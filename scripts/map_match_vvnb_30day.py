#!/usr/bin/env python3
"""Stream the full VVNB 30-day aircraft/ground file through map matching."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

from map_match_aircraft import (
    DEFAULT_EDGES,
    WGS84_TO_UTM,
    classify_confidence,
    load_edges,
    point_to_polyline,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = Path("/Users/vientu/NCKH/VVNB_ground_all (1).csv")
DEFAULT_OUTPUT_CSV = PROJECT_ROOT / "data" / "processed" / "vvnb_map_matching_30day_20261211_v1.csv"
DEFAULT_REPORT_JSON = PROJECT_ROOT / "outputs" / "reports" / "vvnb_map_matching_30day_20261211_v1.json"
DEFAULT_REPORT_MD = PROJECT_ROOT / "outputs" / "reports" / "vvnb_map_matching_30day_20261211_v1.md"
CELL_SIZE_M = 250.0


def now_vietnam_iso() -> str:
    return datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds")


def read_header(path: Path) -> list[str]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return next(csv.reader(handle))


def cell_for(point: tuple[float, float]) -> tuple[int, int]:
    return math.floor(point[0] / CELL_SIZE_M), math.floor(point[1] / CELL_SIZE_M)


def build_spatial_index(edges: list[dict], max_threshold: float) -> dict[tuple[int, int], set[int]]:
    index: dict[tuple[int, int], set[int]] = defaultdict(set)
    for edge_index, edge in enumerate(edges):
        points = edge["line_utm"]
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        min_x, max_x = min(xs) - max_threshold, max(xs) + max_threshold
        min_y, max_y = min(ys) - max_threshold, max(ys) + max_threshold
        min_cell = cell_for((min_x, min_y))
        max_cell = cell_for((max_x, max_y))
        for ix in range(min_cell[0], max_cell[0] + 1):
            for iy in range(min_cell[1], max_cell[1] + 1):
                index[(ix, iy)].add(edge_index)
    return index


def candidate_edges(index: dict[tuple[int, int], set[int]], point: tuple[float, float], max_threshold: float) -> set[int]:
    center = cell_for(point)
    radius = math.ceil(max_threshold / CELL_SIZE_M) + 1
    result: set[int] = set()
    for ix in range(center[0] - radius, center[0] + radius + 1):
        for iy in range(center[1] - radius, center[1] + radius + 1):
            result.update(index.get((ix, iy), set()))
    return result


def run_full(input_path: Path, edges_path: Path, output_csv: Path, report_json: Path, report_md: Path, thresholds: list[float]) -> dict:
    if thresholds != sorted(set(thresholds)):
        raise ValueError("thresholds phải tăng dần và không trùng")
    edges = load_edges(edges_path)
    spatial_index = build_spatial_index(edges, max(thresholds))
    fields = read_header(input_path)
    aircraft_col = "icao24" if "icao24" in fields else "aircraft_id"
    lat_col = "latitude" if "latitude" in fields else "lat"
    lon_col = "longitude" if "longitude" in fields else "lon"
    timestamp_col = "timestamp_vn" if "timestamp_vn" in fields else ("timestamp_utc" if "timestamp_utc" in fields else None)
    ground_col = "onground" if "onground" in fields else ("on_ground" if "on_ground" in fields else None)
    callsign_col = "callsign" if "callsign" in fields else None
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    report_json.parent.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    daily_counts = Counter()
    matched_counts = Counter({threshold: 0 for threshold in thresholds})
    matched_distance_sums = Counter({threshold: 0.0 for threshold in thresholds})
    invalid_rows = []
    total_rows = 0
    valid_rows = 0
    min_ts = max_ts = None
    ground_values = Counter()
    airport_values = Counter()
    output_fields = ["source_row", "aircraft_id", "callsign", "timestamp", "latitude", "longitude", "ground_status_raw", "airport", "nearest_segment_id", "distance_m", "projection_fraction"]
    for threshold in thresholds:
        suffix = str(int(threshold))
        output_fields.extend([f"matched_{suffix}m", f"confidence_{suffix}m"])
    output_fields.append("source_input")

    with input_path.open(newline="", encoding="utf-8-sig") as source, output_csv.open("w", newline="", encoding="utf-8") as destination:
        reader = csv.DictReader(source)
        writer = csv.DictWriter(destination, fieldnames=output_fields)
        writer.writeheader()
        for source_row, row in enumerate(reader, start=2):
            total_rows += 1
            timestamp = row.get(timestamp_col, "") if timestamp_col else ""
            if timestamp:
                min_ts = timestamp if min_ts is None or timestamp < min_ts else min_ts
                max_ts = timestamp if max_ts is None or timestamp > max_ts else max_ts
                daily_counts[timestamp[:10]] += 1
            ground_values[row.get(ground_col, "") if ground_col else ""] += 1
            airport_values[row.get("airport", "")] += 1
            try:
                lat, lon = float(row[lat_col]), float(row[lon_col])
                if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    raise ValueError
            except (TypeError, ValueError):
                invalid_rows.append(source_row)
                continue
            valid_rows += 1
            point = WGS84_TO_UTM.transform(lon, lat)
            candidates = candidate_edges(spatial_index, point, max(thresholds))
            best = None
            for edge_index in candidates:
                distance_m, projection_fraction = point_to_polyline(point, edges[edge_index]["line_utm"])
                if best is None or distance_m < best[0]:
                    best = (distance_m, projection_fraction, edges[edge_index])
            if best is None:
                nearest_segment_id, distance_m, projection_fraction = "", None, None
            else:
                distance_m, projection_fraction, edge = best
                nearest_segment_id = edge["segment_id"] if distance_m <= max(thresholds) else ""
                if distance_m > max(thresholds):
                    distance_m, projection_fraction = None, None
            result = {"source_row": source_row, "aircraft_id": row.get(aircraft_col, ""), "callsign": row.get(callsign_col, "") if callsign_col else "", "timestamp": timestamp, "latitude": lat, "longitude": lon, "ground_status_raw": row.get(ground_col, "") if ground_col else "", "airport": row.get("airport", ""), "nearest_segment_id": nearest_segment_id, "distance_m": round(distance_m, 3) if distance_m is not None else "", "projection_fraction": round(projection_fraction, 6) if projection_fraction is not None else "", "source_input": str(input_path)}
            for threshold in thresholds:
                suffix = str(int(threshold))
                matched = distance_m is not None and distance_m <= threshold
                result[f"matched_{suffix}m"] = str(matched).lower()
                result[f"confidence_{suffix}m"] = classify_confidence(distance_m) if matched else "unmatched"
                if matched:
                    matched_counts[threshold] += 1
                    matched_distance_sums[threshold] += distance_m
            writer.writerow(result)
    threshold_summaries = [{"threshold_m": threshold, "matched": matched_counts[threshold], "unmatched": valid_rows - matched_counts[threshold], "match_rate": round(matched_counts[threshold] / valid_rows, 6) if valid_rows else 0.0, "mean_matched_distance_m": round(matched_distance_sums[threshold] / matched_counts[threshold], 3) if matched_counts[threshold] else None} for threshold in thresholds]
    start_day, end_day = (min(daily_counts), max(daily_counts)) if daily_counts else (None, None)
    missing_days = []
    if start_day and end_day:
        from datetime import date, timedelta
        cursor, end_date = date.fromisoformat(start_day), date.fromisoformat(end_day)
        while cursor <= end_date:
            if cursor.isoformat() not in daily_counts:
                missing_days.append(cursor.isoformat())
            cursor += timedelta(days=1)
    report = {"dataset_version": "vvnb_map_matching_30day_20261211_v1", "created_at": now_vietnam_iso(), "input": {"path": str(input_path), "records_total": total_rows, "records_valid_coordinates": valid_rows, "records_invalid_coordinates": len(invalid_rows), "columns": fields, "timestamp_column": timestamp_col, "ground_column": ground_col, "airport_values": dict(airport_values), "ground_status_values": dict(ground_values), "time_min": min_ts, "time_max": max_ts, "distinct_days_with_data": len(daily_counts), "missing_days_between_min_max": missing_days, "daily_counts": dict(sorted(daily_counts.items()))}, "graph": {"path": str(edges_path), "segments": len(edges), "spatial_index_cell_size_m": CELL_SIZE_M}, "thresholds": threshold_summaries, "interpretation": {"status": "full_stream_completed", "ground_status_inferred": False, "note": "Ngày không có bản ghi được giữ là missing; không nội suy."}, "outputs": {"matches_csv": str(output_csv), "report_json": str(report_json), "report_markdown": str(report_md)}}
    report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown = ["# VVNB Map Matching — 30-day stream", "", f"- Trạng thái: **{report['interpretation']['status']}**", f"- Bản ghi: {total_rows}; tọa độ hợp lệ: {valid_rows}; lỗi: {len(invalid_rows)}", f"- Khoảng thời gian: `{min_ts}` → `{max_ts}`", f"- Ngày có dữ liệu: {len(daily_counts)}; ngày thiếu trong khoảng: {', '.join(missing_days) if missing_days else 'không có'}", "", "## Kết quả theo ngưỡng", "", "| Ngưỡng (m) | Matched | Unmatched | Match rate | Khoảng cách matched trung bình (m) |", "|---:|---:|---:|---:|---:|"]
    markdown.extend(f"| {item['threshold_m']} | {item['matched']} | {item['unmatched']} | {item['match_rate']:.2%} | {item['mean_matched_distance_m'] if item['mean_matched_distance_m'] is not None else '—'} |" for item in threshold_summaries)
    markdown.extend(["", "## Giới hạn", "", "- Xử lý stream toàn bộ file, không nạp toàn bộ dữ liệu vào RAM.", "- Không nội suy ngày thiếu.", "- `onground` được giữ nguyên từ nguồn, không suy diễn."])
    report_md.write_text("\n".join(markdown) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--edges", type=Path, default=DEFAULT_EDGES)
    parser.add_argument("--output-csv", type=Path, default=DEFAULT_OUTPUT_CSV)
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT_JSON)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    parser.add_argument("--thresholds", type=float, nargs="+", default=[25.0, 50.0, 75.0])
    args = parser.parse_args()
    print(json.dumps(run_full(args.input.resolve(), args.edges.resolve(), args.output_csv.resolve(), args.report_json.resolve(), args.report_md.resolve(), sorted(set(args.thresholds))), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
