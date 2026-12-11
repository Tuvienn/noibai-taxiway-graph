# VVNB Handoff Package — MVP

Ngày bàn giao: 2026-12-11  
Trạng thái: **MVP_HANDOFF_READY_WITH_DOCUMENTED_LIMITATIONS**

## 1. Mục đích

Gói này giúp thành viên khác:

- Hiểu dữ liệu được lấy từ đâu.
- Biết artifact nào là đầu vào, trung gian và đầu ra.
- Kiểm tra checksum của các file chính.
- Tái lập pipeline trong cùng môi trường Python.
- Biết rõ giới hạn trước khi dùng dữ liệu cho nghiên cứu tiếp theo.

Phạm vi bàn giao là dữ liệu không gian VVNB, Physical/Segment Graph, Map Matching, Trajectory QC và Feature Engineering V1. Không bàn giao nhãn ùn tắc, target hoặc mô hình dự báo.

## 2. Trạng thái và quyết định phạm vi

- Technical ROI: OSM aerodrome area VVNB, relation 20136775/area 3620136775.
- Operational Study ROI: phạm vi khu bay theo lớp/semantic đã đối chiếu GMC/AIP, nằm trong Technical ROI.
- Operational Study ROI là phạm vi nghiên cứu provisional, không phải ranh giới vận hành pháp lý.
- Physical Graph và Segment Graph được giữ baseline với trạng thái QC PASS_WITH_WARNINGS.
- Edge ngắn, degree cao, duplicate endpoint và candidate adjacency được giữ/gắn cờ; không tự động xóa, gộp hoặc tách.

## 3. Lineage

    OSM Overpass raw snapshot
      -> normalized spatial JSON + manifest
      -> Physical Graph nodes/edges
      -> Segment Graph nodes/adjacency
      -> Map Matching 25/50/75 m
      -> Trajectory Continuity QC
      -> Segment-time aggregation 5 phút/1 phút
      -> Feature Engineering V1 + validation

Nguồn chính thức GMC/AIP đi song song với nhánh OSM để kiểm tra semantic, designation và ROI; không thay thế raw OSM.

## 4. Data dictionary rút gọn

### 4.1. Spatial normalized

- osm_type, osm_id: định danh nguồn OSM.
- aeroway: lớp taxiway, runway, apron, holding_position hoặc parking_position.
- ref, ref_status: designation nguồn và trạng thái có/thiếu ref.
- operational_status: active_candidate hoặc disused_candidate.
- source_node_ids: node OSM dùng làm anchor topology.
- geometry: tọa độ lưu EPSG:4326.

### 4.2. Physical Graph

- node_id, edge_id, segment_id: định danh graph trong dataset version.
- node_u, node_v: hai đầu edge.
- node_type: endpoint hoặc junction.
- degree, incident_way_count: thông tin topology.
- lon, lat: tọa độ EPSG:4326.
- x_m, y_m: tọa độ metric EPSG:32648.
- length_m: chiều dài edge tính ở EPSG:32648.
- osm_ref, ref_status, operational_status: thuộc tính nguồn.
- duplicate_endpoint_pair_candidate: cờ cảnh báo trùng endpoint.
- confidence, source_ref, dataset_version: provenance.

### 4.3. Segment Graph

- segment_id: node của Segment Graph, tương ứng một segment Physical Graph.
- adjacency_id: định danh quan hệ kề.
- from_segment_id, to_segment_id: hai segment liên quan.
- intersection_node_id: physical node tạo quan hệ kề.
- relation_type: confirmed hoặc candidate.
- confidence, source_ref, dataset_version: provenance.

### 4.4. Map Matching và trajectory QC

- aircraft_id, callsign, timestamp, latitude, longitude: dữ liệu chuyển động nguồn.
- nearest_segment_id: segment gần nhất.
- distance_m: khoảng cách tới segment.
- projection_fraction: vị trí chiếu trên segment.
- matched_25m, matched_50m, matched_75m: cờ theo ngưỡng.
- confidence_25m/50m/75m: mức tin cậy theo ngưỡng.
- trajectory_session_id: phiên quỹ đạo sau khi tách gap.
- gap_s, displacement_m, implied_speed_mps: chỉ số continuity.
- gap_status: first_record, continuous, gap_warning hoặc gap_split.
- jump_candidate_* và transition_valid_*: độ nhạy jump 20/30/40 m/s.

### 4.5. Segment-time và Feature V1

- time_bin_start, bin_minutes, segment_id: khóa tổng hợp.
- records_matched_50m, unique_aircraft_count, trajectory_session_count: quy mô quan sát.
- dwell_seconds, transition_in_count, transition_out_count: hành vi theo segment.
- gap_warning_records, gap_split_records: chất lượng continuity.
- source_speed_missing_rate: tỷ lệ thiếu tốc độ nguồn.
- derived_speed_coverage_rate, derived_speed_mean_mps: tốc độ suy ra dùng cho QC/tổng hợp.
- stopped/slow/moving: phân loại tốc độ, không phải nhãn ùn tắc.

## 5. Artifact chính thức và hỗ trợ

Danh sách artifact chính thức kèm kích thước và SHA256 nằm trong:

outputs/reports/vvnb_handoff_manifest_20261211_v1.json

### 5.1. Handoff chính thức

