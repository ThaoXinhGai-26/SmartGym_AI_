const state = {
  user: null, view: "home", packages: [], members: [], cards: [], payments: [], trainers: [], publicStats: null,
  bookings: [], feedback: [], exercises: [], workouts: [], staff: [], overview: null, query: "",
  assistantPending: false, assistantSuggestionRole: null, assistantHasSent: false,
  passwordResetOtp: "", passwordResetEmail: "", passwordResetPhone: "", passwordResetComplete: false,
  registrationOtp: "", registrationEmail: "", registrationPhone: "",
  exerciseQuery: "", exerciseGroup: "Tất cả"
};
const roles = { member: "Hội viên", staff: "Nhân viên", manager: "Quản lý" };
const genderOptions = [["", "Chọn giới tính"], ["Nam", "Nam"], ["Nữ", "Nữ"], ["Khác", "Khác"]];
const amenities = ["Điểm cấp nước", "Phòng thay đồ", "Sự kiện đặc biệt", "Dịch vụ Wifi", "Lớp tập Cardio", "Quán cà phê / sảnh", "Huấn luyện viên cá nhân", "Lớp tập thể dục nhóm", "Đồ giải khát"];
const muscleGroups = ["Lưng", "Tim mạch", "Ngực", "Cẳng tay", "Cẳng chân", "Cổ", "Vai", "Bắp tay", "Bụng"];
const cardLockReasons = ["Vi phạm nội quy phòng tập", "Chưa thanh toán", "Gây mất trật tự", "Nguy cơ mất an toàn", "Khác"];
const assistantSuggestions = {
  member: [
    "Tôi muốn đăng ký gói tập",
    "Tôi muốn xem giá và thời hạn các gói",
    "Tôi muốn đặt lịch với huấn luyện viên",
    "Tôi xem ngày hết hạn thẻ ở đâu?",
    "Tôi muốn xem video hướng dẫn bài tập",
    "Tôi chưa biết nên tập gì"
  ],
  staff: [
    "Tôi muốn tìm hội viên",
    "Tôi cần tạo thẻ hội viên",
    "Tôi muốn xác nhận thanh toán tiền mặt",
    "Tôi muốn xử lý phản hồi của hội viên",
    "Tôi muốn xem lịch tập hôm nay",
    "Tôi muốn tạo kế hoạch tập"
  ],
  manager: [
    "Tôi muốn quản lý nhân sự",
    "Tôi muốn xem báo cáo doanh thu",
    "Tôi muốn quản lý các gói tập",
    "Tôi muốn xem lịch tập hôm nay",
    "Tôi muốn thêm huấn luyện viên",
    "Tôi muốn tạo kế hoạch tập"
  ]
};
const $ = selector => document.querySelector(selector);
const esc = value => String(value ?? "").replace(/[&<>"']/g, character => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[character]));
const money = value => Number(value || 0).toLocaleString("vi-VN") + "đ";
const dateText = value => value ? new Date(value + "T00:00:00").toLocaleDateString("vi-VN") : "—";
const localDateString = date => [
  date.getFullYear(),
  String(date.getMonth() + 1).padStart(2, "0"),
  String(date.getDate()).padStart(2, "0")
].join("-");
const today = () => localDateString(new Date());
const minimumAgeBirthdate = () => {
  const current = new Date();
  const year = current.getFullYear() - 13;
  const cutoff = new Date(year, current.getMonth(), current.getDate());
  if (cutoff.getMonth() !== current.getMonth()) cutoff.setDate(0);
  return localDateString(cutoff);
};
const addMonths = (value, months) => {
  const [year, month, day] = value.split("-").map(Number);
  const date = new Date(year, month - 1 + Number(months), 1);
  date.setDate(Math.min(day, new Date(date.getFullYear(), date.getMonth() + 1, 0).getDate()));
  return localDateString(date);
};
const cardStatus = card => card.locked
  ? card.lock_reason === "Chờ thanh toán" ? "Chờ thanh toán" : "Bị khóa"
  : card.expires_at < today() ? "Hết hạn" : "Còn hạn";
const tag = status => {
  const cls = ["Còn hạn", "Đã thanh toán", "Đã xử lý", "Đã xác nhận", "Hoàn thành"].includes(status)
    ? "ok" : ["Hết hạn", "Bị khóa", "Đã hủy"].includes(status) ? "error" : "warn";
  return `<span class="tag ${cls}">${esc(status)}</span>`;
};
const paymentDisplayStatus = payment =>
  payment.status === "Đã thanh toán" && !payment.staff_id ? "Chờ xác nhận" : payment.status;
const paymentNeedsConfirmation = payment =>
  !payment.staff_id && ["Chờ thanh toán", "Đã thanh toán"].includes(payment.status);
const button = (label, action, style = "secondary") =>
  `<button class="button ${style} small" onclick="${action}">${label}</button>`;

async function api(url, options = {}) {
  const response = await fetch(url, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options
  });
  const result = response.status === 204 ? {} : await response.json();
  if (!response.ok) throw new Error(result.error || `Yêu cầu thất bại (${response.status}).`);
  return result;
}

async function submitPasswordResetRequest(event) {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.currentTarget).entries());
  try {
    const result = await api("/api/forgot-password", { method: "POST", body: JSON.stringify(data) });
    state.passwordResetEmail = data.email;
    state.passwordResetPhone = data.phone;
    state.passwordResetOtp = result.demo_otp;
    state.passwordResetComplete = false;
    render();
  } catch (error) { toast(error.message, true); }
}

async function submitNewPassword(event) {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.currentTarget).entries());
  if (data.new_password !== data.confirm_password) {
    toast("Mật khẩu xác nhận không khớp.", true);
    return;
  }
  delete data.confirm_password;
  try {
    await api("/api/reset-password", { method: "POST", body: JSON.stringify(data) });
    state.passwordResetOtp = "";
    state.passwordResetComplete = true;
    render();
    toast("Đặt lại mật khẩu thành công.");
  } catch (error) { toast(error.message, true); }
}

async function submitRegistrationRequest(event) {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.currentTarget).entries());
  try {
    const result = await api("/api/register/request-otp", { method: "POST", body: JSON.stringify(data) });
    state.registrationOtp = result.demo_otp;
    state.registrationEmail = data.email;
    state.registrationPhone = data.phone;
    render();
  } catch (error) { toast(error.message, true); }
}

async function submitRegistrationOtp(event) {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.currentTarget).entries());
  try {
    await api("/api/register", { method: "POST", body: JSON.stringify(data) });
    state.registrationOtp = "";
    state.registrationEmail = "";
    state.registrationPhone = "";
    state.view = "home";
    await reload();
    render();
    toast("Đăng ký thành công.");
  } catch (error) { toast(error.message, true); }
}

function toast(message, failed = false) {
  const element = $("#toast");
  element.textContent = message;
  element.classList.toggle("error", failed);
  element.style.display = "block";
  clearTimeout(element.timer);
  element.timer = setTimeout(() => { element.style.display = "none"; }, 2800);
}

function closeModal() { $("#modal").classList.remove("open"); }
function showModal(html) {
  $("#modal-content").innerHTML = html;
  $("#modal").classList.add("open");
}

