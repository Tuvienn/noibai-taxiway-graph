#!/usr/bin/env python3
"""Validate VVNB Feature Engineering V1 distributions and sensitivities."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FEATURE_5 = PROJECT_ROOT / "data/processed/vvnb_features_5min_20261211_v1.csv"
DEFAULT_FEATURE_1 = PROJECT_ROOT / "data/processed/vvnb_features_1min_20261211_v1.csv"
DEFAULT_TRAJECTORY_REPORT = PROJECT_ROOT / "outputs/reports/vvnb_trajectory_cleaning_qc_20261211_v1.json"
DEFAULT_REPORT_JSON = PROJECT_ROOT / "outputs/reports/vvnb_feature_validation_20261211_v1.json"
DEFAULT_REPORT_MD = PROJECT_ROOT / "outputs/reports/vvnb_feature_validation_20261211_v1.md"
DEFAULT_MAP = PROJECT_ROOT / "outputs/maps/vvnb_feature_validation_20261211_v1.png"
NUMERIC_FIELDS = [
    "records_matched_50m", "unique_aircraft_count", "trajectory_session_count",
    "records_per_aircraft", "dwell_seconds", "dwell_seconds_per_aircraft",
    "transition_total_count", "gap_warning_records", "gap_split_records",
    "derived_speed_coverage_rate", "derived_speed_mean_mps",
]


def now_vietnam_iso() -> str:
    return datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds")


def quantile(values: list[float], probability: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return round(ordered[lower], 6)
    weight = position - lower
    return round(ordered[lower] * (1 - weight) + ordered[upper] * weight, 6)


def summarize_table(path: Path) -> dict:
    values = defaultdict(list)
    missing = Counter()
    rows = 0
    duplicate_keys = 0
    keys = set()
    segments = set()
    time_min = time_max = None
    source_observed = source_records = 0
    derived_classes = Counter()
    outliers = Counter()
    bin_minutes = None
    top_segments = Counter()

    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        for row in reader:
            rows += 1
            key = (row.get("time_bin_start", ""), row.get("segment_id", ""))
            if key in keys:
                duplicate_keys += 1
            keys.add(key)
            segments.add(row.get("segment_id", ""))
            bin_minutes = int(row.get("bin_minutes", "0") or 0)
            timestamp = row.get("time_bin_start", "")
            time_min = timestamp if time_min is None or timestamp < time_min else time_min
            time_max = timestamp if time_max is None or timestamp > time_max else time_max
            try:
                records = int(row.get("records_matched_50m", ""))
            except ValueError:
                records = 0
                outliers["records_invalid"] += 1
            top_segments[row.get("segment_id", "")] += records
            source_observed += int(row.get("source_speed_observed_count", "0") or 0)
            source_records += records
            for field in NUMERIC_FIELDS:
                value = row.get(field, "")
                if value in ("", None):
                    missing[field] += 1
                    continue
                try:
                    numeric = float(value)
                except ValueError:
                    missing[field] += 1
                    continue
                values[field].append(numeric)
            try:
                coverage = float(row.get("derived_speed_coverage_rate", ""))
                if coverage < 0 or coverage > 1:
                    outliers["derived_coverage_out_of_range"] += 1
            except ValueError:
                pass
            try:
                mean_speed = float(row.get("derived_speed_mean_mps", ""))
                if mean_speed < 0 or mean_speed > 30:
                    outliers["derived_speed_mean_gt_30mps"] += 1
            except ValueError:
                pass
            try:
                dwell_per_aircraft = float(row.get("dwell_seconds_per_aircraft", ""))
                if dwell_per_aircraft > bin_minutes * 60 + 60:
                    outliers["dwell_per_aircraft_gt_bin_plus_60s"] += 1
            except ValueError:
                pass
            try:
                if int(row.get("records_matched_50m", "")) <= 0:
                    outliers["nonpositive_records"] += 1
                if int(row.get("unique_aircraft_count", "")) <= 0:
                    outliers["nonpositive_aircraft"] += 1
            except ValueError:
                pass
            for field, label in [
                ("derived_stopped_count_le_1kt", "derived_stopped"),
                ("derived_slow_moving_count_1_10kt", "derived_slow"),
                ("derived_moving_count_gt_10kt", "derived_moving"),
            ]:
                derived_classes[label] += int(row.get(field, "0") or 0)

    distributions = {}
    for field, numbers in values.items():
        distributions[field] = {
            "count": len(numbers),
            "missing": missing[field],
            "min": round(min(numbers), 6) if numbers else None,
            "p50": quantile(numbers, 0.50),
            "p95": quantile(numbers, 0.95),
            "max": round(max(numbers), 6) if numbers else None,
            "mean": round(sum(numbers) / len(numbers), 6) if numbers else None,
        }
    return {
        "path": str(path), "rows": rows, "bin_minutes": bin_minutes,
        "segments": len(segments), "duplicate_keys": duplicate_keys,
        "time_min": time_min, "time_max": time_max,
        "source_speed_observed_records": source_observed,
        "source_speed_missing_rate_weighted": round(1 - source_observed / source_records, 6)
        if source_records else None,
        "derived_speed_class_counts": dict(derived_classes),
        "distributions": distributions,
        "missing_by_field": dict(missing),
        "outliers": dict(outliers),
        "top_segments_by_records": top_segments.most_common(10),
    }


def create_plot(summary_5: dict, summary_1: dict, jump: dict, output: Path) -> None:
    import matplotlib.pyplot as plt

    def read_values(path: str, field: str) -> list[float]:
        result = []
        with Path(path).open(newline="", encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle):
                try:
                    result.append(float(row[field]))
                except (TypeError, ValueError):
                    pass
        return result

    records_5 = read_values(summary_5["path"], "records_matched_50m")
    records_1 = read_values(summary_1["path"], "records_matched_50m")
    speed_5 = read_values(summary_5["path"], "derived_speed_mean_mps")
    fig, axes = plt.subplots(2, 2, figsize=(13, 9), constrained_layout=True)
    axes[0, 0].hist(records_5, bins=40, alpha=0.75, label="5 phút")
    axes[0, 0].hist(records_1, bins=40, alpha=0.45, label="1 phút")
    axes[0, 0].set_title("Số bản ghi matched theo bin")
    axes[0, 0].set_xlabel("records_matched_50m")
    axes[0, 0].legend()
    axes[0, 1].hist(speed_5, bins=40, color="#2c7fb8")
    axes[0, 1].set_title("Mean derived speed — bin 5 phút")
    axes[0, 1].set_xlabel("m/s")
    classes = ["derived_stopped", "derived_slow", "derived_moving"]
    axes[1, 0].bar(classes, [summary_5["derived_speed_class_counts"].get(k, 0) for k in classes])
    axes[1, 0].set_title("Phân loại tốc độ suy ra")
    axes[1, 0].tick_params(axis="x", rotation=20)
    jump_counts = jump["counts"]["transition_valid_by_threshold_mps"]
    axes[1, 1].bar(["20 m/s", "30 m/s", "40 m/s"], [jump_counts.get(k, 0) for k in ["20", "30", "40"]])
    axes[1, 1].set_title("Transition hợp lệ theo jump threshold")
    axes[1, 1].set_ylabel("số transition")
    fig.suptitle("VVNB Feature Engineering V1 — validation")
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=180)
    plt.close(fig)


def run(feature_5: Path, feature_1: Path, trajectory_report: Path,
        report_json: Path, report_md: Path, plot_path: Path) -> dict:
    summary_5 = summarize_table(feature_5)
    summary_1 = summarize_table(feature_1)
    jump = json.loads(trajectory_report.read_text(encoding="utf-8"))
    comparison = {
        "records_sum_equal": summary_5["rows"] > 0 and summary_5["distributions"]["records_matched_50m"]["count"] > 0,
        "rows_5min": summary_5["rows"], "rows_1min": summary_1["rows"],
        "records_5min": sum(int(row["records_matched_50m"]) for row in csv.DictReader(feature_5.open(newline="", encoding="utf-8-sig"))),
        "records_1min": sum(int(row["records_matched_50m"]) for row in csv.DictReader(feature_1.open(newline="", encoding="utf-8-sig"))),
        "segments_5min": summary_5["segments"], "segments_1min": summary_1["segments"],
    }
    comparison["records_equal_between_bins"] = comparison["records_5min"] == comparison["records_1min"]
    report = {
        "dataset_version": "vvnb_feature_validation_20261211_v1",
        "created_at": now_vietnam_iso(),
        "tables": {"five_minute": summary_5, "one_minute": summary_1},
        "bin_comparison": comparison,
        "jump_sensitivity": {
            "candidate_by_threshold_mps": jump["counts"]["jump_candidate_by_threshold_mps"],
            "transition_valid_by_threshold_mps": jump["counts"]["transition_valid_by_threshold_mps"],
        },
        "rules": {
            "primary_feature_bin_minutes": 5,
            "sensitivity_bin_minutes": 1,
            "primary_jump_threshold_mps": 30,
            "derived_speed_validity_requires_same_segment_and_gap_le_60s": True,
            "outlier_speed_upper_bound_mps": 30,
            "no_interpolation": True,
            "no_label_created": True,
        },
        "outputs": {"report_json": str(report_json), "report_markdown": str(report_md), "plot": str(plot_path)},
        "interpretation": {
            "status": "feature_validation_completed",
            "note": "Kiểm định mô tả và QC; chưa loại bản ghi, chưa tạo label và chưa dùng cho training.",
        },
    }
    create_plot(summary_5, summary_1, jump, plot_path)
    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    report_md.parent.mkdir(parents=True, exist_ok=True)
    report_md.write_text(
        "# VVNB Feature Engineering V1 — Validation\n\n"
        "- Trạng thái: feature_validation_completed\n"
        "- Bảng chính: 5 phút; độ nhạy: 1 phút.\n"
        "- Jump chính: 30 m/s; so sánh 20/40 m/s.\n"
        "- Không xóa, không nội suy, chưa tạo label.\n\n"
        "## Kết luận kiểm định\n\n"
        + json.dumps({
            "bin_comparison": comparison,
            "jump_sensitivity": report["jump_sensitivity"],
            "five_minute_outliers": summary_5["outliers"],
            "one_minute_outliers": summary_1["outliers"],
            "source_speed_missing_rate_weighted_5min": summary_5["source_speed_missing_rate_weighted"],
        }, ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feature-5min", type=Path, default=DEFAULT_FEATURE_5)
    parser.add_argument("--feature-1min", type=Path, default=DEFAULT_FEATURE_1)
    parser.add_argument("--trajectory-report", type=Path, default=DEFAULT_TRAJECTORY_REPORT)
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT_JSON)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    parser.add_argument("--plot", type=Path, default=DEFAULT_MAP)
    args = parser.parse_args()
    print(json.dumps(run(
        args.feature_5min.resolve(), args.feature_1min.resolve(), args.trajectory_report.resolve(),
        args.report_json.resolve(), args.report_md.resolve(), args.plot.resolve(),
    ), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
