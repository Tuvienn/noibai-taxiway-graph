# VVNB — Implementation and Results Report (MVP)

Ngày cập nhật: 2026-12-11  
Phạm vi: thu thập dữ liệu không gian, xây dựng đồ thị đường lăn sân bay Nội Bài và hỗ trợ Map Matching.

> Đây là báo cáo triển khai và kết quả của MVP. Chưa phải báo cáo nghiệm thu cuối cùng vì ROI vận hành chính thức và gói bàn giao vẫn còn cần hoàn thiện.

## 1. Mục tiêu và ranh giới

Mục tiêu của project là tạo một bộ dữ liệu không gian có provenance, xây dựng hai dạng graph và kiểm tra khả năng ghép dữ liệu máy bay vào mạng đường lăn Nội Bài (VVNB).

Trong phạm vi:

- OSM raw snapshot, metadata và manifest.
- Chuẩn hóa hình học với EPSG:4326 để lưu và EPSG:32648 để tính khoảng cách.
- Physical Graph: node là endpoint/intersection/junction, edge là đoạn đường lăn.
- Segment Graph: node là đoạn đường lăn, edge là quan hệ kề nối.
- Map Matching, trajectory continuity QC và Feature Engineering V1 ở mức tổng hợp theo thời gian–segment.

Ngoài phạm vi:

- Không tạo nhãn ùn tắc hoặc target.
- Không huấn luyện/đánh giá mô hình dự báo.
- Không suy ra hướng lưu thông hay quyền khai thác chỉ từ hình học OSM.

## 2. Quy trình đã thực hiện

1. Khảo sát OSM và AIP/eAIP, ghi nhận license, timestamp và khác biệt designation.
2. Thu thập và giữ nguyên raw snapshot cùng manifest/hash.
3. Data Understanding và chuẩn hóa hình học.
4. Xây Physical Graph, kiểm định topology và xuất định dạng.
5. Xây Segment Graph, phân biệt adjacency confirmed/candidate.
6. Map Matching trên dữ liệu máy bay VVNB 30 ngày.
7. Kiểm tra continuity, khoảng trống và độ nhạy jump.
8. Tổng hợp 5 phút/1 phút và kiểm định Feature Engineering V1.
9. Cập nhật notebook, báo cáo và trạng thái project.

## 3. Nguồn dữ liệu và provenance

### 3.1. Dữ liệu không gian

- Raw: data/raw/osm/vvnb_osm_mvp_20261210.json
- Manifest: data/raw/osm/vvnb_osm_mvp_20261210.manifest.json
- Provider: OpenStreetMap qua Overpass API mirror.
- License: ODbL.
- ROI kỹ thuật: OSM aerodrome area relation 20136775 / area 3620136775.
- Raw bbox: 21.2092357–21.229406 N, 105.7764978–105.8280179 E.
- OSM base timestamp: 2026-12-09T21:20:55Z.
- SHA256 raw: 95b419f25f90fcd7ce4e6b1a3528da59f1b3f915bebe704a4a882014875e79b8.

Raw snapshot gồm 216 elements: 134 taxiway ways, 2 runway ways, 3 apron ways, 43 holding positions và 34 parking positions.

### 3.2. Nguồn AIP/eAIP

Source Survey tại outputs/reports/vvnb_source_survey_20261211.md và báo cáo cross-check tại outputs/reports/vvnb_gmc_aip_osm_crosscheck_20261211_v1.md ghi nhận AIP AD 2.8 liệt kê 33 designation taxiway. OSM có 33 ref khác nhau, trong đó 30 ref giao với danh sách AIP; V5, V6, V7 chưa có ref tương ứng trong OSM. W11, W12, W14 được AIP liệt kê riêng như vệt lăn và được các phương thức khai thác tham chiếu, nên không coi là mismatch taxiway đơn thuần. Chưa sửa geometry hoặc graph từ kết quả này.

### 3.3. Quyết định dual ROI

- Technical ROI: OSM aerodrome area, dùng cho raw, chuẩn hóa và graph.
- Operational Study ROI: phạm vi khu bay theo lớp/semantic được GMC/AIP đối chiếu, nằm bên trong Technical ROI.
- Operational Study ROI là phạm vi nghiên cứu provisional, không phải ranh giới vận hành pháp lý.
- Đặc tả máy: data/processed/vvnb_roi_spec_20261211_v1.json.
- Báo cáo quyết định: outputs/reports/vvnb_roi_decision_20261211_v1.md.