function formModal(title, fields, initial = {}, saveLabel = "Lưu", description = "", successMessage = "Đã lưu dữ liệu.") {
  showModal(`<h3>${esc(title)}</h3>${description ? `<p class="muted">${esc(description)}</p>` : ""}<form id="edit-form">
    <div class="form-grid">${fields.map(field => {
      const value = initial[field.key] ?? field.default ?? "";
      const required = field.required ? "required" : "";
      const options = field.options || [];
      let input;
      if (field.type === "select") {
        input = `<select name="${esc(field.key)}" ${required}>${options.map(option =>
          `<option value="${esc(option[0])}" ${String(option[0]) === String(value) ? "selected" : ""}>${esc(option[1])}</option>`
        ).join("")}</select>`;
      } else if (field.type === "checkboxes") {
        const selected = Array.isArray(value) ? value.map(String) : [];
        input = `<div class="grid">${options.map(option =>
          `<label class="tag"><input type="checkbox" name="${esc(field.key)}" value="${esc(option[0])}" ${selected.includes(String(option[0])) ? "checked" : ""}> ${esc(option[1])}</label>`
        ).join("")}</div>`;
      } else if (field.type === "textarea") {
        input = `<textarea name="${esc(field.key)}" ${required}>${esc(value)}</textarea>`;
      } else {
        const min = field.min === "today" ? today() : field.min;
        const max = field.max === "today" ? today() : field.max;
        input = `<input name="${esc(field.key)}" type="${esc(field.type || "text")}" value="${esc(value)}" ${required} ${min !== undefined ? `min="${esc(min)}"` : ""} ${max !== undefined ? `max="${esc(max)}"` : ""}>`;
      }
      return `<div style="${field.full ? "grid-column:1/-1" : ""}"><label>${esc(field.label)}${field.required ? " *" : ""}</label>${input}</div>`;
    }).join("")}</div><div class="modal-actions"><button type="button" class="button secondary" onclick="closeModal()">Hủy</button><button class="button">${esc(saveLabel)}</button></div>
  </form>`);
  $("#edit-form").onsubmit = async event => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget).entries());
    const invalidBirthdateField = fields.find(field =>
      field.key === "birthdate" &&
      data.birthdate &&
      (field.max === "today" ? data.birthdate > today() : field.max && data.birthdate > field.max)
    );
    if (invalidBirthdateField) {
      toast("Hội viên phải từ 13 tuổi trở lên mới được đăng ký tập.", true);
      return;
    }
    const endpoint = event.currentTarget.dataset.endpoint || "";
    const method = event.currentTarget.dataset.method || "POST";
    fields.filter(field => field.type === "checkboxes").forEach(field => {
      data[field.key] = new FormData(event.currentTarget).getAll(field.key);
    });
    try {
      const result = await api("/api" + endpoint, {
        method, body: JSON.stringify(data)
      });
      if (endpoint.startsWith("/exercises") && data.video_url &&
          (!result.item || !result.item.video_url ||
           youtubeEmbedUrl(result.item.video_url) !== youtubeEmbedUrl(data.video_url))) {
        throw new Error("Máy chủ chưa lưu được video. Hãy đóng ứng dụng và chạy lại run.bat, sau đó thêm liên kết lại.");
      }
      closeModal();
      toast(successMessage);
      await reload();
      render();
      if (result.item && result.item.invoice_number) printInvoice(result.item);
    } catch (error) { toast(error.message, true); }
  };
  return $("#edit-form");
}

async function reload() {
  const sessionResult = await api("/api/session");
  state.user = sessionResult.user;
  if (state.user && state.user.role === "member" && state.user.locked_cards && state.user.locked_cards.length) {
    state.packages = [];
    state.members = [];
    state.cards = [];
    state.payments = [];
    state.trainers = [];
    state.bookings = [];
    state.feedback = [];
    state.exercises = [];
    state.workouts = [];
    state.staff = [];
    state.overview = null;
    return;
  }
  if (!state.user) {
    state.members = [];
    state.cards = [];
    state.payments = [];
    state.trainers = [];
    state.bookings = [];
    state.feedback = [];
    state.exercises = [];
    state.workouts = [];
    state.staff = [];
    state.overview = null;
  }
  const tasks = [
    api("/api/packages").then(result => { state.packages = result.items; }),
    api("/api/public-stats").then(result => { state.publicStats = result.stats; })
  ];
  if (state.user) {
    tasks.push(
      api("/api/trainers").then(result => { state.trainers = result.items; }),
      api("/api/exercises").then(result => { state.exercises = result.items; })
    );
    tasks.push(api("/api/cards").then(result => { state.cards = result.items; }));
    tasks.push(api("/api/bookings").then(result => { state.bookings = result.items; }));
    tasks.push(api("/api/feedback").then(result => { state.feedback = result.items; }));
    tasks.push(api("/api/workout-plans").then(result => { state.workouts = result.items; }));
    tasks.push(api(state.user.role === "member" ? "/api/my-payments" : "/api/payments")
      .then(result => { state.payments = result.items; }));
    if (state.user.role !== "member") {
      tasks.push(api("/api/members").then(result => { state.members = result.items; }));
      tasks.push(api("/api/overview").then(result => { state.overview = result.stats; }));
    }
    if (state.user.role === "manager") {
      tasks.push(api("/api/staff").then(result => { state.staff = result.items; }));
    }
  }
  await Promise.all(tasks);
}

function navItems() {
  if (!state.user) return [["home", "🏠", "Trang chủ"], ["packages", "📦", "Gói tập"], ["login", "🔑", "Đăng nhập"], ["register", "📝", "Đăng ký"]];
  if (state.user.role === "member" && state.user.locked_cards && state.user.locked_cards.length) {
    return [["home", "🔒", "Thẻ bị khóa"]];
  }
  if (state.user.role === "member") return [
    ["home", "🏠", "Tổng quan"], ["packages", "📦", "Gói tập"], ["cards", "⏳", "Thẻ & thanh toán"],
    ["bookings", "📅", "Lịch tập"], ["trainers", "🧑‍🏫", "Huấn luyện viên"],
    ["feedback", "💬", "Phản hồi"], ["exercises", "🏃", "Bài tập"], ["profile", "👤", "Tài khoản"]
  ];
  return [
    ["home", "🏠", "Tổng quan"], ["members", "👥", "Hội viên"], ["cards", "💳", "Thẻ tập"],
    ["packages", "📦", "Gói tập"], ["payments", "💰", "Thanh toán"], ["bookings", "📅", "Lịch tập"],
    ["trainers", "🧑‍🏫", "Huấn luyện viên"], ["feedback", "📨", "Phản hồi"],
    ["reports", "📊", "Thống kê"], ["exercises", "🏃", "Bài tập"], ["workouts", "🛠️", "Kế hoạch tập"],
    ...(state.user.role === "manager" ? [["staff", "🛡️", "Nhân sự"]] : []), ["profile", "👤", "Tài khoản"]
  ];
}

function renderNav() {
  const items = navItems();
  $("#nav").innerHTML = items.map(([id, icon, label]) =>
    `<a class="${state.view === id ? "active" : ""}" onclick="go('${id}')"><span>${icon}</span>${label}</a>`
  ).join("");
  $("#topbar-auth").innerHTML = state.user
    ? button("Đăng xuất", "logout()")
    : button("Đăng nhập", "go('login')");
  $("#account").innerHTML = state.user
    ? `<div class="account-name">${esc(state.user.name)}</div><div class="account-role">${roles[state.user.role]}</div>`
    : `<div class="account-name">Chưa đăng nhập</div><div class="account-role">Ứng dụng quản lý phòng gym</div>`;
  const assistantAllowed = state.user && !(state.user.locked_cards && state.user.locked_cards.length);
  $("#assistant-toggle").hidden = !assistantAllowed;
  if (!assistantAllowed) $("#assistant-panel").hidden = true;
  const suggestionRole = assistantAllowed ? state.user.role : null;
  if (state.assistantSuggestionRole !== suggestionRole) {
    state.assistantSuggestionRole = suggestionRole;
    state.assistantHasSent = false;
    $("#assistant-suggestions").innerHTML = suggestionRole
      ? (assistantSuggestions[suggestionRole] || []).map(question =>
        `<button type="button" class="assistant-suggestion" data-question="${esc(question)}">${esc(question)}</button>`
      ).join("")
      : "";
    $("#assistant-suggestions").hidden = !suggestionRole || state.assistantHasSent;
  }
}

function appendAssistantMessage(role, message, evidence = [], route = null) {
  const log = $("#assistant-log");
  const citations = evidence.length
    ? `<div class="assistant-citations">Nguồn: ${evidence.map(item => `${esc(item.source)}${item.page ? `, trang ${esc(item.page)}` : ""}`).join(" · ")}</div>`
    : "";
  const action = route ? `<button class="button secondary small" type="button" onclick="go('${esc(route)});document.querySelector('#assistant-panel').hidden=true">Mở màn hình này</button>` : "";
  log.insertAdjacentHTML("beforeend", `<div class="assistant-message ${role === "user" ? "assistant-user" : "assistant-bot"}">${esc(message)}${citations}${action}</div>`);
  log.scrollTop = log.scrollHeight;
}

