# VVNB Trajectory Cleaning & QC

- Bản ghi: 2716618
- Aircraft: 1511
- Ngưỡng Map Matching chính: 50 m
- Gap liên tục: ≤60 s; gap cảnh báo: 60–300 s; gap >300 s tạo session mới
- Bước nhảy: độ nhạy 20/30/40 m/s

## Kết quả

```json
{
  "gap_status": {
    "first_record": 1511,
    "continuous": 2698973,
    "gap_warning": 7594,
    "gap_split": 8540
  },
  "jump_candidate_by_threshold_mps": {
    "20": 94862,
    "30": 57797,
    "40": 36089
  },
  "transition_valid_by_threshold_mps": {
    "20": 1980405,
    "30": 2001909,
    "40": 2011324
  },
  "out_of_order_rows": 0,
  "max_displacement_m": 6382.491,
  "max_implied_speed_mps": 501.168
}
```

## Giới hạn

- Bảng này là dữ liệu dẫn xuất; raw và kết quả map matching không bị sửa.
- Không nội suy gap hoặc ngày thiếu.
- `jump_candidate` và `transition_valid` là cờ QC, chưa phải nhãn ùn tắc.
