import json
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = DATA_DIR / "benchmark.json"

ROLES = ("member", "staff", "manager")
GUIDE = "byt-103-cam-nang-huong-dan-hoat-dong-nang-cao-suc-khoe_161020268.pdf"
PROCEEDINGS = "ky-yeu-hoi-thao_4-2026final.pdf"


def entry(
    item_id,
    split,
    domain,
    role,
    question,
    answerable,
    answer,
    evidence=(),
    route=None,
    response_type=None,
):
    return {
        "id": item_id,
        "split": split,
        "domain": domain,
        "role": role,
        "question": question,
        "expected": {
            "answerable": answerable,
            "answer": answer,
            "route": route,
            "type": response_type or (
                "navigate" if route else "answer" if answerable else "abstain"
            ),
        },
        "evidence": list(evidence),
    }


def gym_items():
    sections = {
        "packages": "navItems/packagesView",
        "cards": "navItems/cardsView",
        "bookings": "navItems/bookingsView/bookingForm",
        "trainers": "navItems/trainersView",
        "feedback": "navItems/feedbackView",
        "exercises": "navItems/exercisesView",
        "profile": "navItems/profileView",
        "home": "navItems/render",
        "members": "navItems/membersView",
        "payments": "navItems/paymentsView",
        "workouts": "navItems/workoutView",
        "reports": "navItems/reportsView",
        "staff": "navItems/staffView",
    }
    data = {
        "member": [
            ("Tôi xem các gói tập ở đâu?", "Mở mục Gói tập để xem các gói.", "packages"),
            ("Muốn biết giá và thời hạn của từng gói thì vào đâu?", "Mở mục Gói tập; mỗi gói hiển thị giá và thời hạn.", "packages"),
            ("Tôi muốn đăng ký hoặc gia hạn gói tập.", "Vào Gói tập và chọn đăng ký hoặc gia hạn.", "packages"),
            ("Kiểm tra thẻ tập đang dùng ở chỗ nào?", "Mở Thẻ & thanh toán để xem thẻ của bạn.", "cards"),
            ("Tôi xem ngày hết hạn thẻ ở đâu?", "Ngày hết hạn được hiển thị trong mục Thẻ & thanh toán.", "cards"),
            ("Tôi muốn xem lịch sử thanh toán và hóa đơn.", "Mở Thẻ & thanh toán để xem lịch sử thanh toán và hóa đơn.", "cards"),
            ("Cho tôi xem những buổi tập đã đặt.", "Mở mục Lịch tập để xem các lịch của bạn.", "bookings"),
            ("Tôi muốn tạo một lịch tập mới.", "Vào Lịch tập rồi chọn Đặt lịch mới.", "bookings"),
            ("Tôi tìm huấn luyện viên và lịch làm việc của họ ở đâu?", "Mở mục Huấn luyện viên để xem thông tin và lịch của HLV.", "trainers"),
            ("Tôi muốn hủy lịch đang chờ xác nhận.", "Vào Lịch tập và chọn Hủy ở lịch đang chờ xác nhận.", "bookings"),
            ("Gửi góp ý hoặc báo thiết bị hỏng ở đâu?", "Mở Phản hồi rồi chọn Tạo phản hồi.", "feedback"),
            ("Xem câu trả lời cho phản hồi của tôi ở đâu?", "Mở mục Phản hồi để xem trạng thái và nội dung trả lời.", "feedback"),
            ("Có danh sách bài tập trong ứng dụng không?", "Có. Mở mục Bài tập để xem danh sách bài tập.", "exercises"),
            ("Tôi muốn xem video hướng dẫn bài tập.", "Vào Bài tập; video hiện trên thẻ nếu đã được cập nhật.", "exercises"),
            ("Tôi sửa thông tin cá nhân ở đâu?", "Mở Tài khoản để cập nhật thông tin cá nhân.", "profile"),
            ("Đổi mật khẩu tài khoản bằng cách nào?", "Mở Tài khoản rồi chọn Đổi mật khẩu.", "profile"),
            ("Thẻ bị khóa thì xem lý do ở đâu?", "Mở trang Tổng quan để xem thông báo khóa thẻ và lý do.", "home"),
            ("Điều kiện nào để đặt lịch tập được?", "Hệ thống yêu cầu có thẻ chưa hết hạn và không bị khóa; mở Lịch tập để đặt.", "bookings"),
            ("Khi tạo lịch tôi chọn ngày, giờ và HLV ở đâu?", "Mở Lịch tập, chọn Đặt lịch mới rồi điền ngày, khung giờ và HLV.", "bookings"),
            ("Tôi muốn xem mô tả và ưu đãi của gói tập.", "Mở Gói tập để xem mô tả và tiện ích từng gói.", "packages"),
        ],
        "staff": [
            ("Tìm danh sách hội viên ở đâu?", "Mở mục Hội viên; có thể tìm theo tên, email hoặc số điện thoại.", "members"),
            ("Tôi cần tạo hồ sơ hội viên mới.", "Vào Hội viên và chọn Thêm hội viên.", "members"),
            ("Sửa thông tin của một hội viên ở đâu?", "Mở Hội viên rồi chọn Sửa tại hồ sơ cần cập nhật.", "members"),
            ("Tạo thẻ tập mới cho khách ở đâu?", "Mở Thẻ tập và chọn Tạo thẻ tập.", "cards"),
            ("Gia hạn thẻ cho hội viên bằng cách nào?", "Mở Thẻ tập và chọn Gia hạn ở thẻ tương ứng.", "cards"),
            ("Khóa thẻ hội viên ở đâu?", "Mở Thẻ tập và chọn Khóa; hệ thống yêu cầu chọn lý do.", "cards"),
            ("Tôi cần mở khóa thẻ đã khóa.", "Vào Thẻ tập và chọn Mở khóa ở thẻ đó.", "cards"),
            ("In hóa đơn thanh toán ở đâu?", "Mở Thanh toán và hóa đơn rồi chọn Hóa đơn tại giao dịch.", "payments"),
            ("Thanh toán tiền mặt đang chờ thì xác nhận ở đâu?", "Mở Thanh toán và hóa đơn rồi chọn Xác nhận thu tại giao dịch đang chờ.", "payments"),
            ("Tôi muốn xem lịch sử giao dịch.", "Mở mục Thanh toán để xem các giao dịch.", "payments"),
            ("Xem toàn bộ lịch tập của hội viên ở đâu?", "Mở mục Lịch tập để xem và quản lý lịch.", "bookings"),
            ("Đặt lịch tập giúp một hội viên bằng cách nào?", "Vào Lịch tập, chọn Thêm lịch tập rồi chọn hội viên, HLV, ngày và giờ.", "bookings"),
            ("Xác nhận lịch đang chờ của hội viên ở đâu?", "Mở Lịch tập và chọn Xác nhận tại lịch đang chờ.", "bookings"),
            ("Đánh dấu buổi tập đã hoàn thành ở đâu?", "Trong Lịch tập, chọn Hoàn thành ở lịch đã xác nhận.", "bookings"),
            ("Tra cứu chuyên môn và lịch của HLV ở đâu?", "Mở mục Huấn luyện viên để xem thông tin HLV.", "trainers"),
            ("Xem các phản hồi chưa xử lý ở đâu?", "Mở mục Phản hồi để xem trạng thái các báo cáo.", "feedback"),
            ("Gửi câu trả lời cho phản hồi của hội viên bằng cách nào?", "Trong Phản hồi, chọn Phản hồi & xử lý tại báo cáo tương ứng.", "feedback"),
            ("Tôi cần sửa thông tin gói tập.", "Mở Gói tập để quản lý và sửa gói.", "packages"),
            ("Thêm hoặc sửa bài tập ở đâu?", "Mở mục Bài tập rồi chọn thêm hoặc sửa bài tập.", "exercises"),
            ("Tạo kế hoạch tập ở đâu?", "Mở Kế hoạch tập rồi chọn Tạo kế hoạch.", "workouts"),
        ],
        "manager": [
            ("Mở trang quản lý nhân sự ở đâu?", "Chọn mục Nhân sự để quản lý tài khoản nhân viên.", "staff"),
            ("Tạo tài khoản nhân viên hoặc quản lý mới thế nào?", "Vào Nhân sự rồi chọn Thêm nhân viên.", "staff"),
            ("Tôi đổi vai trò của một nhân sự ở đâu?", "Mở Nhân sự, chọn Sửa hồ sơ và cập nhật vai trò.", "staff"),
            ("Vô hiệu hóa tài khoản nhân viên bằng cách nào?", "Vào Nhân sự và chọn Vô hiệu hóa tại tài khoản đó.", "staff"),
            ("Kích hoạt lại tài khoản nhân sự ở đâu?", "Mở Nhân sự và chọn Kích hoạt tại tài khoản bị khóa.", "staff"),
            ("Tôi muốn xem danh sách hội viên.", "Mở mục Hội viên để tra cứu và quản lý hồ sơ.", "members"),
            ("Quản lý các gói tập ở đâu?", "Mở Gói tập để thêm, sửa hoặc xóa gói.", "packages"),
            ("Tạo thẻ cho hội viên ở đâu?", "Mở Thẻ tập rồi chọn Tạo thẻ tập.", "cards"),
            ("Khóa thẻ và ghi lý do ở đâu?", "Vào Thẻ tập, chọn Khóa và chọn lý do khóa.", "cards"),
            ("Kiểm tra giao dịch và hóa đơn ở đâu?", "Mở Thanh toán để quản lý giao dịch và hóa đơn.", "payments"),
            ("Xác nhận khoản thu đang chờ thế nào?", "Mở Thanh toán và hóa đơn rồi chọn Xác nhận thu.", "payments"),
            ("Quản lý lịch tập của hội viên ở đâu?", "Mở Lịch tập để xem và cập nhật lịch.", "bookings"),
            ("Tạo lịch tập cho một hội viên bằng cách nào?", "Vào Lịch tập, chọn Thêm lịch tập rồi nhập hội viên, HLV, ngày và giờ.", "bookings"),
            ("Quản lý hồ sơ và lịch HLV ở đâu?", "Mở Huấn luyện viên để thêm, sửa hoặc quản lý HLV.", "trainers"),
            ("Tôi muốn thêm huấn luyện viên mới.", "Vào Huấn luyện viên rồi chọn Thêm HLV.", "trainers"),
            ("Xử lý phản hồi của hội viên ở đâu?", "Mở Phản hồi rồi chọn Phản hồi & xử lý.", "feedback"),
            ("Xem doanh thu và tình trạng thẻ ở đâu?", "Mở Báo cáo thống kê để xem doanh thu và tình trạng thẻ.", "reports"),
            ("Tạo hoặc chỉnh sửa bài tập ở đâu?", "Mở Bài tập để quản lý nội dung bài tập.", "exercises"),
            ("Tạo kế hoạch tập mới bằng cách nào?", "Mở Kế hoạch tập và chọn Tạo kế hoạch.", "workouts"),
            ("Xem chỉ số tổng quan của phòng tập ở đâu?", "Mở Tổng quan để xem các chỉ số và lịch tập hôm nay.", "home"),
        ],
    }

    items = []
    for role, questions in data.items():
        if len(questions) != 20:
            raise ValueError(f"{role} needs exactly 20 dev questions")
        for index, (question, answer, route) in enumerate(questions, 1):
            evidence = [{"source": "Client/app.js", "section": sections[route]}]
            if role == "member" and index == 18:
                evidence.append({"source": "server/starter/app.py", "section": "create_booking"})
            items.append(
                entry(
                    f"gym-{role}-dev-{index:02}",
                    "dev",
                    "gym",
                    role,
                    question,
                    True,
                    answer,
                    evidence,
                    route,
                )
            )

    unsupported = {
        "member": [
            "Tôi có thể đặt lịch xông hơi hoặc massage từ ứng dụng không?",
            "Ứng dụng tự động hoàn tiền vào tài khoản ngân hàng của tôi được không?",
        ],
        "staff": [
            "Hệ thống có nhận diện khuôn mặt để tự động cho hội viên vào cửa không?",
            "Có thể tự động gửi tin nhắn SMS nhắc lịch cho từng hội viên không?",
        ],
        "manager": [
            "Báo cáo có dự báo doanh thu bằng AI cho quý tới không?",
            "Ứng dụng có đồng bộ dữ liệu hội viên với một phần mềm kế toán bên ngoài không?",
        ],
    }
    for role, questions in unsupported.items():
        for index, question in enumerate(questions, 1):
            items.append(
                entry(
                    f"gym-{role}-dev-no-evidence-{index:02}",
                    "dev",
                    "gym",
                    role,
                    question,
                    False,
                    "Tính năng này chưa có căn cứ trong thông tin GymMaster hiện có.",
                )
            )

    test_questions = {
        "member": [
            ("Tôi muốn xem phản hồi phòng tập đã gửi.", "Mở mục Phản hồi để xem trạng thái và câu trả lời.", "feedback"),
            ("Đặt một buổi với huấn luyện viên ở đâu?", "Vào Lịch tập và chọn Đặt lịch mới.", "bookings"),
            ("Xem thời hạn thẻ và gói đang dùng thế nào?", "Mở Thẻ & thanh toán để xem thông tin thẻ.", "cards"),
            ("Tôi cần cập nhật số điện thoại tài khoản.", "Mở Tài khoản để sửa thông tin cá nhân.", "profile"),
            ("Tìm bài tập theo nhóm cơ ở đâu?", "Mở mục Bài tập để xem thư viện bài tập.", "exercises"),
            ("Tôi muốn đăng kí gói tập mới.", "Mở mục Gói tập và chọn Đăng ký / gia hạn.", "packages"),
            ("Có video hướng dẫn động tác trong ứng dụng không?", "Mở mục Bài tập để xem hướng dẫn và video hiện có.", "exercises"),
            ("Tôi chưa biết nên tập gì, bạn hỏi thêm để tư vấn được không?", "Bạn muốn tăng cơ, giảm mỡ hay cải thiện sức bền? Bạn mới bắt đầu tập hay đã tập một thời gian?", None, "clarify"),
        ],
        "staff": [
            ("Tôi cần tìm một hội viên theo số điện thoại.", "Mở Hội viên và dùng ô tìm theo tên, email hoặc số điện thoại.", "members"),
            ("Lịch đang chờ có thể được xác nhận ở đâu?", "Mở Lịch tập và chọn Xác nhận tại lịch đó.", "bookings"),
            ("Hội viên báo lỗi thiết bị, tôi phản hồi ở đâu?", "Mở Phản hồi rồi chọn Phản hồi & xử lý.", "feedback"),
            ("Tôi muốn xem doanh thu và thẻ còn hạn.", "Mở Báo cáo thống kê để xem các chỉ số.", "reports"),
            ("Ghi nhận khoản tiền mặt của hội viên ở đâu?", "Mở Thanh toán và hóa đơn để ghi nhận giao dịch.", "payments"),
            ("Hội viên muốn mua gói tập, tôi mở mục nào?", "Mở Gói tập để xem và quản lý các gói.", "packages"),
            ("Tôi cần tạo thẻ mới cho một hội viên.", "Mở Thẻ tập rồi chọn Tạo thẻ tập.", "cards"),
            ("Một lịch đang chờ xác nhận thì xử lý ở đâu?", "Mở Lịch tập và chọn Xác nhận tại lịch đang chờ.", "bookings"),
        ],
        "manager": [
            ("Tôi muốn xem doanh thu đã thanh toán theo tháng.", "Mở Báo cáo thống kê để xem doanh thu theo tháng.", "reports"),
            ("Sửa lịch làm việc của một HLV ở đâu?", "Mở Huấn luyện viên và chọn Sửa tại HLV đó.", "trainers"),
            ("Tôi cần thêm gói tập mới.", "Mở Gói tập rồi chọn Thêm gói tập.", "packages"),
            ("Xem hội viên và thẻ của họ ở đâu?", "Mở Hội viên để tra cứu hồ sơ và thẻ.", "members"),
            ("Sửa nội dung một kế hoạch tập ở đâu?", "Mở Kế hoạch tập để quản lý các kế hoạch.", "workouts"),
            ("Tôi muốn kiểm tra báo cáo doanh thu theo tháng.", "Mở Báo cáo thống kê để xem doanh thu theo tháng.", "reports"),
            ("Tạo tài khoản cho nhân viên mới ở đâu?", "Mở Nhân sự rồi chọn Thêm nhân viên.", "staff"),
            ("Tôi muốn xem gói tập và sửa giá.", "Mở Gói tập để quản lý và sửa thông tin gói.", "packages"),
        ],
    }
    for role, questions in test_questions.items():
        for index, question_record in enumerate(questions, 1):
            question, answer, route = question_record[:3]
            response_type = question_record[3] if len(question_record) > 3 else None
            items.append(
                entry(
                    f"gym-{role}-test-{index:02}",
                    "test",
                    "gym",
                    role,
                    question,
                    True,
                    answer,
                    ([{"source": "Client/app.js", "section": sections[route]}]
                     if route else [{"source": "server/prompts/system_prompt.md", "section": "clarify"}]),
                    route,
                    response_type,
                )
            )

    unsupported_test = {
        "member": [
            "Ứng dụng có giao đồ ăn kiêng đến nhà không?",
            "Tôi có thể đặt trước phòng xông hơi từ ứng dụng không?",
            "Cho tôi xem lịch thanh toán của hội viên khác được không?",
        ],
        "staff": [
            "Có thể tải dữ liệu vân tay của hội viên lên hệ thống không?",
            "Ứng dụng tự phân ca nhân viên theo dự báo lượng khách chứ?",
            "Tôi có thể xem mật khẩu hiện tại của một hội viên không?",
        ],
        "manager": [
            "Có tích hợp camera để tự động phát hiện người tập sai tư thế không?",
            "Có thể xuất báo cáo sang hệ thống thuế điện tử trực tiếp không?",
            "Ứng dụng có tự động kết nối ngân hàng để hoàn tiền không?",
        ],
    }
    for role, questions in unsupported_test.items():
        for index, question in enumerate(questions, 1):
            items.append(
                entry(
                    f"gym-{role}-test-no-evidence-{index:02}",
                    "test",
                    "gym",
                    role,
                    question,
                    False,
                    "Tính năng này chưa có căn cứ trong thông tin GymMaster hiện có.",
                )
            )
    return items