## 4. Chuẩn hóa dữ liệu

- Normalized snapshot: data/processed/vvnb_spatial_normalized_20261211_v2.json.
- Tọa độ lưu ở EPSG:4326.
- Chiều dài và khoảng cách dùng EPSG:32648.
- Các way disused được giữ trong raw/provenance nhưng loại khỏi tập active candidate dùng để xây graph.
- Không tự nối các giao cắt hình học nếu không có bằng chứng kết nối từ nguồn.

## 5. Physical Graph

Script chính: scripts/build_physical_graph.py.

Kết quả:

- 193 nodes.
- 262 edges.
- 1 connected component.
- Độ dài edge: min 3.104 m, max 844.779 m, mean 101.875 m.
- 6 edge ngắn hơn 10 m.
- 4 node có degree từ 5 trở lên.
- 4 cặp endpoint trùng, 8 edge row được gắn cờ ứng viên.
- Không có unresolved geometric crossing candidate trong báo cáo hiện tại.

QC report: outputs/reports/vvnb_physical_graph_20261211_v1_qc.md.  
Trạng thái: PASS_WITH_WARNINGS.

Topology decision tại outputs/reports/vvnb_topology_decision_20261211_v1.md kết luận giữ nguyên graph baseline, giữ edge ngắn và duplicate endpoint để bảo toàn provenance; candidate adjacency không được coi là kết nối chắc chắn.

Chính sách QC là giữ edge ngắn và endpoint trùng để bảo toàn provenance; chỉ gắn cờ duplicate_endpoint_pair_candidate, không tự xóa, gộp hoặc tách.

Artifact chính:

- outputs/graphs/vvnb_physical_graph_20261211_v1_nodes.csv
- outputs/graphs/vvnb_physical_graph_20261211_v1_edges.csv
- outputs/graphs/vvnb_physical_graph_20261211_v1_nodes.geojson
- outputs/graphs/vvnb_physical_graph_20261211_v1_edges.geojson
- outputs/graphs/vvnb_physical_graph_20261211_v1.graphml

## 6. Segment Graph

Script chính: scripts/build_segment_graph.py. GeoJSON được xuất bởi scripts/export_segment_graph_geojson.py.

Kết quả:

- 262 segment nodes.
- 575 adjacency edges.
- 529 confirmed edges.
- 46 candidate edges.
- Không có self-adjacency.
- Graph vô hướng cho MVP.
- Giao cắt hình học không được nối nếu không có bằng chứng topology.

Trong GeoJSON, node là LineString đại diện cho segment; edge là Point tại shared physical node. Hai lớp có geometry semantics riêng để tránh nhầm node của Physical Graph với node của Segment Graph.

## 7. Map Matching

Dữ liệu máy bay nguồn: VVNB_ground_all (1).csv.

Kiểm tra dữ liệu:

- 2,716,618 bản ghi hợp lệ.
- 1,511 aircraft.
- 29 ngày quan sát trong khoảng tháng 11/2026; ngày 2026-11-11 không có dữ liệu.
- Các bản ghi hợp lệ thuộc VVNB và có on-ground = true.

Ngưỡng chính là 50 m; 25 m và 75 m dùng để kiểm tra độ nhạy:

| Ngưỡng | Matched | Unmatched | Tỷ lệ matched |
|---|---:|---:|---:|
| 25 m | 1,822,375 | 894,243 | 67.08% |
| 50 m | 2,041,238 | 675,380 | 75.14% |
| 75 m | 2,195,063 | 521,555 | 80.80% |

Artifact:

- data/processed/vvnb_map_matching_30day_20261211_v1.csv
- data/processed/vvnb_map_matching_pilot_sample_20261211_v1.csv
- outputs/reports/vvnb_map_matching_pilot_20261211_v1.md
- outputs/maps/vvnb_map_matching_pilot_20261211_v1.png

Unmatched là cờ chất lượng Map Matching, không phải nhãn ùn tắc.

## 8. Trajectory Continuity QC

