# VVNB Map Matching — 30-day stream

- Trạng thái: **full_stream_completed**
- Bản ghi: 2716618; tọa độ hợp lệ: 2716618; lỗi: 0
- Khoảng thời gian: `2026-11-01 00:00:00+07:00` → `2026-11-30 23:57:09+07:00`
- Ngày có dữ liệu: 29; ngày thiếu trong khoảng: 2026-11-11

## Kết quả theo ngưỡng

| Ngưỡng (m) | Matched | Unmatched | Match rate | Khoảng cách matched trung bình (m) |
|---:|---:|---:|---:|---:|
| 25.0 | 1822375 | 894243 | 67.08% | 4.235 |
| 50.0 | 2041238 | 675380 | 75.14% | 7.824 |
| 75.0 | 2195063 | 521555 | 80.80% | 11.856 |

## Giới hạn

- Xử lý stream toàn bộ file, không nạp toàn bộ dữ liệu vào RAM.
- Không nội suy ngày thiếu.
- `onground` được giữ nguyên từ nguồn, không suy diễn.
