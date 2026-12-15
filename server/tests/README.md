# Hướng dẫn kiểm thử

## Yêu cầu

- Python 3.10 trở lên.
- Từ thư mục gốc dự án, tạo môi trường và cài thư viện:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r server\requirements.txt
```

## Chạy toàn bộ kiểm thử API

```powershell
python -m unittest discover -s server\tests -t server -p "test_*.py" -v
```

Các test API dùng SQLite tạm riêng, tạo mới trước mỗi test; dữ liệu ứng dụng trong `server/gymmaster.sqlite3` không bị thay đổi.

## Chạy một nhóm test

Từ thư mục gốc, chuyển vào `server`, sau đó chạy lệnh tương ứng:

```powershell
Set-Location server
..\.venv\Scripts\python.exe -m unittest tests.test_access -v
..\.venv\Scripts\python.exe -m unittest tests.test_cards_bookings -v
..\.venv\Scripts\python.exe -m unittest tests.test_members_packages_exercises -v
..\.venv\Scripts\python.exe -m unittest tests.test_payments_feedback -v
..\.venv\Scripts\python.exe -m unittest tests.test_assistant -v
..\.venv\Scripts\python.exe -m unittest tests.test_assistant_benchmark -v
..\.venv\Scripts\python.exe -m unittest tests.test_system -v
```

## Chạy test case trong CSV

Các dòng trong `TestCase_SmartGym_AI.csv` được ánh xạ bởi `test_documented_cases.py`.

```powershell
python -m tests.run_test_cases
```

Chạy một nhóm use case, ví dụ UC01:

```powershell
python -m tests.run_test_cases --uc UC01
```

Kết quả được ghi vào `server/tests/results/TestCase_SmartGym_AI_results.csv`.

## Thêm test

- Thêm test theo nhóm vào file `test_*.py`, kế thừa `GymMasterTestCase` trong `tests.support`.
- Dùng `self.client` để gọi API và `self.login(email)` để đăng nhập.
- Kiểm tra status HTTP, nội dung phản hồi và quyền truy cập.
- Với test case tài liệu, thêm dòng CSV theo đúng mã UC; `case_support.py` ánh xạ các dòng có thể tự động hóa.
- Bao phủ luồng thành công và các trường hợp sai quyền, dữ liệu không hợp lệ hoặc xung đột.
