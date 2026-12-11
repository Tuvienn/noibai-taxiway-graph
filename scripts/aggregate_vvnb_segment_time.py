#!/usr/bin/env python3
"""Aggregate VVNB trajectory QC rows into time-bin by taxiway-segment tables."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "processed" / "vvnb_trajectory_qc_20261211_v1.csv"
DEFAULT_SOURCE_INPUT = Path("/Users/vientu/NCKH/VVNB_ground_all (1).csv")
DEFAULT_OUTPUT_5MIN = PROJECT_ROOT / "data" / "processed" / "vvnb_segment_time_5min_20261211_v1.csv"
DEFAULT_OUTPUT_1MIN = PROJECT_ROOT / "data" / "processed" / "vvnb_segment_time_1min_20261211_v1.csv"
DEFAULT_REPORT_JSON = PROJECT_ROOT / "outputs" / "reports" / "vvnb_segment_time_aggregation_20261211_v1.json"
DEFAULT_REPORT_MD = PROJECT_ROOT / "outputs" / "reports" / "vvnb_segment_time_aggregation_20261211_v1.md"
BIN_MINUTES = (5, 1)
OUTPUT_FIELDS = [
    "time_bin_start", "bin_minutes", "segment_id", "records_matched_50m",
    "unique_aircraft_count", "trajectory_session_count", "speed_observed_count",
    "speed_missing_count", "stopped_count_speed_le_1kt",
    "slow_moving_count_speed_1_10kt", "moving_count_speed_gt_10kt",
    "mean_speed_knots", "min_speed_knots", "max_speed_knots",
    "same_segment_continuous_records", "dwell_seconds", "transition_in_count",
    "transition_out_count", "gap_warning_records", "gap_split_records",
]


def now_vietnam_iso() -> str:
    return datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds")


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value)


def floor_timestamp(value: datetime, minutes: int) -> datetime:
    seconds = minutes * 60
    return datetime.fromtimestamp(int(value.timestamp() // seconds) * seconds, tz=value.tzinfo)


def true(value: str | None) -> bool:
    return (value or "").strip().lower() == "true"


def new_bucket(bin_start: datetime, minutes: int, segment_id: str) -> dict:
    return {
        "time_bin_start": bin_start.isoformat(timespec="seconds"),
        "bin_minutes": minutes, "segment_id": segment_id,
        "aircraft_ids": set(), "session_ids": set(), "records": 0,
        "speed_observed": 0, "speed_missing": 0, "stopped": 0, "slow": 0,
        "moving": 0, "speed_sum": 0.0, "speed_min": None, "speed_max": None,
        "same_segment": 0, "dwell_seconds": 0.0, "transition_in": 0,
        "transition_out": 0, "gap_warning": 0, "gap_split": 0,
    }


def get_bucket(buckets: dict, bin_start: datetime, minutes: int, segment_id: str) -> dict:
    key = (bin_start.isoformat(timespec="seconds"), segment_id)
    if key not in buckets:
        buckets[key] = new_bucket(bin_start, minutes, segment_id)
    return buckets[key]


def add_speed(bucket: dict, value: str) -> bool:
    try:
        speed = float(value)
    except (TypeError, ValueError):
        bucket["speed_missing"] += 1
        return False
    if speed < 0:
        bucket["speed_missing"] += 1
        return False
    bucket["speed_observed"] += 1
    bucket["speed_sum"] += speed
    bucket["speed_min"] = speed if bucket["speed_min"] is None else min(bucket["speed_min"], speed)
    bucket["speed_max"] = speed if bucket["speed_max"] is None else max(bucket["speed_max"], speed)
    if speed <= 1:
        bucket["stopped"] += 1
    elif speed <= 10:
        bucket["slow"] += 1
    else:
        bucket["moving"] += 1
    return True


def write_table(path: Path, buckets: dict) -> int:
    rows = sorted(buckets.values(), key=lambda x: (x["time_bin_start"], x["segment_id"]))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        for item in rows:
            n = item["speed_observed"]
            writer.writerow({
                "time_bin_start": item["time_bin_start"], "bin_minutes": item["bin_minutes"],
                "segment_id": item["segment_id"], "records_matched_50m": item["records"],
                "unique_aircraft_count": len(item["aircraft_ids"]),
                "trajectory_session_count": len(item["session_ids"]),
                "speed_observed_count": n, "speed_missing_count": item["speed_missing"],
                "stopped_count_speed_le_1kt": item["stopped"],
                "slow_moving_count_speed_1_10kt": item["slow"],
                "moving_count_speed_gt_10kt": item["moving"],
                "mean_speed_knots": round(item["speed_sum"] / n, 3) if n else "",
                "min_speed_knots": round(item["speed_min"], 3) if item["speed_min"] is not None else "",
                "max_speed_knots": round(item["speed_max"], 3) if item["speed_max"] is not None else "",
                "same_segment_continuous_records": item["same_segment"],
                "dwell_seconds": round(item["dwell_seconds"], 3),
                "transition_in_count": item["transition_in"],
                "transition_out_count": item["transition_out"],
                "gap_warning_records": item["gap_warning"], "gap_split_records": item["gap_split"],
            })
    return len(rows)


def run(input_path: Path, source_input: Path, output_5min: Path, output_1min: Path,
        report_json: Path, report_md: Path) -> dict:
    buckets = {minutes: {} for minutes in BIN_MINUTES}
    states: dict[str, dict] = {}
    total = invalid = matched = unmatched = alignment_mismatches = 0
    speed_missing_global = 0
    aircraft_ids: set[str] = set()
    segment_ids: set[str] = set()
    daily_counts = Counter()
    gap_counts = Counter()
    transition_counts = Counter()
    min_ts = max_ts = None
    source_handle = None
    source_reader = None
    if source_input.exists():
        source_handle = source_input.open(newline="", encoding="utf-8-sig")
        source_reader = csv.DictReader(source_handle)
    try:
        with input_path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            for row_index, row in enumerate(reader, start=2):
                total += 1
                source_speed = ""
                if source_reader is not None:
                    source_row = next(source_reader, None)
                    if source_row is None or str(row_index) != row.get("source_row", ""):
                        alignment_mismatches += 1
                    else:
                        source_speed = source_row.get("speed_knots", "")
                aircraft = row.get("aircraft_id", "") or "unknown"
                aircraft_ids.add(aircraft)
                try:
                    timestamp = parse_timestamp(row.get("timestamp", ""))
                except (TypeError, ValueError):
                    invalid += 1
                    continue
                daily_counts[timestamp.date().isoformat()] += 1
                min_ts = timestamp if min_ts is None or timestamp < min_ts else min_ts
                max_ts = timestamp if max_ts is None or timestamp > max_ts else max_ts
                gap_status = row.get("gap_status", "")
                gap_counts[gap_status] += 1
                for threshold in (20, 30, 40):
                    if true(row.get(f"transition_valid_{threshold}mps")):
                        transition_counts[str(threshold)] += 1
                is_matched = true(row.get("matched_50m")) and bool(row.get("nearest_segment_id", ""))
                segment = row.get("nearest_segment_id", "") if is_matched else ""
                try:
                    gap_s = float(row.get("gap_s", "")) if row.get("gap_s", "") else None
                except ValueError:
                    gap_s = None
                previous = states.get(aircraft)
                if not is_matched:
                    unmatched += 1
                else:
                    matched += 1
                    segment_ids.add(segment)
                    try:
                        source_speed_value = float(source_speed)
                        if source_speed_value < 0:
                            raise ValueError
                    except (TypeError, ValueError):
                        speed_missing_global += 1
                    for minutes in BIN_MINUTES:
                        current_bin = floor_timestamp(timestamp, minutes)
                        bucket = get_bucket(buckets[minutes], current_bin, minutes, segment)
                        bucket["records"] += 1
                        bucket["aircraft_ids"].add(aircraft)
                        session_id = row.get("trajectory_session_id", "")
                        if session_id:
                            bucket["session_ids"].add(session_id)
                        add_speed(bucket, source_speed)
                        if gap_status == "gap_warning":
                            bucket["gap_warning"] += 1
                        elif gap_status == "gap_split":
                            bucket["gap_split"] += 1
                        valid_transition = true(row.get("transition_valid_30mps"))
                        if previous and previous["matched"] and valid_transition and gap_status == "continuous":
                            if previous["segment"] == segment:
                                bucket["same_segment"] += 1
                                if gap_s is not None and gap_s >= 0:
                                    bucket["dwell_seconds"] += gap_s
                            else:
                                bucket["transition_in"] += 1
                                previous_bin = floor_timestamp(previous["timestamp"], minutes)
                                previous_bucket = get_bucket(
                                    buckets[minutes], previous_bin, minutes, previous["segment"]
                                )
                                previous_bucket["transition_out"] += 1
                if previous is None or gap_status != "out_of_order":
                    states[aircraft] = {
                        "timestamp": timestamp, "matched": is_matched, "segment": segment,
                    }
    finally:
        if source_handle is not None:
            source_handle.close()

    table_rows = {
        "5": write_table(output_5min, buckets[5]),
        "1": write_table(output_1min, buckets[1]),
    }
    missing_days = []
    if min_ts is not None and max_ts is not None:
        cursor = min_ts.date()
        while cursor <= max_ts.date():
            if cursor.isoformat() not in daily_counts:
                missing_days.append(cursor.isoformat())
            cursor += timedelta(days=1)
    report = {
        "dataset_version": "vvnb_segment_time_aggregation_20261211_v1",
        "created_at": now_vietnam_iso(),
        "input": {
            "trajectory_qc_csv": str(input_path), "source_csv": str(source_input),
            "records_total": total, "records_invalid_timestamp": invalid,
            "records_matched_50m": matched, "records_unmatched_50m": unmatched,
            "aircraft_count": len(aircraft_ids), "segment_count": len(segment_ids),
            "time_min": min_ts.isoformat(timespec="seconds") if min_ts else None,
            "time_max": max_ts.isoformat(timespec="seconds") if max_ts else None,
            "distinct_days_with_data": len(daily_counts),
            "missing_days_between_min_max": missing_days,
            "daily_counts": dict(sorted(daily_counts.items())),
            "source_alignment_mismatches": alignment_mismatches,
        },
        "rules": {
            "primary_map_matching_threshold_m": 50, "primary_jump_threshold_mps": 30,
            "sensitivity_jump_thresholds_mps": [20, 40], "continuous_gap_max_s": 60,
            "gap_warning_range_s": [60, 300], "session_split_gap_gt_s": 300,
            "interpolation": False, "stopped_definition": "speed_knots <= 1",
            "slow_moving_definition": "1 < speed_knots <= 10",
            "moving_definition": "speed_knots > 10",
            "unmatched_rows_in_segment_tables": False,
        },
        "quality_counts": {
            "gap_status": dict(gap_counts),
            "transition_valid_by_jump_threshold_mps": dict(transition_counts),
            "speed_missing_rows_for_matched_records": speed_missing_global,
        },
        "outputs": {
            "five_minute_csv": str(output_5min), "one_minute_csv": str(output_1min),
            "report_json": str(report_json), "report_markdown": str(report_md),
            "table_rows_by_bin_minutes": table_rows,
        },
        "interpretation": {
            "status": "segment_time_tables_created",
            "note": "Bảng dẫn xuất chuẩn bị Feature Engineering; chưa phải nhãn ùn tắc và không nội suy gap.",
            "transition_note": "transition_in/out chỉ dùng gap <=60s và transition_valid_30mps=true.",
        },
    }
    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown = [
        "# VVNB Segment–Time Aggregation", "",
        "- Trạng thái: segment_time_tables_created",
        "- Bảng chính: bin 5 phút; bảng độ nhạy: bin 1 phút.",
        "- Map matching chính: 50 m; jump chính: 30 m/s; độ nhạy: 20/40 m/s.",
        "- Không xóa bản ghi nguồn, không nội suy gap và chưa tạo nhãn ùn tắc.", "",
        "## Quy tắc tổng hợp", "",
        "- Chỉ bản ghi matched_50m=true được đưa vào bảng segment–time.",
        "- gap <= 60s mới dùng để tính cùng đoạn, dwell và chuyển đoạn.",
        "- 60 < gap <= 300s là cảnh báo; gap > 300s là phiên mới.",
        "- Dừng/chậm dựa trên speed_knots: dừng <=1, chậm 1–10, di chuyển >10.", "",
        "## Kết quả", "",
        "JSON summary:",
        json.dumps({"input": report["input"], "quality_counts": report["quality_counts"],
                    "table_rows_by_bin_minutes": table_rows}, ensure_ascii=False, indent=2),
        "", "## Giới hạn", "",
        "- Các biến dừng/chậm là feature mô tả chuyển động, chưa phải nhãn ùn tắc.",
        "- Tốc độ được ghép từ file nguồn theo source_row; kiểm tra source_alignment_mismatches trước khi dùng.",
        "- Ngày không có dữ liệu được giữ là missing, không nội suy.",
    ]
    report_md.parent.mkdir(parents=True, exist_ok=True)
    report_md.write_text("\n".join(markdown) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--source-input", type=Path, default=DEFAULT_SOURCE_INPUT)
    parser.add_argument("--output-5min", type=Path, default=DEFAULT_OUTPUT_5MIN)
    parser.add_argument("--output-1min", type=Path, default=DEFAULT_OUTPUT_1MIN)
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT_JSON)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    args = parser.parse_args()
    report = run(args.input.resolve(), args.source_input.resolve(), args.output_5min.resolve(),
                 args.output_1min.resolve(), args.report_json.resolve(), args.report_md.resolve())
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
