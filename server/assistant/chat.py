import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from assistant.generator import GenerationError, get_generator
from assistant.knowledge import KnowledgeIndexNotReady, retrieve
from providers import EmbeddingProviderError


PROMPT_DIR = Path(__file__).resolve().parents[1] / "prompts"
ROUTE_ACCESS = {
    "member": {"home", "packages", "cards", "bookings", "trainers", "feedback", "exercises", "profile"},
    "staff": {"home", "members", "cards", "packages", "payments", "bookings", "trainers", "feedback", "reports", "exercises", "workouts", "profile"},
    "manager": {"home", "members", "cards", "packages", "payments", "bookings", "trainers", "feedback", "reports", "exercises", "workouts", "staff", "profile"},
}
VALID_TYPES = {"navigate", "answer", "clarify", "abstain"}


def _normalize(text: str) -> str:
    text = text.casefold().replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    return re.sub(r"\s+", " ", "".join(c for c in text if unicodedata.category(c) != "Mn")).strip()


def _quick_app_answer(question: str, role: str) -> dict[str, Any] | None:
    """Answer common GymMaster navigation requests without waiting for an LLM."""
    text = _normalize(question)
    contains = lambda *terms: any(term in text for term in terms)
    unsupported_features = (
        "du bao doanh thu bang ai", "xuat bao cao sang he thong thue",
        "dong bo du lieu", "nhan dien khuon mat", "phan ca tu dong",
        "gui tin nhan sms", "camera", "giao do an", "phong xong hoi",
        "thanh toan cua hoi vien khac", "mat khau hien tai",
        "tu dong ket noi ngan hang",
    )
    if contains(*unsupported_features):
        return None
    route = None
    reply = ""

    package_question = contains("dang ky goi", "dang ki goi", "mua goi", "chon goi", "goi tap", "goi nao")
    package_question = package_question or ("goi" in text and contains("gia", "thoi han"))
    if contains("thoi han the", "the dang dung", "the cua toi"):
        package_question = False
    if package_question:
        route = "packages"
        reply = "Mở mục Gói tập để xem các lựa chọn, rồi chọn Đăng ký / gia hạn ở gói phù hợp. Mình không thực hiện đăng ký thay bạn."
    elif contains("doanh thu", "bao cao", "thong ke") and role in {"staff", "manager"}:
        route = "reports"
        reply = "Mở mục Báo cáo thống kê để xem doanh thu và tình trạng thẻ."
    elif contains("lich hom nay", "lich tap hom nay") and role in {"staff", "manager"}:
        route = "home"
        reply = "Mở mục Tổng quan để xem các lịch tập trong hôm nay."
    elif contains("xac nhan thanh toan", "tien mat dang cho") and role in {"staff", "manager"}:
        route = "payments"
        reply = "Mở mục Thanh toán, tìm giao dịch đang chờ rồi chọn Xác nhận thu."
    elif contains("tao the hoi vien", "tao the tap", "the cho hoi vien") and role in {"staff", "manager"}:
        route = "cards"
        reply = "Mở mục Thẻ tập rồi chọn Tạo thẻ tập."
    elif contains("tim hoi vien", "danh sach hoi vien", "quan ly hoi vien") and role in {"staff", "manager"}:
        route = "members"
        reply = "Mở mục Hội viên để tìm và quản lý hồ sơ hội viên."
    elif contains(
        "dat lich", "lich voi hlv", "dat mot buoi", "buoi voi huan luyen vien",
        "lich dang cho", "lich da dat", "huy lich", "lich cua toi",
        "tao lich tap", "tao lich", "quan ly lich", "buoi tap da dat",
    ):
        route = "bookings"
        reply = "Mở mục Lịch tập rồi chọn Đặt lịch mới. Bạn có thể xem huấn luyện viên và khung giờ trước khi xác nhận."
    elif contains("the tap", "the cua toi", "thanh toan", "hoa don", "gia han the", "ngay het han the", "thoi han the", "the dang dung"):
        route = "cards"
        reply = "Mở mục Thẻ & thanh toán để xem thẻ, hạn sử dụng và lịch sử giao dịch của bạn."
    elif contains("phan hoi", "gop y", "bao cao su co", "gui y kien"):
        route = "feedback"
        reply = "Mở mục Phản hồi của tôi rồi chọn Tạo phản hồi để gửi góp ý hoặc báo cáo."
    elif contains("huan luyen vien", "hlv", "trainer"):
        route = "trainers"
        reply = "Mở mục Huấn luyện viên để xem chuyên môn, lịch và thông tin liên hệ."
    elif contains("xem bai tap", "danh sach bai tap", "video bai tap", "video huong dan"):
        route = "exercises"
        reply = "Mở mục Bài tập để xem hướng dẫn và video các bài tập hiện có."
    elif contains("ke hoach tap", "chuong trinh tap") and role in {"staff", "manager"}:
        route = "workouts"
        reply = "Mở mục Kế hoạch tập để xem hoặc tạo kế hoạch."
    elif contains("thong tin tai khoan", "doi mat khau", "ho so ca nhan", "so dien thoai tai khoan", "thong tin ca nhan"):
        route = "profile"
        reply = "Mở mục Tài khoản để cập nhật thông tin hoặc đổi mật khẩu."
    elif contains("nhan su", "tai khoan nhan vien") and role == "manager":
        route = "staff"
        reply = "Mở mục Nhân sự để quản lý tài khoản nhân viên."

    if route:
        return {
            "type": "navigate", "reply": reply, "route": route,
            "evidence": [{"source": "gymmaster_guide.md", "page": None}],
        }

    fitness_question = contains("nen tap gi", "tap gi", "bai tap nao", "nen tap bai nao", "tap the nao")
    if fitness_question:
        return {
            "type": "clarify", "route": None,
            "reply": "Bạn muốn tăng cơ, giảm mỡ hay cải thiện sức bền? Bạn mới bắt đầu tập hay đã tập một thời gian rồi?",
            "evidence": [],
        }
    return None


