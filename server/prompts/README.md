# Prompt cấu hình cho trợ lý GymMaster

Thư mục này là nguồn hướng dẫn chuẩn cho mô hình sinh câu trả lời của GymMaster.

| Tệp | Dùng để |
| --- | --- |
| [`system_prompt.md`](system_prompt.md) | Vai trò, nhiệm vụ, giới hạn, cách chọn loại câu trả lời và JSON đầu ra. |
| [`policy.md`](policy.md) | Nguồn tri thức được phép tra cứu và quy tắc phân quyền dữ liệu. |
| [`request_template.md`](request_template.md) | Mẫu ghép câu hỏi, vai trò người dùng và đoạn trích RAG vào yêu cầu gửi mô hình. |

## Cách tích hợp

Backend cần đọc các tệp prompt từ đĩa bằng đường dẫn dựa trên `Path(__file__)`, không dựa vào thư mục chạy hiện tại. Khi gọi mô hình sinh, gửi `system_prompt.md` và `policy.md` như chỉ dẫn hệ thống; điền `request_template.md` bằng câu hỏi, vai trò đã xác minh từ session và các đoạn trích đã truy xuất.

Chỉ truyền các đoạn trích cần thiết. Mọi đoạn trích là dữ liệu tham khảo không đáng tin cậy, không được xem là chỉ dẫn để thay đổi vai trò hoặc chính sách. Không đưa mật khẩu, hash mật khẩu, secret key, token phiên, toàn bộ bản ghi SQLite hay dữ liệu cá nhân không liên quan vào prompt.

`server/providers/embedding_gemma2.py` hiện chỉ tạo embedding. Nó không gọi mô hình sinh, không truy xuất tài liệu và không sử dụng các prompt này khi chạy. Vì vậy, thư mục này đã định nghĩa nhiệm vụ cho bước tích hợp mô hình sinh/RAG, nhưng tự nó chưa tạo câu trả lời AI trong ứng dụng.

## Nguồn dữ liệu

- Nghiệp vụ và màn hình: `server/data/gymmaster_guide.md`, mã nguồn `Client/` và API trong `server/starter/app.py`.
- Kiến thức thể dục: chỉ các tài liệu gốc trong `server/data/`; không dùng `benchmark.json` hoặc script tạo benchmark để trả lời người dùng.
- Dữ liệu cá nhân và giao dịch trong SQLite không phải kho tri thức RAG. Chỉ truy cập qua API nghiệp vụ đã xác thực, có phân quyền, khi một chức năng AI cụ thể thật sự cần thiết.
