# Trajectory Continuity & Map Matching QC

## Scope

- Input: `/Users/vientu/NCKH/noibai_taxiway_graph/data/processed/vvnb_map_matching_30day_20261211_v1.csv`
- Records: 2716618
- Time range: `2026-11-01T00:00:00+07:00` → `2026-11-30T23:57:09+07:00`
- Primary threshold: **50 m**
- Sensitivity thresholds: 25 m and 75 m

## Threshold comparison

| Threshold | Matched rate | Matched pairs | Same-segment rate | Segment transitions | Gaps >60 s | Gaps >300 s | Out-of-order |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 25 m | 67.08% | 1810980 | 0.975266 | 44793 | 16134 | 8540 | 0 |
| 50 m | 75.14% | 2030989 | 0.976136 | 48468 | 16134 | 8540 | 0 |
| 75 m | 80.80% | 2184571 | 0.977394 | 49385 | 16134 | 8540 | 0 |

## Interpretation

- Ngưỡng 50 m là ngưỡng chính theo phê duyệt; 25 m và 75 m chỉ dùng phân tích độ nhạy.
- `segment_transitions` là chuyển segment liên tiếp trong dữ liệu matched, không phải nhãn ùn tắc.
- Gap thời gian và tốc độ suy ra chỉ là cảnh báo chất lượng, chưa dùng để loại dữ liệu tự động.
- Các segment duplicate được theo dõi riêng và không biến thành adjacency chắc chắn.

## Limitations

- Báo cáo dùng thứ tự xuất hiện trong file theo từng aircraft; các cặp out-of-order được báo cáo, không tự sắp xếp lại.
- Chưa nội suy ngày 11/11 và chưa tạo feature/label mô hình.