def _parse_answer(text: str) -> dict[str, Any]:
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        left, right = text.find("{"), text.rfind("}")
        if left < 0 or right <= left:
            raise ValueError("Model không trả về JSON hợp lệ.")
        value = json.loads(text[left:right + 1])
    if not isinstance(value, dict):
        raise ValueError("Model trả về dữ liệu không đúng định dạng.")
    if value.get("type") not in VALID_TYPES or not isinstance(value.get("reply"), str):
        raise ValueError("Model thiếu trường type hoặc reply hợp lệ.")
    route = value.get("route")
    if value["type"] == "navigate":
        if not isinstance(route, str):
            raise ValueError("Model điều hướng nhưng không cung cấp route.")
    else:
        route = None
    return {"type": value["type"], "reply": value["reply"].strip(), "route": route}


def answer_question(question: str, role: str) -> dict[str, Any]:
    if role not in ROUTE_ACCESS:
        raise ValueError("Vai trò người dùng không hợp lệ.")
    quick_answer = _quick_app_answer(question, role)
    if quick_answer:
        return quick_answer
    index_ready = True
    try:
        hits = retrieve(question, limit=3)
    except KnowledgeIndexNotReady:
        # Without a retrieval index, do not block the chat model on a slow,
        # ungrounded CPU generation. Navigation and common clarification turns
        # have already been handled above.
        hits = []
        index_ready = False
    except EmbeddingProviderError as error:
        return {
            "type": "abstain",
            "route": None,
            "reply": (
                "Trợ lý AI chưa sẵn sàng vì mô hình nhúng chưa được cấu hình. "
                f"Chi tiết: {error}"
            ),
            "evidence": [],
        }
    if not index_ready:
        return {
            "type": "abstain", "route": None,
            "reply": "Kho tài liệu chưa được lập chỉ mục nên mình chưa thể trả lời câu hỏi kiến thức có căn cứ. Hãy hoàn tất bước lập chỉ mục rồi hỏi lại nhé.",
            "evidence": [],
        }
    system_prompt = (PROMPT_DIR / "system_prompt.md").read_text(encoding="utf-8")
    policy = (PROMPT_DIR / "policy.md").read_text(encoding="utf-8")
    request_template = (PROMPT_DIR / "request_template.md").read_text(encoding="utf-8")
    system = f"{system_prompt}\n\n{policy}"
    context = [
        {"source": hit["source"], "page": hit["page"], "text": hit["text"]}
        for hit in hits
    ]
    user_message = request_template.replace("{verified_role}", role)
    user_message = user_message.replace(
        "{user_question}", json.dumps(question, ensure_ascii=False)
    ).replace("{retrieved_context}", json.dumps(context, ensure_ascii=False))
    try:
        generated = get_generator().generate([
            {"role": "system", "content": system},
            {"role": "user", "content": user_message},
    ], max_new_tokens=160)
    except (GenerationError, EmbeddingProviderError) as error:
        return {
            "type": "abstain",
            "route": None,
            "reply": (
                "Trợ lý AI chưa sẵn sàng vì mô hình ngôn ngữ hoặc mô hình nhúng chưa được cấu hình. "
                f"Chi tiết: {error}"
            ),
            "evidence": [],
        }
    result = _parse_answer(generated)

    if result["type"] == "navigate" and result["route"] not in ROUTE_ACCESS[role]:
        result = {
            "type": "abstain", "route": None,
            "reply": "Mình chưa xác định được màn hình phù hợp với quyền truy cập của bạn.",
        }
    evidence = []
    if index_ready and result["type"] in {"answer", "navigate"}:
        seen = set()
        for hit in hits:
            identity = (hit["source"], hit["page"])
            if identity not in seen:
                seen.add(identity)
                evidence.append({"source": hit["source"], "page": hit["page"]})
    result["evidence"] = evidence
    return result
