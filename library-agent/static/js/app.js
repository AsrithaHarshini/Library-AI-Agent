/**
 * app.js — SmartLib AI · Library Agent Frontend
 * ChatGPT-style UI + Dashboard + Search + My Books + Profile
 */

"use strict";

// ─────────────────────────────────────────────────────────────
// State
// ─────────────────────────────────────────────────────────────
const API = "";            // same origin — Flask serves frontend
let   authToken  = localStorage.getItem("smartlib_token") || null;
let   currentUser = JSON.parse(localStorage.getItem("smartlib_user") || "null");
let   chatSessionToken = localStorage.getItem("smartlib_chat_session") || null;
let   currentPage = "landing";
let   searchPage  = 1;
let   searchDebounceTimer = null;

// ─────────────────────────────────────────────────────────────
// Utility helpers
// ─────────────────────────────────────────────────────────────
function api(path, opts = {}) {
  const headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
  if (authToken) headers["Authorization"] = `Bearer ${authToken}`;
  return fetch(API + path, { ...opts, headers })
    .then(r => r.json().then(d => ({ ok: r.ok, status: r.status, data: d })));
}

function showToast(msg, type = "success") {
  const toast = document.getElementById("mainToast");
  const body  = document.getElementById("toastMsg");
  if (!toast || !body) return;
  toast.className = `toast align-items-center border-0 text-white bg-${
    type === "success" ? "success" : type === "error" ? "danger" : "primary"
  }`;
  body.textContent = msg;
  new bootstrap.Toast(toast, { delay: 3500 }).show();
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.appendChild(document.createTextNode(str || ""));
  return div.innerHTML;
}

/**
 * Very lightweight markdown → HTML renderer for chat bubbles.
 * Handles **bold**, *italic*, `code`, ## headings, - lists, numbered lists, 📚 emoji lines.
 */
