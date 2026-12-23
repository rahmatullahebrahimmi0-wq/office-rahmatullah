(() => {
  "use strict";

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  const els = {
    form: $("#commandForm"),
    prompt: $("#prompt"),
    sendBtn: $("#sendBtn"),
    charCount: $("#charCount"),
    chips: $("#chips"),
    modelText: $("#modelText"),
    modelPill: $("#modelPill"),
    officeDot: $("#officeDot"),
    officeText: $("#officeText"),
    liveDot: $("#liveDot"),
    liveMeta: $("#liveMeta"),
    cancelBtn: $("#cancelBtn"),
    emptyState: $("#emptyState"),
    taskEcho: $("#taskEcho"),
    planBox: $("#planBox"),
    timeline: $("#timeline"),
    finalAnswer: $("#finalAnswer"),
    taskError: $("#taskError"),
    employees: $("#employees"),
    toolCount: $("#toolCount"),
    llmSummary: $("#llmSummary"),
    composioSummary: $("#composioSummary"),
    execSummary: $("#execSummary"),
    bamyanSummary: $("#bamyanSummary"),
    schedulerSummary: $("#schedulerSummary"),
    connections: $("#connections"),
    composioNote: $("#composioNote"),
    history: $("#history"),
    refreshHistory: $("#refreshHistory"),
    toasts: $("#toasts"),
    livePanel: $("#livePanel"),
    schedulerPill: $("#schedulerPill"),
    scheduleForm: $("#scheduleForm"),
    scheduleName: $("#scheduleName"),
    scheduleTime: $("#scheduleTime"),
    schedulePrompt: $("#schedulePrompt"),
    scheduleEnabled: $("#scheduleEnabled"),
    daysPicker: $("#daysPicker"),
    scheduleTemplates: $("#scheduleTemplates"),
    scheduleList: $("#scheduleList"),
  };

  const state = {
    employees: [],
    tools: [],
    employeeMap: new Map(),
    toolMap: new Map(),
    status: null,
    taskId: null,
    task: null,
    plan: null,
    steps: new Map(),
    stream: null,
    busy: false,
    done: false,
    startedAt: 0,
    schedules: [],
    scheduler: null,
    selectedDays: new Set(),
  };

  const FALLBACK_EMPLOYEES = [
    { id: "manager", name: "مدیر دفتر", role: "هماهنگ‌کننده و ناظر زمان‌بند", emoji: "🧭", accent: "#e7c873" },
    { id: "engineer", name: "برنامه‌نویس، عیب‌یاب و مسئول گیت‌هاب", role: "مهندس نرم‌افزار و انتشار کد", emoji: "🛠️", accent: "#7dd3fc" },
    { id: "cinema", name: "تهیه‌کنندهٔ ویدیوهای سریالی", role: "کارگردان بامیان سینما", emoji: "🎬", accent: "#c4b5fd" },
    { id: "social", name: "مسئول تلگرام، جیمیل و انتشار", role: "ارتباطات و شبکه‌های اجتماعی", emoji: "📣", accent: "#fbbf24" },
    { id: "researcher", name: "جستجوگر وب", role: "پژوهشگر و راستی‌آزمای منابع", emoji: "🔎", accent: "#5eead4" },
    { id: "writer", name: "نویسنده، مترجم و تولیدکنندهٔ محتوا", role: "نگارش، ترجمه و کپی‌رایتینگ", emoji: "✍️", accent: "#fca5a5" },
    { id: "archivist", name: "مسئول گوگل درایو و فایل‌ها", role: "مدیر اسناد و بایگانی", emoji: "📁", accent: "#f59e0b" },
  ];

  const EMPLOYEE_STATUS = {
    idle: { label: "آماده", cls: "idle" },
    planning: { label: "در حال برنامه‌ریزی", cls: "planning" },
    working: { label: "در حال کار", cls: "working" },
    done: { label: "انجام شد", cls: "done" },
    error: { label: "خطا", cls: "error" },
  };

  const TASK_STATUS = {
    queued: { label: "در نوبت", cls: "queued" },
    running: { label: "در حال اجرا", cls: "working" },
    completed: { label: "پایان", cls: "done" },
    failed: { label: "خطا", cls: "error" },
    cancelled: { label: "متوقف", cls: "error" },
    pending: { label: "در نوبت", cls: "queued" },
  };

  const STEP_STATUS = {
    pending: { label: "در نوبت", cls: "queued" },
    running: { label: "در حال کار", cls: "working" },
    completed: { label: "انجام شد", cls: "done" },
    failed: { label: "خطا", cls: "error" },
  };

  // ------------------------------ helpers ------------------------------

  function toFa(value) {
    return String(value).replace(/[0-9]/g, (digit) => "۰۱۲۳۴۵۶۷۸۹"[Number(digit)]);
  }

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function escapeAttr(value) {
    return escapeHtml(value).replace(/`/g, "&#96;");
  }

  function truncate(value, limit) {
    const text = String(value ?? "");
    return text.length > limit ? text.slice(0, limit - 1).trimEnd() + "…" : text;
  }

  function fmtDuration(ms) {
    const value = Number(ms || 0);
    if (value <= 0) return "—";
    if (value < 1000) return `${toFa(value)} میلی‌ثانیه`;
    const seconds = value / 1000;
    if (seconds < 60) return `${toFa(seconds.toFixed(seconds < 10 ? 1 : 0))} ثانیه`;
    const minutes = Math.floor(seconds / 60);
    const rest = Math.round(seconds % 60);
    return `${toFa(minutes)}:${toFa(String(rest).padStart(2, "0"))} دقیقه`;
  }

  function fmtDate(iso) {
    if (!iso) return "";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "";
    try {
      return date.toLocaleString("fa-IR", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return "";
    }
  }

  function agentMeta(id) {
    return state.employeeMap.get(id) || {
      id,
      name: id,
      role: "کارمند دفتر",
      emoji: "👤",
      accent: "#e7c873",
    };
  }

  function toolLabel(id) {
    return state.toolMap.get(id)?.label || id;
  }

  function statusPill(status, map) {
    const info = map[status] || { label: status || "نامشخص", cls: "idle" };
    return `<span class="status-pill status-${info.cls}">${info.label}</span>`;
  }

  async function api(path, { method = "GET", body } = {}) {
    const response = await fetch(path, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
    let data = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }
    if (!response.ok) {
      const detail = data && (data.detail !== undefined ? data.detail : data);
      let message;
      if (typeof detail === "string") {
        message = detail;
      } else if (detail && typeof detail === "object") {
        message = detail.message || detail.detail || `خطای ${response.status}`;
        if (detail.hint) message += ` — ${detail.hint}`;
      } else {
        message = `خطای ${response.status}`;
      }
      const error = new Error(message);
      error.status = response.status;
      error.data = data;
      throw error;
    }
    return data;
  }

  function toast(message, type = "info", duration = 6000) {
    const node = document.createElement("div");
    node.className = `toast ${type}`;
    node.textContent = message;
    els.toasts.appendChild(node);
    window.setTimeout(() => {
      node.classList.add("leaving");
      window.setTimeout(() => node.remove(), 280);
    }, duration);
  }

  // ----------------------------- markdown -----------------------------

  function safeUrl(url) {
    const value = String(url || "").trim();
    if (/^(https?:\/\/|\/files\/|mailto:|#)/i.test(value)) return value;
    return "";
  }

  function renderMarkdown(source) {
    if (!source) return "";
    let text = String(source).replace(/\r\n?/g, "\n");

    const blocks = [];
    const inlineCodes = [];
    text = text.replace(/```[^\n]*\n?([\s\S]*?)```/g, (_match, code) => {
      const token = `\u0000B${blocks.length}\u0000`;
      blocks.push(`<pre><code>${escapeHtml(code.replace(/\n$/, ""))}</code></pre>`);
      return `\n${token}\n`;
    });
    text = text.replace(/```([^\n`]+)```/g, (_match, code) => {
      const token = `\u0000I${inlineCodes.length}\u0000`;
      inlineCodes.push(`<code>${escapeHtml(code)}</code>`);
      return token;
    });
    text = escapeHtml(text);
    text = text.replace(/`([^`\n]+)`/g, (_match, code) => {
      const token = `\u0000I${inlineCodes.length}\u0000`;
      inlineCodes.push(`<code>${code}</code>`);
      return token;
    });

    text = text.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, (match, alt, url) => {
      const safe = safeUrl(url);
      if (!safe) return match;
      return `<img src="${escapeAttr(safe)}" alt="${escapeAttr(alt)}" loading="lazy">`;
    });

    text = text.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (match, label, url) => {
      const safe = safeUrl(url);
      if (!safe) return label;
      return `<a href="${escapeAttr(safe)}" target="_blank" rel="noopener noreferrer">${label}</a>`;
    });

    const inline = (value) =>
      value
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/__([^_]+)__/g, "<strong>$1</strong>")
        .replace(/\*([^*\n]+)\*/g, "<em>$1</em>")
        .replace(/~~([^~]+)~~/g, "<del>$1</del>");

    const html = [];
    const lines = text.split("\n");
    let paragraph = [];
    let list = null;

    const flushParagraph = () => {
      if (!paragraph.length) return;
      html.push(`<p>${inline(paragraph.join("<br>"))}</p>`);
      paragraph = [];
    };
    const flushList = () => {
      if (!list) return;
      html.push(`<${list.type}>${list.items.map((item) => `<li>${inline(item)}</li>`).join("")}</${list.type}>`);
      list = null;
    };
    const flushAll = () => {
      flushParagraph();
      flushList();
    };

    for (const rawLine of lines) {
      const line = rawLine.replace(/\s+$/, "");
      if (!line.trim()) {
        flushAll();
        continue;
      }
      if (/^\u0000B\d+\u0000$/.test(line.trim())) {
        flushAll();
        html.push(line.trim());
        continue;
      }
      const heading = line.match(/^(#{1,6})\s+(.*)$/);
      if (heading) {
        flushAll();
        const level = Math.min(heading[1].length + 1, 5);
        html.push(`<h${level}>${inline(heading[2])}</h${level}>`);
        continue;
      }
      if (/^(-{3,}|\*{3,}|_{3,})$/.test(line.trim())) {
        flushAll();
        html.push("<hr>");
        continue;
      }
      const quote = line.match(/^>\s?(.*)$/);
      if (quote) {
        flushParagraph();
        flushList();
        const quoteLines = [quote[1]];
        html.push(`<blockquote>${inline(quoteLines.join("<br>"))}</blockquote>`);
        continue;
      }
      const unordered = line.match(/^\s*[-*+]\s+(.*)$/);
      if (unordered) {
        flushParagraph();
        if (!list || list.type !== "ul") {
          flushList();
          list = { type: "ul", items: [] };
        }
        list.items.push(unordered[1]);
        continue;
      }
      const ordered = line.match(/^\s*\d+[.)]\s+(.*)$/);
      if (ordered) {
        flushParagraph();
        if (!list || list.type !== "ol") {
          flushList();
          list = { type: "ol", items: [] };
        }
        list.items.push(ordered[1]);
        continue;
      }
      flushList();
      paragraph.push(line);
    }
    flushAll();

    let result = html.join("\n");
    result = result.replace(/\u0000B(\d+)\u0000/g, (_m, index) => blocks[Number(index)] || "");
    result = result.replace(/\u0000I(\d+)\u0000/g, (_m, index) => inlineCodes[Number(index)] || "");
    return result;
  }

  // ----------------------------- init -----------------------------

  async function init() {
    bindEvents();
    const results = await Promise.allSettled([
      loadEmployees(),
      loadStatus(),
      loadHistory(),
      loadSchedules(),
    ]);
    if (results.every((item) => item.status === "rejected")) {
      toast("اتصال به سرور دفتر برقرار نشد. صفحه را دوباره بارگذاری کنید.", "error");
    }
    const lastTask = readStorage("office.lastTask");
    if (lastTask) {
      resumeTask(lastTask);
    }
    window.setInterval(loadSchedules, 30000);
    window.setInterval(loadStatus, 60000);
    window.addEventListener("focus", loadSchedules);
  }

  function bindEvents() {
    els.form.addEventListener("submit", (event) => {
      event.preventDefault();
      const prompt = els.prompt.value.trim();
      if (!prompt) {
        toast("اول دستورت را بنویس.", "error");
        els.prompt.focus();
        return;
      }
      startTask(prompt);
    });

    els.prompt.addEventListener("input", updateCharCount);
    els.prompt.addEventListener("keydown", (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
        event.preventDefault();
        els.form.requestSubmit();
      }
    });

    els.chips.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-prompt]");
      if (!button) return;
      els.prompt.value = button.dataset.prompt || "";
      updateCharCount();
      els.prompt.focus();
    });

    els.cancelBtn.addEventListener("click", cancelTask);
    els.refreshHistory.addEventListener("click", loadHistory);
    els.history.addEventListener("click", (event) => {
      const item = event.target.closest("[data-task-id]");
      if (item) resumeTask(item.dataset.taskId);
    });
    els.finalAnswer.addEventListener("click", (event) => {
      const button = event.target.closest("[data-copy]");
      if (!button) return;
      const text = state.task?.final_answer || "";
      navigator.clipboard.writeText(text).then(
        () => toast("پاسخ نهایی کپی شد.", "success"),
        () => toast("کپی کردن ممکن نشد.", "error")
      );
    });
    els.connections.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-connect]");
      if (!button || button.disabled) return;
      connectToolkit(button.dataset.connect, button);
    });
    bindSchedulerEvents();
    updateCharCount();
  }

  function bindSchedulerEvents() {
    els.scheduleForm.addEventListener("submit", submitSchedule);
    els.daysPicker.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-day]");
      if (!button) return;
      const day = Number(button.dataset.day);
      if (state.selectedDays.has(day)) state.selectedDays.delete(day);
      else state.selectedDays.add(day);
      button.classList.toggle("active", state.selectedDays.has(day));
    });
    els.scheduleTemplates.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-template]");
      if (!button) return;
      applyScheduleTemplate(button.dataset.template);
    });
    els.scheduleList.addEventListener("click", onScheduleListClick);
  }

  function updateCharCount() {
    els.charCount.textContent = toFa(els.prompt.value.length);
  }

  function readStorage(key) {
    try {
      return window.localStorage.getItem(key);
    } catch {
      return null;
    }
  }

  function writeStorage(key, value) {
    try {
      if (value) window.localStorage.setItem(key, value);
      else window.localStorage.removeItem(key);
    } catch {
      /* storage may be unavailable */
    }
  }

  // ----------------------------- data loading -----------------------------

  async function loadEmployees() {
    try {
      const data = await api("/api/employees");
      state.employees = data.employees || [];
      state.tools = data.tools || [];
    } catch (error) {
      state.employees = FALLBACK_EMPLOYEES;
      state.tools = [];
    }
    state.employeeMap = new Map(state.employees.map((item) => [item.id, item]));
    state.toolMap = new Map(state.tools.map((item) => [item.id, item]));
    renderEmployees();
    els.toolCount.textContent = state.tools.length ? `${toFa(state.tools.length)} ابزار` : "—";
  }

  async function loadStatus() {
    try {
      const status = await api("/api/status");
      state.status = status;
      renderStatus(status);
    } catch (error) {
      els.modelText.textContent = "وضعیت نامشخص";
      els.llmSummary.textContent = "دردسترس نیست";
      els.llmSummary.className = "bad";
      els.composioSummary.textContent = "دردسترس نیست";
      els.composioSummary.className = "bad";
    }
  }

  async function loadHistory() {
    try {
      const data = await api("/api/tasks?limit=20");
      renderHistory(data.tasks || []);
    } catch {
      /* keep previous history */
    }
  }

  // ----------------------------- rendering: side panel -----------------------------

  function renderEmployees() {
    els.employees.innerHTML = state.employees
      .map(
        (employee) => `
        <div class="employee" data-agent="${employee.id}" style="--accent:${escapeAttr(employee.accent || "#e7c873")}" title="${escapeAttr(employee.tagline || employee.role || "")}">
          <span class="employee-avatar" aria-hidden="true">${employee.emoji || "👤"}</span>
          <div class="employee-info">
            <strong>${escapeHtml(employee.name)}</strong>
            <span>${escapeHtml(employee.role || "")}</span>
          </div>
          <div class="employee-state">
            ${statusPill("idle", EMPLOYEE_STATUS)}
            <span class="employee-activity"></span>
          </div>
        </div>`
      )
      .join("");
  }

  function setEmployeeState(agentId, status, activity = "") {
    const card = els.employees.querySelector(`.employee[data-agent="${agentId}"]`);
    if (!card) return;
    const info = EMPLOYEE_STATUS[status] || EMPLOYEE_STATUS.idle;
    const pill = card.querySelector(".status-pill");
    pill.className = `status-pill status-${info.cls}`;
    pill.textContent = info.label;
    card.classList.toggle("is-working", status === "working" || status === "planning");
    const label = card.querySelector(".employee-activity");
    if (label) label.textContent = activity ? truncate(activity, 34) : "";
  }

  function resetEmployees() {
    state.employees.forEach((employee) => setEmployeeState(employee.id, "idle"));
  }

  function setOffice(kind) {
    els.officeDot.className = `dot ${kind}`;
    els.officeText.textContent = kind === "busy" ? "در حال اجرا" : kind === "error" ? "خطا" : "آماده";
  }

  function renderStatus(status) {
    const llm = status.llm || {};
    const provider = llm.provider === "openrouter" ? "OpenRouter" : "Pollinations";
    const model = llm.model || "—";
    els.modelText.textContent = `${provider} · ${model}`;
    els.modelPill.title = llm.openrouter_configured
      ? `OpenRouter فعال است (${llm.openrouter_model})`
      : `مدل رایگان Pollinations (${llm.pollinations_model})؛ کلید OpenRouter تنظیم نشده است.`;

    els.llmSummary.textContent = `${provider}`;
    els.llmSummary.className = "good";

    const composio = status.composio || {};
    if (!composio.configured) {
      els.composioSummary.textContent = "تنظیم نشده";
      els.composioSummary.className = "bad";
    } else if (!composio.reachable) {
      els.composioSummary.textContent = "دردسترس نیست";
      els.composioSummary.className = "bad";
    } else {
      els.composioSummary.textContent = "متصل";
      els.composioSummary.className = "good";
    }

    if (composio.execution_available === true) {
      els.execSummary.textContent = "فعال";
      els.execSummary.className = "good";
    } else if (composio.execution_available === false) {
      els.execSummary.textContent = "نیاز به مجوز";
      els.execSummary.className = "warn";
    } else {
      els.execSummary.textContent = "نامشخص";
      els.execSummary.className = "warn";
    }

    renderConnections(composio);
    renderComposioNote(composio);

    const bamyan = status.bamyan || {};
    if (bamyan.reachable) {
      els.bamyanSummary.textContent = bamyan.version ? `نسخهٔ ${toFa(bamyan.version)}` : "در دسترس";
      els.bamyanSummary.className = "good";
    } else {
      els.bamyanSummary.textContent = "در دسترس نیست";
      els.bamyanSummary.className = "bad";
    }
    renderSchedulerStatus(status.scheduler);
  }

  const CONNECTION_ICONS = {
    googledrive: "📁",
    github: "🐙",
    youtube: "▶️",
    facebook: "📘",
    telegram: "✈️",
    gmail: "✉️",
  };

  const CONNECTION_LABELS = {
    googledrive: "گوگل درایو",
    github: "گیت‌هاب",
    youtube: "یوتیوب",
    facebook: "فیسبوک",
    telegram: "تلگرام",
    gmail: "جیمیل",
  };

  function renderConnections(composio) {
    const connections = composio.connections || {};
    const order = ["googledrive", "github", "youtube", "facebook", "telegram", "gmail"];
    els.connections.innerHTML = order
      .map((slug) => {
        const item = connections[slug] || {
          toolkit: slug,
          label: slug,
          connected: false,
          status: "",
        };
        const label = item.label || CONNECTION_LABELS[slug] || slug;
        const statusText = item.connected
          ? "متصل"
          : composio.configured
            ? "متصل نیست"
            : "کلید تنظیم نشده";
        const action = item.connected
          ? `<button class="connection-action connected" type="button" disabled>متصل</button>`
          : `<button class="connection-action" type="button" data-connect="${slug}">اتصال</button>`;
        return `
          <div class="connection">
            <span class="connection-icon" aria-hidden="true">${CONNECTION_ICONS[slug] || "🔗"}</span>
            <div class="connection-name">
              <strong>${escapeHtml(label)}</strong>
              <span>${escapeHtml(statusText)}</span>
            </div>
            ${action}
          </div>`;
      })
      .join("");
  }

  function renderComposioNote(composio) {
    if (!composio.configured) {
      els.composioNote.hidden = false;
      els.composioNote.innerHTML =
        '<strong>Composio تنظیم نشده است.</strong> کلید <code>COMPOSIO_API_KEY</code> را در Secrets یا فایل .env بگذارید تا ابزارهای ابری (درایو، گیت‌هاب، یوتیوب، فیسبوک، تلگرام و جیمیل) فعال شوند.';
      return;
    }
    if (composio.execution_available === false) {
      els.composioNote.hidden = false;
      const reason = composio.hint || "کلید Composio مجوز اجرای ابزار (tool_execution) ندارد.";
      els.composioNote.innerHTML = `<strong>اجرای ابزارها محدود است.</strong> ${escapeHtml(reason)} <a href="${escapeAttr(composio.dashboard_url || "https://dashboard.composio.dev")}" target="_blank" rel="noopener noreferrer">داشبورد Composio</a>`;
      return;
    }
    const connections = composio.connections || {};
    const missing = Object.values(connections).filter((item) => !item.connected);
    if (composio.reachable && missing.length) {
      els.composioNote.hidden = false;
      els.composioNote.innerHTML = `<strong>اتصال‌ها ناقص است.</strong> ${escapeHtml(
        missing.map((item) => item.label).join("، ")
      )} متصل نیست؛ دکمهٔ «اتصال» را بزنید. ابزارهای محلی جست‌وجو، فایل، بامیان سینما و زمان‌بند بدون این اتصال هم کار می‌کنند.`;
      return;
    }
    els.composioNote.hidden = true;
    els.composioNote.innerHTML = "";
  }

  async function connectToolkit(toolkit, button) {
    const previous = button.textContent;
    button.disabled = true;
    button.textContent = "در حال اتصال…";
    try {
      const result = await api(`/api/connect/${toolkit}`, { method: "POST" });
      if (result.redirect_url) {
        window.open(result.redirect_url, "_blank", "noopener,noreferrer");
        toast("صفحهٔ اجازهٔ دسترسی باز شد. پس از تأیید، وضعیت را به‌روزرسانی کنید.", "info", 8000);
      } else {
        toast("درخواست اتصال ثبت شد. برای تکمیل، داشبورد Composio را بررسی کنید.", "info", 8000);
      }
      loadStatus();
    } catch (error) {
      toast(error.message || "اتصال ممکن نشد.", "error", 9000);
      button.disabled = false;
      button.textContent = previous;
    }
  }

  function renderHistory(tasks) {
    if (!tasks.length) {
      els.history.innerHTML = '<p class="muted small">هنوز کاری ثبت نشده است.</p>';
      return;
    }
    els.history.innerHTML = tasks
      .map((task) => {
        const info = TASK_STATUS[task.status] || { label: task.status, cls: "idle" };
        return `
          <button type="button" class="history-item ${task.id === state.taskId ? "is-active" : ""}" data-task-id="${task.id}">
            <span class="history-prompt">${escapeHtml(truncate(task.prompt, 110))}</span>
            <span class="history-meta">
              <span class="status-pill status-${info.cls}">${info.label}</span>
              <span>${escapeHtml(fmtDate(task.created_at))}</span>
            </span>
          </button>`;
      })
      .join("");
  }

  // ----------------------------- task lifecycle -----------------------------

  async function startTask(prompt) {
    if (state.busy) {
      toast("یک کار در حال اجراست؛ اول آن را متوقف کنید.", "info");
      return;
    }
    resetTaskUI(prompt);
    setBusy(true);
    setOffice("busy");
    els.liveDot.classList.add("active");
    setEmployeeState("manager", "planning", "ساخت نقشهٔ اجرا");
    els.liveMeta.textContent = "مدیر دفتر در حال برنامه‌ریزی است…";

    try {
      const result = await api("/api/tasks", { method: "POST", body: { prompt } });
      state.taskId = result.task_id;
      state.task = result.task;
      writeStorage("office.lastTask", state.taskId);
      watchTask(state.taskId);
      loadHistory();
      if (window.innerWidth < 1020) {
        els.livePanel.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    } catch (error) {
      setBusy(false);
      setOffice("error");
      els.liveDot.classList.remove("active");
      showTaskError(error.message || "ثبت کار ممکن نشد.");
      toast(error.message || "ثبت کار ممکن نشد.", "error");
    }
  }

  function resetTaskUI(prompt) {
    state.done = false;
    state.plan = null;
    state.steps.clear();
    els.emptyState.hidden = true;
    els.finalAnswer.hidden = true;
    els.finalAnswer.innerHTML = "";
    els.taskError.hidden = true;
    els.taskError.textContent = "";
    els.planBox.hidden = true;
    els.planBox.innerHTML = "";
    els.timeline.innerHTML = "";
    els.taskEcho.hidden = false;
    els.taskEcho.textContent = prompt;
    els.liveMeta.textContent = "در حال شروع…";
    els.cancelBtn.hidden = false;
    resetEmployees();
    updateCharCount();
  }

  function setBusy(busy) {
    state.busy = busy;
    els.sendBtn.disabled = busy;
    const label = els.sendBtn.querySelector("span");
    if (label) label.textContent = busy ? "در حال اجرا…" : "شروع کار";
  }

  function closeStream() {
    if (state.stream) {
      state.stream.close();
      state.stream = null;
    }
  }

  function watchTask(taskId) {
    closeStream();
    const stream = new EventSource(`/api/tasks/${taskId}/events`);
    state.stream = stream;
    stream.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data);
        handleEvent(payload);
      } catch {
        /* ignore malformed frames */
      }
    };
    stream.onerror = () => {
      if (state.done || state.stream !== stream) {
        stream.close();
        return;
      }
      els.liveMeta.textContent = "اتصال قطع شد؛ تلاش دوباره…";
    };
  }

  function handleEvent(payload) {
    const type = payload.type || "";
    const data = payload.data || {};

    switch (type) {
      case "snapshot": {
        applySnapshot(data);
        break;
      }
      case "task.created":
      case "task.updated": {
        if (data.task) {
          state.task = data.task;
          if (data.task.summary) els.liveMeta.textContent = "در حال اجرا…";
        }
        break;
      }
      case "plan.created": {
        state.plan = data.plan;
        renderPlan(data.plan);
        setEmployeeState("manager", "working", "هماهنگی گام‌ها");
        break;
      }
      case "step.started": {
        const step = data.step;
        if (!step) break;
        state.steps.set(step.id, step);
        upsertStepCard(step);
        markPlanStep(step.idx, "active");
        const employee = agentMeta(step.agent_id);
        setEmployeeState(step.agent_id, "working", step.title || "در حال کار");
        setEmployeeState("manager", "working", "هماهنگی گام‌ها");
        const total = state.plan?.steps?.length || state.steps.size;
        els.liveMeta.textContent = `گام ${toFa(step.idx)} از ${toFa(total)} · ${employee.name}`;
        break;
      }
      case "step.tool": {
        const step = data.step;
        if (!step) break;
        state.steps.set(step.id, step);
        upsertStepCard(step);
        break;
      }
      case "step.completed": {
        const step = data.step;
        if (!step) break;
        state.steps.set(step.id, step);
        upsertStepCard(step);
        markPlanStep(step.idx, "done");
        setEmployeeState(step.agent_id, "done", step.title || "انجام شد");
        break;
      }
      case "step.failed": {
        const step = data.step;
        if (!step) break;
        state.steps.set(step.id, step);
        upsertStepCard(step);
        setEmployeeState(step.agent_id, "error", data.error || step.error || "خطا");
        break;
      }
      case "task.completed": {
        finishTask(data.task, data.steps || []);
        break;
      }
      case "task.failed":
      case "task.cancelled": {
        finishTask(data.task, data.steps || []);
        break;
      }
      default:
        break;
    }
  }

  function applySnapshot(data) {
    const task = data.task;
    if (!task) return;
    state.task = task;
    state.taskId = task.id;
    state.plan = task.plan || state.plan || null;
    els.emptyState.hidden = true;
    els.taskEcho.hidden = false;
    els.taskEcho.textContent = task.prompt || "";
    els.planBox.hidden = !state.plan;
    if (state.plan) renderPlan(state.plan);

    state.steps.clear();
    els.timeline.innerHTML = "";
    const steps = (data.steps || []).slice().sort((a, b) => a.idx - b.idx);
    steps.forEach((step) => {
      state.steps.set(step.id, step);
      upsertStepCard(step);
    });
    steps.forEach((step) => {
      markPlanStep(step.idx, step.status === "completed" ? "done" : step.status === "running" ? "active" : "");
      if (step.status === "completed") {
        setEmployeeState(step.agent_id, "done", step.title || "انجام شد");
      } else if (step.status === "running") {
        setEmployeeState(step.agent_id, "working", step.title || "در حال کار");
      } else if (step.status === "failed") {
        setEmployeeState(step.agent_id, "error", step.error || "خطا");
      }
    });

    if (task.status === "completed" || task.status === "failed" || task.status === "cancelled") {
      finishTask(task, steps);
      return;
    }

    setBusy(true);
    els.cancelBtn.hidden = false;
    setOffice("busy");
    els.liveDot.classList.add("active");
    setEmployeeState("manager", "working", "هماهنگی گام‌ها");
    els.liveMeta.textContent = task.status === "queued" ? "در انتظار شروع…" : "در حال اجرا…";
  }

  function renderPlan(plan) {
    if (!plan || !Array.isArray(plan.steps) || !plan.steps.length) {
      els.planBox.hidden = true;
      return;
    }
    els.planBox.hidden = false;
    const steps = plan.steps
      .map(
        (step) => `
        <span class="plan-step" data-index="${step.index}">
          <span class="num">${toFa(step.index)}</span>
          <span>${escapeHtml(step.title)}</span>
        </span>`
      )
      .join("");
    els.planBox.innerHTML = `
      <div class="plan-head">
        <strong>نقشهٔ مدیر دفتر</strong>
        <span>${toFa(plan.steps.length)} گام</span>
      </div>
      <p class="plan-summary">${escapeHtml(plan.summary || "اجرای مرحله‌به‌مرحلهٔ درخواست")}</p>
      <div class="plan-steps">${steps}</div>`;
  }

  function markPlanStep(index, mode) {
    const node = els.planBox.querySelector(`.plan-step[data-index="${index}"]`);
    if (!node) return;
    if (mode) node.classList.add(mode);
    if (mode === "done") node.classList.remove("active");
    if (mode === "active") node.classList.remove("done");
  }

  function upsertStepCard(step) {
    let card = els.timeline.querySelector(`.step[data-step-id="${step.id}"]`);
    if (!card) {
      card = document.createElement("article");
      card.className = "step";
      card.dataset.stepId = step.id;
      card.innerHTML = '<div class="step-rail"><span class="step-avatar"></span></div><div class="step-card"></div>';
      els.timeline.appendChild(card);
    }
    const employee = agentMeta(step.agent_id);
    card.style.setProperty("--accent", employee.accent || "#e7c873");
    card.classList.toggle("is-running", step.status === "running");
    card.dataset.agent = step.agent_id;

    const avatar = card.querySelector(".step-avatar");
    avatar.textContent = employee.emoji || "👤";
    avatar.title = employee.name;

    const body = card.querySelector(".step-card");
    const status = STEP_STATUS[step.status] || STEP_STATUS.pending;
    const toolBox = renderToolBox(step);
    const report = step.report
      ? `<div class="step-report markdown">${renderMarkdown(step.report)}</div>`
      : step.status === "running"
        ? '<div class="step-thinking"><span class="dots"><span></span><span></span><span></span></span> در حال نوشتن گزارش…</div>'
        : "";
    const footParts = [`گام ${toFa(step.idx)}`];
    if (step.duration_ms) footParts.push(fmtDuration(step.duration_ms));
    if (step.status === "failed" && step.error) footParts.push("اجرا ناتمام");

    body.innerHTML = `
      <header class="step-head">
        <div class="step-who">
          <strong>${escapeHtml(employee.name)}</strong>
          <span>${escapeHtml(step.title || step.instruction || "")}</span>
        </div>
        ${statusPill(step.status, STEP_STATUS)}
      </header>
      ${toolBox}
      ${report}
      <footer class="step-foot">${footParts
        .map((part) => `<span>${escapeHtml(part)}</span>`)
        .join('<span class="sep"></span>')}</footer>`;
  }

  function renderToolBox(step) {
    if (!step.tool) return "";
    const failed = step.tool_ok === false;
    const finished = step.tool_ok === true || failed;
    const stateText = failed ? "اجرا نشد" : step.tool_ok === true ? "اجرا شد" : "در حال اجرا";
    const summary = step.tool_summary || (failed ? "ابزار خطا داد." : "در انتظار نتیجه…");
    const detail = step.tool_detail
      ? `<details><summary>مشاهدهٔ خروجی ابزار</summary><pre>${escapeHtml(step.tool_detail)}</pre></details>`
      : "";
    return `
      <div class="tool-box ${failed ? "failed" : ""}">
        <div class="tool-box-head">
          <span class="tool-icon" aria-hidden="true">${failed ? "!" : "⚙"}</span>
          <strong>${escapeHtml(toolLabel(step.tool))}</strong>
          <span class="tool-state">${finished ? stateText : "در حال اجرا"}</span>
        </div>
        <div class="tool-summary">${escapeHtml(summary)}</div>
        ${detail}
      </div>`;
  }

  function finishTask(task, steps = []) {
    if (!task) return;
    state.task = task;
    state.taskId = task.id;
    state.done = true;
    closeStream();
    setBusy(false);
    els.cancelBtn.hidden = true;
    els.liveDot.classList.remove("active");

    if (steps.length) {
      state.steps.clear();
      els.timeline.innerHTML = "";
      steps
        .slice()
        .sort((a, b) => a.idx - b.idx)
        .forEach((step) => {
          state.steps.set(step.id, step);
          upsertStepCard(step);
        });
    }

    if (task.status === "completed") {
      setOffice("idle");
      els.liveMeta.textContent = "کار تمام شد";
      setEmployeeState("manager", "done", "جمع‌بندی نهایی");
      if (task.plan?.steps) task.plan.steps.forEach((step) => markPlanStep(step.index, "done"));
      showFinal(task);
      writeStorage("office.lastTask", task.id);
    } else {
      setOffice("error");
      els.liveMeta.textContent = task.status === "cancelled" ? "کار متوقف شد" : "اجرا با خطا متوقف شد";
      showTaskError(
        task.error ||
          (task.status === "cancelled" ? "اجرای این کار متوقف شد." : "اجرای کار کامل نشد.")
      );
      $$("#employees .employee.is-working").forEach((card) => {
        setEmployeeState(card.dataset.agent, "idle");
      });
      toast(task.status === "cancelled" ? "کار متوقف شد." : "اجرای کار با خطا متوقف شد.", "error");
    }

    loadHistory();
    loadStatus();
    loadSchedules();
  }

  function showFinal(task) {
    const answer = task.final_answer || "پاسخ نهایی خالی است.";
    const stepCount = state.steps.size || task.plan?.steps?.length || 0;
    els.finalAnswer.hidden = false;
    els.finalAnswer.innerHTML = `
      <div class="final-head">
        <div class="final-title"><span class="final-seal" aria-hidden="true">ر</span> نتیجهٔ نهایی دفتر</div>
        <div class="final-meta">
          <span>${toFa(stepCount)} گام</span>
          <span>${fmtDuration(task.duration_ms)}</span>
          <button type="button" class="copy-btn" data-copy>کپی پاسخ</button>
        </div>
      </div>
      <div class="markdown">${renderMarkdown(answer)}</div>`;
  }

  function showTaskError(message) {
    els.taskError.hidden = false;
    els.taskError.textContent = message || "خطای نامشخص";
  }

  async function cancelTask() {
    if (!state.taskId || state.done) return;
    els.cancelBtn.disabled = true;
    try {
      await api(`/api/tasks/${state.taskId}/cancel`, { method: "POST" });
      toast("درخواست توقف ثبت شد.", "info");
    } catch (error) {
      toast(error.message || "توقف کار ممکن نشد.", "error");
    } finally {
      els.cancelBtn.disabled = false;
    }
  }

  async function resumeTask(taskId) {
    if (state.busy && taskId === state.taskId) return;
    try {
      const data = await api(`/api/tasks/${taskId}`);
      const task = data.task;
      state.taskId = task.id;
      state.task = task;
      state.plan = task.plan || null;
      state.done = task.status === "completed" || task.status === "failed" || task.status === "cancelled";
      writeStorage("office.lastTask", task.id);
      els.emptyState.hidden = true;
      els.taskEcho.hidden = false;
      els.taskEcho.textContent = task.prompt || "";
      els.finalAnswer.hidden = true;
      els.finalAnswer.innerHTML = "";
      els.taskError.hidden = true;
      els.timeline.innerHTML = "";
      state.steps.clear();
      els.planBox.hidden = !state.plan;
      if (state.plan) renderPlan(state.plan);
      (data.steps || [])
        .slice()
        .sort((a, b) => a.idx - b.idx)
        .forEach((step) => {
          state.steps.set(step.id, step);
          upsertStepCard(step);
          markPlanStep(step.idx, step.status === "completed" ? "done" : step.status === "running" ? "active" : "");
          if (step.status === "completed") setEmployeeState(step.agent_id, "done", step.title);
          else if (step.status === "running") setEmployeeState(step.agent_id, "working", step.title);
          else if (step.status === "failed") setEmployeeState(step.agent_id, "error", step.error);
        });

      if (state.done) {
        finishTask(task, data.steps || []);
      } else {
        setBusy(true);
        els.cancelBtn.hidden = false;
        setOffice("busy");
        els.liveDot.classList.add("active");
        setEmployeeState("manager", "working", "هماهنگی گام‌ها");
        els.liveMeta.textContent = "اتصال به جریان زندهٔ کار…";
        watchTask(task.id);
      }
      renderHistory(await loadHistoryData());
    } catch (error) {
      writeStorage("office.lastTask", null);
      state.taskId = null;
      if (error.status === 404) {
        els.emptyState.hidden = false;
      } else {
        toast(error.message || "بارگذاری کار ممکن نشد.", "error");
      }
    }
  }

  // ----------------------------- scheduler -----------------------------

  const DAY_LABELS = {
    1: "دوشنبه",
    2: "سه‌شنبه",
    3: "چهارشنبه",
    4: "پنجشنبه",
    5: "جمعه",
    6: "شنبه",
    7: "یکشنبه",
  };

  const SCHEDULE_TEMPLATES = {
    video: {
      name: "سریال روزانه",
      time: "18:00",
      days: [],
      prompt:
        "یک ویدیوی سریالی کوتاه و مستند بساز، وضعیت پروژه را پیگیری کن و پس از آماده شدن، قسمت جدید را در یوتیوب و تلگرام منتشر کن. خلاصهٔ کار را در گوگل درایو بایگانی کن.",
    },
    telegram: {
      name: "پیام روزانهٔ تلگرام",
      time: "20:00",
      days: [],
      prompt:
        "یک متن کوتاه و جذاب دربارهٔ موضوع روز بنویس و آن را در کانال تلگرام منتشر کن. اگر تصویر مرتبط لازم بود، یک تصویر بساز.",
    },
    drive: {
      name: "بایگانی روزانه در درایو",
      time: "23:30",
      days: [],
      prompt:
        "گزارش کوتاهی از کارهای امروز دفتر بنویس و فایل متنی آن را در گوگل درایو ذخیره کن.",
    },
  };

  function fmtTehran(iso) {
    if (!iso) return "—";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "—";
    try {
      return date.toLocaleString("fa-IR", {
        timeZone: "Asia/Tehran",
        weekday: "short",
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return fmtDate(iso);
    }
  }

  function daysLabel(days) {
    if (!Array.isArray(days) || !days.length) return "هر روز";
    return days.map((day) => DAY_LABELS[day] || String(day)).join("، ");
  }

  async function loadSchedules() {
    try {
      const data = await api("/api/schedules");
      state.scheduler = data.scheduler || state.scheduler;
      state.schedules = data.schedules || [];
      renderSchedulerStatus(data.scheduler);
      renderScheduleList();
    } catch {
      /* keep the last known scheduler state */
    }
  }

  function renderSchedulerStatus(status) {
    if (status) state.scheduler = status;
    const info = state.scheduler;
    if (!info) {
      els.schedulerPill.textContent = "نامشخص";
      els.schedulerSummary.textContent = "نامشخص";
      els.schedulerSummary.className = "warn";
      return;
    }
    const enabled = Number(info.enabled_jobs || 0);
    const jobs = Number(info.jobs || 0);
    els.schedulerPill.textContent = info.running ? `فعال · ${toFa(jobs)} کار` : "خاموش";
    els.schedulerSummary.textContent = enabled
      ? `${toFa(enabled)} فعال`
      : jobs
        ? "همه غیرفعال"
        : "بدون کار";
    els.schedulerSummary.className = enabled ? "good" : "warn";
  }

  function renderScheduleList() {
    if (!state.schedules.length) {
      els.scheduleList.innerHTML =
        '<div class="schedule-empty">هنوز زمان‌بندی‌ای ثبت نشده است.<br>یک کار بسازید تا در ساعت مشخص هر روز اجرا شود.</div>';
      return;
    }
    els.scheduleList.innerHTML = state.schedules
      .map((schedule) => {
        const enabled = Boolean(schedule.enabled);
        const next = schedule.next_run_local ? fmtTehran(schedule.next_run_local) : "—";
        const last = schedule.last_run_local ? fmtTehran(schedule.last_run_local) : "";
        const lastTask = schedule.last_task_id
          ? `<button type="button" data-open-task="${escapeAttr(schedule.last_task_id)}">آخرین اجرا</button>`
          : "";
        return `
          <div class="schedule-item ${enabled ? "" : "is-off"}">
            <div class="schedule-item-head">
              <div>
                <strong>${escapeHtml(schedule.name)}</strong>
                <span class="schedule-time">${toFa(schedule.time_of_day)} · ${escapeHtml(daysLabel(schedule.days))}</span>
              </div>
              <span class="schedule-status ${enabled ? "on" : "off"}">${enabled ? "فعال" : "غیرفعال"}</span>
            </div>
            <div class="schedule-next">اجرای بعدی: ${escapeHtml(next)}${last ? ` · آخرین: ${escapeHtml(last)}` : ""}</div>
            <div class="schedule-actions-row">
              <button type="button" data-schedule-run="${escapeAttr(schedule.id)}">اجرای فوری</button>
              <button type="button" data-schedule-toggle="${escapeAttr(schedule.id)}" data-enabled="${enabled ? "1" : "0"}">${enabled ? "غیرفعال کن" : "فعال کن"}</button>
              ${lastTask}
              <button type="button" class="danger" data-schedule-delete="${escapeAttr(schedule.id)}">حذف</button>
            </div>
          </div>`;
      })
      .join("");
  }

  function applyScheduleTemplate(key) {
    const template = SCHEDULE_TEMPLATES[key];
    if (!template) return;
    els.scheduleName.value = template.name;
    els.scheduleTime.value = template.time;
    els.schedulePrompt.value = template.prompt;
    els.scheduleEnabled.checked = true;
    state.selectedDays = new Set(template.days);
    $$("#daysPicker button").forEach((button) =>
      button.classList.toggle("active", state.selectedDays.has(Number(button.dataset.day)))
    );
    els.scheduleName.focus();
  }

  async function submitSchedule(event) {
    event.preventDefault();
    const name = els.scheduleName.value.trim();
    const prompt = els.schedulePrompt.value.trim();
    const time = els.scheduleTime.value;
    if (name.length < 2) {
      toast("نام زمان‌بندی را کامل بنویس.", "error");
      els.scheduleName.focus();
      return;
    }
    if (prompt.length < 5) {
      toast("دستور کامل زمان‌بندی را بنویس.", "error");
      els.schedulePrompt.focus();
      return;
    }
    const submit = els.scheduleForm.querySelector('button[type="submit"]');
    submit.disabled = true;
    try {
      const data = await api("/api/schedules", {
        method: "POST",
        body: {
          name,
          prompt,
          time,
          days: Array.from(state.selectedDays).sort((a, b) => a - b),
          enabled: els.scheduleEnabled.checked,
        },
      });
      toast(`زمان‌بندی «${data.schedule.name}» ثبت شد.`, "success");
      els.scheduleName.value = "";
      els.schedulePrompt.value = "";
      els.scheduleEnabled.checked = true;
      state.selectedDays.clear();
      $$("#daysPicker button").forEach((button) => button.classList.remove("active"));
      await loadSchedules();
      loadStatus();
    } catch (error) {
      toast(error.message || "ثبت زمان‌بندی ممکن نشد.", "error", 9000);
    } finally {
      submit.disabled = false;
    }
  }

  async function onScheduleListClick(event) {
    const runButton = event.target.closest("[data-schedule-run]");
    if (runButton) {
      runButton.disabled = true;
      try {
        const data = await api(`/api/schedules/${runButton.dataset.scheduleRun}/run`, {
          method: "POST",
        });
        toast("اجرای فوری شروع شد.", "success");
        if (!state.busy) resumeTask(data.task.id);
        else toast("کار فعلی تمام شود، سپس اجرای زمان‌بند را ببینید.", "info");
        loadSchedules();
      } catch (error) {
        toast(error.message || "اجرای زمان‌بندی ممکن نشد.", "error");
        runButton.disabled = false;
      }
      return;
    }

    const toggleButton = event.target.closest("[data-schedule-toggle]");
    if (toggleButton) {
      const enabled = toggleButton.dataset.enabled !== "1";
      toggleButton.disabled = true;
      try {
        await api(`/api/schedules/${toggleButton.dataset.scheduleToggle}`, {
          method: "PATCH",
          body: { enabled },
        });
        toast(enabled ? "زمان‌بندی فعال شد." : "زمان‌بندی غیرفعال شد.", "info");
        await loadSchedules();
        loadStatus();
      } catch (error) {
        toast(error.message || "تغییر وضعیت ممکن نشد.", "error");
        toggleButton.disabled = false;
      }
      return;
    }

    const deleteButton = event.target.closest("[data-schedule-delete]");
    if (deleteButton) {
      if (!window.confirm("این زمان‌بندی حذف شود؟")) return;
      deleteButton.disabled = true;
      try {
        await api(`/api/schedules/${deleteButton.dataset.scheduleDelete}`, {
          method: "DELETE",
        });
        toast("زمان‌بندی حذف شد.", "success");
        await loadSchedules();
        loadStatus();
      } catch (error) {
        toast(error.message || "حذف زمان‌بندی ممکن نشد.", "error");
        deleteButton.disabled = false;
      }
      return;
    }

    const openButton = event.target.closest("[data-open-task]");
    if (openButton) resumeTask(openButton.dataset.openTask);
  }


  async function loadHistoryData() {
    try {
      const data = await api("/api/tasks?limit=20");
      return data.tasks || [];
    } catch {
      return [];
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
