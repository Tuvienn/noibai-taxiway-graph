# VVNB Feature Engineering V1

- Bảng chính: 5 phút; độ nhạy: 1 phút.
- Map matching chính: 50 m; jump chính: 30 m/s.
- Feature tốc độ nguồn chỉ là tham khảo vì tỷ lệ thiếu rất cao.
- Tốc độ suy ra chỉ tính trên cùng segment, gap <=60 giây và transition hợp lệ.
- Chưa tạo nhãn ùn tắc, chưa nội suy và chưa huấn luyện mô hình.

## Kết quả

{
  "table_rows": {
    "5": 47760,
    "1": 91466
  },
  "table_records": {
    "5": 2041238,
    "1": 2041238
  },
  "derived_meta": {
    "trajectory_rows": 2716618,
    "derived_valid_by_bin_minutes": {
      "5": 1965478,
      "1": 1965478
    }
  }
}