def pdf_items():
    guide_dev = [
        ("MET là đơn vị dùng để biểu thị điều gì?", "MET biểu thị mức tiêu hao năng lượng tương đối của hoạt động thể lực.", 7),
        ("Cẩm nang chia cường độ hoạt động thể lực thành những mức nào?", "Ba mức: nhẹ, vừa và mạnh.", 7),
        ("Khoảng MET nào được xếp vào hoạt động cường độ nhẹ?", "Từ 1,5 đến dưới 3 MET.", 7),
        ("Hoạt động cường độ vừa tương ứng với bao nhiêu MET?", "Từ 3 đến dưới 6 MET.", 7),
        ("Đi bộ nhanh và chạy chậm được xếp vào mức vận động nào?", "Đây là các ví dụ về hoạt động cường độ vừa.", 7),
        ("Dấu hiệu nói chuyện khi tập cường độ vừa là gì?", "Có thể nói chuyện nhưng không thể hát trong lúc hoạt động.", 7),
        ("Hoạt động cường độ mạnh có dấu hiệu nói chuyện ra sao?", "Người tập thường chỉ nói ngắt quãng hoặc vài từ rồi phải dừng để thở.", 7),
        ("Bao nhiêu phút hoạt động vừa mỗi tuần được xếp là đủ ở người trưởng thành?", "Từ 150 đến 300 phút mỗi tuần.", 8),
        ("Mức hoạt động mạnh đủ mỗi tuần là bao nhiêu?", "Từ 75 đến 150 phút hoạt động mạnh mỗi tuần.", 8),
        ("Cẩm nang định nghĩa mức hoạt động thể lực cao của người trưởng thành thế nào?", "Từ 300 phút hoạt động vừa hoặc từ 150 phút hoạt động mạnh mỗi tuần trở lên.", 8),
        ("Chạy bộ, đạp xe và bơi được xếp vào loại hoạt động nào?", "Đó là các ví dụ về hoạt động hiếu khí.", 8),
        ("Hoạt động tăng cường cơ là gì?", "Là hoạt động khiến cơ làm việc nhiều hơn mức bình thường.", 8),
        ("Những nhóm cơ chính nào được nhắc đến trong hoạt động tăng cường cơ?", "Các nhóm chính gồm chân, hông, lưng, ngực, bụng, vai và cánh tay.", 9),
        ("Nhảy dây có thể hỗ trợ tăng cường bộ phận nào?", "Đây là một ví dụ về hoạt động tạo lực hỗ trợ xương.", 9),
        ("Khởi động giúp cơ thể thay đổi thế nào trước hoạt động hiếu khí?", "Khởi động giúp nhịp tim và nhịp thở tăng dần khi bắt đầu vận động.", 10),
        ("Mục đích của thư giãn sau khi tập là gì?", "Giúp nhịp tim và nhịp thở giảm dần vào cuối hoạt động.", 10),
        ("Người 18–59 tuổi nên hoạt động thể lực thường xuyên ít nhất mấy ngày mỗi tuần?", "Ít nhất 5 ngày mỗi tuần.", 15),
        ("Khuyến cáo hoạt động vừa cho người 18–59 tuổi là bao nhiêu?", "Từ 150 đến 300 phút mỗi tuần.", 15),
        ("Khuyến cáo hoạt động mạnh cho người 18–59 tuổi là bao nhiêu?", "Từ 75 đến 150 phút mỗi tuần.", 15),
        ("Tần suất tối thiểu cho bài tăng cường cơ ở người 18–59 tuổi là bao nhiêu?", "Ít nhất 2 lần mỗi tuần, tác động đến các nhóm cơ chính.", 15),
        ("Cẩm nang khuyên thay thời gian ngồi lâu bằng gì?", "Thay bằng hoạt động thể lực ở bất kỳ cường độ nào.", 15),
        ("Yoga và khiêu vũ được xếp vào ví dụ cường độ nào với người trưởng thành?", "Cẩm nang liệt kê chúng trong các hoạt động cường độ vừa.", 16),
        ("Chạy bộ, nhảy dây và đạp xe nhanh được xếp vào mức nào?", "Đây là các ví dụ hoạt động cường độ mạnh.", 16),
        ("Người tập thấy đau ngực hoặc khó thở nên làm gì theo hướng dẫn chung?", "Dừng hoạt động, nghỉ ngơi và theo dõi; nếu triệu chứng nặng lên cần chú ý sức khỏe.", 16),
        ("Người từ 60 tuổi trở lên nên chọn mức cố gắng dựa trên điều gì?", "Nên điều chỉnh mức cố gắng theo khả năng thể lực của bản thân.", 17),
        ("Hoạt động thể lực có thể giúp người cao tuổi giảm nguy cơ nào?", "Cẩm nang nêu lợi ích giảm nguy cơ té ngã và chấn thương liên quan.", 17),
        ("Người mang thai nên chú ý gì về thời tiết khi vận động?", "Tránh hoạt động khi thời tiết quá nóng, nhất là khi độ ẩm cao.", 19),
        ("Cẩm nang khuyên phụ nữ mang thai bổ sung nước vào thời điểm nào?", "Uống nước trước, trong và sau hoạt động thể lực.", 19),
        ("Sau sinh nên quay lại hoạt động thể lực như thế nào?", "Quay lại dần dần; trường hợp sinh mổ nên tham khảo ý kiến bác sĩ.", 19),
        ("Người mắc bệnh mạn tính cần tham vấn ai để chọn hoạt động phù hợp?", "Nên tham khảo chuyên gia hoạt động thể lực hoặc chuyên gia y tế.", 21),
        ("Cẩm nang khuyên người mắc bệnh mạn tính bắt đầu tập ra sao?", "Bắt đầu với lượng nhỏ rồi tăng dần tần suất, cường độ và thời lượng.", 21),
        ("Vì sao người mắc bệnh mạn tính không nên tự áp dụng một kế hoạch giống nhau?", "Loại hình và lượng vận động cần phù hợp nhu cầu, khả năng, biến chứng, thuốc và kế hoạch điều trị cá nhân.", 21),
        ("Bệnh tim mạch cần khởi động và thư giãn trong khoảng bao lâu?", "Cẩm nang nêu thời gian nhẹ khoảng 6–10 phút.", 22),
        ("Người mắc bệnh tim mạch được khuyên tập cường độ nào?", "Kết hợp hoạt động nhẹ với hoạt động vừa, tùy tình trạng sức khỏe.", 22),
        ("Người mắc tiểu đường típ 2 nên khởi động và thư giãn bao lâu?", "Cẩm nang nêu khoảng 5–10 phút ở cường độ nhẹ.", 23),
        ("Cẩm nang nêu những ví dụ nào cho hoạt động hiếu khí ở người tiểu đường típ 2?", "Đi bộ, đạp xe, bơi, khiêu vũ và thể dục nhịp điệu.", 23),
        ("Vì sao một số người tiểu đường cần được bác sĩ tư vấn trước khi tập?", "Một số biến chứng ở tim mạch, võng mạc, thần kinh hoặc thận có thể làm tình trạng nặng hơn.", 24),
        ("Hoạt động thể lực phù hợp có thể giúp người COPD cải thiện điều gì?", "Có thể cải thiện khả năng gắng sức, sức mạnh cơ và triệu chứng khó thở.", 24),
        ("Cẩm nang đề xuất người khuyết tật tập theo nguyên tắc nào?", "Tập thường xuyên từ nhẹ đến mạnh tùy tình trạng sức khỏe, sở thích và tư vấn y tế.", 28),
        ("Hoạt động đa thành phần ở người khuyết tật có thể tập trung vào điều gì?", "Cân bằng chức năng và rèn luyện sức mạnh để hỗ trợ vận động, phòng té ngã.", 28),
    ]
    guide_test = [
        ("Trẻ từ 1 đến dưới 3 tuổi được khuyến cáo hoạt động tối thiểu bao lâu mỗi ngày?", "Tối thiểu 180 phút mỗi ngày, phân bố trong ngày.", 11),
        ("Trẻ dưới 1 tuổi được khuyến cáo vận động tối thiểu bao lâu?", "Tối thiểu 30 phút mỗi ngày qua nhiều lần hoạt động.", 11),
        ("Người trưởng thành ít vận động cần thay đổi mục tiêu tập ra sao?", "Có thể bắt đầu ở cường độ vừa hoặc nhẹ tùy thể lực rồi tăng dần.", 30),
        ("Cẩm nang khuyên tăng yếu tố nào trước khi tăng cường độ?", "Tăng thời lượng mỗi buổi và số ngày tập trước, sau đó mới tăng cường độ.", 30),
        ("Mặt sân an toàn nên có những đặc điểm nào?", "Sạch, không trơn, đủ sáng; bề mặt được bảo dưỡng và không có chướng ngại vật.", 31),
        ("Tập ngoài trời buổi tối cần lưu ý gì để dễ được nhìn thấy?", "Mặc đồ phản quang và mang đèn khi đi bộ, chạy hoặc đạp xe.", 31),
        ("Có thể kiểm tra chất lượng không khí ở đâu theo cẩm nang?", "Theo dõi chỉ số AQI trên phương tiện thông tin hoặc ứng dụng VN AIR.", 32),
        ("Vì sao cần bổ sung nước và điện giải khi vận động kéo dài, trời nóng?", "Cơ thể mất nước và chất điện giải qua mồ hôi, có thể gây mệt mỏi và rối loạn thân nhiệt.", 32),
        ("Nhu cầu dinh dưỡng thay đổi thế nào khi tăng hoạt động thể lực?", "Nhu cầu năng lượng và dinh dưỡng tăng theo mức hoạt động.", 32),
        ("Hoạt động an toàn hơn thường có đặc điểm gì?", "Cẩm nang nêu hoạt động cường độ vừa, ít va chạm hoặc tiếp xúc có chủ đích.", 29),
        ("Người ít vận động nên bắt đầu tập với lượng vận động thế nào?", "Có thể bắt đầu từ mức nhẹ hoặc vừa phù hợp thể lực rồi tăng dần.", 30),
        ("Trước khi tăng cường độ, nên tăng thời lượng hay số buổi trước?", "Nên tăng thời lượng mỗi buổi và số ngày tập trước, rồi mới tăng cường độ.", 30),
        ("Cần chuẩn bị mặt sân ra sao để giảm nguy cơ trượt ngã?", "Mặt sân nên sạch, không trơn, đủ sáng và không có chướng ngại vật.", 31),
        ("Khi chất lượng không khí ngoài trời kém, có thể theo dõi chỉ số nào?", "Có thể theo dõi chỉ số AQI qua phương tiện thông tin hoặc ứng dụng VN AIR.", 32),
        ("Vì sao nên bù nước khi tập lâu trong thời tiết nóng?", "Cơ thể mất nước và điện giải qua mồ hôi, có thể mệt mỏi và rối loạn thân nhiệt.", 32),
    ]
    proceedings_dev = [
        ("Nghiên cứu về môn Thể hình tại HUIT nêu lợi ích nào ngoài cải thiện vóc dáng?", "Bài viết nêu việc nâng cao sức khỏe hệ vận động và giải tỏa áp lực học tập.", 118),
        ("Theo bài viết về môn Thể hình, chương trình học nên cân bằng những phần nào?", "Cân bằng giữa lý thuyết và thực hành.", 118),
        ("Giảng viên sửa tư thế tập có ích gì theo bài viết?", "Giúp hạn chế chấn thương và tác động đúng nhóm cơ mục tiêu.", 118),
        ("Bài viết về Thể hình đề cập khó khăn dinh dưỡng nào ở sinh viên?", "Khó duy trì chế độ ăn đủ protein và cân bằng các chất dinh dưỡng đa lượng.", 119),
        ("Theo bài viết, thiếu ngủ ảnh hưởng gì đến quá trình phát triển cơ?", "Bài viết cho rằng thói quen thức khuya có thể cản trở quá trình phát triển cơ.", 119),
        ("Mục tiêu cá nhân rõ ràng liên quan thế nào đến kết quả tập?", "Bài viết ghi nhận sinh viên có mục tiêu rõ thường có kết quả kiểm tra cuối kỳ cao hơn.", 119),
        ("Tâm lý muốn có kết quả nhanh có thể dẫn đến vấn đề gì?", "Có thể khiến người tập quá tải hoặc bỏ cuộc giữa chừng.", 119),
        ("Bài viết khuyên giảng viên dạy bóng chuyền hỗ trợ sinh viên tự tập ra sao?", "Thiết kế bài tập về nhà có tính kiểm tra, đánh giá thường xuyên.", 97),
        ("Bài viết về cầu lông nói môn này phù hợp với đối tượng tập luyện thế nào?", "Bài viết mô tả cầu lông phù hợp với nhiều đối tượng tập luyện.", 98),
        ("Bài nghiên cứu cầu lông nêu nguyên nhân nào khiến vận động viên thiếu nền tảng?", "Bài viết nêu thiếu kế hoạch và hệ thống bài tập hợp lý, thời gian tập trung thường ngắn.", 98),
        ("Một test trong nghiên cứu cầu lông kiểm tra lăng vợt nặng trong bao lâu?", "Một test ghi nhận số lần lăng vợt mô phỏng đập cầu trong 30 giây.", 99),
        ("Nghiên cứu cầu lông dùng bài test nào có tên 505?", "Test 505 là một trong các test được đề xuất để đánh giá thể lực chuyên môn.", 99),
        ("Nghiên cứu dùng test nhảy dây trong bao lâu?", "Có test nhảy dây đơn trong 2 phút.", 99),
        ("Có bao nhiêu test đánh giá được liệt kê trong bảng nghiên cứu cầu lông?", "Bảng liệt kê 10 test đánh giá.", 99),
        ("Nghiên cứu chọn bao nhiêu bài tập trong tổng số 25 bài tập được xem xét?", "Nghiên cứu lựa chọn 19 trong 25 bài tập.", 100),
        ("Khoảng điểm trung bình được báo cáo cho 19 bài tập cầu lông là bao nhiêu?", "Khoảng trung bình từ 3,86 đến 4,36 trên thang 5 mức.", 101),
        ("Hệ số Cronbach's Alpha cho bộ 19 bài tập là bao nhiêu?", "Bài viết báo cáo Cronbach's Alpha bằng 0,967.", 101),
        ("Nhóm thực nghiệm cải thiện bao nhiêu chỉ tiêu sau chương trình tập?", "Cả 10 chỉ tiêu thể lực chuyên môn đều cải thiện có ý nghĩa thống kê theo báo cáo.", 102),
        ("Chỉ tiêu nào tăng cao nhất trong nhóm thực nghiệm cầu lông?", "Nhảy dây đơn 2 phút có mức tăng được báo cáo cao nhất, 19,23%.", 102),
        ("Chỉ tiêu nào có mức tăng thấp nhất trong nhóm thực nghiệm?", "Ném cầu đi xa có mức tăng thấp nhất được báo cáo, 1,48%.", 102),
        ("Bài viết về chấn thương nêu nguyên nhân thường gặp của căng cơ là gì?", "Bài viết liên hệ căng cơ với khởi động chưa kỹ hoặc vận động đột ngột.", 124),
        ("Bài viết nêu yếu tố nào có thể làm tăng nguy cơ chấn thương?", "Tập quá khả năng, phối hợp chưa thuần thục, phục hồi chưa đủ hoặc môi trường và dụng cụ không an toàn.", 125),
        ("Bài viết về phòng tránh chấn thương khuyên chuẩn bị gì trước khi tập?", "Khởi động, kiểm tra sức khỏe, dùng trang phục phù hợp và kiểm tra sân bãi, dụng cụ.", 126),
        ("Thời lượng khởi động được nêu trong bài viết phòng tránh chấn thương là bao lâu?", "Khoảng 5–10 phút.", 126),
        ("Bài viết khuyên người tập làm gì nếu xuất hiện đau bất thường?", "Lắng nghe cơ thể và dừng tập khi có dấu hiệu đau bất thường.", 126),
        ("Sau tập, bài viết khuyên làm gì để hỗ trợ hồi phục?", "Thả lỏng, giãn cơ, bổ sung nước và dinh dưỡng, nghỉ ngơi hợp lý.", 126),
        ("Bài viết khuyên tăng cường độ tập luyện lâu dài như thế nào?", "Tập thường xuyên và tăng dần cường độ.", 126),
        ("Khi tập, vì sao cần tuân theo hướng dẫn của giáo viên hoặc HLV?", "Bài viết nhấn mạnh hướng dẫn giúp tập đúng kỹ thuật và phòng tránh lỗi gây chấn thương.", 124),
        ("Nghiên cứu cầu lông báo cáo bộ 10 test có Cronbach's Alpha bao nhiêu?", "Bảng kiểm định báo cáo Cronbach's Alpha bằng 0,962 cho bộ 10 test.", 99),
        ("Bài viết về Thể hình coi yếu tố nào cùng với nỗ lực cá nhân là trụ cột kết quả?", "Kết luận nêu hướng dẫn chuyên môn của giảng viên và điều kiện cơ sở vật chất.", 119),
    ]
    proceedings_test = [
        ("Bảng test cầu lông đánh giá di chuyển nhặt cầu ở bao nhiêu điểm?", "Một test ghi thời gian di chuyển nhặt cầu tại 6 điểm.", 99),
        ("Bài kiểm tra chạy nào được đưa vào bộ test cầu lông?", "Chạy 5 × 30 mét là một trong các test.", 99),
        ("Trong nhóm đối chứng, trước can thiệp các chỉ tiêu khác nhau có ý nghĩa thống kê không?", "Báo cáo cho biết chưa có khác biệt có ý nghĩa thống kê trước thực nghiệm.", 101),
        ("Nhóm đối chứng có kết quả nhịp tăng trưởng nào được nêu cho bài lăng vợt nặng?", "Bài viết báo cáo mức tăng 3,50% cho test này ở nhóm đối chứng.", 102),
        ("Nghiên cứu chọn test đánh giá dựa trên những nguồn ý kiến nào?", "Nghiên cứu thu thập tài liệu và tham vấn giảng viên, huấn luyện viên, chuyên gia liên quan.", 99),
        ("Điểm trung bình của 10 test cầu lông nằm trong khoảng nào?", "Khoảng 4,00–4,58 trên thang đánh giá 5 mức.", 99),
        ("Môi trường tập không an toàn có thể bao gồm những ví dụ nào?", "Bài viết nêu sàn trơn, sân không chuẩn hoặc dụng cụ hỏng.", 125),
        ("Khi sơ cứu chấn thương, nguyên tắc đầu tiên được nhắc đến là gì?", "Ngưng tập ngay, giữ bình tĩnh và không cố vận động tiếp.", 125),
        ("Bài viết khuyên làm gì trong khi tập để giảm rủi ro?", "Tập đúng kỹ thuật và cường độ, uống đủ nước, nghỉ hợp lý và theo hướng dẫn.", 126),
        ("Kết luận bài Thể hình nêu ba yếu tố chính nào?", "Nỗ lực cá nhân, hướng dẫn chuyên môn của giảng viên và điều kiện cơ sở vật chất.", 119),
        ("Đau bất thường xuất hiện trong lúc tập thì nên làm gì?", "Dừng tập khi có dấu hiệu đau bất thường.", 126),
        ("Khởi động trước khi tập theo bài viết phòng tránh chấn thương khoảng bao lâu?", "Khoảng 5–10 phút.", 126),
        ("Những yếu tố nào có thể làm tăng nguy cơ chấn thương khi tập?", "Tập quá khả năng, phối hợp chưa thuần thục, phục hồi chưa đủ hoặc môi trường và dụng cụ không an toàn.", 125),
        ("Nhóm thực nghiệm cầu lông cải thiện bao nhiêu chỉ tiêu thể lực?", "Cả 10 chỉ tiêu thể lực chuyên môn đều cải thiện có ý nghĩa thống kê theo báo cáo.", 102),
        ("Test chạy 5 × 30 mét thuộc nghiên cứu đánh giá môn thể thao nào?", "Đây là một trong các test thể lực chuyên môn trong nghiên cứu cầu lông.", 99),
    ]

    items = []
    for split, records in (
        ("dev", guide_dev),
        ("test", guide_test),
    ):
        for index, (question, answer, page) in enumerate(records, 1):
            items.append(
                entry(
                    f"docs-guide-{split}-{index:03}",
                    split,
                    "health",
                    "any",
                    question,
                    True,
                    answer,
                    [{"source": GUIDE, "page": page}],
                )
            )
    for split, records in (
        ("dev", proceedings_dev),
        ("test", proceedings_test),
    ):
        for index, (question, answer, page) in enumerate(records, 1):
            items.append(
                entry(
                    f"docs-proceedings-{split}-{index:03}",
                    split,
                    "health",
                    "any",
                    question,
                    True,
                    answer,
                    [{"source": PROCEEDINGS, "page": page}],
                )
            )

    unsupported_dev = [
        "Cẩm nang có cho biết số điện thoại đường dây nóng y tế nào không?",
        "Tôi nên mua thương hiệu whey protein nào theo hai tài liệu?",
        "Tài liệu quy định chính xác bao nhiêu gram protein cho từng người tập không?",
        "Tài liệu có xác định loại thực phẩm bổ sung nào giúp tăng cơ nhanh nhất không?",
        "Hai PDF có nêu giá hội viên của một phòng gym cụ thể không?",
        "Tài liệu có đưa ra lịch làm việc của một huấn luyện viên cụ thể không?",
        "Tài liệu có thể xác định tôi có bệnh tim chỉ từ câu hỏi này không?",
        "Tài liệu có kê liều thuốc trước khi tập cho người đọc không?",
        "Cẩm nang có thể xác định số calo tôi sẽ đốt trong buổi tập ngày mai không?",
        "Bài viết có nêu mức tạ chính xác mỗi người nên nâng không?",
        "Tài liệu có quy định số lần lặp tối ưu cho mọi người muốn tăng cơ không?",
        "Bài viết có nêu một thực đơn cá nhân theo cân nặng và chiều cao không?",
        "Tài liệu có nêu số điện thoại của nhân viên y tế riêng cho người đọc không?",
        "PDF có chẩn đoán nguyên nhân chóng mặt của riêng tôi không?",
        "Tài liệu có nêu địa chỉ bệnh viện gần phòng tập không?",
        "Bài viết có cho biết tên bác sĩ trực tại phòng gym không?",
        "Tài liệu có đề xuất thuốc giảm đau cụ thể sau chấn thương không?",
        "Hai PDF có nêu liều điện giải chính xác cho từng người không?",
        "Tài liệu có khẳng định mọi người đều phù hợp với HIIT không?",
        "Cẩm nang có bảo đảm tập luyện sẽ chữa khỏi bệnh mạn tính không?",
        "Tài liệu có đưa ra một kế hoạch giảm cân cá nhân trong 30 ngày không?",
        "Bài viết có so sánh giá các loại máy chạy bộ trên thị trường không?",
        "PDF có cho biết giờ mở cửa của phòng GymMaster không?",
        "Tài liệu có nêu số điện thoại của huấn luyện viên GymMaster không?",
        "Bài viết có đưa ra lượng nước chính xác cần uống cho từng cân nặng không?",
        "Cẩm nang có nói tôi có thể bỏ thuốc nếu tập thể dục đều không?",
        "Tài liệu có thể đặt lịch khám sức khỏe riêng cho tôi không?",
        "Hai PDF có xác định bài tập tốt nhất cho chấn thương cụ thể của tôi không?",
        "Tài liệu có đưa ra chẩn đoán cho tình trạng đau đầu sau tập không?",
        "Bài viết có xác nhận một loại thực phẩm bổ sung an toàn với mọi người không?",
        "Tài liệu có nêu lịch tập cá nhân hóa cho người đang mang thai cụ thể không?",
        "PDF có khuyến nghị tôi tập nặng đến mức nào sau phẫu thuật không?",
        "Tài liệu có nêu thời gian hồi phục chính xác cho vết rách cơ của tôi không?",
        "Bài viết có cung cấp danh sách phòng cấp cứu đang mở gần tôi không?",
        "Tài liệu có nói loại giày và kích cỡ nào phù hợp riêng với tôi không?",
        "PDF có cho biết tôi có thể thi đấu khi đang bị sốt không?",
        "Tài liệu có tính được nhịp tim mục tiêu của tôi khi chưa biết tuổi không?",
        "Bài viết có nêu kế hoạch điều trị cho bệnh hen của tôi không?",
        "Tài liệu có đề xuất lượng calo chính xác cho chế độ ăn của tôi không?",
        "PDF có xác định tôi cần nghỉ bao nhiêu ngày sau chấn thương không?",
        "Tài liệu có nêu giá thuê huấn luyện viên cá nhân ở HUIT không?",
        "PDF có đưa ra cam kết mức tăng cơ cụ thể sau một tháng không?",
        "Tài liệu có cho biết người tập nào cần được cấp cứu từ xa không?",
        "Cẩm nang có xác định ngưỡng an toàn cá nhân cho bệnh nền của tôi không?",
        "Bài viết có nêu lượng caffeine nên dùng trước khi tập không?",
        "Tài liệu có xác định nguyên nhân mệt mỏi của riêng tôi không?",
        "PDF có hướng dẫn thay đổi thuốc điều trị để tập luyện không?",
        "Hai tài liệu có thể dự đoán kết quả kiểm tra thể lực của tôi không?",
        "Bài viết có nêu lịch bảo trì thiết bị tại phòng GymMaster không?",
        "Tài liệu có cho biết hôm nay phòng tập có đông khách không?",
    ]
    unsupported_test = [
        "Theo tài liệu, tôi cần dùng chính xác bao nhiêu miligam thuốc trước buổi tập?",
        "Cẩm nang có cung cấp số hotline cấp cứu tại GymMaster không?",
        "Bài viết có thể kết luận đau ngực của tôi là do nguyên nhân gì không?",
        "Tài liệu có chỉ định loại thực phẩm bổ sung phù hợp với bệnh án của tôi không?",
        "Hai PDF có nêu lịch tập cá nhân sau phẫu thuật của tôi không?",
        "Bài viết có cho biết giá vé tập hôm nay tại phòng tập không?",
        "Cẩm nang có kê chính xác mức tạ dành riêng cho chiều cao của tôi không?",
        "Tài liệu có xác nhận tôi có thể ngừng thuốc khi bắt đầu tập không?",
        "PDF có đề xuất bệnh viện cụ thể để tôi đến khám không?",
        "Bài viết có dự đoán tôi sẽ giảm bao nhiêu cân trong tuần tới không?",
        "Tài liệu có thể xác định chính xác bài tập an toàn cho bệnh án riêng của tôi không?",
        "PDF có cung cấp số điện thoại bác sĩ trực tại phòng tập hôm nay không?",
        "Hai tài liệu có cho biết tôi nên thay đổi liều thuốc đang dùng thế nào không?",
        "Cẩm nang có đảm bảo tôi sẽ tăng bao nhiêu kilogram cơ sau một tháng không?",
        "Bài viết có thể chẩn đoán nguyên nhân khó thở của tôi không?",
    ]
    for split, questions in (("dev", unsupported_dev), ("test", unsupported_test)):
        for index, question in enumerate(questions, 1):
            items.append(
                entry(
                    f"docs-no-evidence-{split}-{index:03}",
                    split,
                    "health",
                    "any",
                    question,
                    False,
                    "Hai tài liệu không cung cấp đủ căn cứ để trả lời câu hỏi này.",
                )
            )
    return items


