# VVNB Topology Decision — Physical/Segment Graph

Ngày rà soát: 2026-12-11  
Graph baseline: vvnb_physical_graph_20261211_v1  
Trạng thái quyết định: **BASELINE_RETAINED_WITH_WARNINGS**

## 1. Nguyên tắc

- Giữ nguyên provenance của OSM.
- Không tự động xóa, gộp hoặc tách geometry.
- Chỉ xác nhận adjacency khi có source node chung theo quy tắc đã thiết kế.
- Các quan hệ chưa chắc chắn tiếp tục mang relation_type=candidate.
- Không dùng topology để tự gán designation V5/V6/V7 còn thiếu ref.

## 2. Bằng chứng đầu vào

- QC JSON: outputs/reports/vvnb_physical_graph_20261211_v1_qc.json
- QC Markdown: outputs/reports/vvnb_physical_graph_20261211_v1_qc.md
- Physical nodes: outputs/graphs/vvnb_physical_graph_20261211_v1_nodes.csv
- Physical edges: outputs/graphs/vvnb_physical_graph_20261211_v1_edges.csv
- Segment edges: outputs/graphs/vvnb_segment_graph_20261211_v1_edges.csv
- Bản đồ QC: outputs/maps/vvnb_physical_graph_20261211_v1_qc.png

## 3. Rà soát từng nhóm cảnh báo

### 3.1. Edge ngắn hơn 10 m

| Edge | Ref | Dài (m) | Quyết định |
|---|---|---:|---|
| vvnb_tw_37377806_p05 | P5 | 6.115 | Giữ và ghi cảnh báo |
| vvnb_tw_621721270_p01 | W11 | 4.340 | Giữ và ghi cảnh báo |
| vvnb_tw_621721754_p01 | thiếu ref | 3.104 | Giữ, thiếu-ref candidate |
| vvnb_tw_1371038666_p01 | S6 | 4.241 | Giữ và ghi cảnh báo |
| vvnb_tw_1468053106_p02 | S5 | 5.118 | Giữ và ghi cảnh báo |
| vvnb_tw_1468291518_p01 | V8 | 8.210 | Giữ và ghi cảnh báo |

Các edge đều có chiều dài dương, endpoint tồn tại và operational_status=active_candidate. Độ ngắn có thể do OSM tách một đoạn tại node nguồn hoặc do đoạn connector ngắn. Chưa có bằng chứng GMC/AIP để loại bỏ chúng.

**Quyết định:** giữ nguyên trong Physical Graph; không áp dụng ngưỡng xóa tự động.

### 3.2. Node degree cao

| Node | Degree | Nhận xét |
|---|---:|---|
| osm_node_436334257 | 5 | Nút giao có S, S3, V3 và way chưa gán ref |
| osm_node_5873235926 | 6 | Nút giao có S3 và các way source-node chung |
| osm_node_5873235950 | 6 | Nút giao có S3 và way song song/chưa gán ref |
| osm_node_5873236145 | 5 | Nút giao trên nhóm S8 |

Tất cả node có incident edge hợp lệ; không có zero-degree node và không có self-loop. Degree cao không đủ để kết luận node bị nối sai.

**Quyết định:** giữ nguyên node và topology; cần xem xét lại nếu có nguồn chính thức chỉ ra giao cắt không kết nối.

### 3.3. Duplicate endpoint pairs

Có 4 cặp endpoint với 8 edge row:

1. Way 585469903 (ref S3) và way 1312681928 (không ref) có cùng hình học.
2. Hai way trên tiếp tục trùng ở đoạn kế tiếp S3.
3. Way 621721273 và 1468291538 cùng ref P9, hình học khác cách phân đoạn nhưng cùng endpoint.
4. Way 585469903 (ref S3) và way 1312681928 (không ref) có cùng đoạn tiếp theo.

Các cặp này có thể là cách OSM biểu diễn trùng/chéo lớp hoặc duplicate geometry. Chưa có bằng chứng để chọn một way và xóa way còn lại.

**Quyết định:** giữ cả hai source way để bảo toàn provenance; gắn cờ duplicate_endpoint_pair_candidate; không coi đây là adjacency chắc chắn trong Segment Graph.

### 3.4. Segment Graph candidate adjacency

Segment Graph có 575 adjacency edges:

- 529 confirmed.
- 46 candidate.
- Không có self-adjacency.

Candidate tập trung tại 6 physical nodes, chủ yếu quanh các cặp geometry trùng và way chưa gán ref. Candidate không được đưa lên mức confirmed chỉ vì hai đoạn có endpoint gần/trùng.

**Quyết định:** giữ relation_type=candidate; không dùng các candidate này làm kết nối chắc chắn cho phân tích đường đi.

## 4. Kết luận topology

- Physical Graph v1 được giữ nguyên.
- Segment Graph v1 được giữ nguyên.
- Trạng thái QC vẫn là PASS_WITH_WARNINGS, không chuyển thành PASS tuyệt đối.
- Không cần chạy lại graph trong bước topology này.
- Không có cảnh báo nào đủ bằng chứng để tự động sửa.

## 5. Ảnh hưởng đến Map Matching và Feature V1

- Map Matching tiếp tục dùng graph baseline.
- Candidate adjacency không được dùng như ground-truth connection.
- Feature V1 không thay đổi.
- Những cảnh báo này cần được ghi trong giới hạn sử dụng khi bàn giao.

## 6. Việc còn lại

- Nếu nhóm có GMC/AIP vector hoặc dữ liệu vận hành chi tiết, có thể rà soát lại 4 nhóm cảnh báo.
- Rà soát riêng 57 way không có ref và khả năng tương ứng V5/V6/V7.
- Đưa chính sách giữ nguyên/candidate vào data dictionary và handoff package.
