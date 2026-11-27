# Hướng dẫn chức năng GymMaster

Tài liệu này mô tả giao diện và quy trình đã có trong ứng dụng, dùng làm căn cứ cho trợ lý điều hướng. Tên route trong ngoặc là ID view dùng bởi `Client/app.js`.

## Màn hình dùng chung

- **Tổng quan** (`home`): hội viên xem thẻ của mình; nhân viên và quản lý xem số liệu vận hành, thẻ sắp hết hạn và lịch hôm nay.
- **Gói tập** (`packages`): xem gói và đăng ký/gia hạn; nhân viên hoặc quản lý quản lý danh sách gói.
- **Bài tập** (`exercises`): xem nhóm cơ, hướng dẫn và video YouTube; nhân viên hoặc quản lý có thể quản lý bài tập.
- **Huấn luyện viên** (`trainers`): xem chuyên môn, lịch, thông tin liên hệ; quản lý được thêm, sửa, xóa.
- **Tài khoản** (`profile`): cập nhật thông tin cá nhân và đổi mật khẩu.

## Hội viên

- **Thẻ & thanh toán** (`cards`): xem thẻ, hạn sử dụng, lịch sử giao dịch và in hóa đơn đã thanh toán. Có thể gia hạn thẻ còn hiển thị trong danh sách.
- **Lịch tập** (`bookings`): đặt lịch mới, xem trạng thái và hủy lịch đang chờ xác nhận.
- **Phản hồi của tôi** (`feedback`): gửi góp ý hoặc báo cáo và xem phản hồi của nhân viên.
- Hội viên chỉ xem dữ liệu tài khoản của chính mình theo API đã xác thực.

## Nhân viên

- **Hội viên** (`members`): tra cứu và cập nhật hội viên.
- **Thẻ tập** (`cards`): tạo, gia hạn, khóa/mở khóa và quản lý thẻ.
- **Thanh toán** (`payments`): ghi nhận giao dịch, xác nhận tiền mặt đang chờ và xem/in hóa đơn.
- **Lịch tập** (`bookings`): xem lịch, xác nhận lịch chờ, đánh dấu hoàn thành hoặc xóa lịch.
- **Phản hồi** (`feedback`): trả lời góp ý và cập nhật trạng thái xử lý.
- **Thống kê** (`reports`): xem tổng hợp doanh thu và tình trạng thẻ.
- **Kế hoạch tập** (`workouts`): tạo và xem kế hoạch tập.

## Quản lý

Quản lý có các màn hình nghiệp vụ của nhân viên và thêm **Nhân sự** (`staff`) để thêm, sửa, vô hiệu hóa/kích hoạt và xóa tài khoản nhân viên.

## Giới hạn cần nói rõ

- Thanh toán QR, thẻ và ví điện tử chỉ mô phỏng cục bộ; ứng dụng không kết nối ngân hàng. Tiền mặt cần nhân viên xác nhận.
- Trợ lý chỉ hướng dẫn hoặc điều hướng. Nó không thực hiện thay đổi dữ liệu, đặt lịch hay thanh toán.
- Trạng thái thẻ, lịch đặt, giá hiện tại và thông tin cá nhân là dữ liệu runtime; tài liệu tĩnh này không xác nhận các giá trị đó. Hướng người dùng đến màn hình tương ứng để xem.
- Thẻ bị khóa có thể hạn chế quyền truy cập hội viên. Hãy khuyên liên hệ nhân viên nếu không truy cập được.