$("#assistant-toggle").addEventListener("click", () => {
  $("#assistant-panel").hidden = false;
  $("#assistant-input").focus();
});
$("#assistant-close").addEventListener("click", () => { $("#assistant-panel").hidden = true; });
$("#assistant-suggestions").addEventListener("click", event => {
  const suggestion = event.target.closest("[data-question]");
  if (!suggestion) return;
  $("#assistant-input").value = suggestion.dataset.question;
  $("#assistant-form").requestSubmit();
});
$("#assistant-input").addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    $("#assistant-form").requestSubmit();
  }
});
$("#assistant-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (state.assistantPending) return;
  const input = $("#assistant-input");
  const message = input.value.trim();
  if (!message) return;
  state.assistantPending = true;
  state.assistantHasSent = true;
  $("#assistant-suggestions").hidden = true;
  input.value = "";
  $("#assistant-send").disabled = true;
  appendAssistantMessage("user", message);
  const pending = document.createElement("div");
  pending.className = "assistant-message assistant-bot assistant-thinking";
  pending.textContent = "Đang tìm căn cứ và tạo câu trả lời…";
  $("#assistant-log").append(pending);
  $("#assistant-log").scrollTop = $("#assistant-log").scrollHeight;
  try {
    const result = await api("/api/assistant/chat", {
      method: "POST", body: JSON.stringify({ message })
    });
    appendAssistantMessage("assistant", result.reply, result.evidence || [], result.route);
  } catch (error) {
    appendAssistantMessage("assistant", error.message);
  } finally {
    pending.remove();
    state.assistantPending = false;
    $("#assistant-send").disabled = false;
    input.focus();
  }
});

async function go(view) {
  state.view = view;
  if (view === "forgot-password") {
    state.passwordResetOtp = "";
    state.passwordResetEmail = "";
    state.passwordResetPhone = "";
    state.passwordResetComplete = false;
  }
  if (view === "cards" && state.user && state.user.role === "member") {
    try { await reload(); }
    catch (error) { toast(error.message, true); }
  }
  render();
}

function header(title, action = "") {
  return `<div class="section-head"><h2>${title}</h2>${action}</div>`;
}

function table(headings, rows) {
  if (!rows.length) return `<div class="empty">Chưa có dữ liệu.</div>`;
  return `<div class="table-wrap"><table><thead><tr>${headings.map(item => `<th>${item}</th>`).join("")}</tr></thead><tbody>${rows.map(row =>
    `<tr>${row.map(cell => `<td>${cell ?? ""}</td>`).join("")}</tr>`
  ).join("")}</tbody></table></div>`;
}

function metric(value, label) {
  return `<div class="card metric"><small>${label}</small><strong>${value}</strong></div>`;
}

function homeView() {
  if (!state.user) return `<section class="hero"><div class="eyebrow">PHÒNG TẬP GYM CHUYÊN NGHIỆP</div><h1>Định hình cơ thể.<br>Nâng tầm phong độ.</h1><p>Quản lý hội viên, gói tập, lịch tập và thanh toán trong một nơi. Dữ liệu được lưu trên máy tính của bạn.</p><button class="button" onclick="go('register')">Đăng ký ngay</button> <button class="button secondary" onclick="go('login')">Đăng nhập</button></section>
    <div class="grid">${metric(`${state.publicStats?.members || 0}+`, "Hội viên")}${metric(state.publicStats?.trainers || 0, "Huấn luyện viên")}${metric(state.publicStats?.packages || 0, "Gói tập")}${metric("6h–22h", "Mở cửa mỗi ngày")}</div>
    <div class="grid">${[["🏋️","Thiết bị hiện đại"],["🧑‍🏫","HLV chuyên nghiệp"],["📅","Đặt lịch trực tuyến"],["💳","Thanh toán minh bạch"]].map(item => `<div class="card feature"><div class="feature-icon">${item[0]}</div><h3>${item[1]}</h3><span class="muted">Theo dõi và quản lý hoạt động tập luyện thuận tiện.</span></div>`).join("")}</div>${packagesView(false)}`;
  if (state.user.role === "member") {
    const cards = state.cards;
    return `<h2>Xin chào, ${esc(state.user.name)}</h2><div class="grid">${metric(cards.length, "Thẻ tập")}${metric(cards.filter(card => cardStatus(card) === "Còn hạn").length, "Thẻ còn hạn")}${metric(state.feedback.length, "Phản hồi đã gửi")}</div><div class="card"><h3>Thẻ tập của bạn</h3>${cardTable(cards, true)}</div><button class="button" onclick="go('packages')">Khám phá gói tập</button>`;
  }
  const stats = state.overview || {};
  return `${header("Tổng quan")}<div class="grid">${metric(stats.members || 0, "Hội viên")}${metric(stats.active_cards || 0, "Thẻ còn hạn")}${metric(money(stats.revenue), "Tổng doanh thu")}${metric(stats.open_feedback || 0, "Phản hồi chờ xử lý")}</div>
    <div class="card"><h3>Thẻ sắp hết hạn (7 ngày tới)</h3>${table(["Hội viên", "Gói tập", "Ngày hết hạn"], (stats.expiring_cards || []).map(card => [esc(card.member_name), esc(card.package_name), dateText(card.expires_at)]))}</div>
    <div class="card"><h3>Lịch tập hôm nay</h3>${table(["Giờ", "Hội viên", "HLV", "Nội dung", "Trạng thái"], (stats.today_bookings || []).map(booking => [booking.booking_time, esc(booking.member_name), esc(booking.trainer_name), esc(booking.note), tag(booking.status)]))}</div>`;
}

function packagesView(manage = state.user && state.user.role !== "member") {
  const actions = manage ? `<button class="button" onclick="packageForm()">+ Thêm gói tập</button>` : "";
  const packages = state.packages;
  if (manage) return `${header("Quản lý gói tập", actions)}<div class="card">${table(["Mã", "Tên gói", "Giá", "Thời hạn", "Mô tả", "Ưu đãi", "Thao tác"], packages.map(item => [
    item.id, esc(item.name), money(item.price), `${item.duration_months} tháng`, esc(item.description),
    (item.amenities || []).map(index => esc(amenities[index] || "Tiện ích phòng tập")).join(", ") || "—",
    `<div class="actions">${button("Sửa", `packageForm(${item.id})`)}${button("Xóa", `deleteItem('/api/packages/${item.id}')`, "danger")}</div>`
  ]))}</div>`;
  return `${header("Các gói tập")}<div class="grid">${packages.map((item, index) => {
    const alreadyHasPackage = state.user && state.user.role === "member" &&
      state.cards.some(card => card.package_id === item.id && card.expires_at >= today());
    const pendingPackage = state.user && state.user.role === "member" &&
      state.payments.some(payment => payment.package_id === item.id &&
        payment.payment_type === "Đăng ký" && !payment.staff_id &&
        ["Chờ thanh toán", "Đã thanh toán"].includes(payment.status));
    const packageAction = alreadyHasPackage
      ? `<button class="button secondary" disabled>Đã có gói này</button>`
      : pendingPackage
        ? `<button class="button secondary" disabled>Chờ xác nhận</button>`
      : `<button class="button" onclick="choosePackage(${item.id})">${state.user ? "Đăng ký / gia hạn" : "Đăng nhập để đăng ký"}</button>`;
    return `<article class="card package-card ${index === 1 ? "popular" : ""}"><h3>${index === 1 ? "💎 " : "🏋️ "}${esc(item.name)}</h3><div class="package-price">${money(item.price)} <small class="muted">/ ${item.duration_months} tháng</small></div><p class="muted">${esc(item.description)}</p><ul>${(item.amenities || []).map(i => `<li>${esc(amenities[i] || "Tiện ích phòng tập")}</li>`).join("")}</ul>${packageAction}</article>`;
  }).join("")}</div>`;
}

function cardTable(cards, member = false) {
  return table(["Mã thẻ", ...(member ? [] : ["Hội viên"]), "Gói", "Ngày cấp", "Hết hạn", "Trạng thái", ...(member ? [] : ["Lý do khóa"]), "Thao tác"],
    cards.map(card => [
      `T${String(card.id).padStart(3, "0")}`, ...(member ? [] : [esc(card.member_name)]), esc(card.package_name),
      dateText(card.issued_at), dateText(card.expires_at), tag(cardStatus(card)), ...(member ? [] : [esc(card.lock_reason || "—")]),
      member
        ? `<div class="actions">${button("Xem thẻ", `viewMembershipCard(${card.id})`)}${button("Gia hạn", `choosePackage(${card.package_id},${card.id})`)} ${card.workout_name ? `<span class="muted">${esc(card.workout_name)}</span>` : ""}</div>`
        : `<div class="actions">${button("Gia hạn", `extendCard(${card.id})`)}${button(card.locked ? "Mở khóa" : "Khóa", `toggleCard(${card.id},${card.locked ? "false" : "true"})`)}${button("Xóa", `deleteItem('/api/cards/${card.id}')`, "danger")}</div>`
    ]));
}