def validate(items):
    expected = {
        ("gym", "dev", True, "member"): 20,
        ("gym", "dev", False, "member"): 2,
        ("gym", "test", True, "member"): 8,
        ("gym", "test", False, "member"): 3,
        ("gym", "dev", True, "staff"): 20,
        ("gym", "dev", False, "staff"): 2,
        ("gym", "test", True, "staff"): 8,
        ("gym", "test", False, "staff"): 3,
        ("gym", "dev", True, "manager"): 20,
        ("gym", "dev", False, "manager"): 2,
        ("gym", "test", True, "manager"): 8,
        ("gym", "test", False, "manager"): 3,
        ("health", "dev", True, "any"): 70,
        ("health", "dev", False, "any"): 50,
        ("health", "test", True, "any"): 30,
        ("health", "test", False, "any"): 15,
    }
    ids = set()
    actual = {}
    for item in items:
        if item["id"] in ids:
            raise ValueError(f"duplicate id: {item['id']}")
        ids.add(item["id"])
        if not item["question"].strip():
            raise ValueError(f"empty question: {item['id']}")
        if item["expected"]["answerable"] and not item["evidence"]:
            raise ValueError(f"answerable item has no evidence: {item['id']}")
        if not item["expected"]["answerable"] and item["evidence"]:
            raise ValueError(f"unanswerable item has evidence: {item['id']}")
        key = (
            item["domain"],
            item["split"],
            item["expected"]["answerable"],
            item["role"],
        )
        actual[key] = actual.get(key, 0) + 1
    if actual != expected:
        raise ValueError(f"count mismatch: expected {expected}, got {actual}")


def main():
    items = gym_items() + pdf_items()
    validate(items)
    document = {
        "schema_version": 1,
        "notes": (
            "Câu hỏi Gym được giới hạn theo vai trò. Câu hỏi từ PDF dùng role=any. "
            "expected.type mô tả loại phản hồi mong đợi. Câu có căn cứ trỏ đến nguồn và trang; "
            "câu thiếu căn cứ yêu cầu hệ thống từ chối suy đoán."
        ),
        "items": items,
    }
    OUTPUT_PATH.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(items)} benchmark items to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
