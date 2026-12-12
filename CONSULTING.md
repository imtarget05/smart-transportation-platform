# Consulting — Smart Transportation Platform

## AS-IS (hiện trạng)
Quy trình vận hành nhà xe hiện đại phần lớn thủ công: đặt vé qua điện thoại/direct, giữ ghế theo sổ tay, quản lý chuyến trên giấy, báo cáo doanh thu hằng ngày tổng hợp chậm. Không có hệ thống trung tâm chống đặt trùng ghế, không có dashboard tỷ lệ lấp đầy real-time, không có audit trail khi hủy/chuyển đổi chuyến. Rủi ro: quá bán ghế (overbooking), sai sót nhập liệu, khó truy xuất doanh thu theo chuyến.

## TO-BE (mục tiêu)
Hệ thống đặt vé 집중 trung tâm: đặt vé, giữ ghế có khóa đồng thời (anti double-booking), quản lý chuyến (hủy, hoàn tiền mô phỏng), dashboard KPI (tỷ lệ lấp đầy, doanhuruh), backend có load test/caching/transaction. Cloud: autoscaling, monitoring, cost analysis. Consulting: AS-IS → TO-BE phân tích rã ràng.

## Gap analysis
| Khoảng cách | AS-IS | TO-BE |
|---|---|---|
| Chống đặt trùng ghế | Thủ công, dễ lỗi | Khóa hàng + chỉ số duy nhất partial (DB) |
| Quản lý chuyến/hủy | Sổ tay | API transactional + audit |
| Dashboard KPI | Tổng hợp hằng ngày | Real-time từ DB |
| Triển khai cloud | Chưa có | Terraform + Container Apps +監控 |
| Bảo mật | Chưa xác thực | OIDC/JWT RBAC (customer/admin) |

## Risk assessment
- Rủi ro đặt trùng ghế khi nhiều khách đồng thời: giảm bằng DB row lock + partial unique index (đã kiểm thử 12-way concurrent → 1 winner).
- Rủi ro mất dữ liệu khi DB sập: giảm bằng Alembic migration, backup/restore tham khảo, restart persistence đã kiểm thử.
- Rủi ro xác thực: token từ IDP bên ngoài, không lưu trong client lâu dài.

## ADR
Xem `ADR.md` (Azure + Cloudflare target; Container Apps Consumption; Cloudflare Tunnel; Key Vault qua Managed Identity).

## TCO (tham khảo)
Xem `COST_ANALYSIS.md`. LAB gần chi phí 0 (Docker Compose trên workstation). Azure trial: Container Apps + PostgreSQL Managed khoảng $70–140/tháng.