function viewMembershipCard(cardId) {
  const card = state.cards.find(item => item.id === cardId);
  if (!card) return toast("Không tìm thấy thẻ tập.", true);
  showModal(`<h3>Thẻ hội viên</h3>
    <div class="membership-card-preview">
      <div class="membership-card-brand">🏋️ GymMaster</div>
      <div class="membership-card-number">T${String(card.id).padStart(3, "0")}</div>
      <div class="membership-card-name">${esc(state.user.name)}</div>
      <div class="membership-card-package">${esc(card.package_name)}</div>
      <div class="membership-card-dates">
        <div><small>NGÀY CẤP</small><strong>${dateText(card.issued_at)}</strong></div>
        <div><small>CÓ HIỆU LỰC ĐẾN</small><strong>${dateText(card.expires_at)}</strong></div>
      </div>
    </div>
    <p style="margin-top:14px">Trạng thái: ${tag(cardStatus(card))}</p>
    <div class="modal-actions"><button class="button secondary" onclick="closeModal()">Đóng</button></div>`);
}

function membersView() {
  const rows = state.members.filter(member => !state.query || `${member.name} ${member.email} ${member.phone}`.toLowerCase().includes(state.query.toLowerCase()));
  return `${header("Quản lý hội viên", `<button class="button" onclick="memberForm()">+ Thêm hội viên</button>`)}
    <div class="toolbar"><input placeholder="Tìm tên, email hoặc số điện thoại..." oninput="filterQuery(this.value)" value="${esc(state.query)}"></div>
    <div class="card">${table(["Mã HV", "Họ tên", "Số điện thoại", "Email", "Giới tính", "Ngày sinh", "Địa chỉ", "Thẻ tập", "Thao tác"],
      rows.map(member => {
        const cards = state.cards.filter(card => card.member_id === member.id);
        return [`HV${String(member.id).padStart(3, "0")}`, esc(member.name), esc(member.phone), esc(member.email), esc(member.gender), dateText(member.birthdate), esc(member.address),
          cards.length ? cards.map(card => `${esc(card.package_name)} ${tag(cardStatus(card))}`).join(" ") : "Chưa có",
          `<div class="actions">${button("Sửa", `memberForm(${member.id})`)}${state.user.role === "manager" ? button("Xóa", `deleteItem('/api/members/${member.id}')`, "danger") : ""}</div>`];
      }))}</div>`;
}

function cardsView() {
  if (state.user.role === "member") {
    const pendingRegistration = state.payments.some(payment =>
      payment.payment_type === "Đăng ký" && !payment.staff_id &&
      ["Chờ thanh toán", "Đã thanh toán"].includes(payment.status)
    );
    return `${header("Thẻ & thanh toán")}${pendingRegistration ? `<p class="muted">Giao dịch đang chờ nhân viên xác nhận. Thẻ tập sẽ hiển thị tại đây sau khi được xác nhận.</p>` : ""}
  <div class="card">${cardTable(state.cards, true)}</div>
  <div class="card"><h3>Lịch sử thanh toán</h3>${table(["Mã", "Gói", "Ngày", "Tổng tiền", "Phương thức", "Trạng thái", "Hóa đơn"],
    state.payments.map(payment => [`TT${payment.id}`, esc(payment.package_name), dateText(payment.paid_at), money(payment.amount),
      esc(payment.method), tag(paymentDisplayStatus(payment)),
      payment.status === "Đã thanh toán" && payment.staff_id ? button("In hóa đơn", `printInvoice(${payment.id})`) : "—"]))}</div>`;
  }
  return `${header("Quản lý thẻ tập", `<button class="button" onclick="cardForm()">+ Tạo thẻ tập</button>`)}<div class="card">${cardTable(state.cards)}</div>`;
}

function paymentsView() {
  return `${header("Thanh toán & hóa đơn", `<button class="button" onclick="paymentForm()">+ Ghi nhận thanh toán</button>`)}
  <div class="card">${table(["Mã", "Hội viên", "Gói", "Ngày", "Tổng tiền", "Phương thức", "Trạng thái", "Thao tác"],
    state.payments.map(payment => [`TT${payment.id}`, esc(payment.member_name), esc(payment.package_name), dateText(payment.paid_at),
      money(payment.amount), esc(payment.method), tag(paymentDisplayStatus(payment)),
      `<div class="actions">${button("Hóa đơn", `printInvoice(${payment.id})`)}${paymentNeedsConfirmation(payment) ? button(payment.status === "Chờ thanh toán" ? "Xác nhận thu" : "Xác nhận giao dịch", `confirmPayment(${payment.id})`) : ""}${payment.status === "Đã thanh toán" ? button("Hủy", `cancelPayment(${payment.id})`, "danger") : ""}</div>`]))}</div>`;
}

function bookingsView() {
  const member = state.user.role === "member";
  return `${header(member ? "Đặt lịch tập" : "Quản lý lịch tập", `<button class="button" onclick="bookingForm()">+ ${member ? "Đặt lịch mới" : "Thêm lịch tập"}</button>`)}
    <div class="card">${table(["Mã", "Ngày", "Giờ", "Gói tập", ...(member ? [] : ["Hội viên"]), "HLV", "Nội dung", "Trạng thái", "Thao tác"],
      state.bookings.map(booking => [`L${booking.id}`, dateText(booking.booking_date), booking.booking_time,
        esc(booking.package_name || "—"),
        ...(member ? [] : [esc(booking.member_name)]), esc(booking.trainer_name), esc(booking.note), tag(booking.status),
        `<div class="actions">${booking.status === "Chờ xác nhận" ? (member ? button("Hủy", `cancelBooking(${booking.id})`, "danger") : button("Xác nhận", `setBooking(${booking.id},'Đã xác nhận')`)) : ""}
        ${!member && booking.status === "Đã xác nhận" ? button("Hoàn thành", `setBooking(${booking.id},'Hoàn thành')`) : ""}
        ${!member ? button("Xóa", `deleteItem('/api/bookings/${booking.id}')`, "danger") : ""}</div>`]))}</div>`;
}

function trainersView() {
  const canEdit = state.user && state.user.role === "manager";
  return `${header(canEdit ? "Quản lý huấn luyện viên" : "Huấn luyện viên", canEdit ? `<button class="button" onclick="trainerForm()">+ Thêm HLV</button>` : "")}
    <div class="grid">${state.trainers.map(trainer => `<div class="card"><h3>🧑‍🏫 ${esc(trainer.name)}</h3><p>${esc(trainer.specialty)}</p><div class="muted">${esc(trainer.schedule)}</div><div class="muted">${esc(trainer.phone)} · ${esc(trainer.email)}</div>${canEdit ? `<div class="actions" style="margin-top:12px">${button("Sửa", `trainerForm(${trainer.id})`)}${button("Xóa", `deleteItem('/api/trainers/${trainer.id}')`, "danger")}</div>` : ""}</div>`).join("")}</div>`;
}

function feedbackView() {
  const member = state.user.role === "member";
  const form = member ? `<div class="card"><h3>Gửi phản hồi / báo cáo</h3><button class="button" onclick="feedbackForm()">+ Tạo phản hồi</button></div>` : "";
  return `${header(member ? "Phản hồi của tôi" : "Phản hồi hội viên")}${form}<div class="card">${table(["Mã", ...(member ? [] : ["Hội viên"]), "Ngày gửi", "Loại", "Nội dung", "Trạng thái", "Phản hồi gửi hội viên", "Thao tác"],
    state.feedback.map(item => [`BC${item.id}`, ...(member ? [] : [esc(item.member_name)]), dateText(item.created_at), esc(item.category),
      esc(item.content), tag(item.status), item.response ? esc(item.response) : "Chưa có phản hồi",
      member ? "" : `<div class="actions">${button(item.status === "Đã xử lý" ? "Sửa phản hồi" : "Phản hồi & xử lý", `resolveFeedback(${item.id})`)}${button("Xóa", `deleteItem('/api/feedback/${item.id}')`, "danger")}</div>`]))}</div>`;
}

