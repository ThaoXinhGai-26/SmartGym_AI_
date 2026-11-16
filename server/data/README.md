# Định dạng dữ liệu

Benchmark nằm trong [`benchmark.json`](benchmark.json). Mỗi phần tử có `id`, `split` (`dev` hoặc `test`), `domain`, `role`, `question`, `expected` và `evidence`.

## Quy mô

- Nghiệp vụ Gym: mỗi vai trò (`member`, `staff`, `manager`) có 20 câu dev có căn cứ, 2 câu dev thiếu căn cứ, 5 câu test có căn cứ và 2 câu test thiếu căn cứ.
- Câu hỏi kiến thức từ tài liệu: 70 câu dev có căn cứ, 50 câu dev thiếu căn cứ, 20 câu test có căn cứ và 10 câu test thiếu căn cứ. Các câu này có `role: "any"`; số lượng là tổng cho nhóm tài liệu.

`expected.answerable` cho biết câu hỏi có thể trả lời từ căn cứ được cung cấp hay không. `expected.route` là màn hình đích cho câu hỏi điều hướng Gym; câu hỏi tài liệu không có route. Câu có căn cứ trỏ đến tệp và số trang PDF (đếm từ 1) trong `evidence`; câu thiếu căn cứ có `evidence: []` và yêu cầu Bot không suy đoán.

## Nguồn

- Nghiệp vụ Gym: các màn hình và luồng trong `Client/app.js` và `server/starter/app.py`.
- Sức khỏe và hoạt động thể lực: [`byt-103-cam-nang-huong-dan-hoat-dong-nang-cao-suc-khoe_161020268.pdf`](byt-103-cam-nang-huong-dan-hoat-dong-nang-cao-suc-khoe_161020268.pdf).
- Giáo dục thể chất, Thể hình, cầu lông và phòng tránh chấn thương: [`ky-yeu-hoi-thao_4-2026final.pdf`](ky-yeu-hoi-thao_4-2026final.pdf).

Các câu trả lời về sức khỏe là tóm tắt nội dung tài liệu, không thay thế tư vấn y tế cá nhân.

## Tạo lại benchmark

Từ thư mục gốc dự án, chạy:

```powershell
python server\data\build_benchmark.py
```

Script dùng thư viện chuẩn Python và kiểm tra số lượng, ID cùng trạng thái dẫn chứng trước khi ghi `benchmark.json`.
