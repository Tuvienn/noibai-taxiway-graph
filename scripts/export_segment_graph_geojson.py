#!/usr/bin/env python3
"""Export VVNB Segment Graph nodes and adjacency relations as GeoJSON."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_NODES = PROJECT_ROOT / "outputs/graphs/vvnb_segment_graph_20261211_v1_nodes.csv"
DEFAULT_EDGES = PROJECT_ROOT / "outputs/graphs/vvnb_segment_graph_20261211_v1_edges.csv"
DEFAULT_PHYSICAL_NODES = PROJECT_ROOT / "outputs/graphs/vvnb_physical_graph_20261211_v1_nodes.csv"
DEFAULT_MANIFEST = PROJECT_ROOT / "outputs/graphs/vvnb_segment_graph_20261211_v1.manifest.json"
DEFAULT_OUT_NODES = PROJECT_ROOT / "outputs/graphs/vvnb_segment_graph_20261211_v1_nodes.geojson"
DEFAULT_OUT_EDGES = PROJECT_ROOT / "outputs/graphs/vvnb_segment_graph_20261211_v1_edges.geojson"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_linestring(value: str) -> list[list[float]]:
    text = value.strip()
    if not text.upper().startswith("LINESTRING"):
        raise ValueError(f"Unsupported geometry: {value[:40]}")
    body = text[text.find("(") + 1 : text.rfind(")")]
    return [[float(part) for part in pair.strip().split()] for pair in body.split(",")]


def feature_collection(features: list[dict]) -> dict:
    return {"type": "FeatureCollection", "features": features}


def run(nodes_path: Path, edges_path: Path, physical_nodes_path: Path,
        manifest_path: Path, output_nodes: Path, output_edges: Path) -> dict:
    physical_coords = {}
    with physical_nodes_path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            physical_coords[row["node_id"]] = [float(row["lon"]), float(row["lat"])]

    node_features = []
    node_ids = set()
    with nodes_path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            node_ids.add(row["segment_id"])
            properties = {key: value for key, value in row.items() if key != "geometry_wkt_epsg4326"}
            properties["geometry_semantics"] = "segment_geometry_as_graph_node"
            node_features.append({
                "type": "Feature",
                "id": row["segment_id"],
                "geometry": {"type": "LineString", "coordinates": parse_linestring(row["geometry_wkt_epsg4326"])},
                "properties": properties,
            })

    edge_features = []
    edge_ids = set()
    missing_intersection_nodes = []
    with edges_path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            edge_ids.add(row["adjacency_id"])
            point = physical_coords.get(row["intersection_node_id"])
            if point is None:
                missing_intersection_nodes.append(row["intersection_node_id"])
                continue
            properties = dict(row)
            properties["geometry_semantics"] = "shared_physical_node_point"
            edge_features.append({
                "type": "Feature",
                "id": row["adjacency_id"],
                "geometry": {"type": "Point", "coordinates": point},
                "properties": properties,
            })

    output_nodes.parent.mkdir(parents=True, exist_ok=True)
    output_edges.parent.mkdir(parents=True, exist_ok=True)
    output_nodes.write_text(json.dumps(feature_collection(node_features), ensure_ascii=False, indent=2), encoding="utf-8")
    output_edges.write_text(json.dumps(feature_collection(edge_features), ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.setdefault("outputs", {})
    manifest["outputs"]["vvnb_segment_graph_20261211_v1_nodes.geojson"] = {
        "path": str(output_nodes.relative_to(PROJECT_ROOT)),
        "sha256": sha256(output_nodes),
    }
    manifest["outputs"]["vvnb_segment_graph_20261211_v1_edges.geojson"] = {
        "path": str(output_edges.relative_to(PROJECT_ROOT)),
        "sha256": sha256(output_edges),
    }
    manifest.setdefault("geojson", {})
    manifest["geojson"].update({
        "storage_crs": "EPSG:4326",
        "node_geometry_semantics": "Each Segment Graph node is represented by its taxiway segment LineString.",
        "edge_geometry_semantics": "Each adjacency edge is represented by a Point at the shared Physical Graph node.",
        "candidate_relations_preserved": True,
    })
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "status": "segment_graph_geojson_created",
        "segment_node_features": len(node_features),
        "adjacency_edge_features": len(edge_features),
        "missing_intersection_nodes": sorted(set(missing_intersection_nodes)),
        "outputs": [str(output_nodes), str(output_edges), str(manifest_path)],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nodes", type=Path, default=DEFAULT_NODES)
    parser.add_argument("--edges", type=Path, default=DEFAULT_EDGES)
    parser.add_argument("--physical-nodes", type=Path, default=DEFAULT_PHYSICAL_NODES)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output-nodes", type=Path, default=DEFAULT_OUT_NODES)
    parser.add_argument("--output-edges", type=Path, default=DEFAULT_OUT_EDGES)
    args = parser.parse_args()
    print(json.dumps(run(
        args.nodes.resolve(), args.edges.resolve(), args.physical_nodes.resolve(),
        args.manifest.resolve(), args.output_nodes.resolve(), args.output_edges.resolve(),
    ), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