function exercisesView() {
  const canEdit = state.user && state.user.role !== "member";
  const groups = [...new Set(state.exercises.map(item => item.muscle_group))];
  const query = state.exerciseQuery.trim().toLowerCase();
  const visible = state.exercises.filter(item => {
    const matchesGroup = state.exerciseGroup === "Tất cả" || item.muscle_group === state.exerciseGroup;
    const matchesQuery = !query ||
      item.name.toLowerCase().includes(query) ||
      item.muscle_group.toLowerCase().includes(query) ||
      (item.instructions || "").toLowerCase().includes(query);
    return matchesGroup && matchesQuery;
  });
  const renderCard = item => `<div class="card exercise-card">${item.video_url
    ? `<div class="exercise-video"><iframe src="${youtubeEmbedUrl(item.video_url)}" title="Video hướng dẫn ${esc(item.name)}" loading="lazy" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>`
    : `<div class="exercise-video-empty">${canEdit ? "Chưa có video hướng dẫn. Hãy thêm liên kết YouTube." : "Video hướng dẫn chưa được cập nhật."}</div>`}${tag(item.muscle_group)}<h3 style="margin-top:10px">${esc(item.name)}</h3><p class="muted">${esc(item.instructions || "3 hiệp × 12 lần, nghỉ 60 giây giữa các hiệp.")}</p>${canEdit ? `<div class="actions">${button("Sửa", `exerciseForm(${item.id})`)}${button("Xóa", `deleteItem('/api/exercises/${item.id}')`, "danger")}</div>` : ""}</div>`;
  const content = state.exerciseGroup === "Tất cả"
    ? `<div class="grid">${visible.map(renderCard).join("")}</div>`
    : (() => {
        const items = visible.filter(item => item.muscle_group === state.exerciseGroup);
        return items.length
          ? `<section class="exercise-section"><div class="exercise-section-head"><h3>${esc(state.exerciseGroup)}</h3><span class="muted">${items.length} bài tập</span></div><div class="grid">${items.map(renderCard).join("")}</div></section>`
          : "";
      })();
  return `${header("Bài tập dành cho mục tiêu của bạn", canEdit ? `<button class="button" onclick="exerciseForm()">+ Thêm bài tập</button>` : "")}
    <div class="exercise-toolbar">
      <input id="exercise-search" type="search" placeholder="Tìm bài tập, nhóm cơ hoặc hướng dẫn..." value="${esc(state.exerciseQuery)}" oninput="setExerciseQuery(this.value)">
    </div>
    <div class="exercise-chips chips">
      ${["Tất cả", ...groups].map(group => `<button type="button" class="exercise-chip ${state.exerciseGroup === group ? "active" : ""}" onclick="setExerciseGroup('${esc(group)}')">${esc(group)}</button>`).join("")}
    </div>
    ${visible.length ? content : `<div class="card empty">Không tìm thấy bài tập phù hợp.</div>`}`;
}

function setExerciseGroup(group) {
  state.exerciseGroup = group;
  render();
}

function setExerciseQuery(query) {
  const cursor = query.length;
  state.exerciseQuery = query;
  render();
  const input = $("#exercise-search");
  if (input) {
    input.focus();
    input.setSelectionRange(cursor, cursor);
  }
}

function youtubeEmbedUrl(value) {
  const parsed = new URL(value);
  const videoId = ["youtu.be", "www.youtu.be"].includes(parsed.hostname)
    ? parsed.pathname.slice(1).split("/")[0]
    : parsed.searchParams.get("v") || parsed.pathname.match(/^\/(?:embed|shorts|live)\/([^/]+)/)?.[1];
  return `https://www.youtube-nocookie.com/embed/${encodeURIComponent(videoId || "")}`;
}

function workoutView() {
  return `${header("Kế hoạch tập", `<button class="button" onclick="workoutForm()">+ Tạo kế hoạch</button>`)}<div class="grid">${state.workouts.map(plan =>
    `<div class="card"><h3>${esc(plan.name)}</h3><p class="muted">${plan.personal_training_sessions} buổi PT · ${plan.group_classes} lớp nhóm · ${plan.duration_months} tháng</p><pre>${esc(plan.program)}</pre>${button("Xóa", `deleteItem('/api/workout-plans/${plan.id}')`, "danger")}</div>`
  ).join("")}</div>`;
}

function reportsView() {
  const revenue = state.payments.filter(payment => payment.status === "Đã thanh toán");
  const total = revenue.reduce((sum, payment) => sum + payment.amount, 0);
  const grouped = {};
  revenue.forEach(payment => {
    const month = payment.paid_at.slice(0, 7);
    grouped[month] = (grouped[month] || 0) + payment.amount;
  });
  return `${header("Báo cáo thống kê")}<div class="grid">${metric(money(total), "Doanh thu đã thanh toán")}${metric(revenue.length, "Giao dịch thành công")}${metric(state.cards.filter(card => cardStatus(card) === "Còn hạn").length, "Thẻ đang hoạt động")}${metric(state.feedback.length, "Phản hồi")}</div>
    <div class="card"><h3>Doanh thu theo tháng</h3>${table(["Tháng", "Doanh thu"], Object.entries(grouped).sort().reverse().map(([month, amount]) => [month, money(amount)]))}</div>
    <div class="card"><h3>Tình trạng thẻ</h3>${table(["Hội viên", "Gói", "Hết hạn", "Trạng thái"], state.cards.map(card => [esc(card.member_name), esc(card.package_name), dateText(card.expires_at), tag(cardStatus(card))]))}</div>`;
}

function staffView() {
  return `${header("Quản lý nhân sự", `<button class="button" onclick="staffForm()">+ Thêm nhân viên</button>`)}<div class="card">${table(["Mã", "Họ tên", "Chức vụ", "Vai trò", "SĐT", "Email", "Địa chỉ", "Trạng thái", "Thao tác"],
    state.staff.map(user => [`NV${user.id}`, esc(user.name), esc(user.position), roles[user.role], esc(user.phone), esc(user.email), esc(user.address),
      tag(user.active ? "Hoạt động" : "Bị khóa"), `<div class="actions">${button("Sửa", `staffForm(${user.id})`)}${button(user.active ? "Vô hiệu hóa" : "Kích hoạt", `toggleStaff(${user.id},${user.active ? "false" : "true"})`)}${button("Xóa", `deleteItem('/api/staff/${user.id}')`, "danger")}</div>`]))}</div>`;
}

function loginView() {
  return `<div class="card login-card"><h2>Đăng nhập</h2><form onsubmit="login(event)"><label>Email</label><input name="email" type="email" value="nguoitap@gym.vn" required><label>Mật khẩu</label><input name="password" type="password" value="123456" required><p style="text-align:right;margin:8px 0"><a href="#" onclick="event.preventDefault();go('forgot-password')">Quên mật khẩu?</a></p><button class="button full">Đăng nhập</button></form>
  <div class="demo"><b>Tài khoản demo (mật khẩu 123456)</b><br>nguoitap@gym.vn — Hội viên<br>nhanvien@gym.vn — Nhân viên<br>quanly@gym.vn — Quản lý</div></div>`;
}

function forgotPasswordView() {
  if (state.passwordResetComplete) {
    return `<div class="card login-card"><h2>Đã đổi mật khẩu</h2><p>Bạn có thể đăng nhập bằng mật khẩu mới.</p><button class="button full" onclick="go('login')">Quay lại đăng nhập</button></div>`;
  }
  if (state.passwordResetOtp) {
    return `<div class="card login-card"><h2>Nhập mã OTP</h2><p class="muted">Mã OTP mô phỏng được gửi đến số điện thoại ${esc(state.passwordResetPhone)}. Mã có hiệu lực trong 5 phút.</p><div class="demo"><b>SMS mô phỏng</b><br>Mã OTP của bạn: <strong>${esc(state.passwordResetOtp)}</strong><br><small>Chế độ demo: mã hiển thị tại đây, chưa gửi SMS thật.</small></div>
      <form id="reset-password-form"><input type="hidden" name="email" value="${esc(state.passwordResetEmail)}"><input type="hidden" name="phone" value="${esc(state.passwordResetPhone)}"><label>Mã OTP 6 số</label><input name="otp" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" required><label>Mật khẩu mới (ít nhất 6 ký tự)</label><input name="new_password" type="password" minlength="6" required><label>Nhập lại mật khẩu mới</label><input name="confirm_password" type="password" minlength="6" required><br><br><button class="button full">Xác nhận đổi mật khẩu</button></form>
      <p style="text-align:center;margin:14px 0 0"><a href="#" onclick="event.preventDefault();go('forgot-password')">Gửi mã khác</a></p></div>`;
  }
  return `<div class="card login-card"><h2>Quên mật khẩu?</h2><p class="muted">Nhập email và số điện thoại đã đăng ký để nhận mã OTP mô phỏng, sau đó tự đặt mật khẩu mới.</p><form id="forgot-password-form"><label>Email</label><input name="email" type="email" required><label>Số điện thoại</label><input name="phone" type="tel" required><br><br><button class="button full">Gửi mã OTP</button></form><p style="text-align:center;margin:14px 0 0"><a href="#" onclick="event.preventDefault();go('login')">Quay lại đăng nhập</a></p></div>`;
}

