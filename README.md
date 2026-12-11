# Nội Bài — Đồ thị mạng lưới đường lăn

Created: 2026-12-10T16:04:08+07:00  
Last Updated: 2026-12-11T00:00:00+07:00

Mục tiêu: **Thu thập dữ liệu không gian và xây dựng đồ thị mạng lưới đường lăn sân bay Nội Bài.**

Trạng thái: **MVP đã triển khai** — đã có raw snapshot, Physical/Segment Graph, Map Matching 30 ngày, QC, Feature Engineering V1 và handoff package; còn kiểm tra cuối.

- [Bối cảnh và phạm vi](docs/description/PROJECT_CONTEXT.md).
- [Kế hoạch ban đầu](docs/plan/P-001_NOIBAI_TAXIWAY_GRAPH.md).
- [Thiết kế kỹ thuật](docs/architecture/README.md) — đã được duyệt cho MVP.
- [Tiến độ](docs/progress/PROJECT_STATUS.md).
- [Nguồn dữ liệu và source survey](docs/references/README.md) — khảo sát sơ bộ đã hoàn tất.
- [Báo cáo cross-check GMC/AIP–OSM](outputs/reports/vvnb_gmc_aip_osm_crosscheck_20261211_v1.md).
- [Quyết định topology](outputs/reports/vvnb_topology_decision_20261211_v1.md).
- [Báo cáo triển khai và kết quả MVP](docs/reports/VVNB_IMPLEMENTATION_AND_RESULTS.md).
- [Gói bàn giao MVP](docs/reports/VVNB_HANDOFF_PACKAGE.md).
- [Manifest bàn giao SHA256](outputs/reports/vvnb_handoff_manifest_20261211_v1.json).

## Cấu trúc

```text
.agents/             Rules và template dùng chung
docs/                Bối cảnh, kế hoạch, thiết kế, nguồn và tiến độ
docs/reports/        Báo cáo triển khai, kết quả và giới hạn sử dụng
data/raw/            Snapshot dữ liệu gốc khi được duyệt thu thập
data/processed/      Dữ liệu chuẩn hóa/biến đổi
outputs/graphs/      Graph và bảng node/edge sau khi triển khai
outputs/maps/        Bản đồ kiểm tra trực quan
outputs/reports/     Báo cáo chất lượng và bằng chứng
scripts/             Script khi thiết kế và phạm vi triển khai được duyệt
tests/               Kiểm tra dữ liệu, hình học và topology khi triển khai
```

Các artifact hiện có được mô tả trong báo cáo triển khai và kết quả MVP. Graph phục vụ nghiên cứu; không được mặc định phản ánh hướng di chuyển hoặc quyền khai thác thực tế. GMC/AIP đã được đối chiếu và dual ROI provisional đã chốt; không tuyên bố đây là ranh giới pháp lý.

Project độc lập với `amelia42_mini`. Kế hoạch khảo sát sân bay Mỹ tạm hoãn theo yêu cầu của Human; không mang dữ liệu, kết quả hay signature của Amelia sang đây. Project Amelia được giữ nguyên.
