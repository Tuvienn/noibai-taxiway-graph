#!/usr/bin/env python3
"""Build the VVNB Segment Graph from the Physical Graph CSV outputs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from itertools import combinations
from pathlib import Path
import xml.etree.ElementTree as ET


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GRAPH_DIR = PROJECT_ROOT / "outputs" / "graphs"
DEFAULT_VERSION = "vvnb_segment_graph_20261211_v1"
PHYSICAL_VERSION = "vvnb_physical_graph_20261211_v1"
GRAPHML_NS = "http://graphml.graphdrawing.org/xmlns"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now_vietnam_iso() -> str:
    return datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def bool_value(value: str) -> bool:
    return str(value).lower() == "true"


def load_physical_graph(graph_dir: Path) -> tuple[list[dict[str, str]], list[dict[str, str]], Path]:
    base = graph_dir / PHYSICAL_VERSION
    manifest_path = base.with_suffix(".manifest.json")
    nodes = read_csv(base.with_name(base.name + "_nodes.csv"))
    edges = read_csv(base.with_name(base.name + "_edges.csv"))
    if not nodes or not edges:
        raise ValueError("Physical Graph CSV rỗng hoặc không tồn tại")
    return nodes, edges, manifest_path


def validate_physical_edges(nodes: list[dict[str, str]], edges: list[dict[str, str]]) -> None:
    node_ids = {row["node_id"] for row in nodes}
    segment_ids = [row["segment_id"] for row in edges]
    errors: list[str] = []
    if len(segment_ids) != len(set(segment_ids)):
        errors.append("Physical Graph có segment_id trùng")
    for edge in edges:
        if edge["node_u"] not in node_ids or edge["node_v"] not in node_ids:
            errors.append(f"segment {edge['segment_id']} tham chiếu node không tồn tại")
        if edge["node_u"] == edge["node_v"]:
            errors.append(f"segment {edge['segment_id']} là self-loop")
    if errors:
        raise ValueError("Physical Graph validation failed:\n- " + "\n- ".join(errors))


def build_segment_nodes(edges: list[dict[str, str]], dataset_version: str) -> list[dict[str, str]]:
    rows = []
    for edge in sorted(edges, key=lambda row: row["segment_id"]):
        rows.append(
            {
                "segment_id": edge["segment_id"],
                "parent_way_id": edge["parent_way_id"],
                "node_u": edge["node_u"],
                "node_v": edge["node_v"],
                "length_m": edge["length_m"],
                "osm_ref": edge["osm_ref"],
                "ref_status": edge["ref_status"],
                "operational_status": edge["operational_status"],
                "duplicate_endpoint_pair_candidate": edge["duplicate_endpoint_pair_candidate"],
                "geometry_wkt_epsg4326": edge["geometry_wkt_epsg4326"],
                "source_ref": edge["source_ref"],
                "dataset_version": dataset_version,
            }
        )
    return rows


def build_adjacencies(edges: list[dict[str, str]], dataset_version: str) -> list[dict[str, str]]:
    incident: dict[str, list[dict[str, str]]] = defaultdict(list)
    for edge in edges:
        incident[edge["node_u"]].append(edge)
        incident[edge["node_v"]].append(edge)

    rows: list[dict[str, str]] = []
    for intersection_node_id in sorted(incident):
        for left, right in combinations(sorted(incident[intersection_node_id], key=lambda row: row["segment_id"]), 2):
            if left["segment_id"] == right["segment_id"]:
                continue
            first, second = sorted((left["segment_id"], right["segment_id"]))
            candidate = bool_value(left["duplicate_endpoint_pair_candidate"]) or bool_value(right["duplicate_endpoint_pair_candidate"])
            rows.append(
                {
                    "adjacency_id": f"adj_{first}__{second}__{intersection_node_id}",
                    "from_segment_id": first,
                    "to_segment_id": second,
                    "intersection_node_id": intersection_node_id,
                    "relation_type": "candidate" if candidate else "confirmed",
                    "confidence": "candidate_duplicate_endpoint" if candidate else "source_osm_node",
                    "source_ref": f"physical_node:{intersection_node_id}",
                    "dataset_version": dataset_version,
                }
            )
    return sorted(rows, key=lambda row: row["adjacency_id"])


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise ValueError(f"Không thể ghi CSV rỗng: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_graphml(path: Path, nodes: list[dict[str, str]], edges: list[dict[str, str]]) -> None:
    ET.register_namespace("", GRAPHML_NS)
    root = ET.Element(f"{{{GRAPHML_NS}}}graphml")
    node_keys = {"parent_way_id": "long", "length_m": "double", "osm_ref": "string", "geometry_wkt_epsg4326": "string", "source_ref": "string", "dataset_version": "string"}
    edge_keys = {"intersection_node_id": "string", "relation_type": "string", "confidence": "string", "source_ref": "string", "dataset_version": "string"}
    for key, attr_type in node_keys.items():
        ET.SubElement(root, f"{{{GRAPHML_NS}}}key", id=f"n_{key}", **{"for": "node", "attr.name": key, "attr.type": attr_type})
    for key, attr_type in edge_keys.items():
        ET.SubElement(root, f"{{{GRAPHML_NS}}}key", id=f"e_{key}", **{"for": "edge", "attr.name": key, "attr.type": attr_type})
    graph = ET.SubElement(root, f"{{{GRAPHML_NS}}}graph", id="vvnb_segment_graph", edgedefault="undirected")
    for node in nodes:
        graph_node = ET.SubElement(graph, f"{{{GRAPHML_NS}}}node", id=node["segment_id"])
        for key in node_keys:
            ET.SubElement(graph_node, f"{{{GRAPHML_NS}}}data", key=f"n_{key}").text = node[key] or ""
    for edge in edges:
        graph_edge = ET.SubElement(graph, f"{{{GRAPHML_NS}}}edge", id=edge["adjacency_id"], source=edge["from_segment_id"], target=edge["to_segment_id"])
        for key in edge_keys:
            ET.SubElement(graph_edge, f"{{{GRAPHML_NS}}}data", key=f"e_{key}").text = edge[key]
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)


def build_graph(graph_dir: Path, version: str) -> dict:
    physical_nodes, physical_edges, physical_manifest_path = load_physical_graph(graph_dir)
    validate_physical_edges(physical_nodes, physical_edges)
    segment_nodes = build_segment_nodes(physical_edges, version)
    adjacency_edges = build_adjacencies(physical_edges, version)
    segment_ids = {row["segment_id"] for row in segment_nodes}
    errors = []
    seen_adjacency: set[tuple[str, str, str]] = set()
    for row in adjacency_edges:
        key = (row["from_segment_id"], row["to_segment_id"], row["intersection_node_id"])
        if row["from_segment_id"] not in segment_ids or row["to_segment_id"] not in segment_ids:
            errors.append(f"adjacency {row['adjacency_id']} references missing segment")
        if row["from_segment_id"] == row["to_segment_id"]:
            errors.append(f"adjacency {row['adjacency_id']} is self-loop")
        if key in seen_adjacency:
            errors.append(f"duplicate adjacency {row['adjacency_id']}")
        seen_adjacency.add(key)
        if row["relation_type"] not in {"confirmed", "candidate"}:
            errors.append(f"invalid relation type {row['relation_type']}")
    if errors:
        raise ValueError("Segment Graph validation failed:\n- " + "\n- ".join(errors))

    output_dir = graph_dir.resolve()
    base = output_dir / version
    segment_nodes_path = base.with_name(base.name + "_nodes.csv")
    adjacency_edges_path = base.with_name(base.name + "_edges.csv")
    graphml_path = base.with_suffix(".graphml")
    manifest_path = base.with_suffix(".manifest.json")
    write_csv(segment_nodes_path, segment_nodes)
    write_csv(adjacency_edges_path, adjacency_edges)
    write_graphml(graphml_path, segment_nodes, adjacency_edges)

    confirmed = sum(row["relation_type"] == "confirmed" for row in adjacency_edges)
    candidate = sum(row["relation_type"] == "candidate" for row in adjacency_edges)
    manifest = {
        "dataset_version": version,
        "created_at": now_vietnam_iso(),
        "input": {"physical_graph_manifest": str(physical_manifest_path.relative_to(PROJECT_ROOT)), "physical_graph_manifest_sha256": sha256_file(physical_manifest_path)},
        "rules": {"segment_node_source": "Physical Graph edge", "adjacency_source": "shared Physical Graph node", "graph_type": "undirected", "duplicate_endpoint_relation": "candidate", "geometric_crossings_connected": False},
        "counts": {"segment_nodes": len(segment_nodes), "adjacency_edges": len(adjacency_edges), "confirmed_adjacencies": confirmed, "candidate_adjacencies": candidate, "intersection_nodes_with_adjacency": len({row["intersection_node_id"] for row in adjacency_edges})},
        "outputs": {
            segment_nodes_path.name: {"path": str(segment_nodes_path.relative_to(PROJECT_ROOT)), "sha256": sha256_file(segment_nodes_path)},
            adjacency_edges_path.name: {"path": str(adjacency_edges_path.relative_to(PROJECT_ROOT)), "sha256": sha256_file(adjacency_edges_path)},
            graphml_path.name: {"path": str(graphml_path.relative_to(PROJECT_ROOT)), "sha256": sha256_file(graphml_path)},
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"manifest": str(manifest_path.relative_to(PROJECT_ROOT)), "counts": manifest["counts"], "outputs": list(manifest["outputs"])}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph-dir", type=Path, default=DEFAULT_GRAPH_DIR)
    parser.add_argument("--version", default=DEFAULT_VERSION)
    args = parser.parse_args()
    result = build_graph(args.graph_dir.resolve(), args.version)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
