# VVNB Map Matching Pilot

- Trạng thái: **vvnb_pilot_completed**
- Ngưỡng chính: 50 m; độ nhạy: 25 m và 75 m.
- Mẫu trực quan: ba ngày cách nhau trong tháng 11/2026, hai aircraft có nhiều bản ghi nhất mỗi ngày.

## Kết quả toàn bộ file

{
  "records": 2716618,
  "matched_25m": 1822375,
  "matched_50m": 2041238,
  "matched_75m": 2195063,
  "unmatched_25m": 894243,
  "unmatched_50m": 675380,
  "unmatched_75m": 521555
}

## Quy ước unmatched theo segment

- Nếu có nearest segment trong 75 m nhưng không matched ở 50 m: unmatched_50m_within_75m.
- Nếu không có nearest segment trong 75 m: ngoài vùng hỗ trợ graph ở ngưỡng pilot.
- Đây là cờ chất lượng map matching, không phải nhãn ùn tắc hay lỗi khai thác.

## Giới hạn

- Mẫu trực quan phục vụ QC, không thay thế thống kê toàn bộ 30 ngày.
- OSM geometry chưa phải bản đồ khai thác chính thức.
- Các cặp geometry trùng vẫn giữ candidate flag theo chính sách QC.