function registerView() {
  if (state.registrationOtp) {
    return `<div class="card login-card"><h2>Xác thực đăng ký</h2><p class="muted">Mã OTP mô phỏng được gửi đến số điện thoại ${esc(state.registrationPhone)}. Mã có hiệu lực trong 5 phút.</p><div class="demo"><b>SMS mô phỏng</b><br>Mã OTP của bạn: <strong>${esc(state.registrationOtp)}</strong><br><small>Chế độ demo: mã hiển thị tại đây, chưa gửi SMS thật.</small></div>
      <form id="registration-otp-form"><input type="hidden" name="email" value="${esc(state.registrationEmail)}"><input type="hidden" name="phone" value="${esc(state.registrationPhone)}"><label>Mã OTP 6 số</label><input name="otp" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" required><br><br><button class="button full">Xác nhận đăng ký</button></form>
      <p style="text-align:center;margin:14px 0 0"><a href="#" onclick="event.preventDefault();state.registrationOtp='';render()">Quay lại</a></p></div>`;
  }
  return `<div class="card login-card"><h2>Tạo tài khoản hội viên</h2><form id="registration-request-form"><label>Họ tên</label><input name="name" required><label>Email</label><input name="email" type="email" required><label>Số điện thoại</label><input name="phone" required><label>Ngày sinh</label><input name="birthdate" type="date" max="${minimumAgeBirthdate()}" required><label>Mật khẩu (ít nhất 6 ký tự)</label><input name="password" type="password" minlength="6" required><label>Giới tính</label><select name="gender" required>${genderOptions.map(([value, label]) => `<option value="${esc(value)}">${esc(label)}</option>`).join("")}</select><label>Địa chỉ</label><input name="address"><br><br><button class="button full">Gửi mã OTP</button></form></div>`;
}

function profileView() {
  return `${header("Thông tin tài khoản")}<div class="card"><form id="profile-form" class="form-grid">
    ${[
      ["name", "Họ tên", "text"], ["email", "Email", "email"], ["phone", "Số điện thoại", "text"],
      ["birthdate", "Ngày sinh", "date"], ["gender", "Giới tính", "select"], ["address", "Địa chỉ", "text"]
    ].map(([key, label, type]) => {
      const value = state.user[key] || "";
      const input = type === "select"
        ? `<select name="${key}">${genderOptions.map(([optionValue, optionLabel]) => `<option value="${esc(optionValue)}" ${optionValue === value ? "selected" : ""}>${esc(optionLabel)}</option>`).join("")}</select>`
        : `<input name="${key}" type="${type}" value="${esc(value)}" ${key === "birthdate" ? `max="${minimumAgeBirthdate()}" required` : ""} ${["name", "email", "phone"].includes(key) ? "required" : ""}>`;
      return `<div><label>${label}</label>${input}</div>`;
    }).join("")}
    <div class="actions" style="grid-column:1/-1;margin-top:12px"><button class="button">Cập nhật</button><button type="button" class="button secondary" onclick="passwordForm()">Đổi mật khẩu</button></div></form></div>`;
}

function render() {
  renderNav();
  if (state.user && state.user.role === "member" && state.user.locked_cards && state.user.locked_cards.length) {
    state.view = "home";
    $("#page-title").textContent = "Thẻ bị khóa";
    $("#content").innerHTML = `${header("Tài khoản đang bị hạn chế")}<div class="card lock-notice">
      <p>Thẻ tập bị khóa nên bạn tạm thời không thể sử dụng các chức năng khác.</p>
      ${state.user.locked_cards.map(card => `<div class="lock-notice-item"><h3>Thẻ T${String(card.id).padStart(3, "0")} · ${esc(card.package_name)}</h3>
        <p><strong>Lý do:</strong> ${esc(card.lock_reason || "Chưa ghi nhận")}</p>
        <p class="muted">Thẻ sẽ tự động bị xóa sau 7 ngày kể từ ngày khóa.</p></div>`).join("")}
      <p class="muted">Nếu bạn cho rằng đây là nhầm lẫn, vui lòng liên hệ nhân viên phòng tập.</p>
    </div>`;
    return;
  }
  const labels = Object.fromEntries(navItems().map(item => [item[0], item[2]]));
  $("#page-title").textContent = labels[state.view] || "GymMaster";
  const views = {
    home: homeView, packages: () => packagesView(), members: membersView, cards: cardsView,
    payments: paymentsView, bookings: bookingsView, trainers: trainersView, feedback: feedbackView,
    exercises: exercisesView, workouts: workoutView, reports: reportsView, staff: staffView,
    login: loginView, register: registerView, profile: profileView,
    "forgot-password": forgotPasswordView
  };
  if (!views[state.view] || (!state.user && !["home", "packages", "login", "register", "forgot-password"].includes(state.view))) {
    state.view = state.user ? "home" : "login";
    return render();
  }
  $("#content").innerHTML = views[state.view]();
  if ($("#profile-form")) $("#profile-form").onsubmit = saveProfile;
  if ($("#forgot-password-form")) $("#forgot-password-form").onsubmit = submitPasswordResetRequest;
  if ($("#reset-password-form")) $("#reset-password-form").onsubmit = submitNewPassword;
  if ($("#registration-request-form")) $("#registration-request-form").onsubmit = submitRegistrationRequest;
  if ($("#registration-otp-form")) $("#registration-otp-form").onsubmit = submitRegistrationOtp;
  if (state.view === "home" && !state.user) state.members = state.members || [];
}

function filterQuery(query) {
  const cursor = query.length;
  state.query = query;
  render();
  const input = $("#content input[placeholder^='Tìm tên']");
  if (input) { input.focus(); input.setSelectionRange(cursor, cursor); }
}

async function perform(action, message = "Đã cập nhật.") {
  try {
    await action();
    await reload();
    render();
    if (message) toast(message);
  } catch (error) { toast(error.message, true); }
}

async function login(event) {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.currentTarget).entries());
  await perform(async () => { await api("/api/login", { method: "POST", body: JSON.stringify(data) }); state.view = "home"; }, "Đăng nhập thành công.");
}
async function logout() {
  await perform(async () => { await api("/api/logout", { method: "POST", body: "{}" }); state.view = "home"; }, "Đã đăng xuất.");
}
async function saveProfile(event) {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.currentTarget).entries());
  await perform(async () => { await api("/api/profile", { method: "PUT", body: JSON.stringify(data) }); }, "Đã cập nhật hồ sơ.");
}

function packageForm(id) {
  const item = id ? state.packages.find(value => value.id === id) : {};
  const form = formModal(id ? "Sửa gói tập" : "Thêm gói tập", [
    { key: "name", label: "Tên gói", required: true }, { key: "price", label: "Giá (đ)", type: "number", min: 0, required: true },
    { key: "duration_months", label: "Thời hạn (tháng)", type: "number", min: 1, required: true },
    { key: "description", label: "Mô tả", type: "textarea", full: true },
    { key: "amenities", label: "Tiện ích", type: "checkboxes", options: amenities.map((name, index) => [index, name]), full: true }
  ], item ? { ...item, amenities: (item.amenities || []).map(String) } : { amenities: [] }, "Lưu");
  form.dataset.endpoint = `/packages${id ? `/${id}` : ""}`;
  $("#edit-form").dataset.method = id ? "PUT" : "POST";
}

function memberForm(id) {
  const item = id ? state.members.find(value => value.id === id) : {};
  const form = formModal(id ? "Sửa hội viên" : "Thêm hội viên", [
    { key: "name", label: "Họ tên", required: true }, { key: "phone", label: "Số điện thoại", required: true },
    { key: "email", label: "Email", type: "email", required: true }, { key: "birthdate", label: "Ngày sinh", type: "date", max: minimumAgeBirthdate(), required: true },
    { key: "gender", label: "Giới tính", type: "select", options: [["", "Chọn"], ["Nam", "Nam"], ["Nữ", "Nữ"]] },
    { key: "address", label: "Địa chỉ" }
  ], item);
  form.dataset.endpoint = `/members${id ? `/${id}` : ""}`;
  form.dataset.method = id ? "PUT" : "POST";
}

function cardForm() {
  const members = state.members.filter(item => item.role === "member");
  const form = formModal("Tạo thẻ tập", [
    { key: "member_id", label: "Hội viên", type: "select", required: true, options: members.map(item => [item.id, item.name]) },
    { key: "package_id", label: "Gói tập", type: "select", required: true, options: state.packages.map(item => [item.id, item.name]) },
    { key: "issued_at", label: "Ngày cấp", type: "date", required: true, default: today() },
    { key: "expires_at", label: "Ngày hết hạn", type: "date", required: true, default: addMonths(today(), 1) },
    { key: "workout_plan_id", label: "Kế hoạch đi kèm", type: "select", options: [["", "Không có"], ...state.workouts.map(item => [item.id, item.name])] }
  ]);
  form.dataset.endpoint = "/cards";
}

