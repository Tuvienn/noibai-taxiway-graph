# VVNB ROI Decision — Dual ROI

Ngày quyết định: 2026-12-11  
Trạng thái: **APPROVED_FOR_STUDY_SCOPE_PROVISIONAL_BOUNDARY**

## 1. Quyết định

Project sử dụng hai khái niệm ROI:

1. **Technical ROI:** OSM aerodrome area VVNB, dùng làm boundary kỹ thuật của raw snapshot, chuẩn hóa và graph.
2. **Operational Study ROI:** phạm vi nghiên cứu khu bay bên trong Technical ROI, được xác định theo lớp dữ liệu và ngữ nghĩa đã đối chiếu với GMC/AIP.

Operational Study ROI không được gọi là ranh giới pháp lý hoặc ranh giới khai thác chính thức của sân bay.

## 2. Technical ROI

- OSM relation: 20136775.
- OSM area: 3620136775.
- Bbox WGS84: 21.2092357–21.229406 N, 105.7764978–105.8280179 E.
- Quy tắc chọn: features được chọn bằng exact OSM aerodrome area; bbox chỉ dùng để audit.
- Raw snapshot: data/raw/osm/vvnb_osm_mvp_20261210.json.

Technical ROI được giữ nguyên để bảo toàn provenance và khả năng tái lập. Không xây lại raw snapshot từ GMC.

## 3. Operational Study ROI

### 3.1. Mạng chính

Đưa vào mạng nghiên cứu:

- Taxiway có aeroway=taxiway.
- operational_status=active_candidate.
- Các nhóm N/P/S/V được AIP AD 2.8 liệt kê.
- Các vệt lăn W được AIP hỗ trợ và được OSM biểu diễn.
- Taxiway không có ref vẫn giữ như geometry active nhưng gắn trạng thái thiếu designation.

Tại thời điểm quyết định:

- 131 active taxiway ways.
- 33 ref taxiway khác nhau trong OSM.
- 57 taxiway ways không có ref.
- V5, V6, V7 có trong AIP nhưng chưa có ref tương ứng trong OSM.

### 3.2. Lớp tham chiếu

Giữ trong Operational Study ROI nhưng không coi là edge taxiway chính:

- Runway.
- Apron.
- Holding position.
- Parking position.

Các lớp này phục vụ bản đồ, kiểm tra ngữ cảnh và Map Matching; không tự động biến thành taxiway edge.

### 3.3. Loại khỏi mạng chính

- Các way có operational_status=disused_candidate.
- Đường landside, nhà ga và công trình không thuộc raw query được duyệt.
- Hướng di chuyển, quyền ưu tiên hoặc hạn chế khai thác không được suy ra chỉ từ geometry.

Feature disused và feature chưa gán ref vẫn được giữ trong raw/provenance, không bị xóa ngầm.

## 4. Ảnh hưởng đến artifact hiện tại

- Raw snapshot: không thay đổi.
- Normalized dataset: không thay đổi.
- Physical Graph hiện tại phù hợp với Technical ROI và active candidate taxiway.
- Segment Graph hiện tại giữ policy confirmed/candidate; chưa thay đổi theo ROI decision.
- Map Matching và Feature V1 tiếp tục dùng graph hiện tại.
- Chưa cần chạy lại graph vì Operational Study ROI hiện được định nghĩa theo lớp/semantic bên trong cùng Technical ROI.

Chỉ chạy lại graph nếu sau này có quyết định loại bỏ một phần geometry hoặc xác nhận geometry V5–V7 làm thay đổi topology.

## 5. Giới hạn và việc còn lại

- Chưa có polygon vector chính thức của GMC để đo sai số boundary theo mét.
- Operational Study ROI là phạm vi nghiên cứu provisional, không phải chứng nhận khai thác.
- Cần rà soát geometry của 57 way không có ref để tìm khả năng tương ứng V5–V7.
- Cần chốt riêng các cảnh báo topology trước khi hoàn thiện gói bàn giao.

Đặc tả máy có thể tái lập nằm tại:

data/processed/vvnb_roi_spec_20261211_v1.json