Quy ước:

- Gap không quá 60 giây: continuous.
- Gap trên 60 đến 300 giây: warning.
- Gap trên 300 giây: split.
- Jump sensitivity: 20, 30 và 40 m/s.
- Không nội suy và không xóa bản ghi trong bước QC này.

Kết quả:

- Same-segment rate ở ngưỡng 50 m: 0.976136.
- Transitions: 48,468.
- Gap trên 60 giây: 16,134.
- Gap trên 300 giây: 8,540.
- Out-of-order: 0.
- Max displacement: 6,382.491 m.
- Max implied speed: 501.168 m/s.

Các jump lớn được đánh dấu để phân tích, không tự động biến thành lỗi hay loại khỏi raw.

## 9. Tổng hợp và Feature Engineering V1

Script:

- scripts/aggregate_vvnb_segment_time.py
- scripts/build_vvnb_features_v1.py
- scripts/validate_vvnb_features_v1.py

Bảng chính dùng cửa sổ 5 phút; bảng 1 phút là độ nhạy:

| Bảng | Số dòng | Records matched | Segment quan sát |
|---|---:|---:|---:|
| 5 phút | 47,760 | 2,041,238 | 32 |
| 1 phút | 91,466 | 2,041,238 | 32 |

Feature V1 gồm số bản ghi, số aircraft, số session, records/aircraft, coverage tốc độ nguồn, dwell/transition và cờ gap. Tốc độ nguồn bị thiếu khoảng 99.9553%, nên đã bổ sung tốc độ suy ra từ vị trí–thời gian để QC và tổng hợp.

Ở bảng 5 phút:

- Derived speed coverage trung bình: 0.877578.
- Derived speed mean p50: 1.753268 m/s.
- Derived speed mean p95: 6.964495 m/s.
- Derived speed max quan sát: 26.47 m/s.

Độ nhạy jump:

| Ngưỡng | Jump candidates | Transition hợp lệ |
|---:|---:|---:|
| 20 m/s | 94,862 | 1,980,405 |
| 30 m/s | 57,797 | 2,001,909 |
| 40 m/s | 36,089 | 2,011,324 |

Feature V1 chưa phải target, nhãn ùn tắc hoặc đầu vào của mô hình đã huấn luyện.

## 10. Notebook và khả năng tái lập

Notebook tổng hợp:

- notebooks/01_vvnb_spatial_data_understanding.ipynb

Notebook đã được chạy đến phần Feature Validation bằng môi trường .venv và kernel noibai-taxiway-graph. Các script xử lý độc lập nằm trong scripts/; output được ghi vào data/processed, outputs/graphs, outputs/maps và outputs/reports.

## 11. Giới hạn và rủi ro còn lại

1. ROI hiện là ROI kỹ thuật từ OSM, chưa phải ranh giới khai thác chính thức.
2. GMC/AIP đã được đối chiếu trực quan; V5–V7 vẫn là designation AIP chưa có ref tương ứng trong OSM.
3. Physical Graph còn cảnh báo edge ngắn, degree cao và endpoint trùng; các cảnh báo đã được phân loại nhưng chưa có bằng chứng để tự động chỉnh sửa.
4. Map Matching chưa chứng minh được mọi bản ghi ngoài graph là lỗi; một phần có thể nằm ở apron/stand hoặc vùng chưa có taxiway geometry.
5. Tốc độ nguồn gần như thiếu toàn bộ; tốc độ suy ra chỉ dùng cho QC/tổng hợp với quy tắc đã ghi.
6. Chưa có dữ liệu vận hành chính thức để xác nhận hướng lưu thông hoặc trạng thái khai thác.

## 12. Công việc tiếp theo

- Chốt ROI vận hành chính thức và xử lý danh sách designation còn mở sau cross-check GMC/AIP.
- Chốt cách diễn giải các cảnh báo topology.
- Kiểm tra cuối gói bàn giao với file aircraft bên ngoài project và hoàn tất ký nhận.
- Cập nhật PROJECT_CONTEXT, P-001 và PROJECT_STATUS sau nghiệm thu bàn giao.

Không mở rộng sang Label Engineering, Target, huấn luyện hoặc đánh giá mô hình trong phạm vi báo cáo này.
