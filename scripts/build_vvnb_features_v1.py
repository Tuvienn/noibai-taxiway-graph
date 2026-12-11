#!/usr/bin/env python3
"""Build VVNB segment-time Feature Engineering V1 tables."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TRAJECTORY_QC = PROJECT_ROOT / "data" / "processed" / "vvnb_trajectory_qc_20261211_v1.csv"
DEFAULT_AGG_5MIN = PROJECT_ROOT / "data" / "processed" / "vvnb_segment_time_5min_20261211_v1.csv"
DEFAULT_AGG_1MIN = PROJECT_ROOT / "data" / "processed" / "vvnb_segment_time_1min_20261211_v1.csv"
DEFAULT_OUTPUT_5MIN = PROJECT_ROOT / "data" / "processed" / "vvnb_features_5min_20261211_v1.csv"
DEFAULT_OUTPUT_1MIN = PROJECT_ROOT / "data" / "processed" / "vvnb_features_1min_20261211_v1.csv"
DEFAULT_REPORT_JSON = PROJECT_ROOT / "outputs" / "reports" / "vvnb_feature_engineering_v1_20261211.json"
DEFAULT_REPORT_MD = PROJECT_ROOT / "outputs" / "reports" / "vvnb_feature_engineering_v1_20261211.md"

BIN_MINUTES = (5, 1)
DERIVED_STOP_MPS = 0.514444
DERIVED_SLOW_MPS = 5.14444
OUTPUT_FIELDS = [
    "time_bin_start", "bin_minutes", "segment_id", "records_matched_50m",
    "unique_aircraft_count", "trajectory_session_count", "records_per_aircraft",
    "source_speed_observed_count", "source_speed_missing_rate",
    "stopped_count_source_speed_le_1kt", "slow_moving_count_source_speed_1_10kt",
    "moving_count_source_speed_gt_10kt", "same_segment_continuous_records",
    "dwell_seconds", "dwell_seconds_per_aircraft", "transition_in_count",
    "transition_out_count", "transition_total_count", "gap_warning_records",
    "gap_split_records", "derived_speed_valid_count", "derived_speed_coverage_rate",
    "derived_speed_mean_mps", "derived_stopped_count_le_1kt",
    "derived_slow_moving_count_1_10kt", "derived_moving_count_gt_10kt",
]


def now_vietnam_iso() -> str:
    return datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds")


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value)


def floor_timestamp(value: datetime, minutes: int) -> str:
    seconds = minutes * 60
    floored = int(value.timestamp() // seconds) * seconds
    return datetime.fromtimestamp(floored, tz=value.tzinfo).isoformat(timespec="seconds")


def true(value: str | None) -> bool:
    return (value or "").strip().lower() == "true"


def read_derived_speed(trajectory_qc: Path) -> tuple[dict, dict]:
    derived = {minutes: {} for minutes in BIN_MINUTES}
    states: dict[str, dict] = {}
    rows = 0
    valid = Counter()
    with trajectory_qc.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows += 1
            aircraft = row.get("aircraft_id", "") or "unknown"
            try:
                timestamp = parse_timestamp(row.get("timestamp", ""))
            except (TypeError, ValueError):
                continue
            matched = true(row.get("matched_50m")) and bool(row.get("nearest_segment_id", ""))
            segment = row.get("nearest_segment_id", "") if matched else ""
            gap_status = row.get("gap_status", "")
            previous = states.get(aircraft)
            valid_transition = (
                previous is not None
                and previous["matched"]
                and matched
                and previous["segment"] == segment
                and gap_status == "continuous"
                and true(row.get("transition_valid_30mps"))
            )
            speed = None
            try:
                value = float(row.get("implied_speed_mps", ""))
                if value >= 0:
                    speed = value
            except (TypeError, ValueError):
                pass
            if valid_transition and speed is not None:
                for minutes in BIN_MINUTES:
                    key = (floor_timestamp(timestamp, minutes), segment)
                    item = derived[minutes].setdefault(
                        key, {"count": 0, "sum": 0.0, "stopped": 0, "slow": 0, "moving": 0}
                    )
                    item["count"] += 1
                    item["sum"] += speed
                    if speed <= DERIVED_STOP_MPS:
                        item["stopped"] += 1
                    elif speed <= DERIVED_SLOW_MPS:
                        item["slow"] += 1
                    else:
                        item["moving"] += 1
                    valid[minutes] += 1
            if previous is None or gap_status != "out_of_order":
                states[aircraft] = {"matched": matched, "segment": segment}
    return derived, {"trajectory_rows": rows, "derived_valid_by_bin_minutes": dict(valid)}


def transform_table(input_path: Path, output_path: Path, minutes: int, derived: dict) -> tuple[int, int]:
    rows = 0
    records = 0
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with input_path.open(newline="", encoding="utf-8-sig") as source, output_path.open(
        "w", newline="", encoding="utf-8"
    ) as destination:
        reader = csv.DictReader(source)
        writer = csv.DictWriter(destination, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        for row in reader:
            rows += 1
            n_records = int(row["records_matched_50m"])
            n_aircraft = int(row["unique_aircraft_count"])
            records += n_records
            key = (row["time_bin_start"], row["segment_id"])
            speed_count = int(row["speed_observed_count"])
            derived_item = derived.get(key, {"count": 0, "sum": 0.0, "stopped": 0, "slow": 0, "moving": 0})
            derived_count = derived_item["count"]
            transition_total = int(row["transition_in_count"]) + int(row["transition_out_count"])
            writer.writerow({
                "time_bin_start": row["time_bin_start"],
                "bin_minutes": minutes,
                "segment_id": row["segment_id"],
                "records_matched_50m": n_records,
                "unique_aircraft_count": n_aircraft,
                "trajectory_session_count": row["trajectory_session_count"],
                "records_per_aircraft": round(n_records / n_aircraft, 3) if n_aircraft else "",
                "source_speed_observed_count": speed_count,
                "source_speed_missing_rate": round(int(row["speed_missing_count"]) / n_records, 6) if n_records else "",
                "stopped_count_source_speed_le_1kt": row["stopped_count_speed_le_1kt"],
                "slow_moving_count_source_speed_1_10kt": row["slow_moving_count_speed_1_10kt"],
                "moving_count_source_speed_gt_10kt": row["moving_count_speed_gt_10kt"],
                "same_segment_continuous_records": row["same_segment_continuous_records"],
                "dwell_seconds": row["dwell_seconds"],
                "dwell_seconds_per_aircraft": round(float(row["dwell_seconds"]) / n_aircraft, 3) if n_aircraft else "",
                "transition_in_count": row["transition_in_count"],
                "transition_out_count": row["transition_out_count"],
                "transition_total_count": transition_total,
                "gap_warning_records": row["gap_warning_records"],
                "gap_split_records": row["gap_split_records"],
                "derived_speed_valid_count": derived_count,
                "derived_speed_coverage_rate": round(derived_count / n_records, 6) if n_records else "",
                "derived_speed_mean_mps": round(derived_item["sum"] / derived_count, 6) if derived_count else "",
                "derived_stopped_count_le_1kt": derived_item["stopped"],
                "derived_slow_moving_count_1_10kt": derived_item["slow"],
                "derived_moving_count_gt_10kt": derived_item["moving"],
            })
    return rows, records


def run(trajectory_qc: Path, aggregate_5min: Path, aggregate_1min: Path,
        output_5min: Path, output_1min: Path, report_json: Path, report_md: Path) -> dict:
    derived, derived_meta = read_derived_speed(trajectory_qc)
    table_rows = {}
    table_records = {}
    table_rows["5"], table_records["5"] = transform_table(aggregate_5min, output_5min, 5, derived[5])
    table_rows["1"], table_records["1"] = transform_table(aggregate_1min, output_1min, 1, derived[1])
    report = {
        "dataset_version": "vvnb_feature_engineering_v1_20261211",
        "created_at": now_vietnam_iso(),
        "inputs": {
            "trajectory_qc_csv": str(trajectory_qc),
            "segment_time_5min_csv": str(aggregate_5min),
            "segment_time_1min_csv": str(aggregate_1min),
            **derived_meta,
        },
        "rules": {
            "primary_map_matching_threshold_m": 50,
            "primary_jump_threshold_mps": 30,
            "primary_time_bin_minutes": 5,
            "sensitivity_time_bin_minutes": 1,
            "derived_speed_requires_same_segment": True,
            "derived_speed_requires_gap_le_s": 60,
            "derived_speed_requires_transition_valid_30mps": True,
            "derived_stopped_threshold_mps": DERIVED_STOP_MPS,
            "derived_slow_threshold_mps": DERIVED_SLOW_MPS,
            "source_speed_is_reference_only": True,
            "interpolation": False,
            "congestion_label_created": False,
        },
        "features": {
            "count_and_occupancy_proxy": [
                "records_matched_50m", "unique_aircraft_count", "records_per_aircraft",
                "trajectory_session_count", "dwell_seconds", "dwell_seconds_per_aircraft",
            ],
            "movement_and_transition": [
                "transition_in_count", "transition_out_count", "transition_total_count",
                "same_segment_continuous_records",
            ],
            "quality": [
                "source_speed_observed_count", "source_speed_missing_rate",
                "gap_warning_records", "gap_split_records",
            ],
            "derived_speed_sensitivity": [
                "derived_speed_valid_count", "derived_speed_coverage_rate",
                "derived_speed_mean_mps", "derived_stopped_count_le_1kt",
                "derived_slow_moving_count_1_10kt", "derived_moving_count_gt_10kt",
            ],
        },
        "outputs": {
            "five_minute_csv": str(output_5min),
            "one_minute_csv": str(output_1min),
            "report_json": str(report_json),
            "report_markdown": str(report_md),
            "table_rows_by_bin_minutes": table_rows,
            "table_records_by_bin_minutes": table_records,
        },
        "interpretation": {
            "status": "feature_engineering_v1_created",
            "note": "Feature mô tả, chưa phải nhãn ùn tắc và chưa dùng để huấn luyện mô hình.",
        },
    }
    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    report_md.parent.mkdir(parents=True, exist_ok=True)
    report_md.write_text(
        "# VVNB Feature Engineering V1\n\n"
        "- Bảng chính: 5 phút; độ nhạy: 1 phút.\n"
        "- Map matching chính: 50 m; jump chính: 30 m/s.\n"
        "- Feature tốc độ nguồn chỉ là tham khảo vì tỷ lệ thiếu rất cao.\n"
        "- Tốc độ suy ra chỉ tính trên cùng segment, gap <=60 giây và transition hợp lệ.\n"
        "- Chưa tạo nhãn ùn tắc, chưa nội suy và chưa huấn luyện mô hình.\n\n"
        "## Kết quả\n\n"
        + json.dumps({"table_rows": table_rows, "table_records": table_records, "derived_meta": derived_meta},
                     ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trajectory-qc", type=Path, default=DEFAULT_TRAJECTORY_QC)
    parser.add_argument("--aggregate-5min", type=Path, default=DEFAULT_AGG_5MIN)
    parser.add_argument("--aggregate-1min", type=Path, default=DEFAULT_AGG_1MIN)
    parser.add_argument("--output-5min", type=Path, default=DEFAULT_OUTPUT_5MIN)
    parser.add_argument("--output-1min", type=Path, default=DEFAULT_OUTPUT_1MIN)
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT_JSON)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    args = parser.parse_args()
    print(json.dumps(run(
        args.trajectory_qc.resolve(), args.aggregate_5min.resolve(), args.aggregate_1min.resolve(),
        args.output_5min.resolve(), args.output_1min.resolve(),
        args.report_json.resolve(), args.report_md.resolve(),
    ), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
