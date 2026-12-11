# VVNB Source Survey — OSM đối chiếu AIP

Ngày khảo sát: 2026-12-11 (Asia/Ho_Chi_Minh)

## Mục tiêu

Đối chiếu snapshot OSM đang dùng cho project với nguồn AIP/eAIP chính thức của Việt Nam, tập trung vào ROI Nội Bài và danh sách designation đường lăn. Báo cáo này chưa thay đổi raw snapshot, geometry hoặc graph.

## Nguồn chính thức đã kiểm tra

1. eAIP Việt Nam, Cục Hàng không Việt Nam/VATM:
   - https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/history-en-GB.html
   - Issue hiện hành được trang lịch sử ghi nhận: effective 29 OCT 2026, publication 01 OCT 2026, AIP AIRAC AMDT 04/26.
2. Trang VVNB AD 2.8 trong gói eAIP 01 OCT 2026:
   - https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-10-01-AIRAC/html/eAIP/VV-AD-2.VVNB-vi-VN.html
   - AD 2.8 liệt kê đặc tính và designation của taxiway.
3. Danh mục sơ đồ hàng không:
   - https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-10-01-AIRAC/html/eAIP/VV-GEN-3.2-vi-VN.html
   - VVNB AD 2-VVNB-5-1 là Aerodrome Ground Movement Chart, ngày 01 OCT 2026.

## Nguồn OSM đang dùng

- Raw snapshot: data/raw/osm/vvnb_osm_mvp_20261210.json
- Manifest: data/raw/osm/vvnb_osm_mvp_20261210.manifest.json
- Provider: OpenStreetMap qua Overpass API mirror
- License: ODbL
- ROI selection: OSM aerodrome area relation 20136775 / area 3620136775
- Raw bbox audit: 21.2092357–21.229406 N, 105.7764978–105.8280179 E
- Snapshot timestamp OSM base: 2026-12-09T21:20:55Z
- Contents: 134 taxiway ways, 2 runway ways, 3 apron ways, 43 holding positions, 34 parking positions

## Đối chiếu designation taxiway

### AIP

AIP AD 2.8 hiện liệt kê các nhóm:

- N, N1, N2, N3, N4, N5
- P3, P4, P5, P6, P7, P8, P9
- S, S1, S3, S4, S5, S6, S7, S8, S9, S10
- V, V1, V2, V3, V4, V5, V6, V7, V8, V9

Tổng số designation taxiway AIP được ghi nhận: 33.

AD 2.8 cũng liệt kê riêng nhóm vệt lăn W1, W1A, W1B, W2, W2A, W3, W4, W5, W6, W7, W11, W12, W13 và W14. Các phương thức khai thác trong AIP có tham chiếu W11, W12 và W14.

### OSM

Ref taxiway có trong raw OSM:

- N, N1, N2, N3, N4, N5
- P3, P4, P5, P6, P7, P8, P9
- S, S1, S3, S4, S5, S6, S7, S8, S9, S10
- V, V1, V2, V3, V4, V8, V9
- W11, W12, W14

Tổng ref khác nhau trong OSM: 33.

### Chênh lệch sau khi kiểm tra GMC/AIP

| Nhóm | Kết quả |
|---|---|
| AIP có, OSM chưa thấy ref tương ứng | V5, V6, V7 |
| OSM có, không thuộc danh sách designation taxiway AD 2.8 | W11, W12, W14; AIP vẫn liệt kê chúng trong nhóm vệt lăn riêng |
| Taxiway way không có ref | 57/134 |
| Way disused | S10 (2 way), P9 (1 way) |

GMC AD 2-VVNB-5-1 hiện hành đã được kiểm tra trực quan. Bố cục N/P/S/V trên GMC phù hợp với bố cục tổng thể của OSM. V5, V6 và V7 có trong AIP nhưng chưa có ref tương ứng trong OSM; chưa đủ bằng chứng để kết luận geometry bị thiếu vì 57 taxiway way OSM không có ref. W11, W12 và W14 không còn được coi là mismatch đơn thuần: AIP hỗ trợ chúng như nhóm vệt lăn riêng.

## Đánh giá ROI

### Kết luận tạm thời

- Giữ OSM aerodrome area VVNB làm ROI kỹ thuật của snapshot hiện tại.
- Giữ raw, normalized và graph hiện tại không thay đổi.
- Dùng AIP để kiểm chứng designation và thuộc tính khai thác; dùng OSM để cung cấp hình học có lineage.
- Chưa tuyên bố ROI OSM là ranh giới khai thác chính thức.

### Việc cần xác minh trước khi chốt ROI

1. Xác định V5–V7 có geometry tương ứng trong 57 way OSM không có ref hay không.
2. Kiểm tra các way không có ref có thuộc mạng taxiway chính hay là đoạn sân đỗ/vệt lăn.
3. Chốt ROI vận hành sau khi hoàn thiện đối chiếu GMC/AIP.
4. Kiểm tra các thay đổi/giới hạn khai thác được nêu trong NOTAM/AIP Supplement hiện hành.

## Trạng thái nghiệm thu

**CROSSCHECK_COMPLETED_WITH_OPEN_DESIGNATION_GAPS — chưa chốt ROI chính thức.**

Báo cáo chi tiết: outputs/reports/vvnb_gmc_aip_osm_crosscheck_20261211_v1.md.

Không có geometry hoặc graph nào được sửa trong bước Source Survey này.
