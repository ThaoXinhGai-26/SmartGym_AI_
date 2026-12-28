# GymMaster

Ứng dụng quản lý phòng gym chạy trên máy local. Giao diện được phục vụ cùng REST API Python; dữ liệu lưu trong SQLite tại `server/gymmaster.sqlite3`.

## Chạy ứng dụng trên Windows

1. Cài Python 3.10 trở lên và bảo đảm lệnh `py` hoặc `python` có trong PATH.
2. Chạy `run.bat` trong thư mục `GymMaster_App`.
3. Mở `http://127.0.0.1:5000` trong trình duyệt. Giữ cửa sổ terminal đang chạy để ứng dụng hoạt động.

Lần đầu chạy, script tạo môi trường `.venv`, cài các phụ thuộc trong `server/requirements.txt` và khởi tạo dữ liệu mẫu. Các lần sau có thể chạy lại `run.bat`; dữ liệu hiện có không bị ghi đè.
Phiên đăng nhập được giữ ổn định qua các lần khởi động lại ứng dụng; sau lần cập nhật này, bạn cần đăng nhập lại một lần.

## Tài khoản mẫu

Mật khẩu của các tài khoản demo là `123456`.

| Vai trò | Email |
| --- | --- |
| Hội viên | `nguoitap@gym.vn` |
| Nhân viên | `nhanvien@gym.vn` |
| Quản lý | `quanly@gym.vn` |

Nhân viên mới được tạo với mật khẩu tạm `123456`; cần đăng nhập và đổi mật khẩu.

## Cấu trúc

- `Client/`: giao diện HTML/CSS/JavaScript.
- `server/starter/app.py`: Flask REST API và phục vụ giao diện.
- `server/starter/results/`: kết quả chạy kiểm thử.
- `server/database/`: kết nối SQLite, tạo/cập nhật schema, dữ liệu mẫu và secret key; xem `server/database/README.md`.
- `server/providers/`: provider embedding local EmbeddingGemma 2.
- `server/assistant/`: truy xuất tài liệu, lập chỉ mục và provider sinh câu trả lời local Qwen.
- `server/prompts/`: vai trò, chính sách và mẫu ngữ cảnh cho trợ lý AI.
- `server/tests/`: kiểm thử API được chia theo nhóm chức năng.
- `server/requirements.txt`: phụ thuộc Python.

API nằm dưới `/api`; ví dụ `GET /api/packages`, `POST /api/login`, `GET /api/cards`. Các API yêu cầu đăng nhập kiểm tra vai trò ở phía máy chủ.

## Chạy kiểm thử

Các kiểm thử chạy trên SQLite tạm riêng, không ghi đè cơ sở dữ liệu ứng dụng trong `server/gymmaster.sqlite3`.

### Chuẩn bị môi trường test

