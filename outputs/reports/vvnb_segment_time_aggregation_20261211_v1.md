# VVNB Segment–Time Aggregation

- Trạng thái: segment_time_tables_created
- Bảng chính: bin 5 phút; bảng độ nhạy: bin 1 phút.
- Map matching chính: 50 m; jump chính: 30 m/s; độ nhạy: 20/40 m/s.
- Không xóa bản ghi nguồn, không nội suy gap và chưa tạo nhãn ùn tắc.

## Quy tắc tổng hợp

- Chỉ bản ghi matched_50m=true được đưa vào bảng segment–time.
- gap <= 60s mới dùng để tính cùng đoạn, dwell và chuyển đoạn.
- 60 < gap <= 300s là cảnh báo; gap > 300s là phiên mới.
- Dừng/chậm dựa trên speed_knots: dừng <=1, chậm 1–10, di chuyển >10.

## Kết quả

JSON summary:
{
  "input": {
    "trajectory_qc_csv": "/Users/vientu/NCKH/noibai_taxiway_graph/data/processed/vvnb_trajectory_qc_20261211_v1.csv",
    "source_csv": "/Users/vientu/NCKH/VVNB_ground_all (1).csv",
    "records_total": 2716618,
    "records_invalid_timestamp": 0,
    "records_matched_50m": 2041238,
    "records_unmatched_50m": 675380,
    "aircraft_count": 1511,
    "segment_count": 32,
    "time_min": "2026-11-01T00:00:00+07:00",
    "time_max": "2026-11-30T23:57:09+07:00",
    "distinct_days_with_data": 29,
    "missing_days_between_min_max": [
      "2026-11-11"
    ],
    "daily_counts": {
      "2026-11-01": 99833,
      "2026-11-02": 103367,
      "2026-11-03": 106151,
      "2026-11-04": 72754,
      "2026-11-05": 103498,
      "2026-11-06": 93050,
      "2026-11-07": 97310,
      "2026-11-08": 116647,
      "2026-11-09": 74790,
      "2026-11-10": 36457,
      "2026-11-12": 72246,
      "2026-11-13": 78298,
      "2026-11-14": 101712,
      "2026-11-15": 99855,
      "2026-11-16": 99433,
      "2026-11-17": 99073,
      "2026-11-18": 93588,
      "2026-11-19": 96496,
      "2026-11-20": 121881,
      "2026-11-21": 109560,
      "2026-11-22": 122846,
      "2026-11-23": 81217,
      "2026-11-24": 95508,
      "2026-11-25": 30060,
      "2026-11-26": 72775,
      "2026-11-27": 121021,
      "2026-11-28": 110288,
      "2026-11-29": 109008,
      "2026-11-30": 97896
    },
    "source_alignment_mismatches": 0
  },
  "quality_counts": {
    "gap_status": {
      "first_record": 1511,
      "continuous": 2698973,
      "gap_warning": 7594,
      "gap_split": 8540
    },
    "transition_valid_by_jump_threshold_mps": {
      "20": 1980405,
      "30": 2001909,
      "40": 2011324
    },
    "speed_missing_rows_for_matched_records": 2040325
  },
  "table_rows_by_bin_minutes": {
    "5": 47760,
    "1": 91466
  }
}

## Giới hạn

- Các biến dừng/chậm là feature mô tả chuyển động, chưa phải nhãn ùn tắc.
- Tốc độ được ghép từ file nguồn theo source_row; kiểm tra source_alignment_mismatches trước khi dùng.
- Ngày không có dữ liệu được giữ là missing, không nội suy.
