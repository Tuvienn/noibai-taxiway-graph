#!/usr/bin/env python3
"""Run a VVNB map-matching pilot report and visual QC map."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = PROJECT_ROOT / "data/processed/vvnb_map_matching_30day_20261211_v1.csv"
DEFAULT_GRAPH = PROJECT_ROOT / "outputs/graphs/vvnb_physical_graph_20261211_v1_edges.geojson"
DEFAULT_SAMPLE = PROJECT_ROOT / "data/processed/vvnb_map_matching_pilot_sample_20261211_v1.csv"
DEFAULT_REPORT_JSON = PROJECT_ROOT / "outputs/reports/vvnb_map_matching_pilot_20261211_v1.json"
DEFAULT_REPORT_MD = PROJECT_ROOT / "outputs/reports/vvnb_map_matching_pilot_20261211_v1.md"
DEFAULT_MAP = PROJECT_ROOT / "outputs/maps/vvnb_map_matching_pilot_20261211_v1.png"
THRESHOLDS = (25, 50, 75)
SAMPLE_DAYS = ("2026-11-03", "2026-11-15", "2026-11-27")
TOP_AIRCRAFT_PER_DAY = 2
MAX_POINTS_PER_TRACK = 2500


def now_vietnam_iso() -> str:
    return datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds")


def true(value: str | None) -> bool:
    return (value or "").lower() == "true"


def select_tracks(input_path: Path) -> dict[tuple[str, str], int]:
    counts = Counter()
    with input_path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            day = row.get("timestamp", "")[:10]
            aircraft = row.get("aircraft_id", "")
            if day in SAMPLE_DAYS and aircraft:
                counts[(day, aircraft)] += 1
    selected = {}
    for day in SAMPLE_DAYS:
        ranked = sorted(
            ((count, aircraft) for (sample_day, aircraft), count in counts.items() if sample_day == day),
            key=lambda item: (-item[0], item[1]),
        )
        for count, aircraft in ranked[:TOP_AIRCRAFT_PER_DAY]:
            selected[(day, aircraft)] = count
    return selected


def empty_segment_stats() -> dict:
    return {
        "nearest_within_75m": 0, "matched_25m": 0, "matched_50m": 0, "matched_75m": 0,
        "distance_sum_m_50m": 0.0, "distance_max_m_50m": 0.0,
        "distance_band_0_10m": 0, "distance_band_10_25m": 0,
        "distance_band_25_50m": 0, "distance_band_50_75m": 0,
    }


def run(input_path: Path, graph_path: Path, sample_path: Path,
        report_json: Path, report_md: Path, map_path: Path) -> dict:
    selected = select_tracks(input_path)
    global_counts = Counter()
    segment_stats = defaultdict(empty_segment_stats)
    sample_rows = defaultdict(list)
    time_min = time_max = None

    with input_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            global_counts["records"] += 1
            timestamp = row.get("timestamp", "")
            time_min = timestamp if time_min is None or timestamp < time_min else time_min
            time_max = timestamp if time_max is None or timestamp > time_max else time_max
            for threshold in THRESHOLDS:
                if true(row.get(f"matched_{threshold}m")):
                    global_counts[f"matched_{threshold}m"] += 1
                else:
                    global_counts[f"unmatched_{threshold}m"] += 1
            segment = row.get("nearest_segment_id", "")
            distance_text = row.get("distance_m", "")
            distance = None
            try:
                distance = float(distance_text)
            except (TypeError, ValueError):
                pass
            if segment and distance is not None and distance <= 75:
                stats = segment_stats[segment]
                stats["nearest_within_75m"] += 1
                if distance <= 10:
                    stats["distance_band_0_10m"] += 1
                elif distance <= 25:
                    stats["distance_band_10_25m"] += 1
                elif distance <= 50:
                    stats["distance_band_25_50m"] += 1
                else:
                    stats["distance_band_50_75m"] += 1
                if true(row.get("matched_25m")):
                    stats["matched_25m"] += 1
                if true(row.get("matched_50m")):
                    stats["matched_50m"] += 1
                    stats["distance_sum_m_50m"] += distance
                    stats["distance_max_m_50m"] = max(stats["distance_max_m_50m"], distance)
                if true(row.get("matched_75m")):
                    stats["matched_75m"] += 1

            key = (timestamp[:10], row.get("aircraft_id", ""))
            if key in selected:
                sample_rows[key].append({
                    "source_row": row.get("source_row", ""),
                    "day": timestamp[:10],
                    "aircraft_id": row.get("aircraft_id", ""),
                    "timestamp": timestamp,
                    "latitude": row.get("latitude", ""),
                    "longitude": row.get("longitude", ""),
                    "nearest_segment_id": segment,
                    "distance_m": row.get("distance_m", ""),
                    "matched_25m": row.get("matched_25m", ""),
                    "matched_50m": row.get("matched_50m", ""),
                    "matched_75m": row.get("matched_75m", ""),
                })

    sample_flat = []
    for key, rows in sample_rows.items():
        stride = max(1, len(rows) // MAX_POINTS_PER_TRACK)
        sample_flat.extend(rows[::stride])
    sample_path.parent.mkdir(parents=True, exist_ok=True)
    with sample_path.open("w", newline="", encoding="utf-8") as handle:
        fields = ["source_row", "day", "aircraft_id", "timestamp", "latitude", "longitude",
                  "nearest_segment_id", "distance_m", "matched_25m", "matched_50m", "matched_75m"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(sample_flat)

    per_segment = []
    for segment, stats in sorted(segment_stats.items()):
        matched50 = stats["matched_50m"]
        stats["unmatched_50m_within_75m"] = stats["nearest_within_75m"] - matched50
        stats["mean_distance_m_50m"] = round(stats["distance_sum_m_50m"] / matched50, 3) if matched50 else None
        stats["distance_max_m_50m"] = round(stats["distance_max_m_50m"], 3)
        per_segment.append({"segment_id": segment, **stats})
    per_segment.sort(key=lambda item: (-item["unmatched_50m_within_75m"], item["segment_id"]))

    sample_counts = Counter()
    for row in sample_flat:
        for threshold in THRESHOLDS:
            sample_counts[f"matched_{threshold}m"] += int(true(row[f"matched_{threshold}m"]))
    sample_summary = {
        "selected_tracks": [{"day": day, "aircraft_id": aircraft, "source_records": count}
                            for (day, aircraft), count in sorted(selected.items())],
        "sample_rows_written": len(sample_flat),
        "match_rates": {
            str(threshold): round(sample_counts[f"matched_{threshold}m"] / len(sample_flat), 6)
            if sample_flat else 0.0
            for threshold in THRESHOLDS
        },
    }

    report = {
        "dataset_version": "vvnb_map_matching_pilot_20261211_v1",
        "created_at": now_vietnam_iso(),
        "input": {
            "map_matching_csv": str(input_path),
            "graph_geojson": str(graph_path),
            "records": global_counts["records"],
            "time_min": time_min,
            "time_max": time_max,
        },
        "rules": {
            "primary_threshold_m": 50,
            "sensitivity_thresholds_m": [25, 75],
            "segment_unmatched_definition": "nearest_segment_id within 75m but matched_50m=false",
            "outside_graph_definition": "nearest_segment_id empty or distance_m >75m",
            "sample_days": list(SAMPLE_DAYS),
            "top_aircraft_per_day": TOP_AIRCRAFT_PER_DAY,
            "max_points_per_track": MAX_POINTS_PER_TRACK,
        },
        "global_counts": dict(global_counts),
        "per_segment": per_segment,
        "visual_sample": sample_summary,
        "outputs": {
            "sample_csv": str(sample_path),
            "report_json": str(report_json),
            "report_markdown": str(report_md),
            "map_png": str(map_path),
        },
        "interpretation": {
            "status": "vvnb_pilot_completed",
            "note": "Pilot dùng dữ liệu VVNB; không dùng pilot Tân Sơn Nhất cũ. Unmatched không phải nhãn lỗi vận hành.",
        },
    }

    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown = [
        "# VVNB Map Matching Pilot",
        "",
        "- Trạng thái: **vvnb_pilot_completed**",
        "- Ngưỡng chính: 50 m; độ nhạy: 25 m và 75 m.",
        "- Mẫu trực quan: ba ngày cách nhau trong tháng 11/2026, hai aircraft có nhiều bản ghi nhất mỗi ngày.",
        "",
        "## Kết quả toàn bộ file",
        "",
        json.dumps(dict(global_counts), ensure_ascii=False, indent=2),
        "",
        "## Quy ước unmatched theo segment",
        "",
        "- Nếu có nearest segment trong 75 m nhưng không matched ở 50 m: unmatched_50m_within_75m.",
        "- Nếu không có nearest segment trong 75 m: ngoài vùng hỗ trợ graph ở ngưỡng pilot.",
        "- Đây là cờ chất lượng map matching, không phải nhãn ùn tắc hay lỗi khai thác.",
        "",
        "## Giới hạn",
        "",
        "- Mẫu trực quan phục vụ QC, không thay thế thống kê toàn bộ 30 ngày.",
        "- OSM geometry chưa phải bản đồ khai thác chính thức.",
        "- Các cặp geometry trùng vẫn giữ candidate flag theo chính sách QC.",
    ]
    report_md.parent.mkdir(parents=True, exist_ok=True)
    report_md.write_text("\n".join(markdown) + "\n", encoding="utf-8")

    create_map(graph_path, sample_flat, map_path)
    return report


def create_map(graph_path: Path, sample_rows: list[dict], output_path: Path) -> None:
    import matplotlib.pyplot as plt

    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    fig, axes = plt.subplots(1, 3, figsize=(20, 7), constrained_layout=True)
    colors = {True: "#1677ff", False: "#d62728"}
    for axis, threshold in zip(axes, THRESHOLDS):
        for feature in graph["features"]:
            coords = feature["geometry"]["coordinates"]
            axis.plot([point[0] for point in coords], [point[1] for point in coords],
                      color="#b8b8b8", linewidth=0.45, alpha=0.75, zorder=1)
        for row in sample_rows:
            try:
                lon, lat = float(row["longitude"]), float(row["latitude"])
            except (TypeError, ValueError):
                continue
            matched = true(row[f"matched_{threshold}m"])
            axis.scatter(lon, lat, s=4, alpha=0.45, color=colors[matched], zorder=2)
        axis.set_title(f"Ngưỡng {threshold} m")
        axis.set_xlabel("Kinh độ")
        axis.set_ylabel("Vĩ độ")
        axis.grid(alpha=0.2)
        axis.set_aspect("equal", adjustable="box")
    fig.suptitle("VVNB Map Matching Pilot — xanh: matched, đỏ: unmatched")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--graph", type=Path, default=DEFAULT_GRAPH)
    parser.add_argument("--sample", type=Path, default=DEFAULT_SAMPLE)
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT_JSON)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    parser.add_argument("--map", type=Path, default=DEFAULT_MAP)
    args = parser.parse_args()
    print(json.dumps(run(
        args.input.resolve(), args.graph.resolve(), args.sample.resolve(),
        args.report_json.resolve(), args.report_md.resolve(), args.map.resolve(),
    ), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
