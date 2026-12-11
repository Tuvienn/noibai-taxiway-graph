# P-001 — Implementation Breakdown cho graph đường lăn Nội Bài

Created: 2026-12-10T16:04:08+07:00  
Last Updated: 2026-12-11T00:00:00+07:00  
Status: **IMPLEMENTED MVP — Source/ROI và handoff package đã tạo; chờ ký nhận cuối**

## Quyền đã có và việc đã thực hiện

Human đã phê duyệt project riêng, Master Workflow, Technical Design + Breakdown, Source Survey, ROI sơ bộ, Physical/Segment Graph, Map Matching pilot và Feature Engineering V1. MVP đã được triển khai trong phạm vi dữ liệu không gian và hỗ trợ Map Matching; raw snapshot được giữ nguyên, các bước xử lý có script, manifest và báo cáo QC.

## Lộ trình đã được duyệt

1. **Source Survey:** đã khảo sát nguồn, license, phạm vi, ngày dữ liệu và khả năng đối chiếu; kết quả nằm trong báo cáo source survey.
2. **Data Collection Approval:** đã được duyệt cho raw snapshot MVP; ROI vận hành chính thức vẫn cần đối chiếu trực quan GMC/AIP.
3. **Data Understanding:** kiểm tra schema, CRS, geometry, thuộc tính thiếu/trùng và xung đột nguồn.
4. **Geometry Normalization:** lưu EPSG:4326; tính chiều dài/khoảng cách ở EPSG:32648.
5. **Physical Graph:** node là endpoint/intersection/junction; edge là segment có `segment_id` duy nhất.
6. **Segment Graph:** node là segment; edge là quan hệ kề nối; MVP vô hướng; kết nối chưa chắc ghi `candidate`.
7. **Map Matching Pilot:** thử với dữ liệu máy bay mẫu, lưu distance/confidence/matched-unmatched.
8. **Export & Validation:** GeoJSON, CSV node/edge, GraphML, bản đồ và báo cáo QC.
9. **Full Scope / Verify:** chỉ mở rộng sau khi MVP đạt nghiệm thu và có Approval.

## Breakdown tasks

| Mã | Task | Phụ thuộc | Đầu ra và kiểm thử |
|---|---|---|---|
| NB-01 | Khảo sát nguồn và license | — | **Hoàn tất** — source survey, GMC/AIP cross-check và đối chiếu AIP/OSM |
| NB-02 | Chốt ROI và layer | NB-01 | **Hoàn tất provisional** — dual ROI; không tuyên bố ranh giới pháp lý |
| NB-03 | Định nghĩa data contract | NB-02 | **Hoàn tất MVP** — raw/normalized/node/edge/match |
| NB-04 | Thu thập raw snapshot | NB-01, NB-02 | **Hoàn tất** — raw bất biến, manifest, hash |
| NB-05 | Data Understanding | NB-04 | **Hoàn tất** — schema, CRS, thiếu/trùng và source metadata |
| NB-06 | Chuẩn hóa geometry | NB-05 | **Hoàn tất** — EPSG:4326/EPSG:32648, geometry hợp lệ |
| NB-07 | Xây Physical Graph | NB-06 | **Hoàn tất** — 193 nodes, 262 edges, topology warnings đã phân loại |
| NB-08 | Xây Segment Graph | NB-07 | **Hoàn tất** — 262 segment nodes, 575 adjacency edges; candidate giữ riêng |
| NB-09 | Map Matching pilot | NB-07, NB-08 | **Hoàn tất** — 25/50/75 m, distance và unmatched |
| NB-10 | Xuất định dạng | NB-07, NB-08 | **Hoàn tất** — CSV, GeoJSON, GraphML và manifest |
| NB-11 | QC và bản đồ | NB-07 đến NB-10 | **Hoàn tất MVP** — topology, continuity, map và feature QC |
| NB-12 | Provenance và tài liệu | Tất cả | **Hoàn tất MVP** — handoff package, data dictionary, lineage, checksum và lệnh tái lập |

## Milestones và Approval gates

| Mốc | Nội dung | Cổng duyệt |
|---|---|---|
| M0 | Technical Design + Breakdown | Đã được Human duyệt |
| M1 | Source Survey | Đã hoàn tất cross-check GMC/AIP và chốt dual ROI provisional |
| M2 | MVP graph | Đã hoàn tất; Physical/Segment Graph đạt `PASS_WITH_WARNINGS`, baseline được giữ nguyên |
| M3 | Map Matching pilot | Đã hoàn tất ở các ngưỡng 25/50/75 m |
| M4 | Full Nội Bài | Đã chạy full 30 ngày dữ liệu VVNB và aggregation/Feature V1 |
| M5 | Verify & Document | Handoff package đã tạo; còn kiểm tra cuối và ký nhận |

## Tiêu chí nghiệm thu

- Raw có nguồn, license, phiên bản, hash và thời điểm rõ.
- Geometry hợp lệ, CRS đúng, không có edge rỗng.
- Node/segment ID duy nhất trong dataset version.
- Giao điểm và kết nối được phân loại; vùng chưa chắc chắn không bị nối tự động.
- Physical Graph và Segment Graph liên kết ngược được.
- Map Matching có distance, confidence và lý do unmatched.
- GeoJSON, CSV, GraphML nhất quán.
- Có bản đồ QC, báo cáo bằng chứng và giới hạn.
- Không tuyên bố graph là mạng vận hành thực tế nếu chưa có nguồn xác nhận.

## Bước tiếp theo

Rà soát geometry V5/V6/V7 và 57 way không có ref, chốt cách diễn giải các cảnh báo topology, rồi tạo gói bàn giao gồm data dictionary, lineage, checksum, lệnh tái lập, danh sách artifact và giới hạn sử dụng. Không mở rộng sang Label Engineering, Target, huấn luyện hoặc đánh giá mô hình trong plan này.

[Bối cảnh](../description/PROJECT_CONTEXT.md) · [Tiến độ](../progress/PROJECT_STATUS.md) · [Rules](../../.agents/README.md).
