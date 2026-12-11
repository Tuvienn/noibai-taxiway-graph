# Technical Design — Đồ thị đường lăn Nội Bài

Created: 2026-12-10T16:04:08+07:00  
Last Updated: 2026-12-10T16:31:04+07:00  
Status: **APPROVED DESIGN — chưa triển khai code hoặc thu thập dữ liệu**

Technical Design và Breakdown đã được Human phê duyệt. Tài liệu này mô tả kiến trúc logic; nó không chọn thư viện hoặc cho phép tải dữ liệu ngoài phạm vi Approval riêng.

## 1. Mục tiêu và nguyên tắc

Pipeline phải thu thập dữ liệu không gian khu bay Nội Bài, giữ raw bất biến, chuẩn hóa hình học, xây dựng hai biểu diễn graph, hỗ trợ Map Matching và xuất các định dạng đã chốt.

- Lưu tọa độ ở **EPSG:4326**.
- Dùng **EPSG:32648** cho chiều dài, khoảng cách và tolerance hình học.
- Không suy ra hướng lưu thông, quyền ưu tiên hoặc hạn chế khai thác chỉ từ hình học.
- Không tự nối hai đường chỉ vì chúng giao nhau khi chưa xác minh ý nghĩa kết nối.
- Mọi output phải truy nguyên được về source snapshot và `dataset_version`.

## 2. Kiến trúc logic

```text
Source Adapter
    → Raw Snapshot + Provenance
    → Data Understanding
    → Geometry Normalization
    → Physical Graph Builder
    → Segment Graph Builder
    → Map Matching Adapter
    → Exporters
    → Validation, Maps, Reports
```

### Modules

1. **Source Adapter:** đọc nguồn được duyệt, ghi URL/truy vấn, thời gian, phiên bản và license.
2. **Raw Data & Provenance:** giữ snapshot bất biến, hash và manifest.
3. **Data Understanding:** kiểm tra schema, CRS, kiểu geometry, thuộc tính thiếu/trùng và xung đột nguồn.
4. **Geometry Normalization:** chuẩn hóa về EPSG:4326 và tính toán metric ở EPSG:32648.
5. **Physical Graph Builder:** tạo node tại endpoint/intersection/junction hợp lệ và edge là segment.
6. **Segment Graph Builder:** tạo node là segment và edge là quan hệ kề nối.
7. **Map Matching Adapter:** ánh xạ điểm máy bay vào segment với khoảng cách và confidence.
8. **Exporters & Validation:** xuất GeoJSON, CSV, GraphML và báo cáo QC.

## 3. Mô hình graph

### Physical Graph

- Node: đầu mút, giao điểm hoặc junction đã xác minh.
- Edge: đoạn giữa hai node liên tiếp.
- Mỗi edge có một `segment_id` duy nhất trong dataset version.
- Giữ topology và hình học gốc để kiểm tra và Map Matching.

### Segment Graph

- Node: một `segment_id` của Physical Graph.
- Edge: quan hệ kề nối giữa hai segment.
- MVP dùng graph vô hướng.
- Kết nối chưa đủ bằng chứng được ghi `candidate`, không coi là kết nối chắc chắn.

Một segment được định nghĩa là đoạn giữa hai node vật lý liên tiếp; tên taxiway là thuộc tính, không tự quyết định ranh giới segment.

## 4. Data contract tối thiểu

### Physical node

`node_id`, `geometry` (EPSG:4326), `node_type`, `source_ref`, `dataset_version`, `confidence`.

### Physical edge / segment

`segment_id`, `node_u`, `node_v`, `geometry` (EPSG:4326), `length_m` (EPSG:32648), `taxiway_name` nếu có, `source_ref`, `license`, `dataset_version`, `confidence`.

### Segment Graph edge

`from_segment_id`, `to_segment_id`, `intersection_node_id`, `relation_type`, `confidence`, `source_ref`.

Định danh logic lâu dài và định danh bản ghi của từng phiên bản sẽ được kiểm tra trong Data Understanding trước khi chốt cơ chế duy trì ID qua các phiên bản.

## 5. Interfaces và folder map

Các interface logic giữa module:

- `SourceSnapshot` → raw path, source metadata, license, hash, `dataset_version`.
- `SpatialFeature` → geometry EPSG:4326, layer, attributes, `source_ref`.
- `PhysicalNode` / `PhysicalEdge` → node/segment geometry, topology và confidence.
- `SegmentAdjacency` → quan hệ giữa hai segment, loại quan hệ và bằng chứng.
- `MatchResult` → aircraft point, `segment_id`, distance, confidence hoặc unmatched reason.

Các thư mục hiện có giữ vai trò:

```text
data/raw/          snapshot gốc và manifest
data/processed/    geometry chuẩn hóa và bảng trung gian
outputs/graphs/    GeoJSON, CSV, GraphML
outputs/maps/      bản đồ kiểm tra
outputs/reports/   QC, provenance và báo cáo
scripts/           pipeline sau khi được duyệt
tests/             kiểm tra schema, geometry, topology, output
```

Việc thư mục tồn tại không có nghĩa module đã được triển khai.

## 6. Map Matching

1. Nhận điểm máy bay và kiểm tra schema/timestamp.
2. Lọc theo ROI Nội Bài.
3. Chuyển tạm sang EPSG:32648.
4. Tìm segment ứng viên và tính khoảng cách đến geometry.
5. Gán `segment_id`, `distance_m`, `confidence` hoặc ghi `unmatched` kèm lý do.
6. Không sửa dữ liệu máy bay raw.

Ngưỡng khoảng cách và confidence chỉ được chốt sau khi kiểm tra dữ liệu hình học thực tế.

## 7. Versioning, provenance và license

Mỗi raw snapshot phải có:

- `source_id`, `source_url` hoặc truy vấn;
- `retrieved_at`, `source_version`;
- `license` và điều kiện sử dụng;
- `sha256`, đường dẫn raw;
- cấu hình và tham số thu thập;
- `dataset_version` của pipeline.

Raw không bị ghi đè. Dữ liệu chuẩn hóa và graph phải giữ tham chiếu ngược về source snapshot.

## 8. Output và validation

- GeoJSON node/edge.
- CSV nodes và edges.
- GraphML Physical Graph và Segment Graph.
- Bản đồ kiểm tra.
- Báo cáo geometry, topology, ID, matched/unmatched và provenance.

Tiêu chí nghiệm thu gồm geometry hợp lệ, ID không trùng, giao điểm được xử lý đúng, không có edge rỗng, Segment Graph không tạo adjacency giả, output liên kết được và có thể truy nguyên.

## 9. Rủi ro kỹ thuật

- Nguồn thiếu hoặc xung đột.
- Giao nhau hình học nhưng không phải kết nối vận hành.
- ID thay đổi khi topology thay đổi.
- Map Matching nhầm các segment gần nhau.
- Hạn chế license hoặc thời điểm dữ liệu không rõ.
- Tolerance/CRS không phù hợp với độ chính xác nguồn.

[Master Workflow](NOIBAI_MASTER_WORKFLOW.md) · [Breakdown P-001](../plan/P-001_NOIBAI_TAXIWAY_GRAPH.md) · [Project Context](../description/PROJECT_CONTEXT.md).
