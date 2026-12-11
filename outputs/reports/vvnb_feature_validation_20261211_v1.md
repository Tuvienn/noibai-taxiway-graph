# VVNB Feature Engineering V1 — Validation

- Trạng thái: feature_validation_completed
- Bảng chính: 5 phút; độ nhạy: 1 phút.
- Jump chính: 30 m/s; so sánh 20/40 m/s.
- Không xóa, không nội suy, chưa tạo label.

## Kết luận kiểm định

{
  "bin_comparison": {
    "records_sum_equal": true,
    "rows_5min": 47760,
    "rows_1min": 91466,
    "records_5min": 2041238,
    "records_1min": 2041238,
    "segments_5min": 32,
    "segments_1min": 32,
    "records_equal_between_bins": true
  },
  "jump_sensitivity": {
    "candidate_by_threshold_mps": {
      "20": 94862,
      "30": 57797,
      "40": 36089
    },
    "transition_valid_by_threshold_mps": {
      "20": 1980405,
      "30": 2001909,
      "40": 2011324
    }
  },
  "five_minute_outliers": {},
  "one_minute_outliers": {},
  "source_speed_missing_rate_weighted_5min": 0.999553
}