Chạy lần đầu bằng `run.bat` để tạo `.venv` và cài đầy đủ thư viện. Sau đó từ thư mục gốc dự án, dùng:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r server\requirements.txt
python -m unittest discover -s server\tests -t server -p "test_*.py" -v
```

Hoặc chạy từng chức năng bằng tên file test:

| Chức năng | Lệnh |
| --- | --- |
| Truy cập, đăng nhập, dashboard | `..\.venv\Scripts\python.exe -m unittest tests.test_access -v` |
| Trợ lý AI, embedding | `..\.venv\Scripts\python.exe -m unittest tests.test_assistant -v` |
| Benchmark và luồng chatbot RAG | `..\.venv\Scripts\python.exe -m unittest tests.test_assistant_benchmark -v` |
| Thẻ hội viên và lịch đặt tập | `..\.venv\Scripts\python.exe -m unittest tests.test_cards_bookings -v` |
| Hội viên, gói tập và bài tập | `..\.venv\Scripts\python.exe -m unittest tests.test_members_packages_exercises -v` |
| Thanh toán và phản hồi | `..\.venv\Scripts\python.exe -m unittest tests.test_payments_feedback -v` |
| Khởi tạo và khóa bí mật hệ thống | `..\.venv\Scripts\python.exe -m unittest tests.test_system -v` |

Các lệnh trên chạy sau khi mở thư mục `server`:

```powershell
Set-Location server
```

Chạy một lớp test cụ thể từ thư mục `server`:

```powershell
..\.venv\Scripts\python.exe -m unittest tests.test_access.AccessAndDashboardApiTests -v
..\.venv\Scripts\python.exe -m unittest tests.test_cards_bookings.CardsAndBookingsApiTests -v
..\.venv\Scripts\python.exe -m unittest tests.test_assistant.AssistantApiTests -v
..\.venv\Scripts\python.exe -m unittest tests.test_assistant_benchmark.AssistantBenchmarkChatTests -v
```

Chạy một test case duy nhất từ thư mục `server`:

```powershell
..\.venv\Scripts\python.exe -m unittest tests.test_access.AccessAndDashboardApiTests.test_seeded_account_can_login_and_read_packages -v
..\.venv\Scripts\python.exe -m unittest tests.test_assistant.AssistantApiTests.test_manager_can_check_embedding_model -v
..\.venv\Scripts\python.exe -m unittest tests.test_cards_bookings.CardsAndBookingsApiTests.test_locked_card_is_deleted_after_seven_days -v
..\.venv\Scripts\python.exe -m unittest tests.test_members_packages_exercises.MembersPackagesAndExercisesApiTests.test_staff_can_add_youtube_video_to_exercise -v
..\.venv\Scripts\python.exe -m unittest tests.test_payments_feedback.PaymentsAndFeedbackApiTests.test_member_checkout_is_persisted_and_only_visible_to_owner -v
```

### Kiểm thử cục bộ end-to-end

1. Chạy ứng dụng:

```powershell
.\run.bat
```

2. Mở `http://127.0.0.1:5000` và đăng nhập bằng tài khoản mẫu:
   - Hội viên: `nguoitap@gym.vn` / `123456`
   - Nhân viên: `nhanvien@gym.vn` / `123456`
   - Quản lý: `quanly@gym.vn` / `123456`

3. Kiểm tra nhanh API bằng PowerShell trong khi ứng dụng đang chạy:

```powershell
Invoke-RestMethod -Method Get -Uri http://127.0.0.1:5000/api/packages
```

Kết quả mong đợi là danh sách gói tập ở dạng JSON. Đăng nhập để kiểm tra API cần quyền:

```powershell
$session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
$body = '{"email":"quanly@gym.vn","password":"123456"}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/api/login -WebSession $session -ContentType "application/json" -Body $body
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/api/assistant/model-check -WebSession $session
```
## EmbeddingGemma 2 local

Provider trong `server/providers/` nạp mô hình Sentence Transformers từ `D:\Models\embeddinggemma-2` theo mặc định và không tải mô hình từ Internet. Có thể đặt đường dẫn khác bằng biến môi trường `GYMMASTER_EMBEDDING_MODEL_PATH`. Mặc định chạy trên CPU; có thể đặt `GYMMASTER_EMBEDDING_DEVICE=cuda` nếu môi trường PyTorch có GPU CUDA. Encoder hình ảnh và âm thanh được tắt vì ứng dụng chỉ tạo embedding văn bản.

Sau khi đăng nhập bằng tài khoản quản lý, kiểm tra mô hình bằng:

```powershell
$session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/api/login -WebSession $session -ContentType 'application/json' -Body '{"email":"quanly@gym.vn","password":"123456"}' | Out-Null
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/api/assistant/model-check -WebSession $session
```

Người dùng đã đăng nhập có thể tạo embedding qua `POST /api/assistant/embeddings` với JSON `{"text":"Tôi muốn xem lịch tập","mode":"query"}`. Dùng `mode: "document"` và `title` tùy chọn để nhúng tài liệu. API trả về vector 768 chiều.

Mô hình embedding chỉ biến văn bản thành vector; riêng nó không tự sinh câu trả lời. API tạo embedding vẫn có thể dùng độc lập cho tác vụ truy xuất khác. Luồng chatbot RAG local được mô tả bên dưới.

## Trợ lý AI local (RAG)

