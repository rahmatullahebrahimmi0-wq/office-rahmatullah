(() => {
  "use strict";

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  const els = {
    modelText: $("#modelText"),
    modelPill: $("#modelPill"),
    officeDot: $("#officeDot"),
    officeText: $("#officeText"),
    homeTasks: $("#homeTasks"),
    homeSuccess: $("#homeSuccess"),
    homeEmployees: $("#homeEmployees"),
    homeSchedules: $("#homeSchedules"),
    homeForm: $("#homeForm"),
    homePrompt: $("#homePrompt"),
    homeVoice: $("#homeVoice"),
    homeVoiceStatus: $("#homeVoiceStatus"),
    chatNew: $("#chatNew"),
    chatHistoryToggle: $("#chatHistoryToggle"),
    conversationDrawer: $("#conversationDrawer"),
    conversationList: $("#conversationList"),
    conversationSearch: $("#conversationSearch"),
    conversationClose: $("#conversationClose"),
    chatConversationTitle: $("#chatConversationTitle"),
    chatAttach: $("#chatAttach"),
    chatFiles: $("#chatFiles"),
    attachmentPreview: $("#attachmentPreview"),
    chatStop: $("#chatStop"),
    chatLiveDot: $("#chatLiveDot"),
    chatManagerStatus: $("#chatManagerStatus"),
    chatMode: $("#chatMode"),
    chatStream: $("#chatStream"),
    chatError: $("#chatError"),
    chatForm: $("#chatForm"),
    chatVoice: $("#chatVoice"),
    chatPrompt: $("#chatPrompt"),
    chatSend: $("#chatSend"),
    chatCharCount: $("#chatCharCount"),
    chatFast: $("#chatFast"),
    voiceHint: $("#voiceHint"),
    progressTrack: $("#progressTrack"),
    progressFill: $("#progressFill"),
    progressPercent: $("#progressPercent"),
    progressLabel: $("#progressLabel"),
    taskEcho: $("#taskEcho"),
    planList: $("#planList"),
    cancelBtn: $("#cancelBtn"),
    stepCount: $("#stepCount"),
    timeline: $("#timeline"),
    employeesRefresh: $("#employeesRefresh"),
    office3dContainer: $("#office3dContainer"),
    office3dStatus: $("#office3dStatus"),
    employeeModal: $("#employeeModal"),
    employeeModalClose: $("#employeeModalClose"),
    employeeModalBody: $("#employeeModalBody"),
    employeeChartTotal: $("#employeeChartTotal"),
    employeeActivityChart: $("#employeeActivityChart"),
    employeeGrid: $("#employeeGrid"),
    employeeTable: $("#employeeTable"),
    cinemaRefresh: $("#cinemaRefresh"),
    cinemaSignal: $("#cinemaSignal"),
    cinemaStatusText: $("#cinemaStatusText"),
    cinemaVersion: $("#cinemaVersion"),
    cinemaProjects: $("#cinemaProjects"),
    cinemaQueue: $("#cinemaQueue"),
    cinemaForm: $("#cinemaForm"),
    cinemaPrompt: $("#cinemaPrompt"),
    cinemaEpisodes: $("#cinemaEpisodes"),
    cinemaSeconds: $("#cinemaSeconds"),
    cinemaStyle: $("#cinemaStyle"),
    cinemaAspect: $("#cinemaAspect"),
    cinemaRecent: $("#cinemaRecent"),
    schedulerPill: $("#schedulerPill"),
    scheduleForm: $("#scheduleForm"),
    scheduleName: $("#scheduleName"),
    scheduleTime: $("#scheduleTime"),
    schedulePrompt: $("#schedulePrompt"),
    daysPicker: $("#daysPicker"),
    networkPicker: $("#networkPicker"),
    scheduleEnabled: $("#scheduleEnabled"),
    scheduleTemplates: $("#scheduleTemplates"),
    scheduleList: $("#scheduleList"),
    scheduleCount: $("#scheduleCount"),
    statsRefresh: $("#statsRefresh"),
    kpiTasks: $("#kpiTasks"),
    kpiSuccess: $("#kpiSuccess"),
    kpiSteps: $("#kpiSteps"),
    kpiSchedules: $("#kpiSchedules"),
    dailyChart: $("#dailyChart"),
    successDonut: $("#successDonut"),
    donutValue: $("#donutValue"),
    statsEmployeeTotal: $("#statsEmployeeTotal"),
    statsEmployees: $("#statsEmployees"),
    toolStats: $("#toolStats"),
    recentTasks: $("#recentTasks"),
    settingsRefresh: $("#settingsRefresh"),
    settingsServices: $("#settingsServices"),
    settingsConnections: $("#settingsConnections"),
    settingsNote: $("#settingsNote"),
    toolCount: $("#toolCount"),
    settingsDevices: $("#settingsDevices"),
    llmSummary: $("#llmSummary"),
    voiceSummary: $("#voiceSummary"),
    imageSummary: $("#imageSummary"),
    mobileSummary: $("#mobileSummary"),
    composioSummary: $("#composioSummary"),
    execSummary: $("#execSummary"),
    bamyanSummary: $("#bamyanSummary"),
    schedulerSummary: $("#schedulerSummary"),
    healingRefresh: $("#healingRefresh"),
    healingCheck: $("#healingCheck"),
    healingHeadline: $("#healingHeadline"),
    healingSummaryText: $("#healingSummaryText"),
    healingStatusPill: $("#healingStatusPill"),
    healingLastCheck: $("#healingLastCheck"),
    healingKpis: $("#healingKpis"),
    healingIssues: $("#healingIssues"),
    healingIssueCount: $("#healingIssueCount"),
    healingEngineer: $("#healingEngineer"),
    healingGuardrails: $("#healingGuardrails"),
    healingDetail: $("#healingDetail"),
    healingDetailBadge: $("#healingDetailBadge"),
    settingsHealCheck: $("#settingsHealCheck"),
    settingsHealingState: $("#settingsHealingState"),
    authGate: $("#authGate"),
    authForm: $("#authForm"),
    authToken: $("#authToken"),
    authError: $("#authError"),
    toasts: $("#toasts"),
  };

  const state = {
    view: "home",
    employees: [],
    tools: [],
    employeeMap: new Map(),
    toolMap: new Map(),
    status: null,
    stats: null,
    history: [],
    schedules: [],
    scheduler: null,
    cinemaStatus: null,
    healing: null,
    selectedHealingId: "",
    taskId: null,
    task: null,
    plan: null,
    steps: new Map(),
    stream: null,
    busy: false,
    done: false,
    startedAt: 0,
    selectedDays: new Set(),
    selectedNetworks: new Set(),
    liveEmployees: new Map(),
    pendingBubbleId: "",
    chatSeq: 0,
    recognition: null,
    recognitionActive: false,
    voiceTarget: null,
    voiceTranscript: "",
    voiceAutoSend: false,
    fastMode: true,
    instantBusy: false,
    instantHistory: [],
    conversations: [],
    conversationId: "",
    conversationTitle: "",
    attachments: [],
    editMessageId: "",
    editBubbleId: "",
    instantController: null,
    installPrompt: null,
    recorder: null,
    recorderStream: null,
    recorderChunks: [],
    recorderTimer: 0,
    recording: false,
  };

  const FALLBACK_EMPLOYEES = [
    { id: "manager", name: "مدیر دفتر", role: "هماهنگ‌کننده و ناظر زمان‌بند", emoji: "🧭", accent: "#d9b45b" },
    { id: "engineer", name: "برنامه‌نویس، عیب‌یاب و مسئول گیت‌هاب", role: "مهندس نرم‌افزار و انتشار کد", emoji: "🛠️", accent: "#7dd3fc" },
    { id: "cinema", name: "تهیه‌کنندهٔ ویدیوهای سریالی", role: "کارگردان بامیان سینما", emoji: "🎬", accent: "#c4b5fd" },
    { id: "social", name: "مسئول تلگرام، جیمیل و انتشار", role: "ارتباطات و شبکه‌های اجتماعی", emoji: "📣", accent: "#fbbf24" },
    { id: "researcher", name: "جستجوگر وب", role: "پژوهشگر و راستی‌آزمای منابع", emoji: "🔎", accent: "#5eead4" },
    { id: "writer", name: "نویسنده، مترجم و تولیدکنندهٔ محتوا", role: "نگارش، ترجمه و کپی‌رایتینگ", emoji: "✍️", accent: "#fca5a5" },
    { id: "archivist", name: "مسئول گوگل درایو و فایل‌ها", role: "مدیر اسناد و بایگانی", emoji: "📁", accent: "#f59e0b" },
  ];

  const EMPLOYEE_STATUS = {
    idle: { label: "فعال", cls: "active" },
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

  const HEAL_STATUS = {
    recorded: { label: "ثبت شد", cls: "recorded" },
    queued: { label: "در نوبت", cls: "queued" },
    analyzing: { label: "در حال تحلیل", cls: "analyzing" },
    patching: { label: "در حال اصلاح کد", cls: "patching" },
    testing: { label: "در حال اجرای تست", cls: "testing" },
    pushing: { label: "در حال انتشار", cls: "pushing" },
    healed: { label: "ترمیم و منتشر شد", cls: "healed" },
    healthy: { label: "سالم", cls: "healthy" },
    failed: { label: "ناموفق", cls: "failed" },
    skipped: { label: "رد شد", cls: "skipped" },
    tested: { label: "تست‌شده", cls: "tested" },
    external: { label: "خطای بیرونی", cls: "external" },
    reported: { label: "گزارش شد", cls: "reported" },
  };

  const DAY_LABELS = {
    1: "دوشنبه",
    2: "سه‌شنبه",
    3: "چهارشنبه",
    4: "پنجشنبه",
    5: "جمعه",
    6: "شنبه",
    7: "یکشنبه",
  };

  const NETWORK_LABELS = {
    youtube: "یوتیوب",
    facebook: "فیسبوک",
    telegram: "تلگرام",
    googledrive: "گوگل درایو",
  };

  const NETWORK_ICONS = {
    youtube: "▶",
    facebook: "f",
    telegram: "✈",
    googledrive: "▣",
  };

  const CONNECTION_ICONS = {
    googledrive: "▣",
    github: "⌘",
    youtube: "▶",
    facebook: "f",
    telegram: "✈",
    gmail: "✉",
  };

  const AGENT_BADGES = {
    manager: "م",
    engineer: "ک",
    cinema: "و",
    social: "پ",
    researcher: "ج",
    writer: "ن",
    archivist: "ف",
  };

  const CONNECTION_LABELS = {
    googledrive: "گوگل درایو",
    github: "گیت‌هاب",
    youtube: "یوتیوب",
    facebook: "فیسبوک",
    telegram: "تلگرام",
    gmail: "جیمیل",
  };

  const PRESETS = {
    code: "یک پروژهٔ FastAPI ساده و کامل برای مدیریت یادداشت بساز؛ فایل‌های main.py، requirements.txt و README.md را در پوشه project ذخیره کن، وابستگی‌ها و قرارداد API را بررسی کن و سپس مخزن office-notes را در گیت‌هاب بساز و همهٔ فایل‌ها را آپلود کن.",
    research: "آخرین خبرها و روندهای مهم هوش مصنوعی را جست‌وجو کن، منابع معتبر را بررسی کن و یک خلاصهٔ منبع‌دار و دقیق ارائه بده.",
    message: "یک پیام کوتاه و حرفه‌ای برای همکارانم بنویس و آن را برایم آماده کن تا در تلگرام یا جیمیل ارسال شود.",
  };

  const SCHEDULE_TEMPLATES = {
    video: {
      name: "سریال روزانه",
      time: "18:00",
      days: [],
      networks: ["youtube", "telegram", "googledrive"],
      prompt: "یک ویدیوی سریالی کوتاه و مستند بساز، وضعیت پروژه را پیگیری کن و پس از آماده شدن، قسمت جدید را در یوتیوب و تلگرام منتشر کن. خلاصهٔ کار را در گوگل درایو بایگانی کن.",
    },
    telegram: {
      name: "پیام روزانهٔ تلگرام",
      time: "20:00",
      days: [],
      networks: ["telegram"],
      prompt: "یک متن کوتاه و جذاب دربارهٔ موضوع روز بنویس و آن را در کانال تلگرام منتشر کن. اگر تصویر مرتبط لازم بود، یک تصویر بساز.",
    },
    drive: {
      name: "بایگانی روزانه در درایو",
      time: "23:30",
      days: [],
      networks: ["googledrive"],
      prompt: "گزارش کوتاهی از کارهای امروز دفتر بنویس و فایل متنی آن را در گوگل درایو ذخیره کن.",
    },
  };

  const WELCOME_HTML = `
    <div class="chat-date">امروز · دفتر کار هوشمند</div>
    <article class="bubble bubble-manager">
      <span class="bubble-avatar" aria-hidden="true">🧭</span>
      <div class="bubble-body">
        <div class="bubble-meta"><strong>مدیر دفتر</strong><span>همین حالا</span></div>
        <p>سلام رحمت‌الله. من مدیر دفتر هستم. دستورت را بنویس یا با میکروفون بگو؛ نقشه را می‌سازم و هفت کارمند را برای اجرا هماهنگ می‌کنم.</p>
        <div class="bubble-suggestions">
          <button type="button" data-chat-prompt="یک پروژهٔ FastAPI ساده بساز و در گیت‌هاب منتشر کن.">پروژهٔ گیت‌هاب</button>
          <button type="button" data-chat-prompt="آخرین روندهای هوش مصنوعی را پژوهش کن و خلاصهٔ منبع‌دار بده.">پژوهش زنده</button>
          <button type="button" data-chat-prompt="هر روز ساعت ۱۸ یک ویدیوی کوتاه بساز و در یوتیوب و تلگرام منتشر کن.">زمان‌بندی روزانه</button>
        </div>
      </div>
    </article>`;

  // ------------------------------ helpers ------------------------------

  function toFa(value) {
    return String(value ?? "").replace(/[0-9]/g, (digit) => "۰۱۲۳۴۵۶۷۸۹"[Number(digit)]);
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

  function truncate(value, max = 120) {
    const text = String(value ?? "");
    return text.length > max ? `${text.slice(0, max - 1)}…` : text;
  }

  function uid(prefix = "id") {
    state.chatSeq += 1;
    return `${prefix}-${Date.now()}-${state.chatSeq}`;
  }

  function fmtDate(iso) {
    if (!iso) return "—";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "—";
    try {
      return date.toLocaleString("fa-IR", {
        timeZone: "Asia/Tehran",
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return toFa(iso.replace("T", " ").slice(0, 16));
    }
  }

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

  function fmtDuration(ms) {
    const value = Number(ms || 0);
    if (!value) return "—";
    if (value < 1000) return `${toFa(value)} میلی‌ثانیه`;
    if (value < 60000) return `${toFa((value / 1000).toFixed(1))} ثانیه`;
    return `${toFa(Math.round(value / 60000))} دقیقه`;
  }

  function statusPill(status, catalog) {
    const info = catalog[status] || { label: status || "—", cls: "idle" };
    return `<span class="status-pill status-${escapeAttr(info.cls)}">${escapeHtml(info.label)}</span>`;
  }

  function agentBadge(agentId) {
    return AGENT_BADGES[agentId] || "•";
  }

  function agentMeta(agentId) {
    return state.employeeMap.get(agentId) || FALLBACK_EMPLOYEES.find((item) => item.id === agentId) || {
      id: agentId || "manager",
      name: agentId || "کارمند دفتر",
      role: "",
      emoji: "👤",
      accent: "#d9b45b",
    };
  }

  function toolLabel(toolId) {
    const tool = state.toolMap.get(toolId);
    return tool?.label || toolId || "ابزار";
  }

  function daysLabel(days) {
    if (!Array.isArray(days) || !days.length) return "هر روز";
    return days.map((day) => DAY_LABELS[day] || String(day)).join("، ");
  }

  function networksLabel(networks) {
    if (!Array.isArray(networks) || !networks.length) return "کانال‌های متصل";
    return networks.map((network) => NETWORK_LABELS[network] || network).join("، ");
  }

  function renderMarkdown(source) {
    const text = String(source ?? "");
    if (!text.trim()) return "";
    const lines = escapeHtml(text).split("\n");
    const html = [];
    let listType = "";
    let inCode = false;
    let codeLines = [];

    const closeList = () => {
      if (listType) {
        html.push(`</${listType}>`);
        listType = "";
      }
    };
    const inline = (value) =>
      value
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/\*([^*]+)\*/g, "<em>$1</em>")
        .replace(/(https?:\/\/[^\s<]+)/g, '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>');

    lines.forEach((line) => {
      if (/^```/.test(line.trim())) {
        closeList();
        if (inCode) {
          html.push(`<pre><code>${codeLines.join("\n")}</code></pre>`);
          codeLines = [];
          inCode = false;
        } else {
          inCode = true;
        }
        return;
      }
      if (inCode) {
        codeLines.push(line);
        return;
      }
      if (!line.trim()) {
        closeList();
        return;
      }
      const heading = line.match(/^(#{1,3})\s+(.+)$/);
      if (heading) {
        closeList();
        const level = heading[1].length;
        html.push(`<h${level}>${inline(heading[2])}</h${level}>`);
        return;
      }
      const unordered = line.match(/^\s*[-*]\s+(.+)$/);
      if (unordered) {
        if (listType !== "ul") {
          closeList();
          html.push("<ul>");
          listType = "ul";
        }
        html.push(`<li>${inline(unordered[1])}</li>`);
        return;
      }
      const ordered = line.match(/^\s*\d+[.)]\s+(.+)$/);
      if (ordered) {
        if (listType !== "ol") {
          closeList();
          html.push("<ol>");
          listType = "ol";
        }
        html.push(`<li>${inline(ordered[1])}</li>`);
        return;
      }
      closeList();
      html.push(`<p>${inline(line)}</p>`);
    });
    closeList();
    if (inCode && codeLines.length) html.push(`<pre><code>${codeLines.join("\n")}</code></pre>`);
    return html.join("");
  }

  async function api(path, options = {}) {
    const { method = "GET", body, timeout = 30000, signal: externalSignal } = options;
    const controller = new AbortController();
    const abortFromOutside = () => controller.abort();
    if (externalSignal) {
      if (externalSignal.aborted) controller.abort();
      else externalSignal.addEventListener("abort", abortFromOutside, { once: true });
    }
    const timer = window.setTimeout(() => controller.abort(), timeout);
    try {
      const response = await fetch(path, {
        method,
        headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
        body: body !== undefined ? JSON.stringify(body) : undefined,
        signal: controller.signal,
      });
      let data = null;
      try {
        data = await response.json();
      } catch {
        data = null;
      }
      if (!response.ok) {
        if (response.status === 401 && data?.auth_required) showAuthGate();
        const detail = data?.detail;
        let message = "درخواست انجام نشد.";
        if (typeof detail === "string") message = detail;
        else if (Array.isArray(detail) && detail.length) message = detail[0]?.msg || message;
        else if (data?.message) message = data.message;
        const error = new Error(message);
        error.status = response.status;
        error.data = data;
        throw error;
      }
      return data;
    } finally {
      window.clearTimeout(timer);
      if (externalSignal) externalSignal.removeEventListener("abort", abortFromOutside);
    }
  }

  function showAuthGate(message = "") {
    if (!els.authGate) return;
    els.authGate.hidden = false;
    if (els.authError) {
      els.authError.hidden = !message;
      els.authError.textContent = message;
    }
    window.setTimeout(() => els.authToken?.focus(), 100);
  }

  async function checkAuth() {
    try {
      const response = await fetch("/api/auth/me");
      const data = await response.json();
      if (data.required && !data.authenticated) showAuthGate();
      else if (els.authGate) els.authGate.hidden = true;
    } catch {
      /* server reachability is handled by the regular status load */
    }
  }

  function toast(message, type = "info", ms = 4200) {
    const node = document.createElement("div");
    node.className = `toast ${type}`;
    node.textContent = message;
    els.toasts.appendChild(node);
    window.setTimeout(() => {
      node.style.opacity = "0";
      node.style.transform = "translateY(8px)";
      window.setTimeout(() => node.remove(), 220);
    }, ms);
  }

  function setOffice(kind) {
    els.officeDot.className = `dot ${kind === "busy" ? "busy" : kind === "error" ? "error" : ""}`.trim();
    els.officeText.textContent = kind === "busy" ? "در حال اجرا" : kind === "error" ? "خطا" : "آماده";
  }

  function setView(name, { updateHash = true } = {}) {
    const allowed = ["home", "chat", "employees", "cinema", "scheduler", "stats", "healing", "settings"];
    const target = allowed.includes(name) ? name : "home";
    state.view = target;
    $$(".view").forEach((view) => view.classList.toggle("is-active", view.dataset.view === target));
    $$(".nav-link").forEach((link) => link.classList.toggle("is-active", link.dataset.nav === target));
    $$(".mobile-dock-link").forEach((link) => link.classList.toggle("is-active", link.dataset.nav === target));
    if (updateHash) {
      try {
        window.history.replaceState(null, "", `#${target}`);
      } catch {
        /* ignore */
      }
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
    if (target !== "employees") office3d.visible = false;
    if (target === "stats") loadStats();
    if (target === "employees") {
      loadStats();
      renderEmployeeGrid();
      renderEmployeeTable();
      openOffice3D();
      syncLiveEmployees();
    }
    if (target === "cinema") loadCinema();
    if (target === "healing") loadHealing();
    if (target === "settings") loadStatus();
    if (target === "chat") window.setTimeout(() => els.chatPrompt.focus(), 180);
  }

  // ------------------------------ init ------------------------------

  async function init() {
    bindEvents();
    await checkAuth();
    initVoiceSupport();
    const hash = window.location.hash.replace("#", "");
    setView(hash || "home", { updateHash: false });
    const results = await Promise.allSettled([
      loadEmployees(),
      loadStatus(),
      loadStats(),
      loadHistory(),
      loadSchedules(),
      loadHealing(),
      loadConversations(),
    ]);
    if (results.every((item) => item.status === "rejected")) {
      toast("اتصال به سرور دفتر برقرار نشد. صفحه را دوباره بارگذاری کنید.", "error", 8000);
    }
    const lastConversation = readStorage("office.lastConversation");
    if (lastConversation && state.conversations.some((item) => item.id === lastConversation)) {
      openConversation(lastConversation);
    }
    window.setInterval(loadSchedules, 30000);
    window.setInterval(loadStatus, 60000);
    window.setInterval(loadStats, 45000);
    window.setInterval(loadHealing, 30000);
    window.setInterval(() => {
      if (state.view === "employees") syncLiveEmployees();
    }, 20000);
    window.addEventListener("hashchange", () => {
      const next = window.location.hash.replace("#", "") || "home";
      if (next !== state.view) setView(next, { updateHash: false });
    });
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
    window.addEventListener("beforeinstallprompt", (event) => {
      event.preventDefault();
      state.installPrompt = event;
      const home = $("#view-home");
      if (!home || $(".install-banner", home)) return;
      const banner = document.createElement("div");
      banner.className = "install-banner";
      banner.innerHTML = '<span><strong>نصب روی اندروید:</strong> دفتر را مثل یک اپلیکیشن روی صفحهٔ اصلی داشته باشید.</span><span><button type="button" data-install-pwa>نصب</button><button type="button" data-dismiss-install aria-label="بستن">×</button></span>';
      home.prepend(banner);
      banner.addEventListener("click", async (clickEvent) => {
        if (clickEvent.target.closest("[data-dismiss-install]")) banner.remove();
        if (clickEvent.target.closest("[data-install-pwa]") && state.installPrompt) {
          state.installPrompt.prompt();
          await state.installPrompt.userChoice.catch(() => null);
          state.installPrompt = null;
          banner.remove();
        }
      });
    });
  }

  function bindEvents() {
    document.addEventListener("click", (event) => {
      const employeeCard = event.target.closest(".employee-card[data-employee]");
      if (employeeCard) {
        openEmployeeModal(employeeCard.dataset.employee);
        return;
      }
      const nav = event.target.closest("[data-nav]");
      if (nav) {
        event.preventDefault();
        const preset = nav.dataset.preset;
        setView(nav.dataset.nav);
        if (preset) applyPreset(preset);
        return;
      }
      const chatPrompt = event.target.closest("[data-chat-prompt]");
      if (chatPrompt) {
        els.chatPrompt.value = chatPrompt.dataset.chatPrompt || "";
        updateChatCount();
        els.chatPrompt.focus();
        return;
      }
      const copy = event.target.closest("[data-copy]");
      if (copy) {
        navigator.clipboard?.writeText(copy.dataset.copy || "").then(
          () => toast("پیام کپی شد.", "success", 1800),
          () => toast("کپی ممکن نشد.", "error")
        );
        return;
      }
      const edit = event.target.closest("[data-edit-message]");
      if (edit) {
        state.editMessageId = edit.dataset.editMessage || "";
        state.editBubbleId = edit.closest(".bubble")?.dataset.bubbleId || "";
        els.chatPrompt.value = edit.dataset.editContent || "";
        updateChatCount();
        els.chatPrompt.focus();
        toast("متن را ویرایش کنید و دوباره بفرستید.", "info");
        return;
      }
      const speak = event.target.closest("[data-speak]");
      if (speak) {
        speakText(speak.dataset.speak || "");
        return;
      }
      const connect = event.target.closest("[data-connect]");
      if (connect && !connect.disabled) {
        connectToolkit(connect.dataset.connect, connect);
        return;
      }
      const task = event.target.closest("[data-task-id]");
      if (task) {
        setView("chat");
        resumeTask(task.dataset.taskId);
        return;
      }
      const healRepair = event.target.closest("[data-heal-repair]");
      if (healRepair && !healRepair.disabled) {
        repairHealing(healRepair.dataset.healRepair, healRepair);
        return;
      }
      const healCheck = event.target.closest("[data-heal-check]");
      if (healCheck && !healCheck.disabled) {
        runHealingCheck(healCheck);
        return;
      }
      const healSelect = event.target.closest("[data-heal-select]");
      if (healSelect) {
        state.selectedHealingId = healSelect.dataset.healSelect || "";
        const issue = (state.healing?.issues || []).find((item) => item.id === state.selectedHealingId);
        renderHealingDetail(issue || null);
        if (els.healingDetail) els.healingDetail.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
    });

    els.homeForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const prompt = els.homePrompt.value.trim();
      if (!prompt) {
        toast("اول دستورت را بنویس یا با میکروفون بگو.", "error");
        els.homePrompt.focus();
        return;
      }
      els.homePrompt.value = "";
      startTask(prompt);
    });

    els.chatForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const prompt = els.chatPrompt.value.trim();
      if (!prompt) {
        toast("پیام خالی است.", "error");
        els.chatPrompt.focus();
        return;
      }
      els.chatPrompt.value = "";
      updateChatCount();
      if (state.fastMode) startInstant(prompt);
      else startTask(prompt);
    });

    if (els.chatFast) {
      els.chatFast.addEventListener("click", () => {
        state.fastMode = !state.fastMode;
        renderFastToggle();
        toast(
          state.fastMode
            ? "حالت پاسخ فوری روشن شد؛ مدیر با Groq کوتاه پاسخ می‌دهد."
            : "حالت کار کامل روشن شد؛ هفت کارمند کار را اجرا می‌کنند.",
          "info"
        );
      });
      renderFastToggle();
    }

    els.chatPrompt.addEventListener("input", updateChatCount);
    els.chatPrompt.addEventListener("keydown", (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
        event.preventDefault();
        els.chatForm.requestSubmit();
      }
    });

    els.chatNew.addEventListener("click", newConversation);
    if (els.chatHistoryToggle) {
      els.chatHistoryToggle.addEventListener("click", async () => {
        await loadConversations(els.conversationSearch?.value || "");
        toggleConversationDrawer(true);
      });
    }
    if (els.conversationClose) {
      els.conversationClose.addEventListener("click", () => toggleConversationDrawer(false));
    }
    if (els.conversationSearch) {
      let searchTimer = 0;
      els.conversationSearch.addEventListener("input", () => {
        window.clearTimeout(searchTimer);
        searchTimer = window.setTimeout(() => loadConversations(els.conversationSearch.value), 250);
      });
    }
    if (els.conversationList) {
      els.conversationList.addEventListener("click", (event) => {
        const rename = event.target.closest("[data-rename-conversation]");
        if (rename) {
          event.stopPropagation();
          renameConversation(rename.dataset.renameConversation);
          return;
        }
        const remove = event.target.closest("[data-delete-conversation]");
        if (remove) {
          event.stopPropagation();
          deleteConversation(remove.dataset.deleteConversation);
          return;
        }
        const item = event.target.closest("[data-conversation-id]");
        if (item) openConversation(item.dataset.conversationId);
      });
    }
    if (els.chatAttach) els.chatAttach.addEventListener("click", () => els.chatFiles?.click());
    if (els.chatFiles) els.chatFiles.addEventListener("change", (event) => handleAttachmentFiles(event.target.files));
    if (els.attachmentPreview) {
      els.attachmentPreview.addEventListener("click", (event) => {
        const remove = event.target.closest("[data-remove-attachment]");
        if (!remove) return;
        state.attachments.splice(Number(remove.dataset.removeAttachment), 1);
        renderAttachmentPreview();
      });
    }
    if (els.chatStop) {
      els.chatStop.addEventListener("click", () => {
        if (state.instantController) {
          state.instantController.abort();
          toast("تولید پاسخ متوقف شد.", "info");
        } else {
          cancelTask();
        }
      });
    }

    els.homeVoice.addEventListener("click", () =>
      startVoice({
        input: els.homePrompt,
        form: els.homeForm,
        status: els.homeVoiceStatus,
        button: els.homeVoice,
        label: "گفتگوی صوتی خانه",
        autoSend: true,
        fast: true,
      })
    );
    els.chatVoice.addEventListener("click", () =>
      startVoice({
        input: els.chatPrompt,
        form: els.chatForm,
        status: els.voiceHint,
        button: els.chatVoice,
        label: "گفتگوی صوتی مدیر",
        autoSend: true,
        fast: true,
      })
    );

    if (els.authForm) {
      els.authForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const token = String(els.authToken?.value || "").trim();
        if (!token) return;
        try {
          const response = await fetch("/api/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ token }),
          });
          const data = await response.json().catch(() => ({}));
          if (!response.ok) throw new Error(data.detail || "ورود ممکن نشد.");
          window.location.reload();
        } catch (error) {
          showAuthGate(error.message || "ورود ممکن نشد.");
        }
      });
    }
    els.cancelBtn.addEventListener("click", cancelTask);
    els.employeesRefresh.addEventListener("click", () => {
      loadStats();
      loadEmployees();
      syncLiveEmployees();
      toast("وضعیت کارمندان تازه شد.", "success");
    });
    if (els.employeeModalClose) els.employeeModalClose.addEventListener("click", closeEmployeeModal);
    if (els.employeeModal) {
      els.employeeModal.addEventListener("click", (event) => {
        if (event.target === els.employeeModal) closeEmployeeModal();
      });
    }
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && els.employeeModal && !els.employeeModal.hidden) closeEmployeeModal();
    });
    els.statsRefresh.addEventListener("click", loadStats);
    els.settingsRefresh.addEventListener("click", loadStatus);
    els.cinemaRefresh.addEventListener("click", loadCinema);
    if (els.healingRefresh) els.healingRefresh.addEventListener("click", loadHealing);
    if (els.healingCheck) els.healingCheck.addEventListener("click", () => runHealingCheck(els.healingCheck));
    if (els.settingsHealCheck) els.settingsHealCheck.addEventListener("click", () => runHealingCheck(els.settingsHealCheck));

    els.cinemaForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const idea = els.cinemaPrompt.value.trim();
      if (!idea) {
        toast("ایدهٔ سریال را بنویس.", "error");
        els.cinemaPrompt.focus();
        return;
      }
      const episodes = els.cinemaEpisodes.value;
      const seconds = els.cinemaSeconds.value;
      const style = els.cinemaStyle.value.trim() || "سینمایی و مستند";
      const aspect = els.cinemaAspect.value;
      const prompt = `یک سریال ویدیویی ${toFa(episodes)} قسمتی دربارهٔ این ایده بساز: ${idea}\nطول هر قسمت حدود ${toFa(seconds)} ثانیه، سبک بصری ${style} و نسبت تصویر ${aspect}. پس از ساخت، وضعیت پروژه را پیگیری کن و در صورت آماده بودن، قسمت‌ها را برای انتشار در یوتیوب و تلگرام آماده کن.`;
      startTask(prompt);
    });

    bindSchedulerEvents();
    updateChatCount();
    renderNetworkPicker();
    renderDayPicker();
  }

  function applyPreset(key) {
    const prompt = PRESETS[key];
    if (!prompt) return;
    els.chatPrompt.value = prompt;
    updateChatCount();
    window.setTimeout(() => els.chatPrompt.focus(), 220);
  }

  function updateChatCount() {
    els.chatCharCount.textContent = toFa(els.chatPrompt.value.length);
  }

  // ------------------------------ data loading ------------------------------

  async function loadEmployees() {
    try {
      const data = await api("/api/employees");
      state.employees = data.employees || [];
      state.tools = data.tools || [];
    } catch {
      state.employees = FALLBACK_EMPLOYEES;
      state.tools = [];
    }
    state.employeeMap = new Map(state.employees.map((item) => [item.id, item]));
    state.toolMap = new Map(state.tools.map((item) => [item.id, item]));
    if (!state.employees.length) state.employees = FALLBACK_EMPLOYEES;
    els.toolCount.textContent = state.tools.length ? `${toFa(state.tools.length)} ابزار` : "—";
    renderEmployeeGrid();
    renderEmployeeTable();
    renderEmployeeChart();
    if (office3d.ready) buildOfficeDesks();
  }

  function renderHealing(data) {
    if (!data) return;
    const status = data.status || state.status?.healing || {};
    const summary = data.summary || status.summary || {};
    const issues = Array.isArray(data.issues) ? data.issues : [];
    const open = Number(summary.open || 0);
    const total = Number(summary.total || issues.length || 0);
    const healed = Number(summary.healed || 0);
    const pushed = Number(summary.pushed || 0);
    const failed = Number(summary.failed || 0);

    if (els.healingHeadline) {
      els.healingHeadline.textContent = status.running
        ? "مهندس خودکار در حال بررسی است"
        : open
          ? `${toFa(open)} پروندهٔ باز نیازمند توجه`
          : "سیستم سالم و آمادهٔ کار است";
    }
    if (els.healingSummaryText) {
      els.healingSummaryText.textContent = status.enabled
        ? "نگهبان فعال است؛ خطاهای سیستمی ثبت می‌شوند و اصلاح فقط پس از سبز شدن pytest منتشر می‌شود."
        : "نگهبان خاموش است؛ برای فعال‌سازی OFFICE_SELF_HEAL_ENABLED را روشن کنید.";
    }
    if (els.healingStatusPill) {
      const cls = status.enabled ? "status-active" : "status-error";
      els.healingStatusPill.className = `status-pill ${cls}`;
      els.healingStatusPill.textContent = status.running
        ? "در حال خودترمیمی"
        : status.enabled
          ? "نگهبان فعال"
          : "نگهبان خاموش";
    }
    if (els.healingLastCheck) {
      const last = status.last_check_at || summary.last_issue_at;
      els.healingLastCheck.textContent = last ? `آخرین فعالیت: ${fmtDate(last)}` : "هنوز بررسی‌ای انجام نشده است.";
    }

    if (els.healingKpis) {
      const kpis = [
        { label: "کل پرونده‌ها", value: total, hint: "خطا و بررسی" },
        { label: "پرونده‌های باز", value: open, hint: "نیازمند توجه" },
        { label: "ترمیم/سالم", value: healed, hint: "بدون تغییر یا اصلاح‌شده" },
        { label: "منتشرشده", value: pushed, hint: "push موفق به GitHub" },
        { label: "ناموفق", value: failed, hint: "نیازمند بررسی دستی" },
      ];
      els.healingKpis.innerHTML = kpis
        .map(
          (item) => `<article class="healing-kpi"><span>${escapeHtml(item.label)}</span><strong>${toFa(item.value)}</strong><small>${escapeHtml(item.hint)}</small></article>`
        )
        .join("");
    }

    if (els.healingIssueCount) {
      els.healingIssueCount.textContent = `${toFa(issues.length)} گزارش`;
    }
    if (els.healingIssues) {
      if (!issues.length) {
        els.healingIssues.innerHTML = '<div class="healing-empty">هنوز خطای سیستمی ثبت نشده است. با دکمهٔ بالا یک بررسی کامل شروع کنید.</div>';
      } else {
        els.healingIssues.innerHTML = issues.map(renderHealingIssue).join("");
      }
    }

    if (els.healingEngineer) {
      const engineer = status.engineer || {};
      const repo = status.repo || {};
      els.healingEngineer.innerHTML = `
        <div class="healing-engineer">
          ${engineerRow("کارمند مسئول", escapeHtml(engineer.agent_name || "برنامه‌نویس و عیب‌یاب"))}
          ${engineerRow("Groq", engineer.groq_configured ? "کلید فعال" : "کلید تنظیم نشده", engineer.groq_configured ? "good" : "warn")}
          ${engineerRow("OpenRouter", engineer.openrouter_configured ? "کلید فعال" : "کلید تنظیم نشده", engineer.openrouter_configured ? "good" : "warn")}
          ${engineerRow("ترتیب مدل‌ها", "Groq → OpenRouter → Pollinations")}
          ${engineerRow("مخزن", `${escapeHtml(repo.remote || "origin")}/${escapeHtml(repo.branch || "main")}`)}
          ${engineerRow("انتشار خودکار", status.auto_push ? "فعال" : "خاموش", status.auto_push ? "good" : "warn")}
          ${engineerRow("به‌روزرسانی سرور", status.auto_restart ? "execv خودکار" : status.auto_reload ? "reload خودکار" : "دستی", status.auto_restart || status.auto_reload ? "good" : "warn")}
          ${engineerRow("محیط ایزوله", repo.is_git ? "آماده" : "مخزن گیت پیدا نشد", repo.is_git ? "good" : "warn")}
        </div>`;
    }
    if (els.healingGuardrails) {
      const guardrails = status.guardrails || [
        "فقط فایل‌های app/ و static/ قابل تغییر هستند",
        "تغییر tests برای جلوگیری از تضعیف آزمون‌ها ممنوع است",
        "هیچ تغییری بدون سبز شدن کامل pytest منتشر نمی‌شود",
      ];
      els.healingGuardrails.innerHTML = guardrails.map((item) => `<li>${escapeHtml(item)}</li>`).join("");
    }
    if (els.healingDetail) {
      const selected = issues.find((item) => item.id === state.selectedHealingId) || issues[0] || null;
      renderHealingDetail(selected);
    }
    if (els.settingsHealingState) {
      els.settingsHealingState.textContent = status.running
        ? "مهندس خودکار در حال کار است…"
        : open
          ? `${toFa(open)} پروندهٔ باز · ${toFa(pushed)} انتشار موفق`
          : "همه‌چیز سالم است · آمادهٔ بررسی";
    }
  }

  function engineerRow(label, value, tone = "") {
    return `<div class="healing-engineer-row"><span>${escapeHtml(label)}</span><strong class="${tone}">${value}</strong></div>`;
  }

  function renderHealingIssue(issue) {
    const status = HEAL_STATUS[issue.status] || HEAL_STATUS.recorded;
    const canRepair = !["healed", "healthy", "skipped", "external", "reported", "tested"].includes(issue.status);
    const tests = issue.tests_ok === true ? "تست سبز" : issue.tests_ok === false ? "تست ناموفق" : "تست نشده";
    return `
      <article class="healing-issue">
        <div class="healing-issue-head">
          <div class="healing-issue-title">
            <strong>${escapeHtml(issue.title || "پروندهٔ خودترمیمی")}</strong>
            <span>${escapeHtml(issue.kind || "system")} · ${fmtDate(issue.created_at)}${issue.attempts ? ` · تلاش ${toFa(issue.attempts)}` : ""}</span>
          </div>
          <span class="heal-status heal-status-${escapeAttr(status.cls)}">${escapeHtml(status.label)}</span>
        </div>
        ${issue.error ? `<p class="healing-issue-error">${escapeHtml(truncate(issue.error, 260))}</p>` : ""}
        ${issue.analysis ? `<p class="healing-issue-analysis"><strong>تحلیل:</strong> ${escapeHtml(truncate(issue.analysis, 220))}</p>` : ""}
        <div class="healing-issue-meta">
          <span class="healing-chip ${issue.tests_ok === true ? "good" : issue.tests_ok === false ? "bad" : ""}">${tests}</span>
          ${issue.pushed ? '<span class="healing-chip good">push موفق</span>' : ""}
          ${issue.commit_sha ? `<span class="healing-chip">${escapeHtml(issue.commit_sha.slice(0, 8))}</span>` : ""}
          ${issue.duration_ms ? `<span class="healing-chip">${fmtDuration(issue.duration_ms)}</span>` : ""}
        </div>
        <div class="healing-issue-actions">
          ${canRepair ? `<button type="button" data-heal-repair="${escapeAttr(issue.id)}">ارسال به مهندس</button>` : ""}
          <button type="button" data-heal-select="${escapeAttr(issue.id)}">جزئیات</button>
        </div>
      </article>`;
  }

  function renderHealingDetail(issue) {
    if (!issue) {
      els.healingDetailBadge.textContent = "—";
      els.healingDetail.innerHTML = '<p class="muted small">هنوز پرونده‌ای وجود ندارد.</p>';
      return;
    }
    const status = HEAL_STATUS[issue.status] || HEAL_STATUS.recorded;
    els.healingDetailBadge.textContent = status.label;
    els.healingDetail.innerHTML = `
      <div class="healing-detail-grid">
        <div class="healing-detail-block"><span>پرونده</span><strong>${escapeHtml(issue.id)}</strong></div>
        <div class="healing-detail-block"><span>وضعیت</span><strong>${escapeHtml(status.label)}</strong></div>
        <div class="healing-detail-block"><span>آخرین به‌روزرسانی</span><strong>${fmtDate(issue.updated_at)}</strong></div>
        <div class="healing-detail-block"><span>تست‌ها</span><strong>${issue.tests_ok === true ? "سبز" : issue.tests_ok === false ? "ناموفق" : "اجرا نشده"}</strong></div>
        <div class="healing-detail-block"><span>کامیت</span><strong>${escapeHtml(issue.commit_sha || "—")}</strong></div>
        <div class="healing-detail-block"><span>انتشار</span><strong>${issue.pushed ? "به GitHub push شد" : "منتشر نشده"}</strong></div>
      </div>
      ${issue.analysis ? `<div class="healing-detail-block"><span>تحلیل مهندس</span><strong>${escapeHtml(issue.analysis)}</strong></div>` : ""}
      ${issue.report ? `<pre class="healing-pre fa">${escapeHtml(issue.report)}</pre>` : ""}
      ${issue.test_output ? `<pre class="healing-pre">${escapeHtml(truncate(issue.test_output, 6000))}</pre>` : ""}
      ${issue.error ? `<pre class="healing-pre fa">${escapeHtml(truncate(issue.error, 5000))}</pre>` : ""}
    `;
  }

  async function loadHealing() {
    try {
      const data = await api("/api/healing?limit=40", { timeout: 25000 });
      state.healing = data;
      renderHealing(data);
    } catch {
      if (state.view === "healing") {
        els.healingHeadline.textContent = "گزارش خودترمیمی در دسترس نیست";
        els.healingSummaryText.textContent = "اتصال سرور یا پایگاه داده را بررسی کنید.";
        els.healingIssues.innerHTML = '<div class="healing-empty">گزارش‌ها خوانده نشدند.</div>';
      }
    }
  }

  async function runHealingCheck(button) {
    if (button.dataset.busy === "1") return;
    button.dataset.busy = "1";
    button.disabled = true;
    const previous = button.innerHTML;
    button.innerHTML = '<span class="healing-spinner"></span> در حال شروع بررسی…';
    try {
      await api("/api/healing/check", {
        method: "POST",
        body: { auto_fix: true },
        timeout: 30000,
      });
      toast("بررسی سلامت و خودترمیمی شروع شد؛ نتیجه در همین تب به‌روز می‌شود.", "success", 6000);
      await loadHealing();
      window.setTimeout(loadHealing, 2500);
      window.setTimeout(loadHealing, 7000);
    } catch (error) {
      toast(error.message || "شروع بررسی خودترمیمی ممکن نشد.", "error", 7000);
    } finally {
      button.disabled = false;
      button.dataset.busy = "0";
      button.innerHTML = previous;
    }
  }

  async function repairHealing(issueId, button) {
    if (!issueId) return;
    button.disabled = true;
    const previous = button.textContent;
    button.textContent = "در حال ارسال…";
    try {
      await api(`/api/healing/issues/${encodeURIComponent(issueId)}/repair`, {
        method: "POST",
        timeout: 30000,
      });
      toast("پرونده به مهندس خودکار سپرده شد.", "success", 5000);
      await loadHealing();
    } catch (error) {
      toast(error.message || "ارسال پرونده به مهندس ممکن نشد.", "error", 7000);
      button.disabled = false;
      button.textContent = previous;
    }
  }

  async function loadStatus() {
    try {
      const status = await api("/api/status", { timeout: 25000 });
      state.status = status;
      renderStatus(status);
      if (status.bamyan) renderCinemaStatus(status.bamyan);
    } catch {
      els.modelText.textContent = "وضعیت نامشخص";
      setOffice("error");
      els.llmSummary.textContent = "دردسترس نیست";
      els.llmSummary.className = "bad";
      els.composioSummary.textContent = "دردسترس نیست";
      els.composioSummary.className = "bad";
      renderSettingsError();
    }
  }

  async function loadStats() {
    try {
      state.stats = await api("/api/stats?days=7");
      renderHome();
      renderStats();
      renderEmployeeGrid();
      renderEmployeeTable();
      renderEmployeeChart();
    } catch {
      /* keep previous snapshot */
    }
  }

  async function loadHistory() {
    try {
      const data = await api("/api/tasks?limit=20");
      state.history = data.tasks || [];
      renderRecentTasks();
      renderCinemaRecent();
      renderHome();
    } catch {
      /* keep previous history */
    }
  }

  async function loadSchedules() {
    try {
      const data = await api("/api/schedules");
      state.scheduler = data.scheduler || state.scheduler;
      state.schedules = data.schedules || [];
      renderSchedulerStatus();
      renderScheduleList();
      renderHome();
    } catch {
      /* keep last known scheduler state */
    }
  }

  async function loadCinema() {
    try {
      const data = await api("/api/cinema/status", { timeout: 25000 });
      state.cinemaStatus = data.status || null;
      renderCinemaStatus(state.cinemaStatus);
    } catch (error) {
      renderCinemaStatus({
        reachable: false,
        error: error.message || "ارتباط با استودیو برقرار نشد.",
      });
    }
  }

  // ------------------------------ status ------------------------------

  const PROVIDER_LABELS = { groq: "Groq", openrouter: "OpenRouter", pollinations: "Pollinations" };

  function providerLabel(provider) {
    return PROVIDER_LABELS[provider] || provider || "—";
  }

  function renderFastToggle() {
    if (!els.chatFast) return;
    els.chatFast.classList.toggle("is-on", state.fastMode);
    els.chatFast.setAttribute("aria-pressed", state.fastMode ? "true" : "false");
  }

  function renderStatus(status) {
    const llm = status.llm || {};
    const provider = providerLabel(llm.provider);
    const model = llm.model || "—";
    els.modelText.textContent = `${provider} · ${model}`;
    const latency = llm.last_latency_ms ? ` · آخرین پاسخ ${toFa(llm.last_latency_ms)} میلی‌ثانیه` : "";
    els.modelPill.title = llm.groq_configured
      ? `Groq فعال است (${llm.groq_active_model || llm.groq_model})${latency}`
      : llm.openrouter_configured
        ? `OpenRouter فعال است (${llm.openrouter_model})${latency}`
        : `مدل رایگان Pollinations (${llm.pollinations_model})؛ کلید Groq یا OpenRouter تنظیم نشده است.`;
    if (!state.busy) setOffice("idle");

    els.llmSummary.textContent = provider;
    els.llmSummary.className = "good";
    if (els.voiceHint && llm.groq_stt_configured) {
      els.voiceHint.textContent = `گفتار با ${llm.groq_stt_model} در Groq به متن تبدیل می‌شود؛ پاسخ کوتاه و فوری.`;
    }

    const voice = status.llm || {};
    if (els.voiceSummary) {
      els.voiceSummary.textContent = voice.groq_stt_configured
        ? voice.groq_stt_model || "Whisper"
        : "تنظیم نشده";
      els.voiceSummary.className = voice.groq_stt_configured ? "good" : "warn";
    }
    const images = status.images || {};
    if (els.imageSummary) {
      const usingCloudflare = images.provider === "cloudflare" && images.cloudflare_available;
      els.imageSummary.textContent = usingCloudflare ? "Workers AI" : "Pollinations";
      els.imageSummary.className = usingCloudflare ? "good" : "warn";
    }
    const mobile = status.mobile || {};
    if (els.mobileSummary) {
      els.mobileSummary.textContent = !mobile.configured
        ? "تنظیم نشده"
        : mobile.reachable
          ? `${toFa(mobile.device_count || 0)} گوشی`
          : "دردسترس نیست";
      els.mobileSummary.className = mobile.configured && mobile.reachable ? "good" : mobile.configured ? "warn" : "bad";
    }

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

    const bamyan = status.bamyan || {};
    els.bamyanSummary.textContent = bamyan.reachable
      ? bamyan.version
        ? `نسخهٔ ${toFa(bamyan.version)}`
        : "در دسترس"
      : "در دسترس نیست";
    els.bamyanSummary.className = bamyan.reachable ? "good" : "bad";

    renderSchedulerStatus();
    renderSettings(status);
  }

  function serviceState(ok, warn = false) {
    if (ok) return { cls: "good", label: "متصل است", dot: "" };
    if (warn) return { cls: "warn", label: "نیاز به بررسی", dot: "warn" };
    return { cls: "bad", label: "اتصال لازم است", dot: "bad" };
  }

  function renderSettings(status) {
    if (!status) {
      renderSettingsError();
      return;
    }
    const llm = status.llm || {};
    const composio = status.composio || {};
    const github = status.github || {};
    const bamyan = status.bamyan || {};
    const images = status.images || {};
    const mobile = status.mobile || {};
    const connections = composio.connections || {};

    const cards = [
      {
        icon: "⌘",
        title: "GitHub",
        note: github.configured
          ? "توکن برای انتشار و آپلود پروژه آماده است."
          : "برای انتشار پروژه، GITHUB_TOKEN یا Composio GitHub را وصل کنید.",
        state: github.configured ? serviceState(true) : serviceState(false, true),
      },
      {
        icon: "◈",
        title: "Composio",
        note: composio.configured
          ? composio.reachable
            ? "کلید فعال است و وضعیت حساب‌ها خوانده می‌شود."
            : "کلید تنظیم شده اما سرویس در دسترس نیست."
          : "کلید COMPOSIO_API_KEY تنظیم نشده است.",
        state: composio.configured && composio.reachable ? serviceState(true) : serviceState(false, composio.configured),
      },
      {
        icon: "⚡",
        title: "Groq (گفتگوی فوری و صدا)",
        note: llm.groq_configured
          ? `مدل گفتگو ${llm.groq_active_model || llm.groq_model} و گفتار ${llm.groq_stt_model} فعال است.`
          : "کلید GROQ_API_KEY تنظیم نشده؛ پاسخ‌ها کندتر و با Pollinations است.",
        state: llm.groq_configured ? serviceState(true) : serviceState(false, true),
      },
      {
        icon: "▤",
        title: "Cloudflare Workers AI",
        note: images.configured
          ? images.cloudflare_available
            ? `تصویر با ${images.cloudflare_model} ساخته می‌شود.`
            : images.last_error || "مجوز Workers AI روی توکن Cloudflare فعال نیست."
          : "کلید Cloudflare تنظیم نشده؛ تصویر با Pollinations ساخته می‌شود.",
        state: images.configured && images.cloudflare_available ? serviceState(true) : serviceState(false, images.configured),
      },
      {
        icon: "▢",
        title: "MobileRun (گوشی)",
        note: mobile.configured
          ? mobile.reachable
            ? `${toFa(mobile.device_count || 0)} گوشی آماده؛ کنترل مرورگر، فیسبوک شخصی و یوتیوب.`
            : mobile.error || "کلید تنظیم شده اما سرویس در دسترس نیست."
          : "کلید MOBILERUN_API_KEY تنظیم نشده است.",
        state: mobile.configured && mobile.reachable ? serviceState(true) : serviceState(false, mobile.configured),
      },
      {
        icon: "◇",
        title: "OpenRouter / Pollinations",
        note: llm.openrouter_configured
          ? `مدل ${llm.openrouter_model || "OpenRouter"} آمادهٔ پشتیبان است.`
          : "کلید OpenRouter تنظیم نشده؛ پشتیبان رایگان Pollinations فعال است.",
        state: llm.openrouter_configured ? serviceState(true) : serviceState(false, true),
      },
      {
        icon: "▣",
        title: "Google Drive",
        note: connections.googledrive?.connected ? "برای بایگانی فایل‌ها آماده است." : "حساب گوگل درایو را در Composio وصل کنید.",
        state: connections.googledrive?.connected ? serviceState(true) : serviceState(false, composio.configured),
      },
      {
        icon: "▶",
        title: "YouTube",
        note: connections.youtube?.connected ? "انتشار ویدیو در یوتیوب فعال است." : "برای انتشار ویدیو، اتصال یوتیوب لازم است.",
        state: connections.youtube?.connected ? serviceState(true) : serviceState(false, composio.configured),
      },
      {
        icon: "f",
        title: "Facebook",
        note: connections.facebook?.connected ? "انتشار پست در صفحهٔ فیسبوک فعال است." : "صفحهٔ فیسبوک را در Composio وصل کنید.",
        state: connections.facebook?.connected ? serviceState(true) : serviceState(false, composio.configured),
      },
      {
        icon: "✈",
        title: "Telegram",
        note: connections.telegram?.connected ? "ارسال پیام و انتشار در تلگرام فعال است." : "برای ارسال پیام، اتصال تلگرام لازم است.",
        state: connections.telegram?.connected ? serviceState(true) : serviceState(false, composio.configured),
      },
    ];

    els.settingsServices.innerHTML = cards
      .map(
        (card) => `
        <article class="service-card">
          <div class="service-card-head">
            <span class="service-icon" aria-hidden="true">${card.icon}</span>
            <h3>${escapeHtml(card.title)}</h3>
          </div>
          <p>${escapeHtml(card.note)}</p>
          <span class="service-status ${card.state.cls}"><span class="dot ${card.state.dot}"></span>${card.state.label}</span>
        </article>`
      )
      .join("");

    const order = ["googledrive", "github", "youtube", "facebook", "telegram", "gmail"];
    els.settingsConnections.innerHTML = order
      .map((slug) => {
        const item = connections[slug] || { connected: false, status: "" };
        const label = CONNECTION_LABELS[slug] || slug;
        const statusText = item.connected ? "متصل است" : composio.configured ? "اتصال لازم است" : "کلید تنظیم نشده";
        return `
          <div class="connection-row">
            <span class="service-icon" aria-hidden="true">${CONNECTION_ICONS[slug] || "⌁"}</span>
            <div><strong>${escapeHtml(label)}</strong><span>${escapeHtml(statusText)}</span></div>
            ${
              item.connected
                ? '<button class="btn btn-ghost" type="button" disabled>متصل</button>'
                : `<button class="btn btn-ghost" type="button" data-connect="${escapeAttr(slug)}">اتصال</button>`
            }
          </div>`;
      })
      .join("");

    if (els.settingsDevices) {
      const devices = mobile.devices || [];
      if (!mobile.configured) {
        els.settingsDevices.innerHTML =
          '<p class="muted small">MobileRun تنظیم نشده است؛ کلید <code>MOBILERUN_API_KEY</code> را در Secrets بگذارید تا کنترل مرورگر، فیسبوک شخصی و یوتیوب روی گوشی فعال شود.</p>';
      } else if (!devices.length) {
        els.settingsDevices.innerHTML = `<p class="muted small">${escapeHtml(mobile.hint || "هیچ گوشی‌ای در حساب MobileRun ثبت نشده است.")}</p>`;
      } else {
        els.settingsDevices.innerHTML = `
          <h3 class="devices-title">گوشی‌های MobileRun</h3>
          ${devices
            .map(
              (device) => `<div class="connection-row">
                <span class="service-icon" aria-hidden="true">▢</span>
                <div><strong>${escapeHtml(device.name || device.id)}</strong><span>${escapeHtml(device.platform || "—")} · ${escapeHtml(device.status || "—")}</span></div>
                <span class="badge">${escapeHtml(device.id)}</span>
              </div>`
            )
            .join("")}`;
      }
    }

    const noteParts = [];
    if (!composio.configured) {
      noteParts.push("<strong>Composio تنظیم نشده است.</strong> کلید <code>COMPOSIO_API_KEY</code> را در Secrets بگذارید تا ابزارهای ابری فعال شوند.");
    } else if (composio.execution_available === false) {
      noteParts.push("<strong>اجرای ابزارها نیاز به مجوز دارد.</strong> در داشبورد Composio دسترسی <code>tool_execution</code> را روی write بگذارید و حساب‌های لازم را وصل کنید.");
    } else if (composio.reachable) {
      const missing = Object.values(connections).filter((item) => !item.connected);
      if (missing.length) {
        noteParts.push(`<strong>${toFa(missing.length)} اتصال ناقص است.</strong> ${escapeHtml(missing.map((item) => item.label || CONNECTION_LABELS[item.toolkit] || item.toolkit).join("، "))} را از همین صفحه یا داشبورد Composio وصل کنید.`);
      } else {
        noteParts.push("<strong>همهٔ اتصال‌های اصلی برقرارند.</strong> ابزارهای ابری آمادهٔ اجرا هستند.");
      }
    }
    if (!llm.groq_configured) {
      noteParts.push("کلید <code>GROQ_API_KEY</code> تنظیم نشده؛ گفتگوی فوری و تبدیل صدای Whisper کندتر یا غیرفعال است.");
    }
    if (images.configured && !images.cloudflare_available) {
      noteParts.push("توکن Cloudflare فعال است اما Workers AI اجازه نداد؛ در داشبورد Cloudflare مجوز <strong>Workers AI</strong> را به توکن بدهید.");
    }
    if (mobile.configured && mobile.reachable && !(mobile.device_count || 0)) {
      noteParts.push("در حساب MobileRun گوشی‌ای ثبت نشده؛ برای کنترل مرورگر، فیسبوک شخصی و یوتیوب یک گوشی بسازید.");
    }
    if (!llm.groq_configured && !llm.openrouter_configured) {
      noteParts.push("مغز رایگان <strong>Pollinations</strong> فعال است؛ برای سرعت بیشتر <code>GROQ_API_KEY</code> را تنظیم کنید.");
    }
    if (!bamyan.reachable) {
      noteParts.push("استودیوی بامیان در دسترس نیست؛ ساخت ویدیو تا بیدار شدن سرویس ممکن است خطا بدهد.");
    }
    els.settingsNote.innerHTML = noteParts.join(" ") || "همهٔ سرویس‌های اصلی در وضعیت عادی هستند.";

    els.toolCount.textContent = state.tools.length ? `${toFa(state.tools.length)} ابزار` : "—";
    els.schedulerSummary.textContent = status.scheduler?.running
      ? `${toFa(status.scheduler.enabled_jobs || 0)} فعال از ${toFa(status.scheduler.jobs || 0)}`
      : "خاموش";
    els.schedulerSummary.className = status.scheduler?.running ? "good" : "warn";
    if (els.settingsHealingState && status.healing) {
      const healing = status.healing;
      const summary = healing.summary || {};
      els.settingsHealingState.textContent = healing.running
        ? "مهندس خودکار در حال کار است…"
        : summary.open
          ? `${toFa(summary.open)} پروندهٔ باز · ${toFa(summary.pushed || 0)} انتشار موفق`
          : "همه‌چیز سالم است · آمادهٔ بررسی";
    }
  }

  function renderSettingsError() {
    els.settingsServices.innerHTML = '<p class="muted">وضعیت سرویس‌ها در دسترس نیست. اتصال سرور را بررسی کنید.</p>';
    els.settingsConnections.innerHTML = "";
    els.settingsNote.textContent = "برای مشاهدهٔ وضعیت اتصال‌ها، سرور دفتر باید در دسترس باشد.";
  }

  async function connectToolkit(toolkit, button) {
    const previous = button.textContent;
    button.disabled = true;
    button.textContent = "در حال اتصال…";
    try {
      const result = await api(`/api/connect/${toolkit}`, { method: "POST", timeout: 30000 });
      if (result.redirect_url) {
        window.open(result.redirect_url, "_blank", "noopener,noreferrer");
        toast("صفحهٔ اجازهٔ دسترسی باز شد. پس از تأیید، وضعیت را به‌روزرسانی کنید.", "info", 8000);
      } else {
        toast("درخواست اتصال ثبت شد. برای تکمیل، داشبورد Composio را بررسی کنید.", "info", 8000);
      }
      loadStatus();
    } catch (error) {
      toast(error.message || "اتصال ممکن نشد.", "error", 8000);
      button.disabled = false;
      button.textContent = previous;
    }
  }

  // ------------------------------ home ------------------------------

  function renderHome() {
    const stats = state.stats;
    const tasks = stats?.tasks || {};
    els.homeTasks.textContent = toFa(tasks.total ?? state.history.length ?? 0);
    els.homeSuccess.textContent = `${toFa(tasks.success_rate ?? 0)}٪`;
    els.homeEmployees.textContent = toFa(state.employees.length || 7);
    els.homeSchedules.textContent = toFa(stats?.schedules?.enabled ?? state.scheduler?.enabled_jobs ?? 0);
  }

  // ------------------------------ employees ------------------------------

  function employeeStatsMap() {
    const map = new Map();
    (state.stats?.employees || []).forEach((item) => map.set(item.agent_id, item));
    return map;
  }

  function employeeProgress(employee, stats) {
    const live = state.liveEmployees.get(employee.id);
    if (live && (live.status === "working" || live.status === "planning")) {
      return Math.max(4, Math.min(100, Number(live.progress || 0)));
    }
    const steps = Number(stats?.steps || 0);
    const completed = Number(stats?.completed || 0);
    if (!steps) return 0;
    return Math.min(100, Math.round((completed / steps) * 100));
  }

  function renderEmployeeGrid() {
    if (!els.employeeGrid) return;
    const statsMap = employeeStatsMap();
    els.employeeGrid.innerHTML = state.employees
      .map((employee) => {
        const stats = statsMap.get(employee.id) || { steps: 0, completed: 0, tools_ok: 0, tools_failed: 0 };
        const live = state.liveEmployees.get(employee.id) || { status: "idle", activity: "" };
        const info = EMPLOYEE_STATUS[live.status] || EMPLOYEE_STATUS.idle;
        const progress = employeeProgress(employee, stats);
        return `
          <article class="employee-card ${live.status === "working" || live.status === "planning" ? "is-working" : ""} ${live.status === "error" ? "is-error" : ""}" data-employee="${escapeAttr(employee.id)}" style="--accent:${escapeAttr(employee.accent || "#d9b45b")}">
            <div class="employee-card-top">
              <span class="employee-avatar" aria-hidden="true">${agentBadge(employee.id)}</span>
              <div><h3>${escapeHtml(employee.name)}</h3><span class="employee-card-role">${escapeHtml(employee.role || "")}</span></div>
              <div class="employee-card-status">${statusPill(live.status, EMPLOYEE_STATUS)}</div>
            </div>
            <div class="employee-progress">
              <div class="employee-progress-head"><span>پیشرفت</span><span>${toFa(progress)}٪</span></div>
              <div class="employee-progress-track"><span class="employee-progress-fill" style="width:${progress}%"></span></div>
            </div>
            <div class="employee-card-activity">${escapeHtml(live.activity || (live.status === "idle" ? "آمادهٔ دریافت کار" : info.label))}</div>
            <div class="employee-metrics">
              <div><strong>${toFa(stats.steps || 0)}</strong><span>گام</span></div>
              <div><strong>${toFa(stats.completed || 0)}</strong><span>کامل</span></div>
              <div><strong>${toFa(stats.tools_ok || 0)}</strong><span>ابزار موفق</span></div>
            </div>
          </article>`;
      })
      .join("");
  }

  function renderEmployeeTable() {
    if (!els.employeeTable) return;
    const statsMap = employeeStatsMap();
    els.employeeTable.innerHTML = state.employees
      .map((employee) => {
        const stats = statsMap.get(employee.id) || { steps: 0, completed: 0, tools_ok: 0, duration_ms: 0 };
        const live = state.liveEmployees.get(employee.id) || { status: "idle" };
        const avg = stats.steps ? Math.round((stats.duration_ms || 0) / stats.steps) : 0;
        return `<tr>
          <td><div class="agent-cell"><span class="employee-avatar" style="width:24px;height:24px;font-size:10px;border-radius:7px">${agentBadge(employee.id)}</span> <div><strong>${escapeHtml(employee.name)}</strong><span>${escapeHtml(employee.role || "")}</span></div></div></td>
          <td>${toFa(stats.steps || 0)}</td>
          <td>${toFa(stats.completed || 0)}</td>
          <td>${toFa(stats.tools_ok || 0)}</td>
          <td>${fmtDuration(avg)}</td>
          <td>${statusPill(live.status, EMPLOYEE_STATUS)}</td>
        </tr>`;
      })
      .join("");
  }

  function renderEmployeeChart() {
    if (!els.employeeActivityChart) return;
    const statsMap = employeeStatsMap();
    const rows = state.employees.map((employee) => ({
      employee,
      steps: Number(statsMap.get(employee.id)?.steps || 0),
    }));
    const max = Math.max(3, ...rows.map((row) => row.steps));
    const total = rows.reduce((sum, row) => sum + row.steps, 0);
    els.employeeChartTotal.textContent = `${toFa(total)} گام`;
    els.employeeActivityChart.innerHTML = rows
      .map(({ employee, steps }) => {
        const height = Math.max(2, Math.round((steps / max) * 100));
        return `<div class="bar-col" title="${escapeAttr(employee.name)}: ${toFa(steps)} گام">
          <span class="bar-value">${toFa(steps)}</span>
          <div class="bar-track"><span class="bar-fill" style="height:${height}%"></span></div>
          <span class="bar-label">${escapeHtml(truncate(employee.name, 14))}</span>
        </div>`;
      })
      .join("");
  }

  function setEmployeeLive(agentId, status, activity = "", progress = 0) {
    if (!agentId) return;
    state.liveEmployees.set(agentId, { status, activity, progress });
    setOfficeEmployeeStatus(agentId, status);
    const card = document.querySelector(`.employee-card[data-employee="${agentId}"]`);
    if (!card) {
      renderEmployeeGrid();
      renderEmployeeTable();
      return;
    }
    const info = EMPLOYEE_STATUS[status] || EMPLOYEE_STATUS.idle;
    const pill = card.querySelector(".status-pill");
    if (pill) {
      pill.className = `status-pill status-${info.cls}`;
      pill.textContent = info.label;
    }
    card.classList.toggle("is-working", status === "working" || status === "planning");
    card.classList.toggle("is-error", status === "error");
    const activityNode = card.querySelector(".employee-card-activity");
    if (activityNode) activityNode.textContent = activity || (status === "idle" ? "آمادهٔ دریافت کار" : info.label);
    const fill = card.querySelector(".employee-progress-fill");
    const label = card.querySelector(".employee-progress-head span:last-child");
    if (fill) fill.style.width = `${Math.max(0, Math.min(100, progress))}%`;
    if (label) label.textContent = `${toFa(Math.max(0, Math.min(100, progress)))}٪`;
  }

  function resetLiveEmployees() {
    state.liveEmployees.clear();
    renderEmployeeGrid();
    renderEmployeeTable();
  }

  // ------------------------------ 3D office (Three.js) ------------------------------

  const office3d = {
    ready: false,
    visible: false,
    scene: null,
    camera: null,
    renderer: null,
    controls: null,
    raycaster: null,
    pointer: null,
    clock: null,
    desks: new Map(),
    pickables: [],
    statuses: new Map(),
    deskLayer: null,
    core: null,
    raf: 0,
    observer: null,
    pointerStart: null,
    hoverPending: null,
  };

  const OFFICE_RADIUS = 5.9;

  function roundRectPath(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.lineTo(x + w - r, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h - r);
    ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    ctx.lineTo(x + r, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - r);
    ctx.lineTo(x, y + r);
    ctx.quadraticCurveTo(x, y, x + r, y);
    ctx.closePath();
  }

  function shortEmployeeName(name) {
    const words = String(name || "").trim().split(/\s+/).slice(0, 2).join(" ");
    return words.replace(/[،,:]+$/, "").replace(/\s+و$/, "");
  }

  function deskLabelTexture(text, accent) {
    const canvas = document.createElement("canvas");
    canvas.width = 512;
    canvas.height = 128;
    const ctx = canvas.getContext("2d");
    if (!ctx) return null;
    ctx.fillStyle = "rgba(5, 11, 23, 0.82)";
    roundRectPath(ctx, 4, 4, 504, 120, 30);
    ctx.fill();
    ctx.strokeStyle = accent;
    ctx.lineWidth = 3;
    roundRectPath(ctx, 4, 4, 504, 120, 30);
    ctx.stroke();
    ctx.fillStyle = "#f7f2e6";
    ctx.font = "700 58px Vazirmatn, Tahoma, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.direction = "rtl";
    ctx.fillText(text, 256, 68, 460);
    const texture = new THREE.CanvasTexture(canvas);
    texture.anisotropy = 4;
    return texture;
  }

  function buildDesk(employee, index) {
    const accent = new THREE.Color(employee.accent || "#d9b45b");
    const angle = (index / 7) * Math.PI * 2 + Math.PI / 2;
    const group = new THREE.Group();
    group.position.set(Math.cos(angle) * OFFICE_RADIUS, 0, Math.sin(angle) * OFFICE_RADIUS);
    group.lookAt(0, 0, 0);
    group.userData.agentId = employee.id;

    const wood = new THREE.MeshStandardMaterial({ color: 0x1b2740, roughness: 0.62, metalness: 0.28 });
    const woodDark = new THREE.MeshStandardMaterial({ color: 0x121c30, roughness: 0.78, metalness: 0.2 });
    const gold = new THREE.MeshStandardMaterial({
      color: 0xd9b45b,
      roughness: 0.32,
      metalness: 0.85,
      emissive: accent,
      emissiveIntensity: 0.32,
    });
    const fabric = new THREE.MeshStandardMaterial({ color: 0x0e1928, roughness: 0.9, metalness: 0.05 });

    const pedestal = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.3, 0.1, 40), woodDark);
    pedestal.position.y = 0.05;
    group.add(pedestal);

    const top = new THREE.Mesh(new THREE.BoxGeometry(2.5, 0.13, 1.25), wood);
    top.position.y = 0.8;
    group.add(top);

    const edge = new THREE.Mesh(new THREE.BoxGeometry(2.54, 0.03, 1.29), gold);
    edge.position.y = 0.87;
    group.add(edge);

    [-1.1, 1.1].forEach((x) => {
      [-0.5, 0.5].forEach((z) => {
        const leg = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.75, 0.1), woodDark);
        leg.position.set(x, 0.4, z);
        group.add(leg);
      });
    });

    const monitor = new THREE.Mesh(new THREE.BoxGeometry(1.04, 0.62, 0.07), woodDark);
    monitor.position.set(0, 1.35, -0.42);
    monitor.rotation.x = -0.08;
    group.add(monitor);

    const screenMaterial = new THREE.MeshStandardMaterial({
      color: 0x040c18,
      emissive: accent,
      emissiveIntensity: 0.22,
      roughness: 0.4,
      metalness: 0.1,
    });
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.94, 0.52), screenMaterial);
    screen.position.set(0, 1.35, -0.375);
    screen.rotation.x = -0.08;
    group.add(screen);

    const stand = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.3, 0.12), woodDark);
    stand.position.set(0, 0.99, -0.44);
    group.add(stand);

    const keyboard = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.04, 0.2), woodDark);
    keyboard.position.set(0, 0.88, 0.16);
    group.add(keyboard);

    const seat = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.36, 0.09, 24), fabric);
    seat.position.set(0, 0.5, 1.05);
    group.add(seat);

    const back = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.72, 0.09), fabric);
    back.position.set(0, 0.88, 1.36);
    group.add(back);

    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.33, 0.68, 22), gold.clone());
    body.position.set(0, 1.02, 1.05);
    group.add(body);

    const shoulders = new THREE.Mesh(new THREE.SphereGeometry(0.27, 20, 14), gold.clone());
    shoulders.position.set(0, 1.36, 1.05);
    shoulders.scale.set(1.15, 0.6, 1);
    group.add(shoulders);

    const headBaseY = 1.62;
    const head = new THREE.Mesh(
      new THREE.SphereGeometry(0.22, 24, 18),
      new THREE.MeshStandardMaterial({ color: 0xf1e3c8, roughness: 0.72, metalness: 0.05 }),
    );
    head.position.set(0, headBaseY, 1.05);
    group.add(head);

    const visor = new THREE.Mesh(
      new THREE.BoxGeometry(0.34, 0.07, 0.06),
      new THREE.MeshStandardMaterial({ color: 0x050d18, emissive: accent, emissiveIntensity: 1.4 }),
    );
    visor.position.set(0, headBaseY + 0.02, 0.86);
    group.add(visor);

    const ringMaterial = new THREE.MeshBasicMaterial({
      color: accent,
      transparent: true,
      opacity: 0.16,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.9, 1.32, 48, 1, 0, Math.PI * 1.6), ringMaterial);
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.11;
    group.add(ring);

    const light = new THREE.PointLight(accent, 0.16, 6.5, 2);
    light.position.set(0, 1.9, 0.35);
    group.add(light);

    const texture = deskLabelTexture(shortEmployeeName(employee.name || employee.id), `#${accent.getHexString()}`);
    let label = null;
    if (texture) {
      const sprite = new THREE.Sprite(
        new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false }),
      );
      sprite.scale.set(3.4, 0.85, 1);
      sprite.position.set(0, 2.75, 0.4);
      group.add(sprite);
      label = sprite;
    }

    return {
      id: employee.id,
      group,
      light,
      ring,
      screen,
      screenMaterial,
      body,
      head,
      headBaseY,
      visor,
      label,
      accent,
      energy: 0,
      phase: index * 1.7,
    };
  }

  function disposeDesk(desk) {
    desk.group.traverse((node) => {
      if (node.geometry) node.geometry.dispose();
      const material = node.material;
      if (Array.isArray(material)) material.forEach((item) => item.dispose());
      else if (material) {
        if (material.map) material.map.dispose();
        material.dispose();
      }
    });
    if (desk.group.parent) desk.group.parent.remove(desk.group);
  }

  function buildOfficeDesks() {
    if (!office3d.ready) return;
    office3d.desks.forEach((desk) => disposeDesk(desk));
    office3d.desks.clear();
    office3d.pickables = [];
    const roster = state.employees.length ? state.employees : FALLBACK_EMPLOYEES;
    roster.slice(0, 7).forEach((employee, index) => {
      const desk = buildDesk(employee, index);
      office3d.deskLayer.add(desk.group);
      office3d.desks.set(employee.id, desk);
      office3d.pickables.push(desk.group);
    });
    office3d.desks.forEach((desk, id) => {
      const live = state.liveEmployees.get(id);
      if (live) office3d.statuses.set(id, live.status);
    });
  }

  function buildOfficeRoom() {
    const scene = office3d.scene;

    const floor = new THREE.Mesh(
      new THREE.CircleGeometry(13, 64),
      new THREE.MeshStandardMaterial({ color: 0x050c18, roughness: 0.92, metalness: 0.15 }),
    );
    floor.rotation.x = -Math.PI / 2;
    scene.add(floor);

    const grid = new THREE.GridHelper(26, 26, 0x1e2f4a, 0x101d31);
    grid.position.y = 0.01;
    scene.add(grid);

    const halo = new THREE.Mesh(
      new THREE.RingGeometry(2.1, 2.35, 72),
      new THREE.MeshBasicMaterial({
        color: 0xd9b45b,
        transparent: true,
        opacity: 0.35,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
        depthWrite: false,
      }),
    );
    halo.rotation.x = -Math.PI / 2;
    halo.position.y = 0.03;
    scene.add(halo);

    const core = new THREE.Group();
    const coreMaterial = new THREE.MeshStandardMaterial({
      color: 0x0a1626,
      emissive: 0xd9b45b,
      emissiveIntensity: 0.5,
      metalness: 0.7,
      roughness: 0.3,
      wireframe: true,
    });
    const inner = new THREE.Mesh(new THREE.IcosahedronGeometry(0.62, 1), coreMaterial);
    core.add(inner);
    const torusA = new THREE.Mesh(
      new THREE.TorusGeometry(1.0, 0.02, 8, 64),
      new THREE.MeshBasicMaterial({ color: 0xd9b45b, transparent: true, opacity: 0.55 }),
    );
    torusA.rotation.x = Math.PI / 2.4;
    core.add(torusA);
    const torusB = new THREE.Mesh(
      new THREE.TorusGeometry(1.35, 0.014, 8, 64),
      new THREE.MeshBasicMaterial({ color: 0x5b8def, transparent: true, opacity: 0.4 }),
    );
    torusB.rotation.x = Math.PI / 1.7;
    torusB.rotation.y = Math.PI / 3;
    core.add(torusB);
    core.position.set(0, 1.5, 0);
    scene.add(core);
    office3d.core = { group: core, inner, torusA, torusB, material: coreMaterial };

    scene.add(new THREE.HemisphereLight(0x3f5a82, 0x081222, 1.25));
    const key = new THREE.DirectionalLight(0xf2d98c, 0.95);
    key.position.set(6, 12, 8);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0x2f6fed, 0.5);
    rim.position.set(-9, 7, -7);
    scene.add(rim);
  }

  function initOffice3D() {
    const container = $("#office3dContainer");
    const badge = $("#office3dStatus");
    if (!container || office3d.ready) return;
    if (!window.THREE) {
      container.innerHTML = '<div class="office3d-fallback">کتابخانهٔ Three.js بارگذاری نشد. اتصال اینترنت را بررسی کنید؛ گزارش کارمندان در پایین همین صفحه در دسترس است.</div>';
      if (badge) badge.textContent = "بدون Three.js";
      return;
    }

    const width = container.clientWidth || 640;
    const height = container.clientHeight || 460;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x03070f);
    scene.fog = new THREE.Fog(0x03070f, 18, 34);

    const camera = new THREE.PerspectiveCamera(44, width / height, 0.1, 120);
    camera.position.set(0, 9.8, 13.5);

    const renderer = new THREE.WebGLRenderer({
      antialias: window.devicePixelRatio < 2,
      alpha: false,
      powerPreference: "high-performance",
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height, false);
    renderer.domElement.style.display = "block";
    renderer.domElement.style.width = "100%";
    renderer.domElement.style.height = "100%";
    renderer.domElement.style.touchAction = "none";
    container.insertBefore(renderer.domElement, container.firstChild);

    office3d.scene = scene;
    office3d.camera = camera;
    office3d.renderer = renderer;
    office3d.raycaster = new THREE.Raycaster();
    office3d.pointer = new THREE.Vector2();
    office3d.clock = new THREE.Clock();
    office3d.ready = true;

    if (window.THREE.OrbitControls) {
      const controls = new THREE.OrbitControls(camera, renderer.domElement);
      controls.target.set(0, 1.2, 0);
      controls.enableDamping = true;
      controls.dampingFactor = 0.075;
      controls.rotateSpeed = 0.55;
      controls.zoomSpeed = 0.7;
      controls.enablePan = false;
      controls.minDistance = 8;
      controls.maxDistance = 32;
      controls.minPolarAngle = 0.35;
      controls.maxPolarAngle = Math.PI / 2.35;
      controls.autoRotate = true;
      controls.autoRotateSpeed = 0.25;
      controls.update();
      office3d.controls = controls;
    }

    const deskLayer = new THREE.Group();
    scene.add(deskLayer);
    office3d.deskLayer = deskLayer;

    buildOfficeRoom();
    buildOfficeDesks();

    const dom = renderer.domElement;
    dom.addEventListener("pointerdown", (event) => {
      office3d.pointerStart = { x: event.clientX, y: event.clientY, t: Date.now() };
      if (office3d.controls?.autoRotate !== undefined) office3d.controls.autoRotate = false;
    });
    dom.addEventListener("pointerup", (event) => {
      const start = office3d.pointerStart;
      office3d.pointerStart = null;
      if (!start) return;
      const moved = Math.hypot(event.clientX - start.x, event.clientY - start.y);
      if (moved > 14 || Date.now() - start.t > 900) return;
      const agentId = pickOfficeAgent(event.clientX, event.clientY);
      if (agentId) openEmployeeModal(agentId);
    });
    dom.addEventListener("pointerleave", () => {
      office3d.pointerStart = null;
      dom.style.cursor = "";
    });
    dom.addEventListener("pointermove", (event) => {
      if (event.pointerType === "touch") return;
      if (office3d.hoverPending) return;
      office3d.hoverPending = window.requestAnimationFrame(() => {
        office3d.hoverPending = null;
        const agentId = pickOfficeAgent(event.clientX, event.clientY);
        dom.style.cursor = agentId ? "pointer" : "grab";
      });
    });

    if (window.ResizeObserver) {
      office3d.observer = new ResizeObserver(() => resizeOffice3D());
      office3d.observer.observe(container);
    } else {
      window.addEventListener("resize", resizeOffice3D);
    }

    if (badge) badge.textContent = "زنده";
    office3d.visible = true;
    animateOffice3D();
  }

  function resizeOffice3D() {
    const container = $("#office3dContainer");
    if (!container || !office3d.ready) return;
    const width = container.clientWidth;
    const height = container.clientHeight;
    if (!width || !height) return;
    office3d.camera.aspect = width / height;
    office3d.camera.updateProjectionMatrix();
    office3d.renderer.setSize(width, height, false);
  }

  function pickOfficeAgent(clientX, clientY) {
    if (!office3d.ready) return "";
    const rect = office3d.renderer.domElement.getBoundingClientRect();
    office3d.pointer.set(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      -((clientY - rect.top) / rect.height) * 2 + 1,
    );
    office3d.raycaster.setFromCamera(office3d.pointer, office3d.camera);
    const hits = office3d.raycaster.intersectObjects(office3d.pickables, true);
    for (const hit of hits) {
      let node = hit.object;
      while (node && !node.userData?.agentId) node = node.parent;
      if (node?.userData?.agentId) return node.userData.agentId;
    }
    return "";
  }

  function isOfficeEmployeeActive(status) {
    return status === "working" || status === "planning" || status === "running";
  }

  function animateOffice3D() {
    if (!office3d.ready || !office3d.visible) {
      office3d.raf = 0;
      return;
    }
    office3d.raf = window.requestAnimationFrame(animateOffice3D);
    const t = office3d.clock.getElapsedTime();

    office3d.desks.forEach((desk) => {
      const status = office3d.statuses.get(desk.id) || "idle";
      const active = isOfficeEmployeeActive(status);
      const errored = status === "error";
      const target = errored ? 0.42 : active ? 1 : 0;
      desk.energy += (target - desk.energy) * 0.07;
      const pulse = 0.5 + 0.5 * Math.sin(t * (errored ? 7.5 : 3.1) + desk.phase);

      desk.light.intensity = 0.14 + desk.energy * (1.5 + pulse * 1.1);
      desk.ring.material.opacity = 0.12 + desk.energy * (0.42 + pulse * 0.38);
      desk.ring.rotation.z = t * (0.25 + desk.energy * 1.1) * (desk.phase % 2 > 1 ? -1 : 1);
      desk.screenMaterial.emissiveIntensity = 0.2 + desk.energy * (1.1 + pulse * 1.2);
      desk.screenMaterial.emissive.setHex(errored ? 0xff5a70 : desk.accent.getHex());
      desk.visor.material.emissiveIntensity = 0.5 + desk.energy * (1.8 + pulse);

      desk.body.rotation.y = active ? Math.sin(t * 2.6 + desk.phase) * 0.2 : desk.body.rotation.y * 0.92;
      desk.head.position.y =
        desk.headBaseY + (active ? Math.abs(Math.sin(t * 3.4 + desk.phase)) * 0.045 : 0);
      if (active) {
        desk.screen.position.z = -0.375 + Math.sin(t * 5 + desk.phase) * 0.004;
      }
    });

    if (office3d.core) {
      const { group, inner, torusA, torusB, material } = office3d.core;
      inner.rotation.y = t * 0.4;
      inner.rotation.x = t * 0.22;
      torusA.rotation.z = t * 0.5;
      torusB.rotation.z = -t * 0.34;
      group.position.y = 1.5 + Math.sin(t * 0.9) * 0.08;
      material.emissiveIntensity = 0.42 + Math.sin(t * 1.6) * 0.18;
    }

    if (office3d.controls) office3d.controls.update();
    office3d.renderer.render(office3d.scene, office3d.camera);
  }

  function setOfficeEmployeeStatus(agentId, status) {
    if (!agentId) return;
    office3d.statuses.set(agentId, status);
    if (!office3d.desks.has(agentId)) return;
    const badge = $("#office3dStatus");
    if (!badge) return;
    const activeCount = [...office3d.statuses.values()].filter(isOfficeEmployeeActive).length;
    badge.textContent = activeCount ? `${toFa(activeCount)} کارمند در حال کار` : "زنده";
  }

  function openOffice3D() {
    initOffice3D();
    office3d.visible = true;
    resizeOffice3D();
    if (!office3d.raf) animateOffice3D();
  }

  // ------------------------------ employee report modal ------------------------------

  function closeEmployeeModal() {
    if (!els.employeeModal) return;
    els.employeeModal.hidden = true;
    document.body.style.overflow = "";
  }

  async function openEmployeeModal(agentId) {
    const employee = agentMeta(agentId);
    const stats = employeeStatsMap().get(agentId) || {
      steps: 0,
      completed: 0,
      tools_ok: 0,
      tools_failed: 0,
      duration_ms: 0,
    };
    const live = state.liveEmployees.get(agentId) || { status: "idle", activity: "", progress: 0 };
    const progress = employeeProgress(employee, stats);
    const toolList = (employee.tools || []).length
      ? employee.tools.map((tool) => `<li><span>${escapeHtml(toolLabel(tool))}</span><code>${escapeHtml(tool)}</code></li>`).join("")
      : '<li><span>ابزار اختصاصی ثبت نشده است</span><code>—</code></li>';
    const skillList = (employee.skills || []).length
      ? employee.skills.map((skill) => `<span class="schedule-chip">${escapeHtml(skill)}</span>`).join("")
      : '<span class="muted small">مهارتی ثبت نشده است.</span>';

    els.employeeModalBody.innerHTML = `
      <div class="employee-modal-head" style="--accent:${escapeAttr(employee.accent || "#d9b45b")}">
        <span class="employee-avatar employee-modal-avatar">${agentBadge(agentId)}</span>
        <div>
          <span class="eyebrow">پروندهٔ کارمند</span>
          <h2>${escapeHtml(employee.name)}</h2>
          <p class="muted small">${escapeHtml(employee.role || "")}</p>
        </div>
      </div>
      <div class="employee-modal-status">
        ${statusPill(live.status, EMPLOYEE_STATUS)}
        <span class="muted small">${escapeHtml(live.activity || (live.status === "idle" ? "آمادهٔ دریافت کار" : ""))}</span>
      </div>
      <div class="employee-progress">
        <div class="employee-progress-head"><span>پیشرفت</span><span>${toFa(progress)}٪</span></div>
        <div class="employee-progress-track"><span class="employee-progress-fill" style="width:${progress}%"></span></div>
      </div>
      <div class="employee-metrics">
        <div><strong>${toFa(stats.steps || 0)}</strong><span>گام</span></div>
        <div><strong>${toFa(stats.completed || 0)}</strong><span>کامل</span></div>
        <div><strong>${toFa(stats.tools_ok || 0)}</strong><span>ابزار موفق</span></div>
        <div><strong>${fmtDuration(stats.steps ? Math.round((stats.duration_ms || 0) / stats.steps) : 0)}</strong><span>میانگین گام</span></div>
      </div>
      <section class="employee-modal-block">
        <span class="eyebrow">مهارت‌ها</span>
        <div class="bubble-suggestions">${skillList}</div>
      </section>
      <section class="employee-modal-block">
        <span class="eyebrow">ابزارهای در اختیار</span>
        <ul class="employee-tool-list">${toolList}</ul>
      </section>
      <section class="employee-modal-block">
        <span class="eyebrow">گزارش کارهای اخیر</span>
        <div id="employeeModalReports" class="healing-issues">
          <p class="muted small">در حال خواندن گزارش‌ها…</p>
        </div>
      </section>`;
    els.employeeModal.hidden = false;
    document.body.style.overflow = "hidden";
    loadEmployeeReports(agentId);
  }

  async function loadEmployeeReports(agentId) {
    const target = $("#employeeModalReports");
    if (!target) return;
    let rows = [];
    try {
      const list = await api("/api/tasks?limit=8");
      const tasks = (list.tasks || []).slice(0, 5);
      const results = await Promise.all(
        tasks.map((task) => api(`/api/tasks/${task.id}`).catch(() => null)),
      );
      results.forEach((result) => {
        if (!result) return;
        (result.steps || [])
          .filter((step) => step.agent_id === agentId)
          .forEach((step) => rows.push({ ...step, task_prompt: result.task?.prompt || "" }));
      });
      [...state.steps.values()]
        .filter((step) => step.agent_id === agentId)
        .forEach((step) => rows.push({ ...step, task_prompt: state.task?.prompt || "" }));
    } catch {
      target.innerHTML = '<p class="muted small">خواندن گزارش‌ها ممکن نشد؛ اتصال سرور را بررسی کنید.</p>';
      return;
    }
    const seen = new Set();
    rows = rows
      .filter((row) => {
        if (!row.id || seen.has(row.id)) return false;
        seen.add(row.id);
        return true;
      })
      .sort((a, b) => String(b.started_at || "").localeCompare(String(a.started_at || "")))
      .slice(0, 6);

    if (!rows.length) {
      target.innerHTML = '<p class="muted small">هنوز گامی برای این کارمند ثبت نشده است.</p>';
      return;
    }
    target.innerHTML = rows
      .map((row) => {
        const badge = row.status === "completed"
          ? '<span class="status-pill status-done">انجام شد</span>'
          : row.status === "failed"
            ? '<span class="status-pill status-error">خطا</span>'
            : row.status === "running"
              ? '<span class="status-pill status-working">در حال اجرا</span>'
              : `<span class="status-pill status-idle">${escapeHtml(row.status || "—")}</span>`;
        const report = row.report || row.tool_summary || row.error || row.title || "بدون گزارش";
        return `<article class="healing-issue">
          <header>
            <div><strong>${escapeHtml(truncate(row.title || row.task_prompt || "گام کاری", 60))}</strong>
            <span class="muted small">${escapeHtml(row.tool ? toolLabel(row.tool) : "بدون ابزار")} · ${escapeHtml(fmtDuration(row.duration_ms || 0))}</span></div>
            ${badge}
          </header>
          <p class="muted small">${escapeHtml(truncate(report, 240))}</p>
        </article>`;
      })
      .join("");
  }

  async function syncLiveEmployees() {
    if (state.stream) return;
    try {
      const data = await api("/api/tasks?limit=6");
      const tasks = (data.tasks || []).filter((task) => task.status === "running" || task.status === "queued");
      if (!tasks.length) return;
      const results = await Promise.all(
        tasks.slice(0, 3).map((task) => api(`/api/tasks/${task.id}`).catch(() => null)),
      );
      results.forEach((result) => {
        (result?.steps || []).forEach((step) => {
          if (step.status === "running") setEmployeeLive(step.agent_id, "working", step.title || "در حال کار", 45);
        });
      });
    } catch {
      /* live sync is best-effort */
    }
  }

  // ------------------------------ stats ------------------------------

  function renderStats() {
    const stats = state.stats;
    const tasks = stats?.tasks || {};
    const steps = stats?.steps || {};
    const schedules = stats?.schedules || {};
    els.kpiTasks.textContent = toFa(tasks.total || 0);
    els.kpiSuccess.textContent = `${toFa(tasks.success_rate || 0)}٪`;
    els.kpiSteps.textContent = toFa(steps.total || 0);
    els.kpiSchedules.textContent = toFa(schedules.enabled || 0);

    const daily = stats?.daily || [];
    const maxDaily = Math.max(3, ...daily.map((day) => Number(day.total || 0)));
    els.dailyChart.innerHTML = daily
      .map((day) => {
        const total = Number(day.total || 0);
        const done = Number(day.completed || 0);
        const height = Math.max(2, Math.round((total / maxDaily) * 100));
        const doneHeight = Math.max(0, Math.round((done / maxDaily) * 100));
        const date = new Date(`${day.date}T00:00:00Z`);
        let label = day.date.slice(5).replace("-", "/");
        try {
          label = date.toLocaleDateString("fa-IR", { weekday: "short", timeZone: "UTC" });
        } catch {
          /* keep numeric label */
        }
        return `<div class="bar-col" title="${toFa(day.date)}: ${toFa(total)} کار">
          <span class="bar-value">${toFa(total)}</span>
          <div class="bar-track">
            <span class="bar-fill" style="height:${height}%"></span>
            <span class="bar-fill done" style="height:${doneHeight}%"></span>
          </div>
          <span class="bar-label">${escapeHtml(label)}</span>
        </div>`;
      })
      .join("");

    const rate = Math.max(0, Math.min(100, Number(tasks.success_rate || 0)));
    els.successDonut.style.setProperty("--pct", `${rate}%`);
    els.donutValue.textContent = `${toFa(rate)}٪`;

    const employees = stats?.employees || [];
    const maxSteps = Math.max(3, ...employees.map((item) => Number(item.steps || 0)));
    els.statsEmployeeTotal.textContent = `${toFa(steps.total || 0)} گام`;
    els.statsEmployees.innerHTML = employees.length
      ? employees
          .map((item) => {
            const employee = agentMeta(item.agent_id);
            const width = Math.round((Number(item.steps || 0) / maxSteps) * 100);
            return `<div class="employee-stat-row">
              <span class="employee-stat-name"><span class="employee-avatar" style="width:20px;height:20px;font-size:8px;border-radius:5px">${agentBadge(item.agent_id)}</span> ${escapeHtml(employee.name)}</span>
              <div class="employee-stat-track"><span class="employee-stat-fill" style="width:${width}%"></span></div>
              <span class="employee-stat-value">${toFa(item.steps || 0)}</span>
            </div>`;
          })
          .join("")
      : '<p class="muted small">هنوز گامی ثبت نشده است.</p>';

    const tools = stats?.tools || [];
    const maxTool = Math.max(1, ...tools.map((item) => Number(item.total || 0)));
    els.toolStats.innerHTML = tools.length
      ? tools
          .map(
            (item) => `<div class="tool-stat-row">
              <span class="tool-stat-name" title="${escapeAttr(item.tool)}">${escapeHtml(toolLabel(item.tool))}</span>
              <div class="tool-stat-track"><span class="tool-stat-fill" style="width:${Math.round((item.total / maxTool) * 100)}%"></span></div>
              <span class="tool-stat-value">${toFa(item.ok || 0)}/${toFa(item.total || 0)}</span>
            </div>`
          )
          .join("")
      : '<p class="muted small">هنوز ابزاری اجرا نشده است.</p>';
  }

  function renderRecentTasks() {
    if (!els.recentTasks) return;
    const tasks = state.history.slice(0, 6);
    els.recentTasks.innerHTML = tasks.length
      ? tasks
          .map((task) => {
            const info = TASK_STATUS[task.status] || { label: task.status, cls: "idle" };
            return `<button type="button" class="mini-item" data-task-id="${escapeAttr(task.id)}" style="text-align:right">
              <span class="mini-item-icon">${task.status === "completed" ? "✓" : task.status === "failed" ? "!" : "◷"}</span>
              <span class="mini-item-body"><strong>${escapeHtml(truncate(task.prompt, 95))}</strong><span>${statusPill(task.status, TASK_STATUS)} · ${escapeHtml(fmtDate(task.created_at))}</span></span>
            </button>`;
          })
          .join("")
      : '<p class="muted small">کاری ثبت نشده است.</p>';
  }

  // ------------------------------ cinema ------------------------------

  function renderCinemaStatus(status) {
    if (!els.cinemaStatusText) return;
    const reachable = Boolean(status?.reachable);
    els.cinemaSignal.className = `studio-signal ${reachable ? "is-online" : "is-offline"}`;
    els.cinemaStatusText.textContent = reachable
      ? `متصل است · ${status?.error ? "هشدار: " + status.error : "آمادهٔ ساخت و انتشار"}`
      : `در دسترس نیست${status?.error ? " · " + status.error : ""}`;
    els.cinemaVersion.textContent = status?.version ? toFa(status.version) : "—";
    els.cinemaProjects.textContent = status?.projects !== undefined ? toFa(status.projects) : "—";
    els.cinemaQueue.textContent = status?.queue !== undefined ? toFa(status.queue) : "—";
  }

  function renderCinemaRecent() {
    if (!els.cinemaRecent) return;
    const tasks = state.history
      .filter((task) => /سریال|ویدیو|بامیان|یوتیوب|تلگرام/.test(task.prompt || ""))
      .slice(0, 5);
    els.cinemaRecent.innerHTML = tasks.length
      ? tasks
          .map((task) => {
            const info = TASK_STATUS[task.status] || { label: task.status, cls: "idle" };
            return `<button type="button" class="mini-item" data-task-id="${escapeAttr(task.id)}" style="text-align:right">
              <span class="mini-item-icon">◉</span>
              <span class="mini-item-body"><strong>${escapeHtml(truncate(task.prompt, 80))}</strong><span>${statusPill(task.status, TASK_STATUS)} · ${escapeHtml(fmtDate(task.created_at))}</span></span>
            </button>`;
          })
          .join("")
      : '<p class="muted small">هنوز پروژه‌ای در این نشست ثبت نشده است.</p>';
  }

  // ------------------------------ scheduler ------------------------------

  function bindSchedulerEvents() {
    els.scheduleForm.addEventListener("submit", submitSchedule);
    els.daysPicker.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-day]");
      if (!button) return;
      const day = Number(button.dataset.day);
      if (state.selectedDays.has(day)) state.selectedDays.delete(day);
      else state.selectedDays.add(day);
      renderDayPicker();
    });
    els.networkPicker.addEventListener("change", (event) => {
      const input = event.target.closest("input[data-network]");
      if (!input) return;
      if (input.checked) state.selectedNetworks.add(input.value);
      else state.selectedNetworks.delete(input.value);
    });
    els.scheduleTemplates.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-template]");
      if (!button) return;
      applyScheduleTemplate(button.dataset.template);
    });
    els.scheduleList.addEventListener("click", onScheduleListClick);
  }

  function renderDayPicker() {
    if (!els.daysPicker) return;
    $$("button[data-day]", els.daysPicker).forEach((button) => {
      button.classList.toggle("is-active", state.selectedDays.has(Number(button.dataset.day)));
    });
  }

  function renderNetworkPicker() {
    if (!els.networkPicker) return;
    $$("input[data-network]", els.networkPicker).forEach((input) => {
      input.checked = state.selectedNetworks.has(input.value);
    });
  }

  function applyScheduleTemplate(key) {
    const template = SCHEDULE_TEMPLATES[key];
    if (!template) return;
    els.scheduleName.value = template.name;
    els.scheduleTime.value = template.time;
    els.schedulePrompt.value = template.prompt;
    state.selectedDays = new Set(template.days);
    state.selectedNetworks = new Set(template.networks);
    els.scheduleEnabled.checked = true;
    renderDayPicker();
    renderNetworkPicker();
  }

  async function submitSchedule(event) {
    event.preventDefault();
    const name = els.scheduleName.value.trim();
    const prompt = els.schedulePrompt.value.trim();
    const time = els.scheduleTime.value.trim();
    if (name.length < 2) return toast("نام زمان‌بندی را کامل بنویس.", "error");
    if (prompt.length < 5) return toast("دستور زمان‌بندی خیلی کوتاه است.", "error");
    if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(time)) return toast("ساعت را به شکل ۱۸:۳۰ بنویس.", "error");
    const button = els.scheduleForm.querySelector('button[type="submit"]');
    if (button) button.disabled = true;
    try {
      await api("/api/schedules", {
        method: "POST",
        body: {
          name,
          prompt,
          time,
          days: [...state.selectedDays],
          networks: [...state.selectedNetworks],
          enabled: els.scheduleEnabled.checked,
        },
      });
      els.scheduleForm.reset();
      els.scheduleTime.value = "18:00";
      els.scheduleEnabled.checked = true;
      state.selectedDays.clear();
      state.selectedNetworks.clear();
      renderDayPicker();
      renderNetworkPicker();
      await loadSchedules();
      toast("زمان‌بندی ثبت شد و در صف دفتر قرار گرفت.", "success");
    } catch (error) {
      toast(error.message || "ثبت زمان‌بندی ممکن نشد.", "error");
    } finally {
      if (button) button.disabled = false;
    }
  }

  function renderSchedulerStatus() {
    if (!els.schedulerPill) return;
    const info = state.scheduler;
    if (!info) {
      els.schedulerPill.textContent = "نامشخص";
      els.schedulerPill.className = "pill warn";
      return;
    }
    const jobs = Number(info.jobs || 0);
    els.schedulerPill.textContent = info.running ? `فعال · ${toFa(jobs)} کار` : "خاموش";
    els.schedulerPill.className = `pill ${info.running ? "good" : "warn"}`;
  }

  function renderScheduleList() {
    if (!els.scheduleList) return;
    els.scheduleCount.textContent = toFa(state.schedules.length);
    if (!state.schedules.length) {
      els.scheduleList.innerHTML = '<p class="muted small">هنوز زمان‌بندی‌ای ثبت نشده است. یک ساعت و شبکه انتخاب کنید و اولین کار خودکار را بسازید.</p>';
      return;
    }
    els.scheduleList.innerHTML = state.schedules
      .map((schedule) => {
        const networks = schedule.networks || [];
        return `<article class="schedule-card ${schedule.enabled ? "" : "is-disabled"}">
          <div class="schedule-card-top">
            <div>
              <h3>${escapeHtml(schedule.name)}</h3>
              <div class="schedule-meta"><span>${escapeHtml(daysLabel(schedule.days))}</span><span>${escapeHtml(schedule.time_of_day)}</span><span>${schedule.enabled ? "فعال" : "غیرفعال"}</span></div>
            </div>
            <span class="schedule-time">${escapeHtml(schedule.time_of_day)}</span>
          </div>
          <p class="schedule-prompt">${escapeHtml(truncate(schedule.prompt, 150))}</p>
          <div class="schedule-chips">${networks.length ? networks.map((network) => `<span class="schedule-chip">${NETWORK_ICONS[network] || "•"} ${escapeHtml(NETWORK_LABELS[network] || network)}</span>`).join("") : '<span class="schedule-chip">کانال‌های متصل</span>'}</div>
          ${schedule.next_run_local ? `<div class="schedule-next">اجرای بعدی: ${escapeHtml(fmtTehran(schedule.next_run_local))}</div>` : ""}
          <div class="schedule-actions">
            <button type="button" data-schedule-action="run" data-id="${escapeAttr(schedule.id)}">اجرای فوری</button>
            <button type="button" data-schedule-action="toggle" data-id="${escapeAttr(schedule.id)}">${schedule.enabled ? "غیرفعال" : "فعال"}</button>
            <button type="button" class="danger" data-schedule-action="delete" data-id="${escapeAttr(schedule.id)}">حذف</button>
          </div>
        </article>`;
      })
      .join("");
  }

  async function onScheduleListClick(event) {
    const button = event.target.closest("[data-schedule-action]");
    if (!button) return;
    const schedule = state.schedules.find((item) => item.id === button.dataset.id);
    if (!schedule) return;
    button.disabled = true;
    try {
      if (button.dataset.scheduleAction === "run") {
        const result = await api(`/api/schedules/${schedule.id}/run`, { method: "POST", timeout: 30000 });
        toast("کار زمان‌بندی‌شده به دفتر سپرده شد.", "success");
        if (result.task?.id) {
          setView("chat");
          await resumeTask(result.task.id);
        }
      } else if (button.dataset.scheduleAction === "toggle") {
        await api(`/api/schedules/${schedule.id}`, {
          method: "PATCH",
          body: { enabled: !schedule.enabled },
        });
        toast(schedule.enabled ? "زمان‌بندی غیرفعال شد." : "زمان‌بندی فعال شد.", "success");
      } else if (button.dataset.scheduleAction === "delete") {
        if (!window.confirm(`«${schedule.name}» حذف شود؟`)) return;
        await api(`/api/schedules/${schedule.id}`, { method: "DELETE" });
        toast("زمان‌بندی حذف شد.", "success");
      }
      await loadSchedules();
    } catch (error) {
      toast(error.message || "عملیات زمان‌بندی ممکن نشد.", "error");
    } finally {
      button.disabled = false;
    }
  }

  // ------------------------------ chat / tasks ------------------------------

  function scrollChat() {
    els.chatStream.scrollTo({ top: els.chatStream.scrollHeight, behavior: "smooth" });
  }

  function typingHtml() {
    return '<span class="typing" aria-label="در حال نوشتن"><i></i><i></i><i></i></span>';
  }

  function fmtMessageTime(value) {
    if (!value) return fmtClock();
    try {
      return new Date(value).toLocaleTimeString("fa-IR", { hour: "2-digit", minute: "2-digit" });
    } catch {
      return fmtClock();
    }
  }

  function attachmentHtml(attachments) {
    if (!Array.isArray(attachments) || !attachments.length) return "";
    return `<div class="bubble-attachments">${attachments
      .map((item) => {
        const url = escapeAttr(item.url || "");
        const name = escapeHtml(item.name || "فایل");
        const isImage = String(item.content_type || "").startsWith("image/");
        return `<span class="bubble-attachment">${isImage ? `<img src="${url}" alt="${name}" loading="lazy">` : "📎"}<a href="${url}" target="_blank" rel="noopener">${name}</a></span>`;
      })
      .join("")}</div>`;
  }

  function bubbleActions(role, messageId, content) {
    const copy = `<button type="button" data-copy="${escapeAttr(content)}">کپی</button>`;
    if (role === "manager") {
      return `<div class="bubble-actions">${copy}<button type="button" data-speak="${escapeAttr(content)}">شنیدن</button></div>`;
    }
    return `<div class="bubble-actions">${copy}${messageId ? `<button type="button" data-edit-message="${escapeAttr(messageId)}" data-edit-content="${escapeAttr(content)}">ویرایش</button>` : ""}</div>`;
  }

  function appendBubble(role, content, { id = "", pending = false, messageId = "", attachments = [], createdAt = "", actions = true } = {}) {
    const bubble = document.createElement("article");
    bubble.className = `bubble bubble-${role}`;
    const bubbleId = id || uid("bubble");
    bubble.dataset.bubbleId = bubbleId;
    if (messageId) bubble.dataset.messageId = messageId;
    if (pending) bubble.dataset.pending = "true";
    const avatar = role === "manager" ? "م" : "ر";
    const name = role === "manager" ? "مدیر دفتر" : "شما";
    bubble.innerHTML = `
      <span class="bubble-avatar" aria-hidden="true">${avatar}</span>
      <div class="bubble-body">
        <div class="bubble-meta"><strong>${name}</strong><span>${fmtMessageTime(createdAt)}</span></div>
        <div class="bubble-content">${content}</div>
        ${attachmentHtml(attachments)}
        ${actions ? bubbleActions(role, messageId, content) : ""}
      </div>`;
    els.chatStream.appendChild(bubble);
    scrollChat();
    return bubbleId;
  }

  function setBubbleMessageId(bubbleId, messageId) {
    const bubble = els.chatStream.querySelector(`[data-bubble-id="${bubbleId}"]`);
    if (!bubble || !messageId) return;
    bubble.dataset.messageId = messageId;
    if (bubble.classList.contains("bubble-user")) {
      const oldActions = bubble.querySelector(".bubble-actions");
      if (oldActions) oldActions.remove();
      const content = bubble.querySelector(".bubble-content")?.innerHTML || "";
      const body = bubble.querySelector(".bubble-body");
      if (body) body.insertAdjacentHTML("beforeend", bubbleActions("user", messageId, content));
    }
  }

  function renderMessages(messages) {
    els.chatStream.innerHTML = '<div class="chat-date">گفتگوی ذخیره‌شده · دفتر کار هوشمند</div>';
    if (!messages?.length) {
      els.chatStream.innerHTML = WELCOME_HTML;
      return;
    }
    messages.forEach((message) => {
      const role = message.role === "assistant" ? "manager" : "user";
      const raw = String(message.content || "");
      const content = role === "manager" ? `<div class="markdown">${renderMarkdown(raw)}</div>` : escapeHtml(raw).replace(/\n/g, "<br>");
      appendBubble(role, content, {
        messageId: message.id,
        attachments: message.meta?.attachments || [],
        createdAt: message.created_at,
        actions: true,
      });
    });
    scrollChat();
  }

  function updateBubble(id, content, { pending = false } = {}) {
    if (!id) return;
    const bubble = els.chatStream.querySelector(`[data-bubble-id="${id}"]`);
    if (!bubble) return;
    const body = bubble.querySelector(".bubble-content");
    if (body) body.innerHTML = content;
    const role = bubble.classList.contains("bubble-manager") ? "manager" : "user";
    const oldActions = bubble.querySelector(".bubble-actions");
    if (oldActions) oldActions.remove();
    const bodyNode = bubble.querySelector(".bubble-body");
    if (bodyNode) bodyNode.insertAdjacentHTML("beforeend", bubbleActions(role, bubble.dataset.messageId || "", content));
    if (pending) bubble.dataset.pending = "true";
    else delete bubble.dataset.pending;
    scrollChat();
  }

  function fmtClock() {
    try {
      return new Date().toLocaleTimeString("fa-IR", { hour: "2-digit", minute: "2-digit" });
    } catch {
      return "همین حالا";
    }
  }

  function resetChat() {
    closeStream();
    els.chatStream.innerHTML = WELCOME_HTML;
    els.chatError.hidden = true;
    els.chatError.textContent = "";
    state.taskId = null;
    state.task = null;
    state.done = false;
    state.pendingBubbleId = "";
    state.conversationId = "";
    state.conversationTitle = "";
    state.attachments = [];
    state.editMessageId = "";
    state.editBubbleId = "";
    renderAttachmentPreview();
    if (els.chatConversationTitle) els.chatConversationTitle.textContent = "مدیر دفتر";
    resetTaskUI("");
    resetLiveEmployees();
    setOffice("idle");
    els.chatManagerStatus.textContent = "آمادهٔ شنیدن دستور";
  }

  function resetTaskUI(prompt) {
    state.plan = null;
    state.steps.clear();
    state.done = false;
    els.chatError.hidden = true;
    els.chatError.textContent = "";
    els.taskEcho.hidden = !prompt;
    els.taskEcho.textContent = prompt || "";
    els.planList.innerHTML = '<p class="muted small">نقشهٔ مدیر پس از شروع کار اینجا نمایش داده می‌شود.</p>';
    els.timeline.innerHTML = '<p class="muted small">هنوز گامی اجرا نشده است.</p>';
    els.stepCount.textContent = "۰ گام";
    els.cancelBtn.hidden = true;
    setProgress(0, "در انتظار دستور");
    els.chatManagerStatus.textContent = "در حال آماده‌سازی…";
    els.chatLiveDot.classList.remove("is-busy");
  }

  function setProgress(percent, label, mode = "running") {
    const value = Math.max(0, Math.min(100, Math.round(percent)));
    els.progressFill.style.width = `${value}%`;
    els.progressPercent.textContent = `${toFa(value)}٪`;
    els.progressLabel.textContent = label;
    els.progressTrack.setAttribute("aria-valuenow", String(value));
    const panel = els.progressTrack.closest(".progress-panel");
    if (panel) {
      panel.classList.toggle("is-error", mode === "error");
      panel.classList.toggle("is-done", mode === "done");
    }
  }

  function setBusy(busy) {
    state.busy = busy;
    els.chatSend.disabled = busy;
    els.cancelBtn.hidden = !busy;
    els.chatLiveDot.classList.toggle("is-busy", busy);
    if (busy) els.chatManagerStatus.textContent = "در حال هماهنگی کارمندان…";
  }

  async function loadConversations(query = "") {
    if (!els.conversationList) return;
    try {
      const suffix = query ? `?q=${encodeURIComponent(query)}` : "";
      const data = await api(`/api/conversations${suffix}`);
      state.conversations = data.conversations || [];
      renderConversationList();
    } catch {
      els.conversationList.innerHTML = '<p class="muted small">تاریخچه در دسترس نیست.</p>';
    }
  }

  function renderConversationList() {
    if (!els.conversationList) return;
    if (!state.conversations.length) {
      els.conversationList.innerHTML = '<p class="muted small">هنوز گفتگویی ذخیره نشده است.</p>';
      return;
    }
    els.conversationList.innerHTML = state.conversations
      .map((item) => {
        const title = escapeHtml(item.title || "گفتگوی جدید");
        const preview = escapeHtml(truncate(item.preview || "بدون پیام", 70));
        const when = item.updated_at ? fmtDate(item.updated_at) : "";
        return `<div class="conversation-item ${item.id === state.conversationId ? "is-active" : ""}" data-conversation-id="${escapeAttr(item.id)}" role="button" tabindex="0">
          <div class="conversation-meta"><span>${toFa(item.message_count || 0)} پیام</span><span>${escapeHtml(when)}</span></div>
          <strong>${title}</strong>
          <small>${preview}</small>
          <span class="conversation-tools"><button type="button" data-rename-conversation="${escapeAttr(item.id)}" aria-label="تغییر نام">✎</button><button class="conversation-delete" type="button" data-delete-conversation="${escapeAttr(item.id)}" aria-label="حذف گفتگو">×</button></span>
        </div>`;
      })
      .join("");
  }

  function toggleConversationDrawer(force) {
    if (!els.conversationDrawer) return;
    const open = typeof force === "boolean" ? force : !els.conversationDrawer.classList.contains("is-open");
    els.conversationDrawer.classList.toggle("is-open", open);
    if (window.innerWidth <= 980) {
      let backdrop = $(".conversation-close-backdrop");
      if (open && !backdrop) {
        backdrop = document.createElement("div");
        backdrop.className = "conversation-close-backdrop";
        backdrop.addEventListener("click", () => toggleConversationDrawer(false));
        document.body.appendChild(backdrop);
      } else if (!open && backdrop) {
        backdrop.remove();
      }
    }
  }

  async function newConversation() {
    if (state.busy || state.instantBusy) {
      toast("یک کار در حال اجراست؛ اول آن را متوقف کنید.", "info");
      return;
    }
    try {
      const data = await api("/api/conversations", { method: "POST", body: { title: "گفتگوی جدید" } });
      state.conversationId = data.conversation.id;
      state.conversationTitle = data.conversation.title;
      writeStorage("office.lastConversation", state.conversationId);
      resetChat();
      state.conversationId = data.conversation.id;
      state.conversationTitle = data.conversation.title;
      els.chatConversationTitle.textContent = "مدیر دفتر";
      toggleConversationDrawer(false);
      await loadConversations();
      els.chatPrompt.focus();
    } catch (error) {
      toast(error.message || "ساخت گفتگوی جدید ممکن نشد.", "error");
    }
  }

  async function ensureConversation() {
    if (state.conversationId) return state.conversationId;
    const data = await api("/api/conversations", { method: "POST", body: { title: "گفتگوی جدید" } });
    state.conversationId = data.conversation.id;
    state.conversationTitle = data.conversation.title;
    writeStorage("office.lastConversation", state.conversationId);
    await loadConversations();
    return state.conversationId;
  }

  async function openConversation(conversationId) {
    if (!conversationId || conversationId === state.conversationId) {
      toggleConversationDrawer(false);
      return;
    }
    if (state.busy || state.instantBusy) {
      toast("یک کار در حال اجراست؛ اول آن را متوقف کنید.", "info");
      return;
    }
    try {
      const data = await api(`/api/conversations/${conversationId}`);
      closeStream();
      state.conversationId = data.conversation.id;
      state.conversationTitle = data.conversation.title;
      writeStorage("office.lastConversation", state.conversationId);
      state.taskId = null;
      state.task = null;
      state.done = false;
      state.pendingBubbleId = "";
      resetTaskUI("");
      renderMessages(data.messages || []);
      els.chatConversationTitle.textContent = data.conversation.title || "مدیر دفتر";
      els.chatManagerStatus.textContent = "گفتگو بازیابی شد";
      setOffice("idle");
      toggleConversationDrawer(false);
      await loadConversations();
      const last = (data.messages || []).slice(-1)[0];
      if (last?.task_id && last.role === "user") {
        try {
          const taskData = await api(`/api/tasks/${last.task_id}`);
          if (!["completed", "failed", "cancelled"].includes(taskData.task.status)) {
            state.taskId = last.task_id;
            state.pendingBubbleId = appendBubble("manager", typingHtml(), { pending: true });
            resetTaskUI(last.content || "");
            applySnapshot(taskData);
            if (!state.done) watchTask(last.task_id);
          }
        } catch {
          /* task may have been pruned; the message remains readable */
        }
      }
    } catch (error) {
      toast(error.message || "بازکردن گفتگو ممکن نشد.", "error");
    }
  }

  async function renameConversation(conversationId) {
    const current = state.conversations.find((item) => item.id === conversationId);
    const title = window.prompt("نام جدید گفتگو:", current?.title || "گفتگو");
    if (!title || !title.trim()) return;
    try {
      const data = await api(`/api/conversations/${conversationId}`, {
        method: "PATCH",
        body: { title: title.trim() },
      });
      if (state.conversationId === conversationId) {
        state.conversationTitle = data.conversation.title;
        els.chatConversationTitle.textContent = data.conversation.title;
      }
      await loadConversations(els.conversationSearch?.value || "");
      toast("نام گفتگو تغییر کرد.", "success");
    } catch (error) {
      toast(error.message || "تغییر نام ممکن نشد.", "error");
    }
  }

  async function deleteConversation(conversationId) {
    if (!conversationId || !window.confirm("این گفتگو و پیام‌هایش حذف شوند؟")) return;
    try {
      await api(`/api/conversations/${conversationId}`, { method: "DELETE" });
      if (state.conversationId === conversationId) {
        state.conversationId = "";
        state.conversationTitle = "";
        resetChat();
      }
      await loadConversations(els.conversationSearch?.value || "");
      toast("گفتگو حذف شد.", "success");
    } catch (error) {
      toast(error.message || "حذف گفتگو ممکن نشد.", "error");
    }
  }

  async function uploadAttachment(file) {
    const form = new FormData();
    form.append("file", file);
    const response = await fetch("/api/uploads", { method: "POST", body: form });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || "بارگذاری فایل ممکن نشد.");
    return data;
  }

  function renderAttachmentPreview() {
    if (!els.attachmentPreview) return;
    els.attachmentPreview.hidden = !state.attachments.length;
    els.attachmentPreview.innerHTML = state.attachments
      .map((item, index) => `<span class="attachment-chip">📎 ${escapeHtml(item.name)} <button type="button" data-remove-attachment="${index}" aria-label="حذف پیوست">×</button></span>`)
      .join("");
  }

  async function handleAttachmentFiles(fileList) {
    const files = Array.from(fileList || []).slice(0, Math.max(0, 8 - state.attachments.length));
    for (const file of files) {
      if (file.size > 20 * 1024 * 1024) {
        toast(`«${file.name}» بزرگ‌تر از ۲۰ مگابایت است.`, "error");
        continue;
      }
      try {
        const uploaded = await uploadAttachment(file);
        state.attachments.push(uploaded);
        renderAttachmentPreview();
      } catch (error) {
        toast(error.message || "بارگذاری فایل ممکن نشد.", "error");
      }
    }
    if (els.chatFiles) els.chatFiles.value = "";
  }

  async function startTask(prompt) {
    if (state.busy) {
      toast("یک کار در حال اجراست؛ اول آن را متوقف کنید.", "info");
      return;
    }
    const clean = String(prompt || "").trim();
    if (!clean) return;
    setView("chat");
    state.taskId = null;
    state.task = null;
    state.done = false;
    resetLiveEmployees();
    const attachments = state.attachments.slice();
    const userBubble = appendBubble("user", escapeHtml(clean).replace(/\n/g, "<br>"), { attachments });
    state.pendingBubbleId = appendBubble("manager", typingHtml(), { pending: true });
    resetTaskUI(clean);
    setBusy(true);
    setOffice("busy");
    setProgress(5, "مدیر دفتر در حال ساخت نقشه…");
    setEmployeeLive("manager", "planning", "ساخت نقشهٔ اجرا", 8);
    try {
      const conversationId = await ensureConversation();
      if (state.editMessageId) {
        await api(`/api/conversations/${conversationId}/messages/${state.editMessageId}`, { method: "DELETE" }).catch(() => {});
        if (state.editBubbleId) {
          els.chatStream.querySelector(`[data-bubble-id="${state.editBubbleId}"]`)?.remove();
        }
        state.editMessageId = "";
        state.editBubbleId = "";
      }
      const result = await api(`/api/conversations/${conversationId}/messages`, {
        method: "POST",
        body: { content: clean, mode: "task", attachments },
        timeout: 45000,
      });
      setBubbleMessageId(userBubble, result.message?.id);
      state.attachments = [];
      renderAttachmentPreview();
      state.taskId = result.task_id;
      state.task = result.task;
      state.done = false;
      writeStorage("office.lastTask", state.taskId);
      setProgress(10, "کار ثبت شد؛ اتصال به جریان زنده…");
      watchTask(state.taskId);
      loadConversations();
    } catch (error) {
      setBusy(false);
      setOffice("error");
      setProgress(0, error.message || "ثبت کار ممکن نشد.", "error");
      updateBubble(state.pendingBubbleId, `<p>${escapeHtml(error.message || "ثبت کار ممکن نشد.")}</p>`);
      showChatError(error.message || "ثبت کار ممکن نشد.");
      toast(error.message || "ثبت کار ممکن نشد.", "error");
    }
  }

  async function startInstant(prompt) {
    if (state.instantBusy) {
      toast("پاسخ فوری در حال آماده‌شدن است؛ یک لحظه صبر کنید.", "info");
      return;
    }
    const clean = String(prompt || "").trim();
    if (!clean) return;
    setView("chat");
    state.instantBusy = true;
    if (els.chatSend) els.chatSend.disabled = true;
    if (els.chatStop) els.chatStop.hidden = false;
    els.chatManagerStatus.textContent = "مدیر در حال پاسخ فوری…";
    setOffice("busy");
    const attachments = state.attachments.slice();
    const userBubble = appendBubble("user", escapeHtml(clean).replace(/\n/g, "<br>"), { attachments });
    const bubbleId = appendBubble("manager", typingHtml(), { pending: true });
    const startedAt = performance.now();
    state.instantController = new AbortController();
    try {
      const conversationId = await ensureConversation();
      if (state.editMessageId) {
        await api(`/api/conversations/${conversationId}/messages/${state.editMessageId}`, { method: "DELETE" }).catch(() => {});
        if (state.editBubbleId) {
          els.chatStream.querySelector(`[data-bubble-id="${state.editBubbleId}"]`)?.remove();
        }
        state.editMessageId = "";
        state.editBubbleId = "";
      }
      const response = await fetch(`/api/conversations/${conversationId}/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: clean, mode: "instant", attachments }),
        signal: state.instantController.signal,
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "جریان پاسخ شروع نشد.");
      }
      if (!response.body) throw new Error("مرورگر جریان پاسخ را پشتیبانی نمی‌کند.");
      state.attachments = [];
      renderAttachmentPreview();
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let partial = "";
      let replyId = "";
      let provider = "";
      let model = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const frames = buffer.split("\n\n");
        buffer = frames.pop() || "";
        for (const frame of frames) {
          const line = frame.split("\n").find((item) => item.startsWith("data:"));
          if (!line) continue;
          let event;
          try {
            event = JSON.parse(line.slice(5).trim());
          } catch {
            continue;
          }
          if (event.type === "meta") {
            setBubbleMessageId(userBubble, event.user_message_id);
          } else if (event.type === "delta") {
            partial += event.text || "";
            updateBubble(
              bubbleId,
              `<div class="markdown">${renderMarkdown(partial)}</div><span class="typing" aria-label="در حال نوشتن"><i></i><i></i><i></i></span>`
            );
          } else if (event.type === "done") {
            replyId = event.message?.id || "";
            provider = event.provider || "";
            model = event.model || "";
            partial = event.message?.content || partial;
          } else if (event.type === "error") {
            throw new Error(event.message || "خطا در جریان پاسخ.");
          }
        }
      }
      const elapsed = Math.round(performance.now() - startedAt);
      updateBubble(
        bubbleId,
        `<div class="markdown">${renderMarkdown(partial)}</div>
         <div class="bubble-time">${escapeHtml(providerLabel(provider))}${model ? ` · ${escapeHtml(model)}` : ""} · ${fmtDuration(elapsed)} · جریان زنده</div>`
      );
      const bubble = els.chatStream.querySelector(`[data-bubble-id="${bubbleId}"]`);
      if (bubble && replyId) bubble.dataset.messageId = replyId;
      els.chatManagerStatus.textContent = "پاسخ آماده شد";
      setOffice("idle");
      speakText(partial);
      loadConversations();
    } catch (error) {
      if (error?.name === "AbortError") {
        updateBubble(bubbleId, '<p>تولید پاسخ متوقف شد. پیام شما ذخیره شده است.</p>');
        els.chatManagerStatus.textContent = "تولید متوقف شد";
        setOffice("idle");
      } else {
        updateBubble(bubbleId, `<p>${escapeHtml(error.message || "پاسخ فوری آماده نشد.")}</p>`);
        els.chatManagerStatus.textContent = "خطا در پاسخ فوری";
        setOffice("error");
        toast(error.message || "پاسخ فوری آماده نشد.", "error");
      }
    } finally {
      state.instantBusy = false;
      state.instantController = null;
      if (els.chatSend) els.chatSend.disabled = false;
      if (els.chatStop) els.chatStop.hidden = true;
    }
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
        handleEvent(JSON.parse(event.data));
      } catch {
        /* ignore malformed frames */
      }
    };
    stream.onerror = () => {
      if (state.done || state.stream !== stream) {
        stream.close();
        return;
      }
      els.chatManagerStatus.textContent = "اتصال قطع شد؛ تلاش دوباره…";
    };
  }

  function handleEvent(payload) {
    const type = payload.type || "";
    const data = payload.data || {};
    if (type === "snapshot") {
      applySnapshot(data);
      return;
    }
    if (type === "task.created" || type === "task.updated") {
      if (data.task) state.task = data.task;
      return;
    }
    if (type === "plan.created") {
      state.plan = data.plan || state.plan;
      renderPlan();
      const count = state.plan?.steps?.length || 0;
      setProgress(16, `نقشه آماده شد؛ ${toFa(count)} گام در انتظار اجرا`);
      updateBubble(
        state.pendingBubbleId,
        `<p><strong>نقشهٔ اجرا آماده شد.</strong> ${escapeHtml(state.plan?.summary || "کارمندان به ترتیب وارد عمل می‌شوند.")}</p><div class="bubble-suggestions">${(state.plan?.steps || []).map((step) => `<span class="schedule-chip">${toFa(step.index)} · ${escapeHtml(step.title)}</span>`).join("")}</div>`,
        { pending: true }
      );
      setEmployeeLive("manager", "working", "هماهنگی گام‌ها", 16);
      return;
    }
    if (type === "step.started" || type === "step.tool" || type === "step.completed" || type === "step.failed") {
      const step = data.step;
      if (!step) return;
      state.steps.set(step.id, step);
      renderTimeline();
      const total = state.plan?.steps?.length || Math.max(state.steps.size, 1);
      const completed = [...state.steps.values()].filter((item) => item.status === "completed").length;
      const progress = 18 + Math.round((completed / Math.max(total, 1)) * 70);
      if (type === "step.started") {
        setProgress(progress, `گام ${toFa(step.idx)} از ${toFa(total)} · ${agentMeta(step.agent_id).name} در حال کار`);
        setEmployeeLive(step.agent_id, "working", step.title || "در حال کار", progress);
        setEmployeeLive("manager", "working", "هماهنگی گام‌ها", progress);
        els.chatManagerStatus.textContent = `${agentMeta(step.agent_id).name} در حال کار است…`;
      } else if (type === "step.completed") {
        setProgress(progress, `گام ${toFa(step.idx)} کامل شد؛ ادامهٔ مسیر…`);
        setEmployeeLive(step.agent_id, "done", step.title || "انجام شد", 100);
      } else if (type === "step.failed") {
        setProgress(progress, `گام ${toFa(step.idx)} با خطا مواجه شد`, "error");
        setEmployeeLive(step.agent_id, "error", step.error || "خطا", progress);
      }
      return;
    }
    if (type === "task.completed" || type === "task.failed" || type === "task.cancelled") {
      finishTask(data.task, data.steps || []);
    }
  }

  function applySnapshot(data) {
    const task = data.task;
    if (!task) return;
    state.task = task;
    state.taskId = task.id;
    state.plan = task.plan || state.plan || null;
    state.steps.clear();
    (data.steps || []).slice().sort((a, b) => a.idx - b.idx).forEach((step) => state.steps.set(step.id, step));
    renderPlan();
    renderTimeline();
    els.taskEcho.hidden = false;
    els.taskEcho.textContent = task.prompt || "";
    (data.steps || []).forEach((step) => {
      if (step.status === "running") setEmployeeLive(step.agent_id, "working", step.title || "در حال کار", 40);
      else if (step.status === "completed") setEmployeeLive(step.agent_id, "done", step.title || "انجام شد", 100);
      else if (step.status === "failed") setEmployeeLive(step.agent_id, "error", step.error || "خطا", 40);
    });
    if (["completed", "failed", "cancelled"].includes(task.status)) {
      finishTask(task, data.steps || []);
      return;
    }
    setBusy(true);
    setOffice("busy");
    const total = state.plan?.steps?.length || state.steps.size || 1;
    const done = [...state.steps.values()].filter((item) => item.status === "completed").length;
    setProgress(18 + Math.round((done / total) * 70), task.status === "queued" ? "در نوبت شروع…" : "در حال اجرا…");
  }

  function renderPlan() {
    if (!state.plan?.steps?.length) {
      els.planList.innerHTML = '<p class="muted small">نقشهٔ مدیر پس از شروع کار اینجا نمایش داده می‌شود.</p>';
      return;
    }
    els.planList.innerHTML = state.plan.steps
      .map((step) => {
        const stored = [...state.steps.values()].find((item) => item.idx === step.index);
        const mode = stored?.status === "completed" ? "is-done" : stored?.status === "failed" ? "is-error" : stored?.status === "running" ? "is-active" : "";
        return `<div class="plan-item ${mode}"><span class="plan-index">${toFa(step.index)}</span><span>${escapeHtml(step.title)}</span></div>`;
      })
      .join("");
  }

  function renderTimeline() {
    const steps = [...state.steps.values()].sort((a, b) => a.idx - b.idx);
    els.stepCount.textContent = `${toFa(steps.length)} گام`;
    if (!steps.length) {
      els.timeline.innerHTML = '<p class="muted small">هنوز گامی اجرا نشده است.</p>';
      return;
    }
    els.timeline.innerHTML = steps
      .map((step) => {
        const employee = agentMeta(step.agent_id);
        const info = STEP_STATUS[step.status] || STEP_STATUS.pending;
        const tool = step.tool ? `<div class="timeline-tool">⚙ ${escapeHtml(toolLabel(step.tool))}${step.tool_ok === false ? " · ناموفق" : step.tool_ok === true ? " · اجرا شد" : ""}</div>` : "";
        return `<article class="timeline-step ${step.status === "running" ? "is-running" : ""}">
          <div class="timeline-step-head">
            <div class="timeline-step-who"><span class="employee-avatar" style="width:22px;height:22px;font-size:9px;border-radius:6px">${agentBadge(step.agent_id)}</span> <strong>${escapeHtml(employee.name)}</strong><span>${toFa(step.idx)}</span></div>
            <span class="status-pill status-${info.cls}">${escapeHtml(info.label)}</span>
          </div>
          <p class="timeline-step-title">${escapeHtml(step.title || step.instruction || "")}</p>
          ${tool}
          ${step.report ? `<p class="timeline-step-report">${escapeHtml(truncate(step.report, 130))}</p>` : ""}
          <div class="timeline-step-foot">${step.duration_ms ? `<span>${fmtDuration(step.duration_ms)}</span>` : ""}${step.error ? `<span>${escapeHtml(truncate(step.error, 80))}</span>` : ""}</div>
        </article>`;
      })
      .join("");
  }

  function finishTask(task, steps = []) {
    if (!task) return;
    state.task = task;
    state.taskId = task.id;
    state.done = true;
    closeStream();
    setBusy(false);
    state.steps.clear();
    (steps || []).slice().sort((a, b) => a.idx - b.idx).forEach((step) => state.steps.set(step.id, step));
    renderPlan();
    renderTimeline();

    if (task.status === "completed") {
      setOffice("idle");
      setProgress(100, "کار با موفقیت کامل شد", "done");
      els.chatManagerStatus.textContent = "کار کامل شد";
      setEmployeeLive("manager", "done", "جمع‌بندی نهایی", 100);
      const answer = task.final_answer || "پاسخ نهایی خالی است.";
      updateBubble(
        state.pendingBubbleId,
        `<div class="markdown">${renderMarkdown(answer)}</div><div class="bubble-time">${fmtDuration(task.duration_ms)} · ${toFa(state.steps.size)} گام · ${escapeHtml(fmtDate(task.finished_at))}</div>`
      );
      toast("کار دفتر با موفقیت کامل شد.", "success");
      writeStorage("office.lastTask", task.id);
    } else {
      setOffice("error");
      setProgress(100, task.status === "cancelled" ? "کار متوقف شد" : "اجرا با خطا متوقف شد", "error");
      els.chatManagerStatus.textContent = task.status === "cancelled" ? "متوقف شد" : "خطا در اجرا";
      const message = task.error || (task.status === "cancelled" ? "اجرای این کار متوقف شد." : "اجرای کار کامل نشد.");
      updateBubble(state.pendingBubbleId, `<p>${escapeHtml(message)}</p>`);
      showChatError(message);
      toast(message, "error", 7000);
    }
    loadHistory();
    loadStats();
    loadSchedules();
  }

  function showChatError(message) {
    els.chatError.hidden = false;
    els.chatError.textContent = message || "خطای نامشخص";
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
    if (!taskId) return;
    if (state.busy && taskId === state.taskId) {
      setView("chat");
      return;
    }
    try {
      const data = await api(`/api/tasks/${taskId}`);
      const task = data.task;
      setView("chat");
      closeStream();
      state.taskId = task.id;
      state.task = task;
      state.done = ["completed", "failed", "cancelled"].includes(task.status);
      writeStorage("office.lastTask", task.id);
      appendBubble("user", escapeHtml(task.prompt || "").replace(/\n/g, "<br>"));
      state.pendingBubbleId = appendBubble("manager", typingHtml(), { pending: true });
      resetTaskUI(task.prompt || "");
      applySnapshot(data);
      if (!state.done) watchTask(task.id);
    } catch (error) {
      toast(error.message || "بارگذاری کار ممکن نشد.", "error");
    }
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

  // ------------------------------ voice ------------------------------

  function serverVoiceAvailable() {
    return Boolean(
      window.MediaRecorder &&
        navigator.mediaDevices &&
        navigator.mediaDevices.getUserMedia &&
        state.status?.llm?.groq_stt_configured
    );
  }

  function initVoiceSupport() {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const server = Boolean(window.MediaRecorder && navigator.mediaDevices?.getUserMedia);
    if (!server && !Recognition) {
      els.chatVoice.disabled = true;
      els.homeVoice.disabled = true;
      els.chatVoice.title = "مرورگر از ورودی صوتی پشتیبانی نمی‌کند.";
      els.homeVoice.title = "مرورگر از ورودی صوتی پشتیبانی نمی‌کند.";
      els.voiceHint.textContent = "مرورگر شما ورودی صوتی را پشتیبانی نمی‌کند؛ متن را تایپ کنید.";
      els.homeVoiceStatus.textContent = "ورودی صوتی در این مرورگر فعال نیست.";
    }
  }

  function startVoice(target) {
    if (state.recording) {
      stopRecording();
      return;
    }
    if (serverVoiceAvailable()) {
      startServerVoice(target);
      return;
    }
    startBrowserVoice(target);
  }

  async function startServerVoice(target) {
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true },
      });
    } catch {
      toast("اجازهٔ دسترسی به میکروفون داده نشد.", "error");
      return;
    }
    state.voiceTarget = target;
    state.voiceTranscript = "";
    state.voiceAutoSend = Boolean(target.autoSend);
    state.recording = true;
    state.recorderStream = stream;
    state.recorderChunks = [];
    const options = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
      ? { mimeType: "audio/webm;codecs=opus" }
      : undefined;
    const recorder = options ? new MediaRecorder(stream, options) : new MediaRecorder(stream);
    state.recorder = recorder;
    recorder.ondataavailable = (event) => {
      if (event.data && event.data.size) state.recorderChunks.push(event.data);
    };
    recorder.onstop = () => finishServerRecording(target);
    recorder.start();
    target.button.classList.add("is-listening");
    target.status.textContent = "در حال گوش دادن… صحبت کنید؛ با سکوت خودکار ارسال می‌شود.";
    if (target.button === els.chatVoice) els.chatMode.textContent = "صوتی";
    monitorSilence(stream);
  }

  function monitorSilence(stream) {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) {
      state.recorderTimer = window.setTimeout(stopRecording, 12000);
      return;
    }
    try {
      const context = new AudioCtx();
      const source = context.createMediaStreamSource(stream);
      const analyser = context.createAnalyser();
      analyser.fftSize = 1024;
      source.connect(analyser);
      const buffer = new Uint8Array(analyser.fftSize);
      const startedAt = performance.now();
      let lastLoudAt = 0;
      state.audioContext = context;
      state.recorderTimer = window.setInterval(() => {
        analyser.getByteTimeDomainData(buffer);
        let sum = 0;
        for (let index = 0; index < buffer.length; index += 1) {
          const value = (buffer[index] - 128) / 128;
          sum += value * value;
        }
        const rms = Math.sqrt(sum / buffer.length);
        const now = performance.now();
        if (rms > 0.04) lastLoudAt = now;
        if (lastLoudAt && now - lastLoudAt > 1200) {
          stopRecording();
          return;
        }
        if (now - startedAt > 12000) stopRecording();
      }, 100);
    } catch {
      state.recorderTimer = window.setTimeout(stopRecording, 12000);
    }
  }

  function stopRecording() {
    const recorder = state.recorder;
    state.recording = false;
    window.clearInterval(state.recorderTimer);
    window.clearTimeout(state.recorderTimer);
    state.recorderTimer = 0;
    if (state.audioContext) {
      state.audioContext.close().catch(() => {});
      state.audioContext = null;
    }
    if (state.recorderStream) {
      state.recorderStream.getTracks().forEach((track) => track.stop());
      state.recorderStream = null;
    }
    const target = state.voiceTarget;
    if (target) {
      target.button.classList.remove("is-listening");
      target.status.textContent = "در حال تبدیل گفتار با Whisper…";
    }
    if (recorder && recorder.state !== "inactive") recorder.stop();
  }

  async function finishServerRecording(target) {
    const chunks = state.recorderChunks;
    state.recorderChunks = [];
    if (target.button === els.chatVoice) els.chatMode.textContent = "متنی";
    const blob = new Blob(chunks, { type: "audio/webm" });
    if (blob.size < 1500) {
      target.status.textContent = "چیزی شنیده نشد؛ دوباره تلاش کنید.";
      return;
    }
    const form = new FormData();
    form.append("file", blob, "voice.webm");
    form.append("language", "fa");
    try {
      const response = await fetch("/api/voice/transcribe", { method: "POST", body: form });
      const data = await response.json().catch(() => null);
      if (!response.ok) throw new Error(data?.detail || "تبدیل گفتار ناموفق بود.");
      const text = String(data.text || "").trim();
      if (!text) throw new Error("گفتاری شنیده نشد.");
      target.status.textContent = `شنیده شد: ${truncate(text, 90)}`;
      handleVoiceTranscript(target, text);
    } catch (error) {
      target.status.textContent = error.message || "تبدیل گفتار ناموفق بود.";
      toast(error.message || "تبدیل گفتار ناموفق بود.", "error");
    }
  }

  function handleVoiceTranscript(target, text) {
    const clean = String(text || "").trim();
    if (!clean) return;
    state.voiceTranscript = clean;
    if (target.fast) {
      state.fastMode = true;
      renderFastToggle();
      if (target.input) target.input.value = "";
      startInstant(clean);
      return;
    }
    target.input.value = clean;
    if (state.voiceAutoSend && target.form) {
      target.status.textContent = "ارسال پیام صوتی به مدیر…";
      target.form.requestSubmit();
    }
  }

  function startBrowserVoice(target) {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition) {
      toast("ورودی صوتی در این مرورگر پشتیبانی نمی‌شود.", "error");
      return;
    }
    if (state.recognitionActive && state.recognition) {
      state.recognition.stop();
      return;
    }
    state.voiceTarget = target;
    state.voiceTranscript = "";
    state.voiceAutoSend = Boolean(target.autoSend);
    const recognition = new Recognition();
    state.recognition = recognition;
    state.recognitionActive = true;
    recognition.lang = "fa-IR";
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;
    target.button.classList.add("is-listening");
    target.status.textContent = "در حال گوش دادن… به فارسی صحبت کنید.";
    if (target.button === els.chatVoice) els.chatMode.textContent = "صوتی";

    recognition.onresult = (event) => {
      let transcript = "";
      let isFinal = false;
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        transcript += event.results[index][0]?.transcript || "";
        if (event.results[index].isFinal) isFinal = true;
      }
      if (transcript.trim()) {
        target.input.value = transcript.trim();
        state.voiceTranscript = transcript.trim();
        target.status.textContent = `شنیده شد: ${truncate(transcript.trim(), 90)}`;
      }
      if (isFinal) target.status.textContent = "متن پیاده شد؛ در حال ارسال…";
    };
    recognition.onerror = (event) => {
      const messages = {
        "not-allowed": "اجازهٔ دسترسی به میکروفون داده نشد.",
        "no-speech": "صدایی شنیده نشد؛ دوباره تلاش کنید.",
        "audio-capture": "میکروفون در دسترس نیست.",
        network: "اتصال شبکه برای تشخیص گفتار برقرار نشد.",
      };
      target.status.textContent = messages[event.error] || "تشخیص گفتار با خطا مواجه شد.";
      if (event.error === "not-allowed") toast(messages[event.error], "error", 7000);
    };
    recognition.onend = () => {
      state.recognitionActive = false;
      target.button.classList.remove("is-listening");
      if (target.button === els.chatVoice) els.chatMode.textContent = "متنی";
      if (state.voiceTranscript) {
        handleVoiceTranscript(target, state.voiceTranscript);
      } else {
        target.status.textContent = "چیزی شنیده نشد؛ دوباره تلاش کنید.";
      }
    };
    try {
      recognition.start();
    } catch {
      state.recognitionActive = false;
      target.button.classList.remove("is-listening");
      toast("شروع ضبط صدا ممکن نشد. دوباره تلاش کنید.", "error");
    }
  }

  function speakText(text) {
    if (!text || !window.speechSynthesis) return;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "fa-IR";
    utterance.rate = 0.96;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  }

  window.addEventListener("beforeunload", closeStream);
  document.addEventListener("DOMContentLoaded", init);
})();
