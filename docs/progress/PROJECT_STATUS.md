# Tiến độ project Nội Bài

Created: 2026-12-10T16:04:08+07:00  
Last Updated: 2026-12-11T00:00:00+07:00

## Đã thực hiện

- Khởi tạo project độc lập `noibai_taxiway_graph`, giữ raw snapshot và manifest có provenance/hash.
- Hoàn tất Source Survey và đối chiếu chính thức GMC/AIP với OSM; chốt dual ROI provisional cho phạm vi nghiên cứu.
- Chuẩn hóa dữ liệu OSM với EPSG:4326 để lưu và EPSG:32648 để tính khoảng cách.
- Xây Physical Graph: 193 nodes, 262 edges, 1 connected component; QC `PASS_WITH_WARNINGS`.
- Xây Segment Graph: 262 segment nodes, 575 adjacency edges (529 confirmed, 46 candidate), có CSV/GeoJSON/GraphML.
- Hoàn tất topology decision: giữ graph baseline, không tự động xóa/gộp/tách các cảnh báo; candidate adjacency vẫn được tách riêng.
- Tạo handoff package gồm data dictionary, lineage, lệnh tái lập, artifact manifest SHA256 và giới hạn sử dụng.
- Chạy Map Matching 30 ngày VVNB và pilot trực quan ở các ngưỡng 25/50/75 m.
- Chạy Trajectory Continuity QC, tổng hợp 5 phút/1 phút và Feature Engineering V1; có báo cáo và hình QC.
- Cập nhật notebook `01_vvnb_spatial_data_understanding.ipynb` đến phần Feature Validation.

## Còn lại trong phạm vi hiện tại

- Rà soát geometry V5/V6/V7 và 57 way không có ref; không tuyên bố Operational Study ROI là ranh giới pháp lý.
- Kiểm tra cuối gói bàn giao với file aircraft bên ngoài project và hoàn tất ký nhận.
- Kiểm tra cuối manifest với file aircraft bên ngoài project và cập nhật tài liệu nếu có sai lệch.
- Hoàn tất ký nhận gói bàn giao MVP.

## Ngoài phạm vi hiện tại

Label Engineering, tạo Target, huấn luyện/đánh giá mô hình dự báo, triển khai dịch vụ và suy luận mạng vận hành thực tế chưa được thực hiện.

## Chỉ số chính

- Raw OSM: 216 elements; 134 taxiway ways; 131 active candidate ways.
- Map Matching: 2,716,618 bản ghi hợp lệ, 1,511 aircraft, 29 ngày; matched 50 m = 75.14%.
- Feature V1: bảng 5 phút 47,760 dòng; bảng 1 phút 91,466 dòng; 32 segment quan sát.

## Bước tiếp theo

Kiểm tra cuối và ký nhận gói bàn giao MVP. Kế hoạch khảo sát Amelia tạm hoãn; project Amelia được giữ nguyên.

[Bối cảnh](../description/PROJECT_CONTEXT.md) · [Kế hoạch](../plan/P-001_NOIBAI_TAXIWAY_GRAPH.md).
