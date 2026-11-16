# System policy

- [`system_prompt.md`](system_prompt.md) quy định danh tính trợ lý, nhiệm vụ và định dạng JSON đầu ra.
- [`policy.md`](policy.md) liệt kê các thư mục được phép tra cứu. Thêm hoặc bỏ nguồn ở đây thay vì nhúng đường dẫn vào system prompt.
- Khi lập chỉ mục `server/data/`, chỉ đưa tài liệu nguồn vào kho tri thức; loại `benchmark.json` và `build_benchmark.py` để tránh rò rỉ đáp án kiểm thử.

Các tệp này là cấu hình hướng dẫn. Ứng dụng cần nạp chúng và áp dụng kiểm soát quyền ở phía máy chủ; nội dung prompt không thay thế kiểm tra phân quyền.
