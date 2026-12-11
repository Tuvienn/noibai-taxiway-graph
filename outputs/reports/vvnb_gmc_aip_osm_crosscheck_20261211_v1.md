# VVNB GMC/AIP–OSM Cross-check

Ngày kiểm tra: 2026-12-11 (Asia/Ho_Chi_Minh)  
Trạng thái: **CROSSCHECK_COMPLETED_WITH_OPEN_DESIGNATION_GAPS**

## 1. Mục tiêu và phạm vi

Đối chiếu snapshot OSM đang dùng với nguồn AIP/eAIP chính thức của Việt Nam, tập trung vào:

- Danh sách designation đường lăn.
- Quan hệ giữa taxiway chính và các vệt lăn W.
- Bố cục trực quan của khu bay trên Ground Movement Chart (GMC).
- Các khác biệt cần giữ lại để xử lý ở bước chốt ROI/topology.

Bước này chỉ tạo bằng chứng và bảng đối chiếu. Không sửa raw OSM, normalized data hoặc graph.

## 2. Nguồn chính thức và phiên bản

- Trang lịch sử eAIP VATM/CAAV:  
  https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/history-en-GB.html
- VVNB AD 2.8, gói eAIP 01 OCT 2026:  
  https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-10-01-AIRAC/html/eAIP/VV-AD-2.VVNB-vi-VN.html
- Danh mục sơ đồ, gồm AD 2-VVNB-5-1 GMC:  
  https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-10-01-AIRAC/html/eAIP/VV-GEN-3.2-vi-VN.html
- GMC graphics endpoint được liên kết từ AD 2.24:  
  https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-10-01-AIRAC/graphics/218836

Trang lịch sử eAIP ghi issue hiện hành là effective 29 OCT 2026, publication 01 OCT 2026, AIRAC AMDT 04/26. Danh mục GEN 3.2 ghi AD 2-VVNB-5-1 là GMC của Nội Bài, ngày 01 OCT 2026. GMC graphics endpoint trả về một tài liệu PDF một trang; đã render để kiểm tra bố cục trực quan.

## 3. Kết quả đọc AIP AD 2.8

AD 2.8 liệt kê 33 designation taxiway:

- N, N1, N2, N3, N4, N5.
- P3, P4, P5, P6, P7, P8, P9.
- S, S1, S3, S4, S5, S6, S7, S8, S9, S10.
- V, V1, V2, V3, V4, V5, V6, V7, V8, V9.

AD 2.8 cũng liệt kê nhóm vệt lăn riêng: W1, W1A, W1B, W2, W2A, W3, W4, W5, W6, W7, W11, W12, W13, W14. Vì vậy W11/W12/W14 không nên được coi là designation taxiway chính bị “dư” trong OSM; chúng là nhóm vệt lăn được AIP nêu riêng. Các phương thức khai thác trong cùng AIP cũng tham chiếu W11, W12 và W14.

## 4. Kết quả đọc GMC trực quan

GMC hiện hành thể hiện các lớp và nhãn chính:

- Hai cặp đường CHC 11L/29R và 11R/29L.
- Hệ thống N1–N5 ở phía Bắc.
- Hệ thống P3–P9 nối các khu vực đường CHC.
- Hệ thống S1–S10 chạy song song ở khu giữa.
- Hệ thống V1–V9 ở khu sân đỗ phía Nam.
- APN 1, APN 2, APN HANGAR, Terminal 1/2, cargo và các holding/hot spot.

Bố cục tổng thể này phù hợp với hình học OSM: N ở phía Bắc, S ở giữa, V phía Nam và P là các connector liên quan đến các đường CHC. Đây là kiểm tra tương ứng không gian ở mức sơ bộ; chưa phải phép kiểm tra sai số tọa độ theo từng vertex.

## 5. Trích xuất OSM và crosswalk

Raw OSM: data/raw/osm/vvnb_osm_mvp_20261210.json.

- 134 taxiway ways.
- 77 way có ref taxiway.
- 33 ref taxiway khác nhau.
- 57/134 taxiway ways không có ref.
- Các way gắn disused trong raw: S10 (2 way) và P9 (1 way); các way này vẫn giữ trong raw/provenance.

| Nhóm đối chiếu | Kết quả | Diễn giải |
|---|---:|---|
| AIP AD 2.8 designation | 33 | Danh sách chính thức N/P/S/V |
| OSM ref taxiway | 33 | Có 30 ref giao với danh sách chính thức |
| AIP có, OSM chưa có ref tương ứng | V5, V6, V7 | Có thể là geometry chưa gắn ref; chưa kết luận thiếu hình học |
| OSM có, không thuộc danh sách taxiway AD 2.8 | W11, W12, W14 | AIP có liệt kê trong nhóm vệt lăn riêng |
| OSM taxiway way không có ref | 57/134 | Cần đối chiếu geometry nếu muốn gán designation |

## 6. Kết luận đối chiếu

1. Không có bằng chứng để xóa hoặc sửa raw OSM.
2. W11, W12 và W14 được phân loại là vệt lăn AIP-supported, không phải lỗi designation OSM.
3. V5, V6 và V7 là ba designation AIP chưa tìm thấy trong ref OSM. Cần kiểm tra các way không có ref ở đúng vị trí trước khi kết luận thiếu dữ liệu.
4. Các way disused trong OSM không được tự động coi là đã bị AIP loại bỏ; cần xem xét trạng thái khai thác riêng.
5. Bố cục GMC và OSM phù hợp ở mức cấu trúc mạng; chưa dùng GMC để hiệu chỉnh tọa độ hoặc tự nối topology.

## 7. Quyết định cho các bước tiếp theo

- Giữ nguyên raw snapshot, normalized data và graph hiện tại.
- Ở bước chốt ROI, sử dụng OSM aerodrome area làm technical ROI và dùng GMC/AIP làm nguồn kiểm chứng operational scope.
- Tạo danh sách kiểm tra riêng cho V5/V6/V7 và 57 way không có ref.
- Không đưa W11/W12/W14 vào nhóm “AIP mismatch”; lưu chúng như lớp vệt lăn/đường phụ nếu geometry phù hợp.
- Chưa chốt ROI vận hành chính thức và chưa xử lý cảnh báo topology ở báo cáo này.

## 8. Bằng chứng và giới hạn

- Bằng chứng văn bản: AD 2.8 và AD 2.24 trong eAIP hiện hành.
- Bằng chứng trực quan: GMC AD 2-VVNB-5-1 từ graphics endpoint chính thức.
- Chưa có bản vector chính thức của GMC để tính sai số hình học theo mét.
- Phân loại V5/V6/V7 ở mức “AIP có, OSM chưa có ref”; không đồng nghĩa geometry chắc chắn bị thiếu.