function paymentForm() {
  const form = formModal("Ghi nhận thanh toán", [
    { key: "card_id", label: "Thẻ tập", type: "select", required: true,
      options: state.cards.map(card => [card.id, `T${card.id} · ${card.member_name} · ${card.package_name}`]) },
    { key: "payment_type", label: "Loại giao dịch", type: "select", options: [["Đăng ký", "Đăng ký"], ["Gia hạn", "Gia hạn"]] },
    { key: "method", label: "Phương thức", type: "select", options: [["Tiền mặt", "Tiền mặt"], ["Chuyển khoản", "Chuyển khoản"], ["Thẻ", "Thẻ"]] }
  ]);
  form.dataset.endpoint = "/payments";
}

function trainerForm(id) {
  const item = id ? state.trainers.find(value => value.id === id) : {};
  const form = formModal(id ? "Sửa huấn luyện viên" : "Thêm huấn luyện viên", [
    { key: "name", label: "Họ tên", required: true }, { key: "specialty", label: "Chuyên môn", required: true },
    { key: "schedule", label: "Lịch làm việc", required: true }, { key: "phone", label: "Số điện thoại", required: true },
    { key: "email", label: "Email", type: "email", required: true }
  ], item);
  form.dataset.endpoint = `/trainers${id ? `/${id}` : ""}`;
  form.dataset.method = id ? "PUT" : "POST";
}

function bookingForm() {
  const isMember = state.user.role === "member";
  const members = state.members.filter(item => item.role === "member");
  const activeCards = state.cards.filter(card => !card.locked && card.expires_at >= today());
  const memberPackages = memberId => [...new Map(activeCards
    .filter(card => card.member_id === Number(memberId))
    .map(card => [card.package_id, [card.package_id, card.package_name]])).values()];
  const packageOptions = isMember
    ? [...new Map(activeCards
      .filter(card => card.member_id === state.user.id && (
        card.staff_id || state.payments.some(payment =>
          payment.card_id === card.id && payment.payment_type === "Đăng ký"
          && payment.status === "Đã thanh toán" && payment.staff_id
        )
      ))
      .map(card => [card.package_id, [card.package_id, card.package_name]])).values()]
    : [];
  const allBookingTimes = ["06:00","07:30","09:00","10:30","13:30","15:00","17:00","18:30","20:00","21:00"];
  const trainerNameById = Object.fromEntries(state.trainers.map(trainer => [trainer.id, trainer]));
  const clockMinutes = value => {
    const [hour, minute] = value.split(":").map(Number);
    return hour * 60 + minute;
  };
  const scheduleRanges = schedule => {
    const text = (schedule || "").toLowerCase().replace(/[–—]/g, "-");
    if (text.includes("cả ngày") || text.includes("toàn ngày")) return [[360, 1260]];
    const rangeMatches = [...text.matchAll(/(\d{1,2}(?:[:.]\d{2}|h(?:\s*\d{2})?)?)\s*-\s*(\d{1,2}(?:[:.]\d{2}|h(?:\s*\d{2})?)?)?/gi)];
    const ranges = rangeMatches.map(match => {
      const parseClock = value => {
        if (!value) return null;
        const normalized = value.replace(".", ":").trim();
        if (/h/i.test(normalized)) {
          const hourMinute = normalized.match(/^(\d{1,2})h(?:\s*(\d{2}))?$/i);
          if (!hourMinute) return null;
          return Number(hourMinute[1]) * 60 + Number(hourMinute[2] || 0);
        }
        const colon = normalized.match(/^(\d{1,2})(?::(\d{2}))?$/);
        if (!colon) return null;
        const hour = Number(colon[1]);
        const minute = Number(colon[2] || 0);
        return hour * 60 + minute;
      };
      return [parseClock(match[1]), parseClock(match[2])];
    }).filter(range => range[0] !== null && range[1] !== null);
    if (ranges.length) return ranges;
    if (text.includes("sáng")) return [[360, 720]];
    if (text.includes("chiều")) return [[780, 1260]];
    if (text.includes("tối")) return [[1020, 1260]];
    return [];
  };
  const availableTimes = trainerId => {
    const trainer = trainerNameById[Number(trainerId)];
    if (!trainer) return [];
    const ranges = scheduleRanges(trainer.schedule);
    return allBookingTimes.filter(time => {
      const minutes = clockMinutes(time);
      return ranges.some(([start, end]) => minutes >= start && minutes <= end);
    });
  };
  const form = formModal("Đặt lịch tập", [
    ...(!isMember ? [{ key: "member_id", label: "Hội viên", type: "select", required: true, options: members.map(item => [item.id, item.name]) }] : []),
    { key: "package_id", label: "Gói tập", type: "select", required: true, options: packageOptions },
    { key: "trainer_id", label: "Huấn luyện viên", type: "select", required: true, options: state.trainers.map(item => [item.id, `${item.name} · ${item.specialty}`]) },
    { key: "booking_date", label: "Ngày tập", type: "date", required: true, default: today() },
    { key: "booking_time", label: "Khung giờ", type: "select", options: allBookingTimes.map(value => [value, value]) },
    { key: "note", label: "Nội dung / ghi chú", type: "textarea", full: true }
  ], {}, "Đặt lịch", isMember
    ? "Chọn gói tập còn hạn đã được nhân viên xác nhận."
    : "Chọn gói tập mà hội viên đã đăng ký.");
  form.dataset.endpoint = "/bookings";
  const trainerSelect = $("#edit-form [name='trainer_id']");
  const timeSelect = $("#edit-form [name='booking_time']");
  const updateTimes = () => {
    const selectedTime = timeSelect.value;
    const times = availableTimes(trainerSelect.value);
    timeSelect.innerHTML = times.map(value =>
      `<option value="${esc(value)}">${esc(value)}</option>`
    ).join("");
    if (times.includes(selectedTime)) timeSelect.value = selectedTime;
  };
  trainerSelect.addEventListener("change", updateTimes);
  updateTimes();
  if (!isMember) {
    const memberSelect = $("#edit-form [name='member_id']");
    const packageSelect = $("#edit-form [name='package_id']");
    const updatePackages = () => {
      const selectedPackage = packageSelect.value;
      const options = memberPackages(memberSelect.value);
      packageSelect.innerHTML = options.map(([id, name]) =>
        `<option value="${esc(id)}">${esc(name)}</option>`
      ).join("");
      if (options.some(([id]) => String(id) === selectedPackage)) packageSelect.value = selectedPackage;
    };
    memberSelect.addEventListener("change", updatePackages);
    updatePackages();
  }
}

function feedbackForm() {
  const registeredPackageOptions = [...new Map(
    state.cards
      .filter(card => card.member_id === state.user.id)
      .map(card => [card.package_id, [card.package_id, card.package_name]])
  ).values()];
  const form = formModal("Gửi phản hồi dịch vụ", [
    { key: "package_id", label: "Gói tập", type: "select", options: [["", "Không liên quan"], ...registeredPackageOptions] },
    { key: "category", label: "Loại vấn đề", type: "select", required: true, options: ["Thiết bị hỏng", "Chất lượng dịch vụ", "Gói tập", "Khác"].map(value => [value, value]) },
    { key: "content", label: "Nội dung phản hồi", type: "textarea", required: true, full: true }
  ]);
  form.dataset.endpoint = "/feedback";
}

function exerciseForm(id) {
  const item = id ? state.exercises.find(value => value.id === id) : {};
  const form = formModal(id ? "Sửa bài tập" : "Thêm bài tập", [
    { key: "name", label: "Tên bài tập", required: true },
    { key: "muscle_group", label: "Nhóm cơ", type: "select", options: muscleGroups.map(value => [value, value]) },
    { key: "instructions", label: "Mô tả / hướng dẫn", type: "textarea", full: true },
    { key: "video_url", label: "Liên kết video YouTube", type: "url", full: true }
  ], item);
  form.dataset.endpoint = `/exercises${id ? `/${id}` : ""}`;
  form.dataset.method = id ? "PUT" : "POST";
}

