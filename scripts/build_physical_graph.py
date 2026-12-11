#!/usr/bin/env python3
"""Build the VVNB physical taxiway graph from normalized OSM data.

The MVP uses OSM node IDs as topology anchors. Geometric crossings without a
shared OSM node are reported separately and are never connected automatically.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

from pyproj import Transformer


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "processed" / "vvnb_spatial_normalized_20261211_v2.json"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "outputs" / "graphs"
DEFAULT_VERSION = "vvnb_physical_graph_20261211_v1"
GRAPHML_NS = "http://graphml.graphdrawing.org/xmlns"
WGS84_TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32648", always_xy=True)
UTM_TO_WGS84 = Transformer.from_crs("EPSG:32648", "EPSG:4326", always_xy=True)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now_vietnam_iso() -> str:
    return datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds")


def distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def wkt_linestring(coords: list[list[float]], decimals: int) -> str:
    return "LINESTRING (" + ", ".join(
        f"{point[0]:.{decimals}f} {point[1]:.{decimals}f}" for point in coords
    ) + ")"


def load_active_taxiways(input_path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    ways = [
        item
        for item in payload["elements"]
        if item.get("osm_type") == "way"
        and item.get("layer") == "taxiway"
        and item.get("operational_status") == "active_candidate"
    ]
    if not ways:
        raise ValueError("Không tìm thấy taxiway active trong normalized input")
    return payload, sorted(ways, key=lambda item: int(item["osm_id"]))


def validate_way_inputs(ways: list[dict[str, Any]]) -> None:
    errors: list[str] = []
    seen_way_ids: set[int] = set()
    for way in ways:
        way_id = int(way["osm_id"])
        if way_id in seen_way_ids:
            errors.append(f"duplicate way id: {way_id}")
        seen_way_ids.add(way_id)
        node_ids = way.get("source_node_ids") or []
        coords4326 = way["geometry_epsg4326"]["coordinates"]
        coords32648 = way["geometry_epsg32648"]["coordinates"]
        if len(node_ids) != len(coords4326) or len(node_ids) != len(coords32648):
            errors.append(f"way {way_id}: node/coordinate length mismatch")
        if len(node_ids) < 2:
            errors.append(f"way {way_id}: fewer than two source nodes")
        if way.get("source_node_ids_status") != "present":
            errors.append(f"way {way_id}: source_node_ids_status is not present")
        for point in coords32648:
            if len(point) != 2 or not all(math.isfinite(float(value)) for value in point):
                errors.append(f"way {way_id}: invalid projected coordinate")
    if errors:
        raise ValueError("Input validation failed:\n- " + "\n- ".join(errors))


def build_source_node_index(ways: list[dict[str, Any]]) -> tuple[
    dict[int, dict[str, Any]], dict[int, set[int]], set[int]
]:
    nodes: dict[int, dict[str, Any]] = {}
    incidence: dict[int, set[int]] = defaultdict(set)
    repeated_in_way: set[int] = set()
    for way in ways:
        way_id = int(way["osm_id"])
        node_ids = [int(value) for value in way["source_node_ids"]]
        coords4326 = way["geometry_epsg4326"]["coordinates"]
        coords32648 = way["geometry_epsg32648"]["coordinates"]
        counts: dict[int, int] = defaultdict(int)
        for node_id, point4326, point32648 in zip(node_ids, coords4326, coords32648):
            counts[node_id] += 1
            incidence[node_id].add(way_id)
            current = nodes.setdefault(
                node_id,
                {
                    "node_id": f"osm_node_{node_id}",
                    "osm_node_id": node_id,
                    "lon": float(point4326[0]),
                    "lat": float(point4326[1]),
                    "x_m": float(point32648[0]),
                    "y_m": float(point32648[1]),
                    "source_ref": f"osm:node/{node_id}",
                },
            )
            if distance((current["x_m"], current["y_m"]), (float(point32648[0]), float(point32648[1]))) > 0.01:
                raise ValueError(f"OSM node {node_id} has inconsistent coordinates")
        repeated_in_way.update(node_id for node_id, count in counts.items() if count > 1)
    return nodes, incidence, repeated_in_way


def build_edges(
    ways: list[dict[str, Any]],
    nodes: dict[int, dict[str, Any]],
    incidence: dict[int, set[int]],
    repeated_in_way: set[int],
    dataset_version: str,
) -> tuple[list[dict[str, Any]], set[int]]:
    anchors = {
        node_id
        for node_id, way_ids in incidence.items()
        if len(way_ids) >= 2
    } | repeated_in_way
    for way in ways:
        node_ids = [int(value) for value in way["source_node_ids"]]
        anchors.add(node_ids[0])
        anchors.add(node_ids[-1])

    edges: list[dict[str, Any]] = []
    for way in ways:
        way_id = int(way["osm_id"])
        node_ids = [int(value) for value in way["source_node_ids"]]
        coords4326 = way["geometry_epsg4326"]["coordinates"]
        coords32648 = way["geometry_epsg32648"]["coordinates"]
        anchor_indices = [index for index, node_id in enumerate(node_ids) if node_id in anchors]
        for part_number, (start, end) in enumerate(zip(anchor_indices, anchor_indices[1:]), start=1):
            fragment_nodes = node_ids[start : end + 1]
            fragment4326 = coords4326[start : end + 1]
            fragment32648 = coords32648[start : end + 1]
            length_m = sum(
                distance((float(a[0]), float(a[1])), (float(b[0]), float(b[1])))
                for a, b in zip(fragment32648, fragment32648[1:])
            )
            if length_m <= 0:
                continue
            first_node, last_node = fragment_nodes[0], fragment_nodes[-1]
            source_order = "forward"
            if str(first_node) > str(last_node):
                source_order = "reversed"
                first_node, last_node = last_node, first_node
                fragment_nodes = list(reversed(fragment_nodes))
                fragment4326 = list(reversed(fragment4326))
                fragment32648 = list(reversed(fragment32648))
            segment_id = f"vvnb_tw_{way_id}_p{part_number:02d}"
            edges.append(
                {
                    "segment_id": segment_id,
                    "edge_id": segment_id,
                    "parent_way_id": way_id,
                    "node_u": f"osm_node_{first_node}",
                    "node_v": f"osm_node_{last_node}",
                    "from_osm_node_id": first_node,
                    "to_osm_node_id": last_node,
                    "length_m": round(length_m, 3),
                    "osm_ref": way.get("osm_ref"),
                    "ref_status": way.get("ref_status"),
                    "operational_status": way.get("operational_status"),
                    "geometry_epsg4326": fragment4326,
                    "geometry_epsg32648": fragment32648,
                    "source_ref": way.get("source_ref"),
                    "dataset_version": dataset_version,
                    "confidence": "source_osm_nodes",
                    "source_order": source_order,
                }
            )
    if not edges:
        raise ValueError("Không tạo được edge nào từ taxiway active")
    return edges, anchors


def cross(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def proper_intersection(a, b, c, d) -> bool:
    ab_c = cross(a, b, c)
    ab_d = cross(a, b, d)
    cd_a = cross(c, d, a)
    cd_b = cross(c, d, b)
    eps = 1e-7
    return (ab_c > eps and ab_d < -eps or ab_c < -eps and ab_d > eps) and (
        cd_a > eps and cd_b < -eps or cd_a < -eps and cd_b > eps
    )


def intersection_point(a, b, c, d) -> tuple[float, float] | None:
    denominator = (a[0] - b[0]) * (c[1] - d[1]) - (a[1] - b[1]) * (c[0] - d[0])
    if abs(denominator) < 1e-12:
        return None
    factor_a = a[0] * b[1] - a[1] * b[0]
    factor_b = c[0] * d[1] - c[1] * d[0]
    x = (factor_a * (c[0] - d[0]) - (a[0] - b[0]) * factor_b) / denominator
    y = (factor_a * (c[1] - d[1]) - (a[1] - b[1]) * factor_b) / denominator
    return x, y


def detect_crossing_candidates(ways: list[dict[str, Any]], nodes: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for index, way_a in enumerate(ways):
        ids_a = set(int(value) for value in way_a["source_node_ids"])
        coords_a = way_a["geometry_epsg32648"]["coordinates"]
        for way_b in ways[index + 1 :]:
            ids_b = set(int(value) for value in way_b["source_node_ids"])
            shared_ids = ids_a & ids_b
            coords_b = way_b["geometry_epsg32648"]["coordinates"]
            found_for_pair: set[tuple[int, int]] = set()
            for segment_index_a, (a, b) in enumerate(zip(coords_a, coords_a[1:])):
                point_a, point_b = (float(a[0]), float(a[1])), (float(b[0]), float(b[1]))
                for segment_index_b, (c, d) in enumerate(zip(coords_b, coords_b[1:])):
                    point_c, point_d = (float(c[0]), float(c[1])), (float(d[0]), float(d[1]))
                    if not proper_intersection(point_a, point_b, point_c, point_d):
                        continue
                    point = intersection_point(point_a, point_b, point_c, point_d)
                    if point is None:
                        continue
                    if any(distance(point, (nodes[node_id]["x_m"], nodes[node_id]["y_m"])) <= 1.0 for node_id in shared_ids):
                        continue
                    key = (segment_index_a, segment_index_b)
                    if key in found_for_pair:
                        continue
                    found_for_pair.add(key)
                    lon, lat = UTM_TO_WGS84.transform(*point)
                    candidates.append(
                        {
                            "candidate_id": f"crossing_{int(way_a['osm_id'])}_{int(way_b['osm_id'])}_{segment_index_a}_{segment_index_b}",
                            "way_a": int(way_a["osm_id"]),
                            "way_b": int(way_b["osm_id"]),
                            "x_m": round(point[0], 3),
                            "y_m": round(point[1], 3),
                            "lon": round(lon, 8),
                            "lat": round(lat, 8),
                            "evidence": "geometric_only",
                            "action": "do_not_connect_in_mvp",
                        }
                    )
    return sorted(candidates, key=lambda item: item["candidate_id"])


def finalize_nodes(nodes: dict[int, dict[str, Any]], edges: list[dict[str, Any]], incidence: dict[int, set[int]]) -> list[dict[str, Any]]:
    degree: dict[int, int] = defaultdict(int)
    for edge in edges:
        degree[int(edge["from_osm_node_id"])] += 1
        degree[int(edge["to_osm_node_id"])] += 1
    output = []
    for node_id in sorted(degree):
        item = dict(nodes[node_id])
        item.update(
            {
                "node_type": "endpoint" if degree[node_id] == 1 else "junction",
                "degree": degree[node_id],
                "incident_way_count": len(incidence[node_id]),
                "dataset_version": edges[0]["dataset_version"],
                "confidence": "source_osm_node",
            }
        )
        output.append(item)
    return output


def count_connected_components(nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> int:
    parent = {node["node_id"]: node["node_id"] for node in nodes}

    def find(node_id: str) -> str:
        while parent[node_id] != node_id:
            parent[node_id] = parent[parent[node_id]]
            node_id = parent[node_id]
        return node_id

    def union(left: str, right: str) -> None:
        root_left, root_right = find(left), find(right)
        if root_left != root_right:
            parent[root_right] = root_left

    for edge in edges:
        union(edge["node_u"], edge["node_v"])
    return len({find(node_id) for node_id in parent})


def feature_collection(features: list[dict[str, Any]]) -> dict[str, Any]:
    return {"type": "FeatureCollection", "features": features}


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_graphml(path: Path, nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> None:
    ET.register_namespace("", GRAPHML_NS)
    root = ET.Element(f"{{{GRAPHML_NS}}}graphml")
    keys = {
        "node_type": ("node", "string"), "degree": ("node", "int"), "lon": ("node", "double"),
        "lat": ("node", "double"), "osm_node_id": ("node", "long"), "length_m": ("edge", "double"),
        "parent_way_id": ("edge", "long"), "osm_ref": ("edge", "string"), "source_ref": ("edge", "string"),
        "duplicate_endpoint_pair_candidate": ("edge", "boolean"),
        "geometry_wkt_epsg4326": ("edge", "string"), "dataset_version": ("all", "string"),
    }
    for key_id, (scope, attr_type) in keys.items():
        ET.SubElement(root, f"{{{GRAPHML_NS}}}key", id=key_id, **{"for": scope, "attr.name": key_id, "attr.type": attr_type})
    graph = ET.SubElement(root, f"{{{GRAPHML_NS}}}graph", id="vvnb_physical_graph", edgedefault="undirected")
    for node in nodes:
        graph_node = ET.SubElement(graph, f"{{{GRAPHML_NS}}}node", id=node["node_id"])
        for key in ("node_type", "degree", "lon", "lat", "osm_node_id", "dataset_version"):
            ET.SubElement(graph_node, f"{{{GRAPHML_NS}}}data", key=key).text = str(node[key])
    for edge in edges:
        graph_edge = ET.SubElement(graph, f"{{{GRAPHML_NS}}}edge", id=edge["edge_id"], source=edge["node_u"], target=edge["node_v"])
        for key, value in {
            "length_m": edge["length_m"], "parent_way_id": edge["parent_way_id"], "osm_ref": edge["osm_ref"] or "",
            "source_ref": edge["source_ref"], "geometry_wkt_epsg4326": wkt_linestring(edge["geometry_epsg4326"], 8),
            "duplicate_endpoint_pair_candidate": str(edge["duplicate_endpoint_pair_candidate"]).lower(),
            "dataset_version": edge["dataset_version"],
        }.items():
            ET.SubElement(graph_edge, f"{{{GRAPHML_NS}}}data", key=key).text = str(value)
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)


def build_graph(input_path: Path, output_dir: Path, version: str) -> dict[str, Any]:
    payload, ways = load_active_taxiways(input_path)
    validate_way_inputs(ways)
    nodes, incidence, repeated_in_way = build_source_node_index(ways)
    edges, anchors = build_edges(ways, nodes, incidence, repeated_in_way, version)
    endpoint_groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for edge in edges:
        endpoint_groups[tuple(sorted((edge["node_u"], edge["node_v"])))].append(edge)
    duplicate_endpoint_pairs = {key for key, group in endpoint_groups.items() if len(group) > 1}
    for edge in edges:
        edge["duplicate_endpoint_pair_candidate"] = tuple(sorted((edge["node_u"], edge["node_v"]))) in duplicate_endpoint_pairs
    nodes_output = finalize_nodes(nodes, edges, incidence)
    connected_components = count_connected_components(nodes_output, edges)
    crossings = detect_crossing_candidates(ways, nodes)
    output_dir.mkdir(parents=True, exist_ok=True)
    base = output_dir / version

    node_rows = []
    for node in nodes_output:
        node_rows.append({key: node[key] for key in ["node_id", "osm_node_id", "node_type", "degree", "incident_way_count", "lon", "lat", "x_m", "y_m", "source_ref", "dataset_version", "confidence"]})
    edge_rows = []
    for edge in edges:
        edge_rows.append({
            "segment_id": edge["segment_id"], "edge_id": edge["edge_id"], "parent_way_id": edge["parent_way_id"],
            "node_u": edge["node_u"], "node_v": edge["node_v"], "from_osm_node_id": edge["from_osm_node_id"],
            "to_osm_node_id": edge["to_osm_node_id"], "length_m": edge["length_m"], "osm_ref": edge["osm_ref"] or "",
            "ref_status": edge["ref_status"], "operational_status": edge["operational_status"],
            "duplicate_endpoint_pair_candidate": str(edge["duplicate_endpoint_pair_candidate"]).lower(),
            "geometry_wkt_epsg4326": wkt_linestring(edge["geometry_epsg4326"], 8),
            "geometry_wkt_epsg32648": wkt_linestring(edge["geometry_epsg32648"], 3),
            "source_ref": edge["source_ref"], "dataset_version": edge["dataset_version"],
            "confidence": edge["confidence"], "source_order": edge["source_order"],
        })
    write_csv(base.with_name(base.name + "_nodes.csv"), node_rows, list(node_rows[0]))
    write_csv(base.with_name(base.name + "_edges.csv"), edge_rows, list(edge_rows[0]))

    node_features = [
        {"type": "Feature", "id": node["node_id"], "geometry": {"type": "Point", "coordinates": [node["lon"], node["lat"]]}, "properties": {key: value for key, value in node.items() if key not in {"lon", "lat"}}}
        for node in nodes_output
    ]
    edge_features = [
        {"type": "Feature", "id": edge["edge_id"], "geometry": {"type": "LineString", "coordinates": edge["geometry_epsg4326"]}, "properties": {key: value for key, value in edge.items() if key not in {"geometry_epsg4326", "geometry_epsg32648"}}}
        for edge in edges
    ]
    nodes_geojson = base.with_name(base.name + "_nodes.geojson")
    edges_geojson = base.with_name(base.name + "_edges.geojson")
    nodes_geojson.write_text(json.dumps(feature_collection(node_features), ensure_ascii=False, indent=2), encoding="utf-8")
    edges_geojson.write_text(json.dumps(feature_collection(edge_features), ensure_ascii=False, indent=2), encoding="utf-8")
    graphml = base.with_suffix(".graphml")
    write_graphml(graphml, nodes_output, edges)
    crossings_path = base.with_name(base.name + "_unresolved_crossings.json")
    crossings_path.write_text(json.dumps({"type": "geometric_only_candidates", "candidates": crossings}, ensure_ascii=False, indent=2), encoding="utf-8")

    output_files = [nodes_geojson, edges_geojson, graphml, crossings_path, base.with_name(base.name + "_nodes.csv"), base.with_name(base.name + "_edges.csv")]
    manifest = {
        "dataset_version": version,
        "created_at": now_vietnam_iso(),
        "input": {"path": str(input_path.relative_to(PROJECT_ROOT)), "sha256": sha256_file(input_path), "source_snapshot_id": payload["source_snapshot_id"]},
        "scope": {"layer": "taxiway", "operational_status": "active_candidate", "disused_in_graph": False},
        "topology": {"anchor": "OSM source_node_ids", "graph_type": "undirected", "tolerance_m": None, "geometric_crossings_connected": False, "anchor_count": len(anchors), "parallel_endpoint_pairs_allowed": True, "duplicate_endpoint_pairs_not_adjacency": True},
        "counts": {"active_input_ways": len(ways), "nodes": len(nodes_output), "edges": len(edges), "connected_components": connected_components, "duplicate_endpoint_pairs": len(duplicate_endpoint_pairs), "duplicate_endpoint_edges": sum(len(endpoint_groups[key]) for key in duplicate_endpoint_pairs), "unresolved_crossing_candidates": len(crossings), "connected_components_not_forced": True},
        "crs": {"storage": "EPSG:4326", "metric": "EPSG:32648"},
        "outputs": {path.name: {"path": str(path.relative_to(PROJECT_ROOT)), "sha256": sha256_file(path)} for path in output_files},
    }
    manifest_path = base.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"manifest": str(manifest_path.relative_to(PROJECT_ROOT)), "counts": manifest["counts"], "output_files": [str(path.relative_to(PROJECT_ROOT)) for path in output_files]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--version", default=DEFAULT_VERSION)
    args = parser.parse_args()
    result = build_graph(args.input.resolve(), args.output_dir.resolve(), args.version)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