function renderMarkdown(text) {
  if (!text) return "";
  let html = escapeHtml(text);

  // Headings
  html = html.replace(/^### (.+)$/gm,   '<h6 class="fw-bold mt-2 mb-1">$1</h6>');
  html = html.replace(/^## (.+)$/gm,    '<h5 class="fw-bold mt-2 mb-1">$1</h5>');

  // Bold & italic
  html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/\*(.+?)\*/g,     '<em>$1</em>');
  html = html.replace(/_(.+?)_/g,       '<em>$1</em>');

  // Inline code
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');

  // Unordered list lines
  html = html.replace(/^[\s]*[-•]\s+(.+)$/gm, '<li>$1</li>');
  // Numbered list
  html = html.replace(/^[\s]*\d+\.\s+(.+)$/gm, '<li>$1</li>');
  // Wrap consecutive <li> blocks
  html = html.replace(/(<li>.*<\/li>\n?)+/gs, m => `<ul class="mb-1">${m}</ul>`);

  // Line breaks
  html = html.replace(/\n\n/g, '<br><br>');
  html = html.replace(/\n/g,   '<br>');

  return html;
}

function formatDate(dateStr) {
  if (!dateStr) return "–";
  const d = new Date(dateStr);
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

function dueDateClass(dueDateStr) {
  if (!dueDateStr) return "";
  const due   = new Date(dueDateStr);
  const today = new Date();
  const diff  = Math.ceil((due - today) / (1000 * 60 * 60 * 24));
  if (diff < 0)   return "due-overdue";
  if (diff <= 3)  return "due-warning";
  return "due-normal";
}

function bookEmoji(category) {
  const map = { textbook: "📗", reference: "📘", journal: "📙", ebook: "💻" };
  return map[category] || "📕";
}

function availHtml(book) {
  if (book.is_ebook) return `<span class="avail-pill avail-yes">💻 E-Book</span>`;
  if (book.available_copies > 0) return `<span class="avail-pill avail-yes">✓ ${book.available_copies} Available</span>`;
  return `<span class="avail-pill avail-no">✗ Not Available</span>`;
}

function categoryBadge(cat) {
  const map = { textbook: "badge-textbook", reference: "badge-reference", journal: "badge-journal", ebook: "badge-ebook" };
  return `<span class="book-category-badge ${map[cat] || "badge-textbook"}">${cat || "book"}</span>`;
}

// ─────────────────────────────────────────────────────────────
// Theme
// ─────────────────────────────────────────────────────────────
function toggleTheme() {
  const html = document.documentElement;
  const isDark = html.getAttribute("data-theme") === "dark";
  const next   = isDark ? "light" : "dark";
  html.setAttribute("data-theme", next);
  localStorage.setItem("smartlib_theme", next);
  document.getElementById("themeIcon").className = isDark ? "bi bi-moon-fill" : "bi bi-sun-fill";
}

function initTheme() {
  const saved = localStorage.getItem("smartlib_theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  document.getElementById("themeIcon").className = saved === "dark" ? "bi bi-sun-fill" : "bi bi-moon-fill";
}

// ─────────────────────────────────────────────────────────────
// Page navigation
// ─────────────────────────────────────────────────────────────
function showPage(name) {
  if (["dashboard", "search", "mybooks", "ai", "profile"].includes(name) && !authToken) {
    showAuthModal("login");
    return;
  }

  currentPage = name;

  // Hide all pages
  document.querySelectorAll(".page").forEach(p => {
    p.classList.remove("active", "ai-page-active");
  });

  const pageMap = {
    landing:   "landingPage",
    dashboard: "dashboardPage",
    search:    "searchPage",
    mybooks:   "mybooksPage",
    ai:        "aiPage",
    profile:   "profilePage",
  };

  const el = document.getElementById(pageMap[name] || "landingPage");
  if (!el) return;
  el.classList.add("active");
  if (name === "ai") el.classList.add("ai-page-active");

  // Show/hide bottom nav
  const bottomNav = document.getElementById("bottomNav");
  if (bottomNav) bottomNav.style.display = (authToken && name !== "landing") ? "flex" : "none";

  // Show nav items
  const navItems = document.getElementById("mainNavItems");
  if (navItems) navItems.style.display = authToken ? "flex" : "none";

  // Update bottom nav active
  ["dashboard", "search", "ai", "mybooks", "profile"].forEach(p => {
    const btn = document.getElementById(`bn${p.charAt(0).toUpperCase() + p.slice(1)}`);
    if (btn) btn.classList.toggle("active", p === name);
  });

  // Page-specific loaders
  if (name === "dashboard") loadDashboard();
  if (name === "search")    initSearch();
  if (name === "mybooks")   loadMyBooksTab("borrowed");
  if (name === "profile")   loadProfile();

  window.scrollTo(0, 0);
}

// ─────────────────────────────────────────────────────────────
// Auth
// ─────────────────────────────────────────────────────────────
function showAuthModal(mode = "login") {
  const modal = new bootstrap.Modal(document.getElementById("authModal"));
  switchAuthForm(mode);
  modal.show();
}

function switchAuthForm(mode) {
  document.getElementById("loginForm").style.display    = mode === "login"    ? "block" : "none";
  document.getElementById("registerForm").style.display = mode === "register" ? "block" : "none";
}

function togglePassword(id) {
  const input = document.getElementById(id);
  input.type = input.type === "password" ? "text" : "password";
}

async function submitLogin() {
  const email    = document.getElementById("loginEmail").value.trim();
  const password = document.getElementById("loginPassword").value;
  const errEl    = document.getElementById("loginError");
  const btn      = document.getElementById("loginBtn");

  if (!email || !password) { showError(errEl, "Please enter email and password."); return; }

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Signing in…';

  const res = await api("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });

  btn.disabled = false;
  btn.innerHTML = '<i class="bi bi-box-arrow-in-right me-2"></i>Sign In';

  if (!res.ok) { showError(errEl, res.data.error || "Login failed"); return; }

  onLoginSuccess(res.data.token, res.data.user);
  bootstrap.Modal.getInstance(document.getElementById("authModal")).hide();
  showToast(`Welcome back, ${res.data.user.name}!`);
  showPage("dashboard");
}

async function submitRegister() {
  const name      = document.getElementById("regName").value.trim();
  const studentId = document.getElementById("regStudentId").value.trim();
  const email     = document.getElementById("regEmail").value.trim();
  const password  = document.getElementById("regPassword").value;
  const dept      = document.getElementById("regDept").value;
  const semester  = document.getElementById("regSem").value;
  const errEl     = document.getElementById("registerError");
  const btn       = document.getElementById("registerBtn");

  if (!name || !studentId || !email || !password) {
    showError(errEl, "Please fill all required fields."); return;
  }
  if (password.length < 6) { showError(errEl, "Password must be at least 6 characters."); return; }

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Creating account…';

  const res = await api("/api/auth/register", {
    method: "POST",
    body: JSON.stringify({ name, student_id: studentId, email, password, department: dept, semester }),
  });

  btn.disabled = false;
  btn.innerHTML = '<i class="bi bi-person-check-fill me-2"></i>Create Account';

  if (!res.ok) { showError(errEl, res.data.error || "Registration failed"); return; }

  onLoginSuccess(res.data.token, res.data.user);
  bootstrap.Modal.getInstance(document.getElementById("authModal")).hide();
  showToast(`Welcome to SmartLib, ${res.data.user.name}! 🎉`);
  showPage("dashboard");
}

function onLoginSuccess(token, user) {
  authToken   = token;
  currentUser = user;
  localStorage.setItem("smartlib_token", token);
  localStorage.setItem("smartlib_user", JSON.stringify(user));
  updateNavUI();
}

function logout() {
  authToken   = null;
  currentUser = null;
  chatSessionToken = null;
  localStorage.removeItem("smartlib_token");
  localStorage.removeItem("smartlib_user");
  localStorage.removeItem("smartlib_chat_session");
  updateNavUI();
  showPage("landing");
  showToast("You've been signed out.", "info");
}

function updateNavUI() {
  const loggedIn = !!authToken;
  document.getElementById("authButtons").style.display    = loggedIn ? "none" : "flex";
  document.getElementById("userMenuDiv").style.display    = loggedIn ? "block" : "none";
  document.getElementById("notifDropdown").style.display  = loggedIn ? "block" : "none";

  const navItems = document.getElementById("mainNavItems");
  if (navItems) navItems.style.display = loggedIn ? "flex" : "none";

  if (loggedIn && currentUser) {
    const initial = (currentUser.name || "S").charAt(0).toUpperCase();
    document.getElementById("navAvatar").textContent  = initial;
    document.getElementById("navUserName").textContent = currentUser.name || "";
    document.getElementById("menuUserName").textContent = currentUser.name || "";
    document.getElementById("menuUserDept").textContent = currentUser.department || "";
  }
}

function showError(el, msg) {
  if (!el) return;
  el.textContent = msg;
  el.classList.remove("d-none");
  setTimeout(() => el.classList.add("d-none"), 5000);
}

// ─────────────────────────────────────────────────────────────
// Dashboard
// ─────────────────────────────────────────────────────────────
async function loadDashboard() {
  if (!authToken) return;

  // Greeting
  const hour = new Date().getHours();
  const greeting = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
  setText("dashGreeting", greeting);
  setText("dashUserName", currentUser?.name?.split(" ")[0] || "Student");

  // Stats
  const statsRes = await api("/api/dashboard/stats");
  if (statsRes.ok) {
    const s = statsRes.data;
    setText("statActiveBorrows", s.active_borrows);
    setText("statTotalBorrowed", s.total_borrowed);
    setText("statReservations",  s.pending_reservations);
    setText("statFines",         s.total_fines > 0 ? `$${s.total_fines.toFixed(2)}` : "$0");
  }

  // Recommendations
  const recRes = await api("/api/books/recommend");
  if (recRes.ok) renderRecommendedBooks(recRes.data);

  // Popular
  const popRes = await api("/api/books/popular");
  if (popRes.ok) renderPopularBooks(popRes.data);

  // Active borrows
  const borrowRes = await api("/api/borrow/my-books");
  if (borrowRes.ok) renderActiveBorrows(borrowRes.data.filter(r => r.status === "borrowed"));
}

function renderRecommendedBooks(books) {
  const el = document.getElementById("recommendedBooks");
  if (!el) return;
  if (!books.length) {
    el.innerHTML = `<div class="empty-state"><i class="bi bi-book text-muted"></i><p class="text-muted">No recommendations yet — update your profile!</p></div>`;
    return;
  }
  el.innerHTML = books.slice(0, 6).map(b => bookCardHtml(b)).join("");
}

function renderPopularBooks(books) {
  const el = document.getElementById("popularBooks");
  if (!el) return;
  el.innerHTML = books.slice(0, 6).map((b, i) => `
    <div class="book-list-item" onclick="showBookDetail(${b.id})">
      <span class="book-list-rank">${i + 1}</span>
      <span class="book-list-emoji">${bookEmoji(b.category)}</span>
      <div class="book-list-info">
        <div class="book-list-title">${escapeHtml(b.title)}</div>
        <div class="book-list-meta">${escapeHtml(b.author || "")} · ${b.borrow_count} borrows</div>
      </div>
      ${availHtml(b)}
    </div>
  `).join("");
}

function renderActiveBorrows(records) {
  const el = document.getElementById("activeBorrowsList");
  if (!el) return;
  if (!records.length) {
    el.innerHTML = `<div class="empty-state small-state"><i class="bi bi-book text-muted"></i><p class="text-muted">No books borrowed</p></div>`;
    return;
  }
  el.innerHTML = records.slice(0, 4).map(r => `
    <div class="borrow-item">
      <span class="borrow-item-icon">📗</span>
      <div class="borrow-item-info">
        <div class="borrow-item-title">${escapeHtml(r.book_title)}</div>
        <div class="borrow-item-due ${dueDateClass(r.due_date)}">
          Due: ${formatDate(r.due_date)}
          ${dueDateClass(r.due_date) === "due-overdue" ? " ⚠ Overdue" : ""}
        </div>
      </div>
    </div>
  `).join("");
}

function bookCardHtml(b) {
  return `
    <div class="book-card" onclick="showBookDetail(${b.id})">
      <div class="book-cover">
        ${bookEmoji(b.category)}
        ${categoryBadge(b.category)}
      </div>
      <div class="book-body">
        <div class="book-title">${escapeHtml(b.title)}</div>
        <div class="book-author">${escapeHtml(b.author || "")}</div>
        <div class="d-flex justify-content-between align-items-center">
          ${availHtml(b)}
          <span class="book-subject small text-muted">${escapeHtml(b.year || "")}</span>
        </div>
      </div>
      <div class="book-actions">
        ${b.available_copies > 0
          ? `<button class="btn btn-sm btn-primary flex-fill" onclick="event.stopPropagation(); borrowBook(${b.id})">Borrow</button>`
          : `<button class="btn btn-sm btn-outline-secondary flex-fill" onclick="event.stopPropagation(); reserveBook(${b.id})">Reserve</button>`}
        ${b.is_ebook && b.ebook_url
          ? `<a href="${escapeHtml(b.ebook_url)}" target="_blank" class="btn btn-sm btn-outline-success" onclick="event.stopPropagation()">E-Book</a>`
          : ""}
      </div>
    </div>
  `;
}

// ─────────────────────────────────────────────────────────────
// Book Detail Modal
// ─────────────────────────────────────────────────────────────
async function showBookDetail(bookId) {
  const modal = new bootstrap.Modal(document.getElementById("bookModal"));
  document.getElementById("bookModalBody").innerHTML = `
    <div class="text-center py-4"><div class="spinner-border text-primary"></div></div>`;
  modal.show();

  const res = await api(`/api/books/${bookId}`);
  if (!res.ok) {
    document.getElementById("bookModalBody").innerHTML = `<p class="text-danger">Failed to load book details.</p>`;
    return;
  }
  const b = res.data;
  const isLoggedIn = !!authToken;
  const actionBtn = isLoggedIn
    ? (b.available_copies > 0
        ? `<button class="btn btn-primary" onclick="borrowBook(${b.id}); bootstrap.Modal.getInstance(document.getElementById('bookModal')).hide()">
             <i class="bi bi-plus-circle me-2"></i>Borrow This Book
           </button>`
        : `<button class="btn btn-outline-warning" onclick="reserveBook(${b.id}); bootstrap.Modal.getInstance(document.getElementById('bookModal')).hide()">
             <i class="bi bi-bookmark-plus me-2"></i>Add to Waitlist
           </button>`)
    : `<button class="btn btn-primary" onclick="showAuthModal('login')"><i class="bi bi-box-arrow-in-right me-2"></i>Sign In to Borrow</button>`;

  document.getElementById("bookModalBody").innerHTML = `
    <div class="book-detail-cover">${bookEmoji(b.category)}</div>
    <div class="d-flex align-items-start justify-content-between flex-wrap gap-2 mb-3">
      <div>
        <h5 class="fw-bold mb-1">${escapeHtml(b.title)}</h5>
        <div class="text-muted">${escapeHtml(b.author || "")}</div>
      </div>
      ${categoryBadge(b.category)}
    </div>
    <div class="row g-2 mb-3">
      <div class="col-6 col-md-3"><div class="p-2 rounded bg-body-tertiary text-center"><div class="fw-semibold">${escapeHtml(b.publisher || "–")}</div><div class="text-muted small">Publisher</div></div></div>
      <div class="col-6 col-md-3"><div class="p-2 rounded bg-body-tertiary text-center"><div class="fw-semibold">${b.year || "–"}</div><div class="text-muted small">Year</div></div></div>
      <div class="col-6 col-md-3"><div class="p-2 rounded bg-body-tertiary text-center"><div class="fw-semibold">${b.edition || "–"}</div><div class="text-muted small">Edition</div></div></div>
      <div class="col-6 col-md-3"><div class="p-2 rounded bg-body-tertiary text-center"><div class="fw-semibold">${b.available_copies}/${b.total_copies}</div><div class="text-muted small">Available</div></div></div>
    </div>
    ${b.description ? `<p class="text-secondary" style="font-size:13px">${escapeHtml(b.description)}</p>` : ""}
    <div class="d-flex flex-wrap gap-2 mb-4">
      <span class="badge bg-secondary">${escapeHtml(b.subject || b.category)}</span>
      <span class="badge bg-secondary">${escapeHtml(b.department || "")}</span>
      ${b.isbn ? `<span class="badge bg-secondary">ISBN: ${escapeHtml(b.isbn)}</span>` : ""}
      <span class="badge bg-secondary">📍 ${escapeHtml(b.location || "Library")}</span>
    </div>
    <div class="d-flex gap-2 flex-wrap">
      ${actionBtn}
      ${b.is_ebook && b.ebook_url
        ? `<a href="${escapeHtml(b.ebook_url)}" target="_blank" class="btn btn-outline-success">
             <i class="bi bi-book me-2"></i>Read Online
           </a>` : ""}
      <button class="btn btn-outline-primary" onclick="askARIA('Tell me about the book: ${escapeHtml(b.title).replace(/'/g,"\\'")}'); bootstrap.Modal.getInstance(document.getElementById('bookModal')).hide()">
        <i class="bi bi-robot me-2"></i>Ask ARIA
      </button>
    </div>
  `;
}

// ─────────────────────────────────────────────────────────────
// Borrow / Return / Reserve
// ─────────────────────────────────────────────────────────────
async function borrowBook(bookId) {
  if (!authToken) { showAuthModal("login"); return; }
  const res = await api("/api/borrow", {
    method: "POST",
    body: JSON.stringify({ book_id: bookId }),
  });
  if (res.ok) {
    showToast("✅ Book borrowed successfully! Due in 14 days.");
    if (currentPage === "dashboard") loadDashboard();
  } else {
    showToast(res.data.error || "Failed to borrow book", "error");
  }
}

async function returnBook(recordId) {
  const res = await api(`/api/borrow/return/${recordId}`, { method: "POST" });
  if (res.ok) {
    showToast("✅ Book returned successfully!");
    loadMyBooksTab("borrowed");
    updateDashboardStats();
  } else {
    showToast(res.data.error || "Failed to return book", "error");
  }
}

async function renewBook(recordId) {
  const res = await api(`/api/borrow/renew/${recordId}`, { method: "POST" });
  if (res.ok) {
    showToast("✅ Book renewed! Due date extended by 14 days.");
    loadMyBooksTab("borrowed");
  } else {
    showToast(res.data.error || "Failed to renew", "error");
  }
}

async function reserveBook(bookId) {
  if (!authToken) { showAuthModal("login"); return; }
  const res = await api("/api/reserve", {
    method: "POST",
    body: JSON.stringify({ book_id: bookId }),
  });
  if (res.ok) {
    showToast(`📌 Reserved! You're #${res.data.queue_position} in the queue.`);
    if (currentPage === "dashboard") loadDashboard();
  } else {
    showToast(res.data.error || "Reservation failed", "error");
  }
}

async function cancelReservation(resId) {
  const res = await api(`/api/reserve/cancel/${resId}`, { method: "DELETE" });
  if (res.ok) {
    showToast("Reservation cancelled.");
    loadMyBooksTab("reservations");
  } else {
    showToast(res.data.error || "Failed to cancel", "error");
  }
}

// ─────────────────────────────────────────────────────────────
// My Books
// ─────────────────────────────────────────────────────────────
async function loadMyBooksTab(tab) {
  // Update active tab
  document.querySelectorAll("#myBooksTabs .nav-link").forEach(el => {
    el.classList.toggle("active",
      (tab === "borrowed"      && el.textContent.includes("Borrowed")) ||
      (tab === "reservations"  && el.textContent.includes("Reservations")) ||
      (tab === "history"       && el.textContent.includes("History"))
    );
  });

  const el = document.getElementById("myBooksContent");
  el.innerHTML = `<div class="text-center py-4"><div class="spinner-border text-primary"></div></div>`;

  if (tab === "borrowed" || tab === "history") {
    const res = await api("/api/borrow/my-books");
    if (!res.ok) { el.innerHTML = `<p class="text-danger p-3">Failed to load.</p>`; return; }
    const records = tab === "borrowed"
      ? res.data.filter(r => r.status === "borrowed")
      : res.data;
    renderBorrowTable(el, records, tab === "borrowed");
  } else {
    const res = await api("/api/reserve/my-reservations");
    if (!res.ok) { el.innerHTML = `<p class="text-danger p-3">Failed to load.</p>`; return; }
    renderReservationTable(el, res.data);
  }
}

function renderBorrowTable(container, records, showActions) {
  if (!records.length) {
    container.innerHTML = `<div class="empty-state">
      <i class="bi bi-book fs-1 text-muted"></i>
      <h6 class="text-muted mt-2">No books here yet</h6>
      <button class="btn btn-primary mt-2" onclick="showPage('search')">Browse Library</button>
    </div>`;
    return;
  }
  container.innerHTML = `
    <div class="table-responsive">
      <table class="table table-hover mb-0">
        <thead class="table-header">
          <tr>
            <th>Book</th>
            <th>Borrowed</th>
            <th>Due Date</th>
            <th>Status</th>
            ${showActions ? "<th>Actions</th>" : "<th>Returned</th>"}
          </tr>
        </thead>
        <tbody>
          ${records.map(r => `
            <tr class="borrow-table-row">
              <td>
                <div class="fw-medium" style="max-width:200px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis">${escapeHtml(r.book_title)}</div>
                <div class="text-muted small">${escapeHtml(r.book_author || "")}</div>
              </td>
              <td>${formatDate(r.borrow_date)}</td>
              <td class="${dueDateClass(r.due_date)}">${formatDate(r.due_date)}</td>
              <td><span class="status-badge status-${r.status}">${r.status}</span></td>
              ${showActions
                ? `<td>
                    <div class="d-flex gap-1">
                      <button class="btn btn-sm btn-outline-success" onclick="returnBook(${r.id})">Return</button>
                      <button class="btn btn-sm btn-outline-primary" onclick="renewBook(${r.id})">Renew</button>
                    </div>
                   </td>`
                : `<td>${formatDate(r.return_date)}</td>`}
            </tr>
          `).join("")}
        </tbody>
      </table>
    </div>`;
}

function renderReservationTable(container, records) {
  if (!records.length) {
    container.innerHTML = `<div class="empty-state">
      <i class="bi bi-bookmark fs-1 text-muted"></i>
      <h6 class="text-muted mt-2">No reservations</h6>
      <p class="text-muted small">Reserve unavailable books to join the waitlist</p>
    </div>`;
    return;
  }
  container.innerHTML = `
    <div class="table-responsive">
      <table class="table table-hover mb-0">
        <thead>
          <tr>
            <th>Book</th>
            <th>Reserved On</th>
            <th>Queue Position</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          ${records.map(r => `
            <tr class="borrow-table-row">
              <td class="fw-medium">${escapeHtml(r.book_title)}</td>
              <td>${formatDate(r.reserved_at)}</td>
              <td>#${r.queue_position}</td>
              <td><span class="status-badge status-${r.status}">${r.status}</span></td>
              <td>
                ${r.status === "pending"
                  ? `<button class="btn btn-sm btn-outline-danger" onclick="cancelReservation(${r.id})">Cancel</button>`
                  : "–"}
              </td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </div>`;
}

// ─────────────────────────────────────────────────────────────
// Search
// ─────────────────────────────────────────────────────────────
function initSearch() {
  // Load popular books by default if input is empty
  const q = document.getElementById("mainSearchInput").value.trim();
  if (!q) {
    api("/api/books?per_page=12").then(res => {
      if (res.ok) renderSearchResults(res.data.books, res.data);
    });
  }
}

function debounceSearch() {
  clearTimeout(searchDebounceTimer);
  searchDebounceTimer = setTimeout(performSearch, 400);
}

function handleSearchKey(e) {
  if (e.key === "Enter") performSearch();
}

async function performSearch(page = 1) {
  searchPage = page;
  const q         = document.getElementById("mainSearchInput").value.trim();
  const dept      = document.getElementById("filterDept").value;
  const category  = document.getElementById("filterCategory").value;
  const available = document.getElementById("filterAvailable").checked;

  const params = new URLSearchParams({ page, per_page: 12 });
  if (q)         params.append("q", q);
  if (dept)      params.append("department", dept);
  if (category)  params.append("category", category);
  if (available) params.append("available", "true");

  document.getElementById("searchResults").innerHTML = `
    <div class="col-12 text-center py-4">
      <div class="spinner-border text-primary"></div>
    </div>`;

  const res = await api(`/api/books?${params}`);
  if (res.ok) renderSearchResults(res.data.books, res.data);
}

function renderSearchResults(books, meta) {
  const el = document.getElementById("searchResults");
  if (!books.length) {
    el.innerHTML = `
      <div class="col-12 text-center py-5 text-muted">
        <i class="bi bi-search fs-1 mb-3 d-block opacity-30"></i>
        <h6>No books found</h6>
        <p class="small">Try different keywords or clear the filters</p>
      </div>`;
    document.getElementById("searchPagination").innerHTML = "";
    return;
  }

  el.innerHTML = books.map(b => `
    <div class="col-6 col-md-4 col-lg-3">
      ${bookCardHtml(b)}
    </div>
  `).join("");

  renderPagination(meta.page, meta.pages);
}

function renderPagination(current, total) {
  const el = document.getElementById("searchPagination");
  if (total <= 1) { el.innerHTML = ""; el.style.display = "none"; return; }
  el.style.display = "flex";
  let html = `<nav><ul class="pagination pagination-sm">`;
  html += `<li class="page-item ${current === 1 ? "disabled" : ""}">
    <a class="page-link" href="#" onclick="performSearch(${current - 1})">‹</a></li>`;
  for (let p = Math.max(1, current - 2); p <= Math.min(total, current + 2); p++) {
    html += `<li class="page-item ${p === current ? "active" : ""}">
      <a class="page-link" href="#" onclick="performSearch(${p})">${p}</a></li>`;
  }
  html += `<li class="page-item ${current === total ? "disabled" : ""}">
    <a class="page-link" href="#" onclick="performSearch(${current + 1})">›</a></li>`;
  html += `</ul></nav>`;
  el.innerHTML = html;
}

function clearFilters() {
  document.getElementById("mainSearchInput").value = "";
  document.getElementById("filterDept").value      = "";
  document.getElementById("filterCategory").value  = "";
  document.getElementById("filterAvailable").checked = false;
  initSearch();
}

// ─────────────────────────────────────────────────────────────
// Profile
// ─────────────────────────────────────────────────────────────
async function loadProfile() {
  if (!authToken || !currentUser) return;

  const u = currentUser;
  const initial = (u.name || "S").charAt(0).toUpperCase();

  setText("profileName",        u.name || "");
  setText("profileStudentId",   `ID: ${u.student_id || ""}`);
  setText("profileRole",        u.role || "student");
  setText("profileAvatarLg",    initial);

  const nameIn = document.getElementById("profileNameInput");
  const emailIn = document.getElementById("profileEmailInput");
  const deptIn  = document.getElementById("profileDeptInput");
  const semIn   = document.getElementById("profileSemInput");
  const courseIn = document.getElementById("profileCourseInput");
  const interIn  = document.getElementById("profileInterestsInput");

  if (nameIn)   nameIn.value   = u.name || "";
  if (emailIn)  emailIn.value  = u.email || "";
  if (deptIn)   deptIn.value   = u.department || "";
  if (semIn)    semIn.value    = u.semester || "1";
  if (courseIn) courseIn.value = u.course || "";
  if (interIn)  interIn.value  = (u.interests || []).join(", ");

  // Analytics
  const statsRes = await api("/api/dashboard/stats");
  if (statsRes.ok) {
    const s = statsRes.data;
    setText("analyticsTotal",        s.total_borrowed);
    setText("analyticsActive",       s.active_borrows);
    setText("analyticsReservations", s.pending_reservations);
    setText("analyticsFines",        s.total_fines > 0 ? `$${s.total_fines.toFixed(2)}` : "$0");
  }
}

async function updateProfile(e) {
  e.preventDefault();
  const data = {
    name:       document.getElementById("profileNameInput").value.trim(),
    department: document.getElementById("profileDeptInput").value,
    semester:   parseInt(document.getElementById("profileSemInput").value),
    course:     document.getElementById("profileCourseInput").value.trim(),
    interests:  document.getElementById("profileInterestsInput").value
                  .split(",").map(s => s.trim()).filter(Boolean),
  };

  const res = await api("/api/auth/update-profile", {
    method: "PUT",
    body: JSON.stringify(data),
  });

  if (res.ok) {
    currentUser = res.data;
    localStorage.setItem("smartlib_user", JSON.stringify(currentUser));
    updateNavUI();
    loadProfile();
    showToast("Profile updated successfully!");
  } else {
    showToast(res.data.error || "Update failed", "error");
  }
}

async function updateDashboardStats() {
  if (currentPage !== "dashboard") return;
  const statsRes = await api("/api/dashboard/stats");
  if (statsRes.ok) {
    const s = statsRes.data;
    setText("statActiveBorrows", s.active_borrows);
    setText("statTotalBorrowed", s.total_borrowed);
    setText("statReservations",  s.pending_reservations);
    setText("statFines",         s.total_fines > 0 ? `$${s.total_fines.toFixed(2)}` : "$0");
  }
}

// ─────────────────────────────────────────────────────────────
// AI Chat
// ─────────────────────────────────────────────────────────────
async function ensureChatSession() {
  if (chatSessionToken) return chatSessionToken;
  if (!authToken) return null;

  const res = await api("/api/chat/start", { method: "POST", body: JSON.stringify({}) });
  if (res.ok) {
    chatSessionToken = res.data.session_token;
    localStorage.setItem("smartlib_chat_session", chatSessionToken);
  }
  return chatSessionToken;
}

async function sendChatMessage() {
  const input = document.getElementById("chatInput");
  const msg   = (input.value || "").trim();
  if (!msg) return;

  if (!authToken) { showAuthModal("login"); return; }

  input.value = "";
  input.style.height = "auto";

  appendUserMessage(msg);

  const token = await ensureChatSession();
  const typingId = appendTypingIndicator();

  document.getElementById("sendBtn").disabled = true;
  document.getElementById("aiStatusText").textContent = "Thinking…";

  const res = await api("/api/chat/message", {
    method: "POST",
    body: JSON.stringify({ message: msg, session_token: token }),
  });

  removeElement(typingId);
  document.getElementById("sendBtn").disabled = false;
  document.getElementById("aiStatusText").textContent = "Ready";

  if (res.ok) {
    appendBotMessage(res.data.response);
  } else {
    appendBotMessage("Sorry, I encountered an error. Please try again.");
  }
}

function sendSuggestion(text) {
  const input = document.getElementById("chatInput");
  input.value = text;
  sendChatMessage();
}

function askARIA(text) {
  showPage("ai");
  setTimeout(() => {
    const input = document.getElementById("chatInput");
    input.value = text;
    sendChatMessage();
  }, 300);
}

function handleChatKey(e) {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendChatMessage();
  }
}

function autoResize(el) {
  el.style.height = "auto";
  el.style.height = Math.min(el.scrollHeight, 140) + "px";
}

function appendUserMessage(text) {
  const container = document.getElementById("chatMessages");
  // Remove welcome message if present
  const welcome = container.querySelector(".chat-welcome");
  if (welcome) welcome.remove();

  const wrapper = document.createElement("div");
  wrapper.className = "chat-msg-wrapper user";
  wrapper.innerHTML = `
    <div class="chat-msg-avatar user">${(currentUser?.name || "U").charAt(0).toUpperCase()}</div>
    <div>
      <div class="chat-bubble user">${escapeHtml(text)}</div>
      <div class="chat-ts">${new Date().toLocaleTimeString([], {hour:"2-digit",minute:"2-digit"})}</div>
    </div>
  `;
  container.appendChild(wrapper);
  scrollChatToBottom();
}

function appendBotMessage(text) {
  const container = document.getElementById("chatMessages");
  const wrapper   = document.createElement("div");
  wrapper.className = "chat-msg-wrapper bot";
  wrapper.innerHTML = `
    <div class="chat-msg-avatar bot"><i class="bi bi-robot"></i></div>
    <div>
      <div class="chat-bubble bot">${renderMarkdown(text)}</div>
      <div class="chat-ts">${new Date().toLocaleTimeString([], {hour:"2-digit",minute:"2-digit"})}</div>
    </div>
  `;
  container.appendChild(wrapper);
  scrollChatToBottom();
}

function appendTypingIndicator() {
  const id = "typing-" + Date.now();
  const container = document.getElementById("chatMessages");
  const el = document.createElement("div");
  el.id = id;
  el.className = "chat-typing";
  el.innerHTML = `
    <div class="chat-msg-avatar bot"><i class="bi bi-robot"></i></div>
    <div class="typing-bubble">
      <div class="typing-dots">
        <span></span><span></span><span></span>
      </div>
    </div>`;
  container.appendChild(el);
  scrollChatToBottom();
  return id;
}

function removeElement(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

function scrollChatToBottom() {
  const c = document.getElementById("chatMessages");
  if (c) c.scrollTop = c.scrollHeight;
}

async function clearChat() {
  if (chatSessionToken) {
    await api(`/api/chat/clear?session_token=${chatSessionToken}`, { method: "DELETE" });
  }
  const container = document.getElementById("chatMessages");
  container.innerHTML = `
    <div class="chat-welcome">
      <div class="chat-welcome-icon"><i class="bi bi-robot"></i></div>
      <h5>Chat cleared! How can I help?</h5>
      <p>Ask me anything about books, availability, or your reading journey.</p>
    </div>`;
}

function toggleChatSidebar() {
  const sidebar = document.querySelector(".chat-sidebar");
  if (sidebar) sidebar.classList.toggle("show");
}

// ─────────────────────────────────────────────────────────────
// Utility
// ─────────────────────────────────────────────────────────────
function setText(id, val) {
  const el = document.getElementById(id);
  if (el) el.textContent = val;
}

// ─────────────────────────────────────────────────────────────
// Hero animation — simulate bot typing
// ─────────────────────────────────────────────────────────────
function startHeroAnimation() {
  const typingEl = document.getElementById("heroTyping");
  if (!typingEl) return;
  setTimeout(() => {
    typingEl.innerHTML = `Found <strong>3 books</strong> for you! 📚<br>
      Top pick: <em>"Introduction to Algorithms"</em> — 3 copies available.`;
    typingEl.classList.remove("typing");
  }, 2500);
}

// ─────────────────────────────────────────────────────────────
// Bootstrap table dark fix
// ─────────────────────────────────────────────────────────────
function syncBootstrapTheme() {
  const isDark = document.documentElement.getAttribute("data-theme") === "dark";
  document.querySelectorAll(".table").forEach(t => {
    t.classList.toggle("table-dark", isDark);
    t.classList.toggle("table-striped", !isDark);
  });
}

// ─────────────────────────────────────────────────────────────
// Init
// ─────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  initTheme();
  updateNavUI();

  // Observe theme changes to sync Bootstrap
  new MutationObserver(syncBootstrapTheme)
    .observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

  if (authToken) {
    showPage("dashboard");
  } else {
    showPage("landing");
    startHeroAnimation();
  }

  // Close mobile chat sidebar on overlay click
  document.addEventListener("click", e => {
    const sidebar = document.querySelector(".chat-sidebar.show");
    if (sidebar && !sidebar.contains(e.target) && !e.target.closest(".btn-icon-only")) {
      sidebar.classList.remove("show");
    }
  });
});