function workoutForm() {
  const form = formModal("Tạo kế hoạch tập", [
    { key: "name", label: "Tên kế hoạch", required: true },
    { key: "personal_training_sessions", label: "Số buổi PT", type: "number", min: 0, default: 0 },
    { key: "duration_months", label: "Thời lượng (tháng)", type: "number", min: 1, required: true, default: 1 },
    { key: "group_classes", label: "Lớp nhóm", type: "select", options: [["Không", "Không"], ["Có", "Có"]] },
    { key: "program", label: "Chương trình tập", type: "textarea", required: true, full: true }
  ]);
  form.dataset.endpoint = "/workout-plans";
}

function staffForm(id) {
  const item = id ? state.staff.find(value => value.id === id) : {};
  const form = formModal("Nhân sự", [
    { key: "name", label: "Họ tên", required: true }, { key: "position", label: "Chức vụ", required: true },
    { key: "role", label: "Vai trò", type: "select", options: [["staff", "Nhân viên"], ["manager", "Quản lý"]] },
    { key: "phone", label: "Số điện thoại", required: true }, { key: "email", label: "Email", type: "email", required: true },
    { key: "gender", label: "Giới tính", type: "select", options: genderOptions }, { key: "birthdate", label: "Ngày sinh", type: "date" },
    { key: "address", label: "Địa chỉ" }
  ], item);
  form.dataset.endpoint = id ? `/staff/${id}` : "/staff";
  form.dataset.method = id ? "PUT" : "POST";
}

function passwordForm() {
  showModal(`<h3>Đổi mật khẩu</h3><form id="password-form"><label>Mật khẩu hiện tại</label><input name="current_password" type="password" required><label>Mật khẩu mới</label><input name="new_password" type="password" minlength="6" required><div class="modal-actions"><button type="button" class="button secondary" onclick="closeModal()">Hủy</button><button class="button">Cập nhật</button></div></form>`);
  $("#password-form").onsubmit = async event => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget).entries());
    try {
      await api("/api/change-password", { method: "POST", body: JSON.stringify(data) });
      closeModal(); toast("Đã đổi mật khẩu.");
    } catch (error) { toast(error.message, true); }
  };
}

async function choosePackage(packageId, cardId = null) {
  const item = state.packages.find(value => value.id === packageId);
  showModal(`<h3>${cardId ? "Gia hạn" : "Đăng ký"} ${esc(item.name)}</h3><p>${money(item.price)} · ${item.duration_months} tháng</p>
    <p class="muted">Thanh toán trong ứng dụng là mô phỏng; không nhập hoặc gửi thông tin thẻ thật.</p>
    <label>Phương thức thanh toán</label><select id="checkout-method"><option value="qr">Chuyển khoản (mô phỏng)</option><option value="card">Thẻ (mô phỏng)</option><option value="momo">Ví điện tử (mô phỏng)</option><option value="cash">Tiền mặt tại quầy</option></select>
    <div class="modal-actions"><button class="button secondary" onclick="closeModal()">Hủy</button><button class="button" onclick="checkout(${packageId},${cardId || "null"})">Xác nhận</button></div>`);
}

async function checkout(packageId, cardId) {
  await perform(async () => {
    const method = $("#checkout-method").value;
    await api("/api/checkout", { method: "POST", body: JSON.stringify({ package_id: packageId, card_id: cardId, method }) });
    closeModal();
    state.view = "cards";
  }, "Đã ghi nhận yêu cầu thanh toán.");
}

async function extendCard(id) {
  await perform(async () => { await api(`/api/cards/${id}`, { method: "PUT", body: JSON.stringify({ action: "extend" }) }); }, "Đã gia hạn thẻ.");
}
async function toggleCard(id, locked) {
  if (locked) {
    const form = formModal(`Xác nhận khóa thẻ T${String(id).padStart(3, "0")}`, [
      { key: "lock_reason", label: "Lý do khóa", type: "select", required: true,
        options: cardLockReasons.map(reason => [reason, reason]) },
      { key: "lock_note", label: "Ghi chú thêm (bắt buộc nếu chọn Khác)", type: "textarea", full: true }
    ], {}, "Khóa thẻ",
      "Hội viên sẽ bị hạn chế sử dụng ứng dụng. Thẻ và các giao dịch liên quan sẽ tự động bị xóa sau 7 ngày nếu không được mở khóa.",
      "Đã khóa thẻ; thẻ sẽ tự xóa sau 7 ngày nếu không mở khóa.");
    form.dataset.endpoint = `/cards/${id}`;
    form.dataset.method = "PUT";
    return;
  }
  if (!confirm("Bạn chắc chắn muốn mở khóa thẻ này?")) return;
  await perform(async () => {
    await api(`/api/cards/${id}`, { method: "PUT", body: JSON.stringify({ locked: false }) });
  }, "Đã mở khóa thẻ.");
}
async function toggleStaff(id, active) {
  await perform(async () => { await api(`/api/staff/${id}`, { method: "PUT", body: JSON.stringify({ active: active === "true" }) }); }, "Đã cập nhật nhân sự.");
}
async function setBooking(id, status) {
  await perform(async () => { await api(`/api/bookings/${id}`, { method: "PUT", body: JSON.stringify({ status }) }); }, "Đã cập nhật lịch.");
}
async function cancelBooking(id) {
  await perform(async () => { await api(`/api/bookings/${id}`, { method: "PUT", body: JSON.stringify({ status: "Đã hủy" }) }); }, "Đã hủy lịch tập.");
}
function resolveFeedback(id) {
  const item = state.feedback.find(value => value.id === id);
  const form = formModal("Phản hồi hội viên", [
    { key: "response", label: "Nội dung gửi hội viên", type: "textarea", required: true, full: true }
  ], {
    response: item.response || "Cảm ơn bạn đã gửi phản hồi. GymMaster đã tiếp nhận và khắc phục vấn đề. Chúng tôi rất mong tiếp tục nhận được góp ý từ bạn."
  }, "Gửi phản hồi");
  form.dataset.endpoint = `/feedback/${id}`;
  form.dataset.method = "PUT";
}
async function confirmPayment(id) {
  await perform(async () => { await api(`/api/payments/${id}`, { method: "PUT", body: "{}" }); }, "Đã xác nhận thanh toán.");
}
async function cancelPayment(id) {
  if (!confirm("Hủy giao dịch này?")) return;
  await perform(async () => { await api(`/api/payments/${id}`, { method: "DELETE" }); }, "Đã hủy giao dịch.");
}
async function deleteItem(url) {
  if (!confirm("Bạn chắc chắn muốn xóa dữ liệu này?")) return;
  await perform(async () => { await api(url, { method: "DELETE" }); }, "Đã xóa dữ liệu.");
}

function printInvoice(idOrPayment) {
  const payment = typeof idOrPayment === "object" ? idOrPayment : state.payments.find(item => item.id === idOrPayment);
  if (!payment) return toast("Không tìm thấy hóa đơn.", true);
  const win = window.open("", "_blank", "width=720,height=700");
  if (!win) return toast("Trình duyệt đã chặn cửa sổ in hóa đơn.", true);
  win.document.write(`<html lang="vi"><head><title>Hóa đơn ${esc(payment.invoice_number)}</title><style>body{font:15px Arial;padding:35px;color:#222}h1{text-align:center}table{width:100%;border-collapse:collapse;margin-top:25px}td{padding:12px;border-bottom:1px solid #ddd}td:first-child{color:#666;width:40%}</style></head><body><h1>HÓA ĐƠN THANH TOÁN</h1><p style="text-align:center">GymMaster · ${esc(payment.invoice_number)}</p><table>
    <tr><td>Hội viên</td><td>${esc(payment.member_name || "Hội viên")}</td></tr><tr><td>Gói tập</td><td>${esc(payment.package_name || "Gói tập")}</td></tr><tr><td>Ngày thanh toán</td><td>${dateText(payment.paid_at)}</td></tr>
    <tr><td>Phương thức</td><td>${esc(payment.method)}</td></tr><tr><td>Trạng thái</td><td>${esc(payment.status)}</td></tr><tr><td><b>Tổng tiền</b></td><td><b>${money(payment.amount)}</b></td></tr></table><script>window.onload=()=>window.print()<\/script></body></html>`);
  win.document.close();
}

function toggleTheme() { document.body.classList.toggle("dark"); }

(async function start() {
  try {
    await reload();
    render();
  } catch (error) {
    $("#content").innerHTML = `<div class="card"><h2>Không thể kết nối máy chủ</h2><p>${esc(error.message)}</p><p>Hãy chạy <code>run.bat</code> trong thư mục GymMaster_App rồi tải lại trang.</p></div>`;
  }
})();