Trợ lý dùng EmbeddingGemma 2 để tìm đoạn tài liệu liên quan và Qwen2.5-1.5B-Instruct để tạo câu trả lời. Model Qwen mặc định được đọc từ `D:\Models\Qwen2.5-1.5B-Instruct`; có thể đổi bằng `GYMMASTER_CHAT_MODEL_PATH`. Biến `GYMMASTER_CHAT_DEVICE` nhận `auto`, `cpu`, `cuda` hoặc thiết bị PyTorch tương ứng; mặc định tự chọn GPU CUDA nếu có, nếu không thì chạy CPU.

Sau khi cài phụ thuộc bằng `run.bat`, lập chỉ mục tài liệu một lần (và chạy lại khi thay đổi tài liệu):

```powershell
Push-Location server
..\.venv\Scripts\python.exe -m assistant.build_index
Pop-Location
```

Lệnh trên chỉ nhúng `server/data/gymmaster_guide.md` và PDF nguồn; không đưa benchmark vào kho tri thức. Chỉ mục lưu cục bộ ở `server/assistant/assistant_index.sqlite3` và được bỏ qua bởi Git. Đăng nhập rồi mở nút **Hỏi AI** ở góc dưới giao diện. Các yêu cầu điều hướng phổ biến trong GymMaster được trả lời nhanh; câu hỏi kiến thức cần index và gọi Qwen. API chat chỉ cho tài khoản đã đăng nhập; route trả về được kiểm tra theo vai trò ở server. Qwen được nạp trễ khi có yêu cầu đầu tiên và chạy chậm hơn trên CPU.

## Video bài tập

Nhân viên hoặc quản lý có thể mở mục **Bài tập**, chọn **Sửa** (hoặc thêm bài tập) và nhập liên kết YouTube. Video sẽ được nhúng trực tiếp trên thẻ bài tập; liên kết `youtube.com/watch`, `youtu.be`, `youtube.com/shorts` và `youtube.com/embed` được hỗ trợ. Các bài tập hiện có chưa có liên kết nên sẽ hiện thông báo cho đến khi được cập nhật. Dữ liệu video được lưu trong SQLite và được bổ sung tự động khi ứng dụng khởi động, không làm mất dữ liệu hiện có. Nếu ứng dụng đang chạy khi cập nhật mã, hãy đóng ứng dụng và chạy lại `run.bat` để máy chủ nạp API và cấu trúc dữ liệu mới.

## Phản hồi hội viên

Nhân viên có thể chọn **Phản hồi & xử lý** để gửi lời cảm ơn và xác nhận khắc phục (nội dung mặc định có thể chỉnh sửa). Hội viên xem câu trả lời trong mục **Phản hồi của tôi**.

## Khóa thẻ

Nhân viên hoặc quản lý chọn lý do trước khi khóa thẻ. Hội viên bị khóa chỉ có thể xem lý do và đăng xuất; nếu không được mở khóa, thẻ sẽ tự động bị xóa sau 7 ngày. Theo quan hệ dữ liệu hiện tại, các giao dịch gắn với thẻ cũng bị xóa cùng thẻ.
Khi tạo thẻ mới, hệ thống dùng lại mã số thẻ trống nhỏ nhất trước khi cấp mã mới.

## Phạm vi thanh toán

Thanh toán QR, thẻ, ví điện tử trên giao diện chỉ là mô phỏng để ghi nhận giao dịch cục bộ; không kết nối ngân hàng/cổng thanh toán và không thu thập thông tin thẻ thật. Thanh toán tiền mặt được ghi nhận ở trạng thái chờ nhân viên xác nhận.

## Dữ liệu

SQLite được tạo tự động ở `server/gymmaster.sqlite3`. Hãy sao lưu tệp này trước khi di chuyển hoặc thay đổi dữ liệu. Có thể đặt đường dẫn khác bằng biến môi trường `GYMMASTER_DB`.

## Chạy chương trình
thực hiện khởi chạy `run.bat`, khi đó môi trường ảo sẽ được thiết lập. Cổng API chạy chương trình là `http://127.0.0.1:5000`

Phat trien tren nhanh dev
