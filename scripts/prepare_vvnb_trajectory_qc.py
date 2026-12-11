#!/usr/bin/env python3
"""Create a stream-derived trajectory QC table from VVNB map-matched data."""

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
DEFAULT_INPUT = PROJECT_ROOT / "data" / "processed" / "vvnb_map_matching_30day_20261211_v1.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "processed" / "vvnb_trajectory_qc_20261211_v1.csv"
DEFAULT_REPORT_JSON = PROJECT_ROOT / "outputs" / "reports" / "vvnb_trajectory_cleaning_qc_20261211_v1.json"
DEFAULT_REPORT_MD = PROJECT_ROOT / "outputs" / "reports" / "vvnb_trajectory_cleaning_qc_20261211_v1.md"
SPEED_THRESHOLDS = (20, 30, 40)
WGS84_TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32648", always_xy=True)


def now_vietnam_iso() -> str:
    return datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds")


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value)


def run(input_path: Path, output_path: Path, report_json: Path, report_md: Path) -> dict:
    total = 0
    invalid = 0
    session_count = 0
    aircraft_ids: set[str] = set()
    gap_counts = Counter()
    jump_counts = Counter({threshold: 0 for threshold in SPEED_THRESHOLDS})
    transition_counts = Counter({threshold: 0 for threshold in SPEED_THRESHOLDS})
    out_of_order = 0
    max_speed = 0.0
    max_displacement = 0.0
    daily_counts = Counter()
    states: dict[str, dict] = {}

    with input_path.open(newline="", encoding="utf-8") as source, output_path.open("w", newline="", encoding="utf-8") as destination:
        reader = csv.DictReader(source)
        input_fields = list(reader.fieldnames or [])
        added_fields = ["trajectory_session_id", "gap_s", "displacement_m", "implied_speed_mps", "gap_status"]
        for threshold in SPEED_THRESHOLDS:
            added_fields.extend([f"jump_candidate_{threshold}mps", f"transition_valid_{threshold}mps"])
        added_fields.append("cleaning_reason")
        writer = csv.DictWriter(destination, fieldnames=input_fields + added_fields)
        writer.writeheader()
        for row in reader:
            total += 1
            aircraft_id = row.get("aircraft_id", "") or "unknown"
            aircraft_ids.add(aircraft_id)
            timestamp_text = row.get("timestamp", "")
            try:
                timestamp = parse_ts(timestamp_text)
                lat, lon = float(row["latitude"]), float(row["longitude"])
                x, y = WGS84_TO_UTM.transform(lon, lat)
            except (KeyError, TypeError, ValueError):
                invalid += 1
                row.update({field: "" for field in added_fields})
                row["cleaning_reason"] = "invalid_timestamp_or_coordinate"
                writer.writerow(row)
                continue
            daily_counts[timestamp.date().isoformat()] += 1
            previous = states.get(aircraft_id)
            gap_s = None
            displacement_m = None
            implied_speed_mps = None
            gap_status = "first_record"
            session_number = 1 if previous is None else previous["session_number"]
            reasons: list[str] = []
            if previous is not None:
                gap_s = (timestamp - previous["timestamp"]).total_seconds()
                if gap_s < 0:
                    out_of_order += 1
                    gap_status = "out_of_order"
                    reasons.append("out_of_order")
                else:
                    displacement_m = math.hypot(x - previous["x"], y - previous["y"])
                    max_displacement = max(max_displacement, displacement_m)
                    if gap_s > 0:
                        implied_speed_mps = displacement_m / gap_s
                        max_speed = max(max_speed, implied_speed_mps)
                    if gap_s <= 60:
                        gap_status = "continuous"
                    elif gap_s <= 300:
                        gap_status = "gap_warning"
                        reasons.append("gap_60_300s")
                    else:
                        gap_status = "gap_split"
                        session_number += 1
                        reasons.append("gap_gt_300s")
                    if gap_s == 0:
                        reasons.append("zero_time_gap")
            session_id = f"{aircraft_id}_{timestamp.date().isoformat()}_s{session_number:03d}"
            row.update({
                "trajectory_session_id": session_id,
                "gap_s": round(gap_s, 3) if gap_s is not None else "",
                "displacement_m": round(displacement_m, 3) if displacement_m is not None else "",
                "implied_speed_mps": round(implied_speed_mps, 3) if implied_speed_mps is not None else "",
                "gap_status": gap_status,
            })
            gap_counts[gap_status] += 1
            current_matched = {threshold: row.get(f"matched_{threshold}m", "") == "true" for threshold in (25, 50, 75)}
            previous_matched = previous.get("matched", {}) if previous else {}
            for threshold in SPEED_THRESHOLDS:
                jump = implied_speed_mps is not None and implied_speed_mps > threshold
                transition_valid = bool(previous and gap_status == "continuous" and current_matched.get(50, False) and previous_matched.get(50, False) and not jump)
                row[f"jump_candidate_{threshold}mps"] = str(jump).lower()
                row[f"transition_valid_{threshold}mps"] = str(transition_valid).lower()
                if jump:
                    jump_counts[threshold] += 1
                    reasons.append(f"jump_gt_{threshold}mps")
                if transition_valid:
                    transition_counts[threshold] += 1
            if not previous:
                reasons.append("first_record")
            if row.get("matched_50m") != "true":
                reasons.append("unmatched_at_50m")
            row["cleaning_reason"] = ";".join(dict.fromkeys(reasons))
            writer.writerow(row)
            if gap_s is not None and gap_s >= 0:
                states[aircraft_id] = {"timestamp": timestamp, "x": x, "y": y, "session_number": session_number, "matched": current_matched}
            elif previous is None:
                states[aircraft_id] = {"timestamp": timestamp, "x": x, "y": y, "session_number": session_number, "matched": current_matched}

    report = {
        "dataset_version": "vvnb_trajectory_qc_20261211_v1",
        "created_at": now_vietnam_iso(),
        "input": {"path": str(input_path), "records": total, "invalid_rows": invalid, "aircraft_count": len(aircraft_ids), "distinct_days": len(daily_counts), "daily_counts": dict(sorted(daily_counts.items()))},
        "rules": {"primary_map_matching_threshold_m": 50, "continuous_gap_max_s": 60, "gap_warning_range_s": [60, 300], "session_split_gap_gt_s": 300, "jump_sensitivity_thresholds_mps": list(SPEED_THRESHOLDS), "interpolation": False},
        "counts": {"gap_status": dict(gap_counts), "jump_candidate_by_threshold_mps": dict(jump_counts), "transition_valid_by_threshold_mps": dict(transition_counts), "out_of_order_rows": out_of_order, "max_displacement_m": round(max_displacement, 3), "max_implied_speed_mps": round(max_speed, 3)},
        "outputs": {"trajectory_qc_csv": str(output_path), "report_json": str(report_json), "report_markdown": str(report_md)},
        "interpretation": {"status": "derived_qc_table_created", "note": "Không xóa bản ghi và không nội suy; cleaning_reason chỉ là cờ chẩn đoán."},
    }
    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown = ["# VVNB Trajectory Cleaning & QC", "", f"- Bản ghi: {total}", f"- Aircraft: {len(aircraft_ids)}", "- Ngưỡng Map Matching chính: 50 m", "- Gap liên tục: ≤60 s; gap cảnh báo: 60–300 s; gap >300 s tạo session mới", "- Bước nhảy: độ nhạy 20/30/40 m/s", "", "## Kết quả", "", "```json", json.dumps(report["counts"], ensure_ascii=False, indent=2), "```", "", "## Giới hạn", "", "- Bảng này là dữ liệu dẫn xuất; raw và kết quả map matching không bị sửa.", "- Không nội suy gap hoặc ngày thiếu.", "- `jump_candidate` và `transition_valid` là cờ QC, chưa phải nhãn ùn tắc."]
    report_md.parent.mkdir(parents=True, exist_ok=True)
    report_md.write_text("\n".join(markdown) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT_JSON)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    args = parser.parse_args()
    print(json.dumps(run(args.input.resolve(), args.output.resolve(), args.report_json.resolve(), args.report_md.resolve()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
