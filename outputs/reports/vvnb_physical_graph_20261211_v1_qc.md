# QC Report — vvnb_physical_graph_20261211_v1

**Status:** PASS_WITH_WARNINGS

## Summary

- Nodes: 193
- Edges: 262
- Connected components: 1
- Edge length (m): min 3.104, max 844.779, mean 101.875
- Short edges < 10 m: 6
- High-degree nodes (degree ≥ 5): 4

## Automated checks

- `manifest_node_count_matches_csv`: PASS
- `manifest_edge_count_matches_csv`: PASS
- `all_edge_endpoints_exist`: PASS
- `no_self_loops`: PASS
- `duplicate_endpoint_pairs_flagged`: PASS
- `all_lengths_positive`: PASS
- `all_edges_active`: PASS
- `geojson_node_count_matches_csv`: PASS
- `geojson_edge_count_matches_csv`: PASS

## Interpretation

- Graph được tạo từ OSM `source_node_ids`; không tự nối giao cắt hình học thiếu bằng chứng OSM.
- Các edge trùng endpoint được giữ để bảo toàn provenance và chỉ là `duplicate_endpoint_pair_candidate`; không coi là adjacency chắc chắn trong Segment Graph.
- Các cảnh báo đã được rà soát theo chính sách giữ provenance; quyết định chi tiết nằm trong `outputs/reports/vvnb_topology_decision_20261211_v1.md`.
- Graph baseline được giữ nguyên; duplicate endpoint chỉ là `candidate`, không được coi là adjacency chắc chắn.
- Bản đồ QC: `outputs/maps/vvnb_physical_graph_20261211_v1_qc.png`

## Limitations

- Bản đồ này chưa phải bản đồ khai thác sân bay chính thức.
- Đã đối chiếu GMC/AIP ở mức semantic/visual; chưa có vector GMC hoặc dữ liệu vận hành để xác nhận từng vertex/topology.
- Không tự động xóa/gộp/tách edge ngắn, node degree cao hoặc duplicate endpoint.
