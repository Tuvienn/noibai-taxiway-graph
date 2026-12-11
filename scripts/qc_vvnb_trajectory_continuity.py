#!/usr/bin/env python3
"""Quality-control the full VVNB map-matching output and trajectory continuity."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path

from pyproj import Transformer


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MATCHES = PROJECT_ROOT / "data" / "processed" / "vvnb_map_matching_30day_20261211_v1.csv"
DEFAULT_REPORT_JSON = PROJECT_ROOT / "outputs" / "reports" / "vvnb_trajectory_continuity_map_matching_qc_20261211_v1.json"
DEFAULT_REPORT_MD = PROJECT_ROOT / "outputs" / "reports" / "vvnb_trajectory_continuity_map_matching_qc_20261211_v1.md"
THRESHOLDS = (25, 50, 75)
WGS84_TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32648", always_xy=True)


def now_vietnam_iso() -> str:
    return datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds")


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value)


def run_qc(matches_path: Path, report_json: Path, report_md: Path) -> dict:
    duplicate_segment_ids = set()
    duplicate_nodes_path = PROJECT_ROOT / "outputs" / "graphs" / "vvnb_segment_graph_20261211_v1_nodes.csv"
    if duplicate_nodes_path.exists():
        with duplicate_nodes_path.open(newline="", encoding="utf-8") as handle:
            duplicate_segment_ids = {row["segment_id"] for row in csv.DictReader(handle) if row.get("duplicate_endpoint_pair_candidate") == "true"}

    counters = {threshold: Counter() for threshold in THRESHOLDS}
    states = {threshold: {} for threshold in THRESHOLDS}
    aircraft_ids = {threshold: set() for threshold in THRESHOLDS}
    total_rows = 0
    invalid_timestamp_rows = 0
    invalid_coordinate_rows = 0
    min_timestamp = max_timestamp = None
    daily_counts = Counter()
    ground_values = Counter()
    duplicate_consecutive_rows = 0
    previous_raw_by_aircraft: dict[str, tuple[datetime, float, float]] = {}

    with matches_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            total_rows += 1
            aircraft_id = row.get("aircraft_id", "") or "unknown"
            ground_values[row.get("ground_status_raw", "")] += 1
            try:
                timestamp = parse_timestamp(row["timestamp"])
            except (KeyError, TypeError, ValueError):
                invalid_timestamp_rows += 1
                continue
            try:
                lat, lon = float(row["latitude"]), float(row["longitude"])
                x, y = WGS84_TO_UTM.transform(lon, lat)
            except (KeyError, TypeError, ValueError):
                invalid_coordinate_rows += 1
                continue
            min_timestamp = timestamp if min_timestamp is None or timestamp < min_timestamp else min_timestamp
            max_timestamp = timestamp if max_timestamp is None or timestamp > max_timestamp else max_timestamp
            daily_counts[timestamp.date().isoformat()] += 1
            previous_raw = previous_raw_by_aircraft.get(aircraft_id)
            if previous_raw and previous_raw[0] == timestamp and previous_raw[1] == lat and previous_raw[2] == lon:
                duplicate_consecutive_rows += 1
            if previous_raw is None or timestamp >= previous_raw[0]:
                previous_raw_by_aircraft[aircraft_id] = (timestamp, lat, lon)

            for threshold in THRESHOLDS:
                aircraft_ids[threshold].add(aircraft_id)
                matched = row.get(f"matched_{threshold}m") == "true"
                counters[threshold]["matched_rows" if matched else "unmatched_rows"] += 1
                segment_id = row.get("nearest_segment_id", "") if matched else ""
                if segment_id in duplicate_segment_ids:
                    counters[threshold]["matched_duplicate_segment_rows"] += 1
                state = states[threshold].get(aircraft_id)
                if state is not None:
                    delta_s = (timestamp - state["timestamp"]).total_seconds()
                    if delta_s < 0:
                        counters[threshold]["out_of_order_pairs"] += 1
                    else:
                        counters[threshold]["consecutive_pairs"] += 1
                        if delta_s == 0:
                            counters[threshold]["zero_time_pairs"] += 1
                        if delta_s > 60:
                            counters[threshold]["gaps_gt_60s"] += 1
                        if delta_s > 300:
                            counters[threshold]["gaps_gt_300s"] += 1
                        displacement_m = math.hypot(x - state["x"], y - state["y"])
                        counters[threshold]["max_displacement_m"] = max(counters[threshold].get("max_displacement_m", 0.0), displacement_m)
                        if delta_s > 0:
                            counters[threshold]["max_implied_speed_mps"] = max(counters[threshold].get("max_implied_speed_mps", 0.0), displacement_m / delta_s)
                        if state["matched"] and matched:
                            counters[threshold]["matched_pairs"] += 1
                            if state["segment_id"] == segment_id:
                                counters[threshold]["same_segment_pairs"] += 1
                            else:
                                counters[threshold]["segment_transitions"] += 1
                    if delta_s < 0:
                        continue
                states[threshold][aircraft_id] = {"timestamp": timestamp, "x": x, "y": y, "matched": matched, "segment_id": segment_id}

    threshold_summaries = []
    for threshold in THRESHOLDS:
        counter = counters[threshold]
        matched_rows = counter["matched_rows"]
        matched_pairs = counter["matched_pairs"]
        threshold_summaries.append({
            "threshold_m": threshold,
            "aircraft_count": len(aircraft_ids[threshold]),
            "matched_rows": matched_rows,
            "unmatched_rows": counter["unmatched_rows"],
            "matched_rate": round(matched_rows / total_rows, 6) if total_rows else 0.0,
            "matched_duplicate_segment_rows": counter["matched_duplicate_segment_rows"],
            "consecutive_pairs": counter["consecutive_pairs"],
            "matched_pairs": matched_pairs,
            "same_segment_pairs": counter["same_segment_pairs"],
            "segment_transitions": counter["segment_transitions"],
            "same_segment_rate": round(counter["same_segment_pairs"] / matched_pairs, 6) if matched_pairs else None,
            "gaps_gt_60s": counter["gaps_gt_60s"],
            "gaps_gt_300s": counter["gaps_gt_300s"],
            "zero_time_pairs": counter["zero_time_pairs"],
            "out_of_order_pairs": counter["out_of_order_pairs"],
            "max_displacement_m": round(counter.get("max_displacement_m", 0.0), 3),
            "max_implied_speed_mps": round(counter.get("max_implied_speed_mps", 0.0), 3),
        })
    report = {
        "dataset_version": "vvnb_trajectory_continuity_map_matching_qc_20261211_v1",
        "created_at": now_vietnam_iso(),
        "input": {"matches_path": str(matches_path), "records": total_rows, "invalid_timestamp_rows": invalid_timestamp_rows, "invalid_coordinate_rows": invalid_coordinate_rows, "timestamp_min": min_timestamp.isoformat() if min_timestamp else None, "timestamp_max": max_timestamp.isoformat() if max_timestamp else None, "distinct_days": len(daily_counts), "daily_counts": dict(sorted(daily_counts.items())), "ground_status_values": dict(ground_values)},
        "primary_threshold_m": 50,
        "sensitivity_thresholds_m": [25, 75],
        "thresholds": threshold_summaries,
        "global_checks": {"timestamp_parse_complete": invalid_timestamp_rows == 0, "coordinate_parse_complete": invalid_coordinate_rows == 0, "consecutive_duplicate_rows": duplicate_consecutive_rows, "aircraft_order_assumption": "file order is used per aircraft; out_of_order_pairs are reported, not sorted in place"},
        "interpretation": {"status": "qc_completed", "primary_threshold": "50m", "note": "Continuity metrics are diagnostics; they do not create congestion labels and do not prove operational taxiway usage."},
    }
    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown = ["# Trajectory Continuity & Map Matching QC", "", "## Scope", "", f"- Input: `{matches_path}`", f"- Records: {total_rows}", f"- Time range: `{report['input']['timestamp_min']}` → `{report['input']['timestamp_max']}`", f"- Primary threshold: **50 m**", "- Sensitivity thresholds: 25 m and 75 m", "", "## Threshold comparison", "", "| Threshold | Matched rate | Matched pairs | Same-segment rate | Segment transitions | Gaps >60 s | Gaps >300 s | Out-of-order |", "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    markdown.extend(f"| {item['threshold_m']} m | {item['matched_rate']:.2%} | {item['matched_pairs']} | {item['same_segment_rate'] if item['same_segment_rate'] is not None else '—'} | {item['segment_transitions']} | {item['gaps_gt_60s']} | {item['gaps_gt_300s']} | {item['out_of_order_pairs']} |" for item in threshold_summaries)
    markdown.extend(["", "## Interpretation", "", "- Ngưỡng 50 m là ngưỡng chính theo phê duyệt; 25 m và 75 m chỉ dùng phân tích độ nhạy.", "- `segment_transitions` là chuyển segment liên tiếp trong dữ liệu matched, không phải nhãn ùn tắc.", "- Gap thời gian và tốc độ suy ra chỉ là cảnh báo chất lượng, chưa dùng để loại dữ liệu tự động.", "- Các segment duplicate được theo dõi riêng và không biến thành adjacency chắc chắn.", "", "## Limitations", "", "- Báo cáo dùng thứ tự xuất hiện trong file theo từng aircraft; các cặp out-of-order được báo cáo, không tự sắp xếp lại.", "- Chưa nội suy ngày 11/11 và chưa tạo feature/label mô hình."])
    report_md.parent.mkdir(parents=True, exist_ok=True)
    report_md.write_text("\n".join(markdown) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches", type=Path, default=DEFAULT_MATCHES)
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT_JSON)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    args = parser.parse_args()
    print(json.dumps(run_qc(args.matches.resolve(), args.report_json.resolve(), args.report_md.resolve()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
