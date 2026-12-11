#!/usr/bin/env python3
"""Run structural QC and render a visual map for a VVNB Physical Graph."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GRAPH_DIR = PROJECT_ROOT / "outputs" / "graphs"
DEFAULT_MAP_DIR = PROJECT_ROOT / "outputs" / "maps"
DEFAULT_REPORT_DIR = PROJECT_ROOT / "outputs" / "reports"
DEFAULT_VERSION = "vvnb_physical_graph_20261211_v1"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def connected_components(node_ids: set[str], edges: list[dict[str, str]]) -> int:
    parent = {node_id: node_id for node_id in node_ids}

    def find(node_id: str) -> str:
        while parent[node_id] != node_id:
            parent[node_id] = parent[parent[node_id]]
            node_id = parent[node_id]
        return node_id

    for edge in edges:
        left, right = find(edge["node_u"]), find(edge["node_v"])
        if left != right:
            parent[right] = left
    return len({find(node_id) for node_id in parent})


def render_map(nodes_geojson: dict, edges_geojson: dict, output_path: Path, version: str) -> None:
    fig, ax = plt.subplots(figsize=(12, 9), dpi=160)
    for feature in edges_geojson["features"]:
        coordinates = feature["geometry"]["coordinates"]
        xs = [point[0] for point in coordinates]
        ys = [point[1] for point in coordinates]
        ax.plot(xs, ys, color="#35688d", linewidth=1.05, alpha=0.78, zorder=1)

    grouped = defaultdict(list)
    for feature in nodes_geojson["features"]:
        props = feature["properties"]
        lon, lat = feature["geometry"]["coordinates"]
        grouped[props["node_type"]].append((lon, lat))
    styles = {
        "endpoint": {"color": "#d97706", "size": 22, "label": "Endpoint"},
        "junction": {"color": "#b42318", "size": 13, "label": "Junction"},
    }
    for node_type, points in grouped.items():
        style = styles.get(node_type, {"color": "#444444", "size": 12, "label": node_type})
        ax.scatter([point[0] for point in points], [point[1] for point in points], s=style["size"], c=style["color"], label=style["label"], alpha=0.85, zorder=2, edgecolors="none")
    ax.set_title(f"VVNB Physical Graph QC — {version}")
    ax.set_xlabel("Longitude (EPSG:4326)")
    ax.set_ylabel("Latitude (EPSG:4326)")
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, linewidth=0.35, alpha=0.35)
    ax.legend(loc="best")
    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def run_qc(graph_dir: Path, map_dir: Path, report_dir: Path, version: str) -> dict:
    base = graph_dir / version
    manifest_path = base.with_suffix(".manifest.json")
    nodes_csv_path = base.with_name(base.name + "_nodes.csv")
    edges_csv_path = base.with_name(base.name + "_edges.csv")
    nodes_geojson_path = base.with_name(base.name + "_nodes.geojson")
    edges_geojson_path = base.with_name(base.name + "_edges.geojson")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    nodes = read_csv(nodes_csv_path)
    edges = read_csv(edges_csv_path)
    nodes_geojson = json.loads(nodes_geojson_path.read_text(encoding="utf-8"))
    edges_geojson = json.loads(edges_geojson_path.read_text(encoding="utf-8"))
    node_ids = {row["node_id"] for row in nodes}
    degree = Counter()
    for edge in edges:
        degree[edge["node_u"]] += 1
        degree[edge["node_v"]] += 1

    duplicate_keys = Counter(tuple(sorted((edge["node_u"], edge["node_v"]))) for edge in edges)
    duplicate_pairs = {key for key, count in duplicate_keys.items() if count > 1}
    checks = {
        "manifest_node_count_matches_csv": len(nodes) == manifest["counts"]["nodes"],
        "manifest_edge_count_matches_csv": len(edges) == manifest["counts"]["edges"],
        "all_edge_endpoints_exist": all(edge["node_u"] in node_ids and edge["node_v"] in node_ids for edge in edges),
        "no_self_loops": all(edge["node_u"] != edge["node_v"] for edge in edges),
        "duplicate_endpoint_pairs_flagged": all(
            (tuple(sorted((edge["node_u"], edge["node_v"]))) in duplicate_pairs)
            == (edge.get("duplicate_endpoint_pair_candidate", "false").lower() == "true")
            for edge in edges
        ),
        "all_lengths_positive": all(float(edge["length_m"]) > 0 for edge in edges),
        "all_edges_active": all(edge["operational_status"] == "active_candidate" for edge in edges),
        "geojson_node_count_matches_csv": len(nodes_geojson["features"]) == len(nodes),
        "geojson_edge_count_matches_csv": len(edges_geojson["features"]) == len(edges),
    }
    lengths = [float(edge["length_m"]) for edge in edges]
    short_edges = [edge for edge in edges if float(edge["length_m"]) < 10.0]
    high_degree_nodes = [node_id for node_id, value in degree.items() if value >= 5]
    zero_degree_nodes = sorted(node_id for node_id in node_ids if degree[node_id] == 0)
    bbox = {
        "min_lon": min(feature["geometry"]["coordinates"][0] for feature in nodes_geojson["features"]),
        "min_lat": min(feature["geometry"]["coordinates"][1] for feature in nodes_geojson["features"]),
        "max_lon": max(feature["geometry"]["coordinates"][0] for feature in nodes_geojson["features"]),
        "max_lat": max(feature["geometry"]["coordinates"][1] for feature in nodes_geojson["features"]),
    }
    map_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    map_path = map_dir / f"{version}_qc.png"
    render_map(nodes_geojson, edges_geojson, map_path, version)
    qc = {
        "dataset_version": version,
        "status": "PASS_WITH_WARNINGS" if all(checks.values()) and (duplicate_pairs or short_edges or high_degree_nodes) else ("PASS" if all(checks.values()) else "REVIEW_REQUIRED"),
        "input_graph_manifest": {"path": str(manifest_path.relative_to(PROJECT_ROOT)), "sha256": sha256_file(manifest_path)},
        "counts": {"nodes": len(nodes), "edges": len(edges), "connected_components": connected_components(node_ids, edges), "zero_degree_nodes": len(zero_degree_nodes), "short_edges_lt_10m": len(short_edges), "high_degree_nodes_ge_5": len(high_degree_nodes), "duplicate_endpoint_pairs": len(duplicate_pairs), "duplicate_endpoint_edges": sum(duplicate_keys[key] for key in duplicate_pairs)},
        "edge_length_m": {"min": round(min(lengths), 3), "max": round(max(lengths), 3), "mean": round(sum(lengths) / len(lengths), 3)},
        "node_degree_distribution": dict(sorted(Counter(degree.values()).items())),
        "bbox_epsg4326": bbox,
        "checks": checks,
        "warnings": {"zero_degree_node_ids": zero_degree_nodes, "short_edge_ids": [edge["edge_id"] for edge in short_edges], "high_degree_node_ids": high_degree_nodes, "duplicate_endpoint_pairs": [{"node_u": key[0], "node_v": key[1], "edge_ids": [edge["edge_id"] for edge in edges if tuple(sorted((edge["node_u"], edge["node_v"]))) == key]} for key in sorted(duplicate_pairs)]},
        "map": {"path": str(map_path.relative_to(PROJECT_ROOT)), "sha256": sha256_file(map_path)},
    }
    json_path = report_dir / f"{version}_qc.json"
    md_path = report_dir / f"{version}_qc.md"
    json_path.write_text(json.dumps(qc, ensure_ascii=False, indent=2), encoding="utf-8")
    failed = [name for name, passed in checks.items() if not passed]
    markdown = [
        f"# QC Report — {version}",
        "",
        f"**Status:** {qc['status']}",
        "",
        "## Summary",
        "",
        f"- Nodes: {len(nodes)}",
        f"- Edges: {len(edges)}",
        f"- Connected components: {qc['counts']['connected_components']}",
        f"- Edge length (m): min {qc['edge_length_m']['min']}, max {qc['edge_length_m']['max']}, mean {qc['edge_length_m']['mean']}",
        f"- Short edges < 10 m: {len(short_edges)}",
        f"- High-degree nodes (degree ≥ 5): {len(high_degree_nodes)}",
        "",
        "## Automated checks",
        "",
    ]
    markdown.extend(f"- `{name}`: {'PASS' if passed else 'FAIL'}" for name, passed in checks.items())
    markdown.extend([
        "",
        "## Interpretation",
        "",
        "- Graph được tạo từ OSM `source_node_ids`; không tự nối giao cắt hình học thiếu bằng chứng OSM.",
        "- Các edge trùng endpoint được giữ để bảo toàn provenance và chỉ là `duplicate_endpoint_pair_candidate`; không coi là adjacency chắc chắn trong Segment Graph.",
        "- Các cảnh báo (nếu có) cần được xem xét trước khi sửa graph hoặc xây Segment Graph.",
        f"- Bản đồ QC: `{map_path.relative_to(PROJECT_ROOT)}`",
        "",
        "## Limitations",
        "",
        "- Bản đồ này chưa phải bản đồ khai thác sân bay chính thức.",
        "- Chưa kiểm chứng đầy đủ với AIP hoặc dữ liệu vận hành.",
    ])
    if failed:
        markdown.extend(["", "## Failed checks", "", *[f"- `{name}`" for name in failed]])
    md_path.write_text("\n".join(markdown) + "\n", encoding="utf-8")
    qc["report"] = {"json_path": str(json_path.relative_to(PROJECT_ROOT)), "markdown_path": str(md_path.relative_to(PROJECT_ROOT)), "markdown_sha256": sha256_file(md_path)}
    json_path.write_text(json.dumps(qc, ensure_ascii=False, indent=2), encoding="utf-8")
    return qc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph-dir", type=Path, default=DEFAULT_GRAPH_DIR)
    parser.add_argument("--map-dir", type=Path, default=DEFAULT_MAP_DIR)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    parser.add_argument("--version", default=DEFAULT_VERSION)
    args = parser.parse_args()
    qc = run_qc(args.graph_dir.resolve(), args.map_dir.resolve(), args.report_dir.resolve(), args.version)
    print(json.dumps(qc, ensure_ascii=False, indent=2))
    if qc["status"] == "REVIEW_REQUIRED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
