# Project Context — Đồ thị đường lăn sân bay Nội Bài

Created: 2026-12-10T16:04:08+07:00  
Last Updated: 2026-12-11T00:00:00+07:00  
Status: ACTIVE — MVP dữ liệu không gian, graph, Map Matching và Feature Engineering V1 đã triển khai; dual ROI và gói bàn giao MVP đã tạo, chờ kiểm tra cuối.

## Mục tiêu

**Thu thập dữ liệu không gian và xây dựng đồ thị mạng lưới đường lăn sân bay Nội Bài.**

Đây là bước xây dựng dữ liệu không gian và graph phục vụ nghiên cứu mạng sân bay. Liên hệ với nghiên cứu dự báo ùn tắc sẽ được xem xét sau khi có graph và dữ liệu chuyển động phù hợp; chưa tạo nhãn hoặc huấn luyện mô hình trong phạm vi hiện tại.

## Phạm vi đã chốt cho triển khai sau Approval nguồn

- Khảo sát nguồn không gian, quyền sử dụng, thời điểm dữ liệu và khả năng đối chiếu.
- Thu thập snapshot và metadata nguồn; giữ nguyên bản gốc.
- Xác định ROI Nội Bài; taxiway là lớp chính, runway/apron/điểm nối lưu riêng.
- Chuẩn hóa hình học/hệ tọa độ, phân loại và xây mạng node–edge.
- Kiểm tra topology, điểm đứt, kết nối bất thường, thuộc tính thiếu và độ phù hợp với nguồn đối chiếu.
- Xây Physical Graph và Segment Graph; hỗ trợ Map Matching; xuất graph, bản đồ kiểm tra và báo cáo có bằng chứng.

## Đầu ra đã tạo trong MVP

- Raw OSM snapshot và manifest có nguồn, license, thời điểm và SHA256.
- Dữ liệu chuẩn hóa EPSG:4326; khoảng cách/chiều dài tính trong EPSG:32648.
- Physical Graph với node/edge định danh duy nhất, CSV/GeoJSON/GraphML và QC report.
- Segment Graph với segment node, adjacency edge và cờ confirmed/candidate; có CSV/GeoJSON/GraphML.
- Map Matching 30 ngày dữ liệu máy bay VVNB, báo cáo continuity và bản đồ pilot.
- Bảng tổng hợp 5 phút/1 phút và Feature Engineering V1 phục vụ nghiên cứu tiếp theo.

Không tự suy ra hướng lưu thông, hạn chế khai thác hoặc quyền di chuyển từ hình học. Không tự nối hai đường chỉ vì chúng cắt nhau trên bản vẽ khi chưa xác định ý nghĩa kết nối.

## Những lựa chọn còn mở

- Nguồn chính/phụ, phạm vi dữ liệu và cách kiểm chứng độ cập nhật.
- Ranh giới ROI cụ thể, tolerance hình học và quy tắc tạo giao điểm sau Data Understanding.
- Nguồn chính/phụ và cách giải quyết xung đột nguồn.
- Thư viện GIS/graph, ngưỡng Map Matching và ngân sách thu thập/xử lý.
- Tiêu chí nghiệm thu và cách giải quyết vùng thiếu hoặc nguồn mâu thuẫn.

## Trạng thái và Rules

Đã khởi tạo project và kế thừa bộ rule dùng chung. Technical Design và Breakdown đã được Human duyệt; Source Survey, raw snapshot, chuẩn hóa, graph, Map Matching, QC và Feature Engineering V1 đã được triển khai bằng script/notebook có thể tái lập. Áp dụng Human Approval, Data Validation, kiểm thử theo rủi ro và báo cáo bằng chứng. Chưa triển khai Label Engineering, Target, huấn luyện hoặc đánh giá mô hình.

## Số liệu kiểm chứng hiện tại

- Raw OSM: 216 elements; 134 taxiway ways; 131 active candidate ways sau loại disused khỏi graph.
- Physical Graph: 193 nodes, 262 edges, 1 connected component; QC `PASS_WITH_WARNINGS`.
- Segment Graph: 262 segment nodes, 575 adjacency edges; 529 confirmed và 46 candidate.
- Topology decision: giữ baseline; edge ngắn, degree cao và duplicate endpoint được gắn cờ, không tự động xóa/gộp/tách.
- Map Matching: 2,716,618 bản ghi hợp lệ, 1,511 aircraft, 29 ngày quan sát; tỷ lệ matched ở ngưỡng 25/50/75 m lần lượt 67.08%/75.14%/80.80%.
- Feature V1: bảng chính 5 phút và độ nhạy 1 phút; chưa phải target hay nhãn ùn tắc.

Project đã tách dual ROI: Technical ROI dùng OSM aerodrome area; Operational Study ROI là phạm vi khu bay theo lớp/semantic được GMC/AIP đối chiếu. Đây là phạm vi nghiên cứu provisional, không phải ranh giới vận hành pháp lý. Gói bàn giao MVP đã gồm data dictionary, lineage, lệnh tái lập, checksum và giới hạn sử dụng; còn kiểm tra cuối với file aircraft bên ngoài project.

Project Amelia42-Mini được giữ nguyên, kế hoạch khảo sát Mỹ tạm hoãn theo yêu cầu Human. Quy tắc timestamp, Type và sampling của Amelia không áp dụng cho project Nội Bài.

[Kế hoạch](../plan/P-001_NOIBAI_TAXIWAY_GRAPH.md) · [Technical Design](../architecture/README.md) · [Tiến độ](../progress/PROJECT_STATUS.md).