- Raw và normalized: data/raw/osm/ và data/processed/vvnb_spatial_normalized...
- ROI: data/processed/vvnb_roi_spec_20261211_v1.json.
- Graph: outputs/graphs/vvnb_physical_graph... và vvnb_segment_graph....
- Bản đồ tổng quan: outputs/maps/vvnb_spatial_overview_20261211_v1.png.
- Map Matching: data/processed/vvnb_map_matching_30day_20261211_v1.csv.
- Trajectory QC: data/processed/vvnb_trajectory_qc_20261211_v1.csv.
- Aggregation: data/processed/vvnb_segment_time_5min... và 1min....
- Feature V1: data/processed/vvnb_features_5min... và 1min....
- Script tái lập bản đồ: scripts/plot_vvnb_spatial_overview.py.
- Notebook: notebooks/01_vvnb_spatial_data_understanding.ipynb.
- Reports: outputs/reports/ và docs/reports/.

### 5.2. Artifact hỗ trợ, không bắt buộc gửi trong gói tối thiểu

- Các báo cáo JSON/Markdown chi tiết của từng bước QC và aggregation.
- `data/processed/vvnb_map_matching_pilot_sample_20261211_v1.csv` và báo cáo pilot tương ứng.
- `outputs/graphs/vvnb_physical_graph_20261211_v1_unresolved_crossings.json`.
- Normalized v1 trong `data/processed/v1/`; đây là bản lịch sử, đã được supersede bởi normalized v2.

Các file thử nghiệm TSN cũ đã được loại khỏi project và không thuộc handoff VVNB.

## 6. Môi trường và lệnh tái lập

### 6.1. Cài môi trường

    python3.11 -m venv .venv
    .venv/bin/python -m pip install -r requirements-notebook.txt

Requirements chính: Python 3.11, pyproj, matplotlib, nbclient, nbformat, jupyter_client và ipykernel.

### 6.2. Chạy notebook

    .venv/bin/python -m jupyter execute --inplace --kernel_name=noibai-taxiway-graph --timeout=1800 notebooks/01_vvnb_spatial_data_understanding.ipynb

Notebook chứa bước raw-to-normalized và các kiểm tra Data Understanding. Kernel noibai-taxiway-graph phải được cài trong môi trường người chạy.

### 6.3. Xây graph và QC

    .venv/bin/python scripts/build_physical_graph.py
    .venv/bin/python scripts/qc_physical_graph.py
    .venv/bin/python scripts/build_segment_graph.py
    .venv/bin/python scripts/export_segment_graph_geojson.py

### 6.4. Map Matching và trajectory QC

File máy bay đầu vào hiện nằm ngoài project tại:

    /Users/vientu/NCKH/VVNB_ground_all (1).csv

Lệnh:

    .venv/bin/python scripts/map_match_vvnb_30day.py --input "/Users/vientu/NCKH/VVNB_ground_all (1).csv" --thresholds 25 50 75
    .venv/bin/python scripts/prepare_vvnb_trajectory_qc.py
    .venv/bin/python scripts/qc_vvnb_trajectory_continuity.py

Để tái lập trên máy khác, cần cung cấp cùng file nguồn máy bay và ghi lại checksum của file đó trước khi chạy.

### 6.5. Aggregation và Feature V1

    .venv/bin/python scripts/aggregate_vvnb_segment_time.py --source-input "/Users/vientu/NCKH/VVNB_ground_all (1).csv"
    .venv/bin/python scripts/build_vvnb_features_v1.py
    .venv/bin/python scripts/validate_vvnb_features_v1.py

### 6.6. Render bản đồ tổng quan không gian

    .venv/bin/python scripts/plot_vvnb_spatial_overview.py

Lệnh trên đọc normalized spatial JSON, không gọi API và không sửa dữ liệu nguồn. Bản đồ được xuất tại `outputs/maps/vvnb_spatial_overview_20261211_v1.png`; các lớp được chú giải theo số lượng element trong normalized snapshot.

## 7. Kết quả kiểm chứng chính

- Raw OSM: 216 elements; 134 taxiway ways.
- Physical Graph: 193 nodes, 262 edges, 1 connected component.
- Segment Graph: 262 segment nodes, 575 adjacency edges; 529 confirmed và 46 candidate.
- Map Matching: 2,716,618 bản ghi, 1,511 aircraft, 29 ngày.
- Matched ở 50 m: 2,041,238 bản ghi, 75.14%.
- Bảng 5 phút: 47,760 dòng.
- Bảng 1 phút: 91,466 dòng.
- Feature V1 đã kiểm tra duplicate key, missing/outlier và độ nhạy jump.

## 8. Giới hạn sử dụng

1. OSM cung cấp hình học nghiên cứu, không phải bản đồ khai thác chính thức.
2. Operational Study ROI là provisional class-based scope.
3. V5/V6/V7 có trong AIP nhưng chưa có ref tương ứng trong OSM.
4. 57 taxiway way OSM không có ref; không tự gán designation.
5. Candidate adjacency không phải kết nối ground-truth.
6. Tốc độ nguồn thiếu gần như toàn bộ; tốc độ suy ra chỉ dùng cho QC/tổng hợp theo quy tắc đã ghi.
7. Map Matching unmatched không phải nhãn ùn tắc.
8. Chưa có Label Engineering, Target, huấn luyện hoặc đánh giá mô hình.

## 9. Kiểm tra bàn giao

- Đọc data dictionary và lineage.
- Kiểm tra SHA256 theo handoff manifest.
- Kiểm tra raw input aircraft có sẵn và đúng checksum của phiên bản dùng để xử lý.
- Chạy thử các lệnh graph/QC trên bản sao project.
- Không chỉnh sửa raw snapshot hoặc graph baseline nếu chưa có quyết định mới.
