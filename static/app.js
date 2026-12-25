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
    navApplying: false,
    employeeChatId: "",
    employeeChat: { agentId: "", conversationId: "", mode: "chat", busy: false, messages: [] },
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
    waiting: { label: "در انتظار نوبت", cls: "planning" },
    offline: { label: "آفلاین", cls: "queued" },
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

  const NAV_VIEWS = ["home", "chat", "employees", "cinema", "scheduler", "stats", "healing", "settings"];

  function navSnapshot() {
    const container = $("#office3dContainer");
    return {
      officeApp: true,
      view: state.view,
      modal: state.employeeChatId || "",
      room: office3d.roomMode?.active ? office3d.roomMode.zoneId : "",
      fullscreen: Boolean(document.fullscreenElement || container?.classList.contains("is-cinema")),
    };
  }

  function pushNav(extra = {}) {
    if (state.navApplying) return;
    try {
      const depth = Number(window.history.state?.depth || 0) + 1;
      const snapshot = { ...navSnapshot(), ...extra, depth };
      window.history.pushState(snapshot, "", `#${snapshot.view || "home"}`);
    } catch {
      /* history is best-effort */
    }
  }

  function replaceNav(extra = {}) {
    if (state.navApplying) return;
    try {
      const depth = Number(window.history.state?.depth || 0);
      const snapshot = { ...navSnapshot(), ...extra, depth };
      window.history.replaceState(snapshot, "", `#${snapshot.view || "home"}`);
    } catch {
      /* history is best-effort */
    }
  }

  function syncNav(extra = {}) {
    replaceNav(extra);
  }

  function goBack() {
    const depth = Number(window.history.state?.depth || 0);
    if (depth > 0) {
      try {
        window.history.back();
        return;
      } catch {
        /* fall through to in-app fallback */
      }
    }
    if (state.view !== "home") {
      setView("home");
      return;
    }
    toast("همین حالا در سالن اصلی هستید.", "info", 1800);
  }

  async function applyNavSnapshot(snapshot) {
    state.navApplying = true;
    const snap = snapshot && snapshot.officeApp
      ? snapshot
      : { officeApp: true, view: "home", modal: "", room: "", fullscreen: false, depth: 0 };
    try {
      if (snap.fullscreen) await enterCinemaMode({ record: false });
      else await exitCinemaMode({ record: false });
      if (snap.view && snap.view !== state.view) {
        setView(snap.view, { updateHash: false, record: false });
      }
      if (snap.modal) await openEmployeeModal(snap.modal, { record: false });
      else closeEmployeeModal({ record: false });
      if (snap.room) enterRoom(snap.room, { record: false });
      else exitRoom({ record: false });
    } finally {
      state.navApplying = false;
    }
  }

  function setView(name, { updateHash = true, record = true } = {}) {
    const target = NAV_VIEWS.includes(name) ? name : "home";
    const previous = state.view;
    const changed = previous !== target;
    state.view = target;
    if (target !== "employees" && office3d.roomMode?.active) exitRoom({ record: false });
    $$(".view").forEach((view) => view.classList.toggle("is-active", view.dataset.view === target));
    $$(".nav-link").forEach((link) => link.classList.toggle("is-active", link.dataset.nav === target));
    $$(".mobile-dock-link").forEach((link) => link.classList.toggle("is-active", link.dataset.nav === target));
    if (updateHash) {
      if (record && changed) pushNav({ modal: "", room: "" });
      else if (record) replaceNav({ modal: "", room: "" });
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
    if (target !== "employees") {
      office3d.visible = false;
      stopOfficeSync();
      pauseOffice3D();
    }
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
    const initialView = NAV_VIEWS.includes(hash) ? hash : "home";
    try {
      window.history.replaceState(
        { officeApp: true, view: initialView, modal: "", room: "", fullscreen: false, depth: 0 },
        "",
        `#${initialView}`,
      );
    } catch {
      /* history is best-effort */
    }
    setView(initialView, { updateHash: false, record: false });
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
    window.addEventListener("popstate", (event) => {
      applyNavSnapshot(event.state);
    });
    window.addEventListener("pageshow", () => {
      if (state.navApplying) return;
      const next = window.location.hash.replace("#", "") || "home";
      if (NAV_VIEWS.includes(next) && next !== state.view) {
        setView(next, { updateHash: false, record: false });
      }
    });
    window.addEventListener("hashchange", () => {
      if (state.navApplying) return;
      const next = window.location.hash.replace("#", "") || "home";
      if (next !== state.view) setView(next, { updateHash: false, record: false });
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
    $("#appBack")?.addEventListener("click", () => goBack());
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
      const employeeSuggest = event.target.closest("[data-employee-suggest]");
      if (employeeSuggest) {
        const input = $("#employeeChatInput");
        if (input) {
          input.value = employeeSuggest.dataset.employeeSuggest || "";
          input.focus();
        }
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
    applyEmployeePresence(data.employees || []);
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

  const PROVIDER_LABELS = { groq: "Groq", venice: "Venice AI", gemini: "Gemini", openrouter: "OpenRouter", pollinations: "Pollinations" };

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
    const chain = (llm.failover_chain || [])
      .map((name) => `${providerLabel(name)}${llm.key_counts && llm.key_counts[name] > 1 ? ` ×${toFa(llm.key_counts[name])}` : ""}`)
      .join(" ← ");
    const cooling = (llm.cooling_down || []).length
      ? ` · ${toFa((llm.cooling_down || []).length)} کلید در استراحت`
      : "";
    els.modelPill.title = llm.failover_configured
      ? `زنجیرهٔ خودکار: ${chain}${latency}${cooling}`
      : `مدل رایگان Pollinations (${llm.pollinations_model})؛ هیچ کلیدی تنظیم نشده است.`;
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
      const usingVenice = images.provider === "venice" && images.venice_available;
      const usingCloudflare = images.provider === "cloudflare" && images.cloudflare_available;
      els.imageSummary.textContent = usingVenice
        ? "Venice"
        : usingCloudflare
          ? "Workers AI"
          : "Pollinations";
      els.imageSummary.className = usingVenice || usingCloudflare ? "good" : "warn";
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
        icon: "✦",
        title: "Venice AI (تصویر)",
        note: images.venice_available
          ? `تصویر با ${images.venice_model} ساخته می‌شود.`
          : images.venice_hint || "کلید Venice تنظیم نشده یا اعتبار ندارد؛ تصویر با گزینهٔ بعدی ساخته می‌شود.",
        state: images.venice_available ? serviceState(true) : serviceState(false, Boolean(images.venice_hint)),
      },
      {
        icon: "▤",
        title: "Cloudflare Workers AI",
        note: images.cloudflare_available
          ? `تصویر با ${images.cloudflare_model} ساخته می‌شود.`
          : images.cloudflare_error
            ? images.cloudflare_error
            : "مجوز Workers AI روی توکن Cloudflare فعال نیست؛ تصویر با Pollinations ساخته می‌شود.",
        state: images.cloudflare_available ? serviceState(true) : serviceState(false, Boolean(images.cloudflare_configured ?? images.configured)),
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
    if (images.venice_configured && !images.venice_available) {
      noteParts.push(
        `کلید Venice هست ولی تصویر Venice فعال نیست: ${escapeHtml(images.venice_hint || "اعتبارحساب را بررسی کنید.")}`
      );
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

  function setEmployeeLive(agentId, status, activity = "", progress = 0, rawStatus = "") {
    if (!agentId) return;
    state.liveEmployees.set(agentId, {
      status,
      raw_status: rawStatus || normalizeOfficeStatus(status),
      activity,
      progress,
    });
    setOfficeEmployeeStatus(agentId, rawStatus || status);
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

  window.addEventListener("error", (event) => {
    if (office3d.ready || office3d.failed) return;
    const badge = document.getElementById("office3dStatus");
    if (badge) badge.textContent = "خطا: " + String(event.message || "خطای ناشناخته").slice(0, 90);
  });

  const OFFICE_ZONES = [
    { id: "entrance", label: "ورودی اصلی", sub: "Main Entrance", x: 0, z: 14.0, color: "#d9b45b", employeeId: "", kind: "entrance" },
    { id: "reception", label: "پذیرش", sub: "Reception", x: -8.6, z: 10.6, color: "#f2d98c", employeeId: "archivist", kind: "reception" },
    { id: "executive", label: "دفتر مدیریت", sub: "Executive Office", x: -13.8, z: 2.2, color: "#d9b45b", employeeId: "manager", kind: "executive" },
    { id: "engineering", label: "آزمایشگاه نرم‌افزار", sub: "Software Engineering Lab", x: -13.4, z: -6.2, color: "#7dd3fc", employeeId: "engineer", kind: "engineering" },
    { id: "video", label: "استودیوی ویدیو", sub: "Video Production Studio", x: -6.8, z: -13.0, color: "#c4b5fd", employeeId: "cinema", kind: "video" },
    { id: "social", label: "شبکه‌های اجتماعی", sub: "Social Media Department", x: 2.4, z: -14.0, color: "#fbbf24", employeeId: "social", kind: "social" },
    { id: "library", label: "کتابخانه پژوهش", sub: "Research Library", x: 10.8, z: -8.6, color: "#5eead4", employeeId: "researcher", kind: "library" },
    { id: "meeting", label: "اتاق جلسات", sub: "Meeting Room", x: 13.4, z: 1.8, color: "#fca5a5", employeeId: "writer", kind: "meeting" },
  ];
  const OFFICE_ZONE_MAP = new Map(OFFICE_ZONES.map((zone) => [zone.id, zone]));

  const ROOM_SPAWNS = {
    entrance: { pos: [0, 1.62, 2.15], look: [0, 1.35, -1.8] },
    reception: { pos: [1.95, 1.62, 2.18], look: [-0.9, 1.25, -0.8] },
    executive: { pos: [-1.65, 1.62, 2.16], look: [0.2, 1.2, -1.4] },
    engineering: { pos: [0, 1.62, 2.18], look: [0, 1.3, -1.8] },
    video: { pos: [0, 1.62, 2.2], look: [0, 1.35, -1.8] },
    social: { pos: [0, 1.62, 2.2], look: [0, 1.35, -1.8] },
    library: { pos: [0, 1.62, 2.2], look: [0, 1.35, -1.8] },
    meeting: { pos: [0, 1.62, 2.2], look: [0, 1.35, -1.5] },
  };

  const AVATAR_PROFILES = {
    manager: { gender: "male", skin: "#c98f6a", hair: "#17171c", hairStyle: "short", suit: "#0a1525", shirt: "#f7f2e6", accent: "#d9b45b", glasses: true, tie: true },
    engineer: { gender: "male", skin: "#d7a17a", hair: "#241a14", hairStyle: "fade", suit: "#0b1b2f", shirt: "#7dd3fc", accent: "#7dd3fc", glasses: false, hoodie: true },
    cinema: { gender: "female", skin: "#e0b08a", hair: "#2b1a18", hairStyle: "ponytail", suit: "#18122c", shirt: "#c4b5fd", accent: "#c4b5fd", glasses: false },
    social: { gender: "female", skin: "#c98f6a", hair: "#3a2218", hairStyle: "long", suit: "#1a1408", shirt: "#fbbf24", accent: "#fbbf24", glasses: false },
    researcher: { gender: "female", skin: "#b97d58", hair: "#151515", hairStyle: "bun", suit: "#071a1a", shirt: "#5eead4", accent: "#5eead4", glasses: true },
    writer: { gender: "male", skin: "#d1a07b", hair: "#2a201a", hairStyle: "curly", suit: "#1a1014", shirt: "#fca5a5", accent: "#fca5a5", glasses: false },
    archivist: { gender: "female", skin: "#a9714f", hair: "#1f1a17", hairStyle: "bob", suit: "#1a1206", shirt: "#f59e0b", accent: "#f59e0b", glasses: true },
  };

  const OFFICE_STATUS_META = {
    WORKING: { label: "در حال کار", short: "WORKING", active: true, color: "#f2d98c", glow: 1.35 },
    THINKING: { label: "در حال اندیشیدن", short: "THINKING", active: true, color: "#5eead4", glow: 1.05 },
    WAITING: { label: "در انتظار نوبت", short: "WAITING", active: false, color: "#f0b45e", glow: 0.55 },
    AVAILABLE: { label: "آماده", short: "AVAILABLE", active: false, color: "#5eead4", glow: 0.5 },
    IDLE: { label: "بی‌کار", short: "IDLE", active: false, color: "#6f829d", glow: 0.28 },
    ERROR: { label: "خطا", short: "ERROR", active: false, color: "#ff5a70", glow: 0.9 },
    OFFLINE: { label: "خارج از دسترس", short: "OFFLINE", active: false, color: "#334155", glow: 0.08 },
  };
  const OFFICE_STATUS_ALIASES = {
    WORKING: "WORKING", THINKING: "THINKING", WAITING: "WAITING", AVAILABLE: "AVAILABLE",
    IDLE: "IDLE", ERROR: "ERROR", OFFLINE: "OFFLINE",
    working: "WORKING", planning: "THINKING", running: "WORKING", waiting: "WAITING",
    available: "AVAILABLE", idle: "IDLE", done: "AVAILABLE", error: "ERROR", offline: "OFFLINE",
  };
  const OFFICE_UI_STATUS = {
    WORKING: "working", THINKING: "planning", WAITING: "waiting", AVAILABLE: "idle",
    IDLE: "idle", ERROR: "error", OFFLINE: "offline",
  };

  const RENDER_POLICY = (() => {
    const policy = window.OfficeRenderPolicy;
    const input = {
      userAgent: navigator.userAgent,
      devicePixelRatio: window.devicePixelRatio || 1,
      screenWidth: window.screen ? window.screen.width : 0,
      maxTouchPoints: navigator.maxTouchPoints || 0,
      coarsePointer: !!(window.matchMedia && window.matchMedia("(pointer: coarse)").matches),
      quality: "balanced",
    };
    if (policy && typeof policy.resolveRenderPolicy === "function") {
      return policy.resolveRenderPolicy(input);
    }
    return {
      version: 0, tier: "desktop", device: "unknown", quality: "balanced",
      pixelRatio: Math.min(input.devicePixelRatio, 2), maxPixelRatio: 2, maxFps: 30,
      lockedFps: 0, maxTextureSize: 1024, lodTextureSize: 512, anisotropy: 4,
      detail: 21, shadows: false, fog: true, precision: "highp", antialias: true,
      label: "۳۰ FPS · بافت ۱۰۲۴",
    };
  })();

  window.officeRenderPolicy = RENDER_POLICY;

  const clampPixelRatio = (ratio) => {
    const api = window.OfficeRenderPolicy;
    if (api && typeof api.clampPixelRatio === "function") return api.clampPixelRatio(ratio, RENDER_POLICY);
    return Math.min(ratio || 1, RENDER_POLICY.maxPixelRatio || 2);
  };

  const clampTextureSize = (size) => {
    const api = window.OfficeRenderPolicy;
    if (api && typeof api.clampTextureSize === "function") return api.clampTextureSize(size, RENDER_POLICY);
    return Math.min(size || RENDER_POLICY.maxTextureSize, RENDER_POLICY.maxTextureSize);
  };

  const QUALITY_PRESETS = {
    low: { pixelRatio: clampPixelRatio(1), fps: Math.min(24, RENDER_POLICY.maxFps), detail: Math.min(13, RENDER_POLICY.detail), fog: true, label: "۲۴ FPS · سبک" },
    balanced: { pixelRatio: clampPixelRatio(Math.min(window.devicePixelRatio || 1, 1.4)), fps: Math.min(30, RENDER_POLICY.maxFps), detail: Math.min(21, RENDER_POLICY.detail), fog: true, label: "۳۰ FPS · متعادل" },
    high: { pixelRatio: clampPixelRatio(Math.min(window.devicePixelRatio || 1, 2)), fps: Math.min(45, RENDER_POLICY.maxFps), detail: Math.min(48, RENDER_POLICY.detail), fog: RENDER_POLICY.tier === "mobile" ? true : false, label: RENDER_POLICY.tier === "mobile" ? "۳۰ FPS · موبایل" : "شفاف · ۴۵ FPS" },
  };

  const office3d = {
    ready: false,
    failed: false,
    visible: false,
    mode: "3d",
    paused: false,
    scene: null,
    camera: null,
    renderer: null,
    controls: null,
    raycaster: null,
    pointer: null,
    clock: null,
    rooms: new Map(),
    desks: new Map(),
    pickables: [],
    statuses: new Map(),
    deskLayer: null,
    roomLayer: null,
    core: null,
    raf: 0,
    observer: null,
    pointerStart: null,
    hoverPending: null,
    quality: RENDER_POLICY.tier === "mobile" ? "balanced" : "high",
    targetFPS: RENDER_POLICY.maxFps,
    policy: RENDER_POLICY,
    lastFrameAt: 0,
    fpsFrames: 0,
    fpsAt: 0,
    joystick: { active: false, dx: 0, dy: 0, pointerId: null },
    tween: null,
    activeZone: "reception",
    uiBound: false,
    pollTimer: 0,
    stream: null,
    envTexture: null,
    keyLight: null,
    fillLight: null,
    resizeBound: false,
    maxAnisotropy: 4,
    roomMode: { active: false, zoneId: "", yaw: 0, pitch: 0, tween: null },
    roomLook: null,
    walkers: new Map(),
    walkerLayer: null,
  };

  const OFFICE_GEO = (() => {
    if (!window.THREE) return null;
    const geometry = {
      box: new THREE.BoxGeometry(1, 1, 1),
      sphere: new THREE.SphereGeometry(1, 18, 14),
      sphereLow: new THREE.SphereGeometry(1, 10, 8),
      cylinder: new THREE.CylinderGeometry(1, 1, 1, 16),
      taper: new THREE.CylinderGeometry(0.78, 1, 1, 16),
      plane: new THREE.PlaneGeometry(1, 1),
      torus: new THREE.TorusGeometry(1, 0.035, 8, 40),
      ring: new THREE.RingGeometry(0.92, 1, 64),
      cone: new THREE.ConeGeometry(1, 1, 16),
    };
    Object.values(geometry).forEach((item) => { item.userData.shared = true; });
    return geometry;
  })();

  function officeMat(color, options = {}) {
    return new THREE.MeshStandardMaterial({
      color,
      roughness: options.roughness ?? 0.58,
      metalness: options.metalness ?? 0.24,
      emissive: options.emissive ?? 0x000000,
      emissiveIntensity: options.emissiveIntensity ?? 0,
      transparent: options.transparent ?? false,
      opacity: options.opacity ?? 1,
      side: options.side ?? THREE.FrontSide,
      envMapIntensity: options.envMapIntensity ?? 1,
    });
  }

  function officeGlow(color, intensity = 1.2) {
    return officeMat(0x050b14, {
      emissive: color,
      emissiveIntensity: intensity,
      roughness: 0.35,
      metalness: 0.5,
    });
  }

  function addBox(parent, width, height, depth, material, x = 0, y = 0, z = 0, ry = 0) {
    const mesh = new THREE.Mesh(OFFICE_GEO.box, material);
    mesh.scale.set(width, height, depth);
    mesh.position.set(x, y, z);
    mesh.rotation.y = ry;
    parent.add(mesh);
    return mesh;
  }

  function addSphere(parent, radius, material, x = 0, y = 0, z = 0, sx = 1, sy = 1, sz = 1) {
    const mesh = new THREE.Mesh(OFFICE_GEO.sphere, material);
    mesh.scale.set(radius * sx, radius * sy, radius * sz);
    mesh.position.set(x, y, z);
    parent.add(mesh);
    return mesh;
  }

  function addCylinder(parent, radius, height, material, x = 0, y = 0, z = 0) {
    const mesh = new THREE.Mesh(OFFICE_GEO.cylinder, material);
    mesh.scale.set(radius, height, radius);
    mesh.position.set(x, y, z);
    parent.add(mesh);
    return mesh;
  }

  function addPlane(parent, width, height, material, x = 0, y = 0, z = 0) {
    const mesh = new THREE.Mesh(OFFICE_GEO.plane, material);
    mesh.scale.set(width, height, 1);
    mesh.position.set(x, y, z);
    parent.add(mesh);
    return mesh;
  }

  function addTorus(parent, radius, material, x = 0, y = 0, z = 0) {
    const mesh = new THREE.Mesh(OFFICE_GEO.torus, material);
    mesh.scale.set(radius, radius, radius);
    mesh.position.set(x, y, z);
    parent.add(mesh);
    return mesh;
  }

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

  function normalizeOfficeStatus(status) {
    const raw = String(status || "").trim();
    return OFFICE_STATUS_ALIASES[raw] || OFFICE_STATUS_ALIASES[raw.toUpperCase()] || "IDLE";
  }

  function officeStatusMeta(status) {
    return OFFICE_STATUS_META[normalizeOfficeStatus(status)] || OFFICE_STATUS_META.IDLE;
  }

  function officeProfile(employee) {
    const base = AVATAR_PROFILES[employee.id] || AVATAR_PROFILES.manager;
    return { ...base, accent: employee.accent || base.accent };
  }

  function guardTextureSize(texture) {
    const image = texture && texture.image;
    if (!image) return texture;
    const max = RENDER_POLICY.maxTextureSize;
    const width = Number(image.width || image.videoWidth || 0);
    const height = Number(image.height || image.videoHeight || 0);
    if (!width || !height || (width <= max && height <= max)) return texture;
    const scale = max / Math.max(width, height);
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(width * scale));
    canvas.height = Math.max(1, Math.round(height * scale));
    const ctx = canvas.getContext("2d");
    if (!ctx) return texture;
    ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
    texture.image = canvas;
    texture.needsUpdate = true;
    return texture;
  }

  function sharpenOfficeTexture(texture) {
    if (!texture) return texture;
    guardTextureSize(texture);
    texture.anisotropy = Math.min(office3d.maxAnisotropy || 4, RENDER_POLICY.anisotropy || 4);
    if (window.THREE) {
      texture.minFilter = THREE.LinearMipmapLinearFilter;
      texture.magFilter = THREE.LinearFilter;
      texture.generateMipmaps = true;
    }
    return texture;
  }

  function makeLabelTexture(title, subtitle, accent, width = 512, height = 160) {
    const canvas = document.createElement("canvas");
    canvas.width = clampTextureSize(width);
    canvas.height = clampTextureSize(height);
    const ctx = canvas.getContext("2d");
    if (!ctx) return null;
    const gradient = ctx.createLinearGradient(0, 0, width, height);
    gradient.addColorStop(0, "rgba(4, 11, 23, 0.94)");
    gradient.addColorStop(1, "rgba(9, 23, 41, 0.86)");
    ctx.fillStyle = gradient;
    roundRectPath(ctx, 3, 3, width - 6, height - 6, 26);
    ctx.fill();
    ctx.strokeStyle = accent;
    ctx.lineWidth = 3;
    roundRectPath(ctx, 3, 3, width - 6, height - 6, 26);
    ctx.stroke();
    ctx.fillStyle = "#f7f2e6";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.direction = "rtl";
    ctx.font = "700 46px Vazirmatn, Tahoma, sans-serif";
    ctx.fillText(title, width / 2, height * 0.42, width - 46);
    ctx.fillStyle = accent;
    ctx.font = "500 22px Vazirmatn, Tahoma, sans-serif";
    ctx.fillText(subtitle, width / 2, height * 0.76, width - 46);
    const texture = new THREE.CanvasTexture(canvas);
    sharpenOfficeTexture(texture);
    texture.encoding = THREE.sRGBEncoding;
    return texture;
  }

  function makeScreenState(employee, profile) {
    const canvas = document.createElement("canvas");
    canvas.width = clampTextureSize(512);
    canvas.height = clampTextureSize(256);
    const ctx = canvas.getContext("2d");
    const texture = new THREE.CanvasTexture(canvas);
    texture.encoding = THREE.sRGBEncoding;
    sharpenOfficeTexture(texture);
    const kind = {
      manager: "analytics", engineer: "code", cinema: "video", social: "social",
      researcher: "research", writer: "writing", archivist: "files",
    }[employee.id] || "analytics";
    return { canvas, ctx, texture, kind, last: 0, tick: 0, profile };
  }

  function drawScreen(desk, time) {
    const screen = desk.screenState;
    if (!screen || !screen.ctx) return;
    if (time - screen.last < 0.18) return;
    screen.last = time;
    screen.tick += 1;
    const ctx = screen.ctx;
    const width = screen.canvas.width;
    const height = screen.canvas.height;
    const meta = officeStatusMeta(desk.status);
    const accent = meta.color;
    const activity = String(state.liveEmployees.get(desk.id)?.activity || "").slice(0, 70);
    const progress = Math.max(0, Math.min(100, Number(state.liveEmployees.get(desk.id)?.progress || 0)));
    const employee = agentMeta(desk.id);

    ctx.clearRect(0, 0, width, height);
    const bg = ctx.createLinearGradient(0, 0, 0, height);
    bg.addColorStop(0, "#061222");
    bg.addColorStop(1, "#020812");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, width, height);
    ctx.strokeStyle = "rgba(217,180,91,0.18)";
    ctx.lineWidth = 1;
    for (let x = 0; x < width; x += 32) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, height); ctx.stroke();
    }
    for (let y = 0; y < height; y += 32) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke();
    }
    ctx.fillStyle = "rgba(4,11,23,0.92)";
    ctx.fillRect(0, 0, width, 54);
    ctx.fillStyle = accent;
    ctx.fillRect(0, 52, width, 2);
    ctx.direction = "rtl";
    ctx.textAlign = "right";
    ctx.font = "700 22px Vazirmatn, Tahoma, sans-serif";
    ctx.fillStyle = "#f7f2e6";
    ctx.fillText(shortEmployeeName(employee.name || desk.id), width - 18, 25);
    ctx.font = "600 15px Vazirmatn, Tahoma, sans-serif";
    ctx.fillStyle = accent;
    ctx.fillText(`${meta.short} · ${meta.label}`, width - 18, 46);
    ctx.direction = "ltr";
    ctx.textAlign = "left";
    ctx.font = "500 12px monospace";
    ctx.fillStyle = "rgba(94,234,212,0.85)";
    ctx.fillText(meta.active ? "CLOUD WORKER · LIVE" : "CLOUD WORKER · STANDBY", 16, 25);
    ctx.fillStyle = "rgba(147,166,191,0.8)";
    ctx.fillText(desk.zoneSub || "OFFICE AI", 16, 44);

    const top = 68;
    if (screen.kind === "code") {
      const lines = [
        "async function executePlan(task) {",
        "  const plan = await manager.plan(task);",
        "  for (const step of plan.steps) {",
        "    const result = await employee.run(step);",
        "    await store.checkpoint(step, result);",
        "  }",
        "  return await worker.finish(task);",
        "}",
      ];
      ctx.direction = "ltr";
      ctx.textAlign = "left";
      ctx.font = "13px monospace";
      const offset = meta.active ? Math.floor(time * 3) % lines.length : 0;
      for (let i = 0; i < 7; i += 1) {
        const line = lines[(i + offset) % lines.length];
        ctx.fillStyle = i % 3 === 0 ? accent : i % 3 === 1 ? "#7dd3fc" : "#d9e1ec";
        ctx.fillText(line, 18, top + 18 + i * 18);
      }
      ctx.fillStyle = "rgba(217,180,91,0.65)";
      ctx.fillText(`// ${activity || "waiting for task"}`, 18, top + 18 + 7 * 18);
    } else if (screen.kind === "video") {
      ctx.direction = "ltr";
      ctx.textAlign = "left";
      const tracks = ["V1", "V2", "A1", "A2"];
      tracks.forEach((track, row) => {
        ctx.fillStyle = "rgba(255,255,255,0.05)";
        ctx.fillRect(22, top + 10 + row * 30, width - 44, 20);
        ctx.fillStyle = row < 2 ? "#c4b5fd" : "#5eead4";
        const start = 28 + ((row * 53 + screen.tick * 2) % 90);
        const clipWidth = 90 + row * 18;
        ctx.globalAlpha = 0.55;
        ctx.fillRect(start, top + 12 + row * 30, clipWidth, 16);
        ctx.globalAlpha = 1;
        ctx.fillStyle = "#d9e1ec";
        ctx.font = "10px monospace";
        ctx.fillText(track, 24, top + 24 + row * 30);
      });
      const playhead = 22 + ((time * 60) % (width - 44));
      ctx.fillStyle = "#f2d98c";
      ctx.fillRect(playhead, top + 6, 2, 124);
      ctx.fillStyle = accent;
      ctx.font = "11px monospace";
      ctx.fillText("TIMELINE · LIVE", 24, top + 136);
    } else if (screen.kind === "social") {
      const bars = 38;
      const barWidth = (width - 48) / bars;
      for (let i = 0; i < bars; i += 1) {
        const amp = (Math.sin(time * 2.2 + i * 0.55) * 0.5 + 0.5) * (meta.active ? 1 : 0.35);
        const h = 8 + amp * 62;
        ctx.fillStyle = i % 4 === 0 ? "#f2d98c" : "#5eead4";
        ctx.globalAlpha = 0.8;
        ctx.fillRect(24 + i * barWidth, top + 80 - h / 2, Math.max(2, barWidth - 2), h);
      }
      ctx.globalAlpha = 1;
      ctx.direction = "ltr";
      ctx.textAlign = "left";
      ctx.font = "11px monospace";
      ctx.fillStyle = accent;
      ctx.fillText("REACH  " + (1240 + (screen.tick * 7) % 900), 24, top + 112);
      ctx.fillText("ENGAGE " + (86 + (screen.tick * 3) % 90) + "%", 180, top + 112);
      ctx.fillText("QUEUE  " + (2 + screen.tick % 5), 340, top + 112);
    } else if (screen.kind === "research") {
      ctx.direction = "rtl";
      ctx.textAlign = "right";
      ctx.font = "13px Vazirmatn, Tahoma, sans-serif";
      const lines = [
        "منبع ۱ · پایگاه داده ابری · تأیید شد",
        "منبع ۲ · مستندات رسمی API · تأیید شد",
        "منبع ۳ · گزارش عملکرد کارگر · در بررسی",
        "یادداشت: نتیجه‌ها با تاریخ و لینک ذخیره می‌شوند.",
      ];
      lines.forEach((line, i) => {
        ctx.fillStyle = i === 3 ? accent : "rgba(217,225,236,0.9)";
        ctx.fillText(line, width - 20, top + 26 + i * 28, width - 40);
      });
      ctx.direction = "ltr";
      ctx.textAlign = "left";
      ctx.fillStyle = "rgba(94,234,212,0.7)";
      ctx.font = "11px monospace";
      ctx.fillText("SOURCES · VERIFIED", 20, top + 136);
    } else if (screen.kind === "writing") {
      ctx.direction = "rtl";
      ctx.textAlign = "right";
      ctx.font = "14px Vazirmatn, Tahoma, sans-serif";
      const lines = [
        "عنوان پیش‌نویس: همکاری هوشمند در دفتر ابری",
        "مقدمه: هفت کارمند، یک نقشهٔ روشن و گزارش زنده.",
        "بدنه: هر گام پس از اجرا در SQLite ثبت می‌شود.",
        "پایان: انتشار چندکاناله با تأیید اتصال واقعی.",
      ];
      lines.forEach((line, i) => {
        ctx.fillStyle = i === 0 ? accent : "rgba(217,225,236,0.88)";
        ctx.fillText(line, width - 20, top + 26 + i * 30, width - 40);
      });
      ctx.direction = "ltr";
      ctx.textAlign = "left";
      ctx.fillStyle = "rgba(252,165,165,0.8)";
      ctx.font = "11px monospace";
      ctx.fillText("DRAFT · LIVE", 20, top + 136);
    } else if (screen.kind === "files") {
      ctx.direction = "ltr";
      ctx.textAlign = "left";
      const files = ["brief.pdf", "assets.zip", "video.mp4", "report.xlsx", "notes.md", "archive.tar"];
      files.forEach((file, i) => {
        const col = i % 3;
        const row = Math.floor(i / 3);
        const x = 22 + col * 158;
        const y = top + 12 + row * 56;
        ctx.fillStyle = "rgba(255,255,255,0.05)";
        ctx.fillRect(x, y, 142, 44);
        ctx.strokeStyle = "rgba(217,180,91,0.22)";
        ctx.strokeRect(x, y, 142, 44);
        ctx.fillStyle = i % 2 ? "#5eead4" : "#f2d98c";
        ctx.font = "18px monospace";
        ctx.fillText("▣", x + 10, y + 28);
        ctx.fillStyle = "#d9e1ec";
        ctx.font = "11px monospace";
        ctx.fillText(file, x + 34, y + 27);
      });
    } else {
      const bars = 8;
      for (let i = 0; i < bars; i += 1) {
        const h = 14 + ((Math.sin(i * 1.3 + screen.tick * 0.15) * 0.5 + 0.5) * 70);
        ctx.fillStyle = i % 2 ? "#5eead4" : "#f2d98c";
        ctx.globalAlpha = 0.75;
        ctx.fillRect(26 + i * 46, top + 100 - h, 26, h);
      }
      ctx.globalAlpha = 1;
      ctx.direction = "ltr";
      ctx.textAlign = "left";
      ctx.font = "11px monospace";
      ctx.fillStyle = accent;
      ctx.fillText("TASKS  " + (state.stats?.tasks?.total || 0), 24, top + 126);
      ctx.fillText("SUCCESS " + (state.stats?.tasks?.success_rate || 0) + "%", 150, top + 126);
      ctx.fillText("STEPS " + (state.stats?.steps?.total || 0), 320, top + 126);
    }

    ctx.fillStyle = "rgba(255,255,255,0.08)";
    ctx.fillRect(18, 222, width - 36, 10);
    ctx.fillStyle = accent;
    ctx.fillRect(18, 222, Math.max(0, (width - 36) * (meta.active ? Math.max(progress, 8) : progress) / 100), 10);
    ctx.direction = "rtl";
    ctx.textAlign = "right";
    ctx.font = "11px Vazirmatn, Tahoma, sans-serif";
    ctx.fillStyle = "rgba(217,225,236,0.78)";
    ctx.fillText(activity || "بدون فعالیت فعال", width - 20, 214, width - 40);
    ctx.textAlign = "left";
    ctx.direction = "ltr";
    ctx.fillStyle = "rgba(147,166,191,0.7)";
    ctx.fillText(progress + "%", 20, 214);
    screen.texture.needsUpdate = true;
  }

  function updateDeskLabel(desk) {
    if (!desk.labelState?.ctx) return;
    const ctx = desk.labelState.ctx;
    const width = desk.labelState.canvas.width;
    const height = desk.labelState.canvas.height;
    const meta = officeStatusMeta(desk.status);
    ctx.clearRect(0, 0, width, height);
    const gradient = ctx.createLinearGradient(0, 0, width, 0);
    gradient.addColorStop(0, "rgba(4,11,23,0.9)");
    gradient.addColorStop(1, "rgba(9,23,41,0.78)");
    ctx.fillStyle = gradient;
    roundRectPath(ctx, 2, 2, width - 4, height - 4, 22);
    ctx.fill();
    ctx.strokeStyle = meta.color;
    ctx.lineWidth = 3;
    roundRectPath(ctx, 2, 2, width - 4, height - 4, 22);
    ctx.stroke();
    ctx.direction = "rtl";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillStyle = "#f7f2e6";
    ctx.font = "700 38px Vazirmatn, Tahoma, sans-serif";
    ctx.fillText(shortEmployeeName(desk.name || desk.id), width / 2, 42, width - 28);
    ctx.fillStyle = meta.color;
    ctx.font = "600 22px Vazirmatn, Tahoma, sans-serif";
    ctx.fillText(`${meta.label} · ${meta.short}`, width / 2, 82, width - 28);
    desk.labelState.texture.needsUpdate = true;
  }

  function buildAvatar(employee, profile, options = {}) {
    const standing = Boolean(options.standing);
    const group = new THREE.Group();
    group.position.set(0, standing ? 0 : 0.12, standing ? 0 : -0.35);
    const skin = officeMat(profile.skin, { roughness: 0.64, metalness: 0.02 });
    const hair = officeMat(profile.hair, { roughness: 0.72, metalness: 0.05 });
    const suit = officeMat(profile.suit, { roughness: 0.48, metalness: 0.3 });
    const shirt = officeMat(profile.shirt, { roughness: 0.7, metalness: 0.05 });
    const accent = officeMat(profile.accent, { roughness: 0.3, metalness: 0.75, emissive: profile.accent, emissiveIntensity: 0.12 });
    const gold = officeMat(0xd9b45b, { roughness: 0.28, metalness: 0.9, emissive: 0x6b4a10, emissiveIntensity: 0.16 });
    const dark = officeMat(0x050b14, { roughness: 0.5, metalness: 0.45 });
    const eyeMat = officeMat(0x101820, { roughness: 0.3, metalness: 0.1 });
    const lipMat = officeMat(0x8d4a46, { roughness: 0.55, metalness: 0.05 });

    const female = profile.gender === "female";
    const hips = addCylinder(group, 0.2, 0.2, suit, 0, 0.58, 0);
    hips.scale.x *= female ? 1.28 : 1.12;
    hips.scale.z *= 0.85;
    const torso = addCylinder(group, 0.22, 0.52, suit, 0, 0.9, 0);
    torso.scale.x *= female ? 1.02 : 1.16;
    torso.scale.z *= 0.7;
    const chest = addSphere(group, 0.24, suit, 0, 1.14, 0.01, female ? 0.95 : 1.18, 0.62, 0.7);
    chest.scale.z *= 0.95;

    if (profile.hoodie) {
      const hood = addTorus(group, 0.17, suit, 0, 1.24, -0.02);
      hood.rotation.x = Math.PI / 2.2;
    }

    const shirtPanel = addBox(group, female ? 0.15 : 0.18, 0.4, 0.035, shirt, 0, 0.98, 0.155);
    shirtPanel.rotation.x = -0.03;
    if (profile.tie) {
      const tie = addBox(group, 0.055, 0.32, 0.025, accent, 0, 0.97, 0.182);
      tie.rotation.x = -0.03;
      const knot = addBox(group, 0.075, 0.06, 0.03, gold, 0, 1.14, 0.18);
      knot.rotation.z = Math.PI / 4;
    }
    [-1, 1].forEach((side) => {
      const lapel = addBox(group, 0.075, 0.34, 0.03, suit, side * 0.11, 1.0, 0.16);
      lapel.rotation.z = side * -0.22;
      lapel.rotation.x = -0.04;
      const trim = addBox(group, 0.018, 0.3, 0.012, accent, side * 0.152, 0.98, 0.176);
      trim.rotation.z = side * -0.22;
    });

    const neck = addCylinder(group, 0.058, 0.12, skin, 0, 1.28, 0);
    neck.scale.z *= 0.9;
    const headGroup = new THREE.Group();
    headGroup.position.set(0, 1.47, 0.01);
    group.add(headGroup);
    const head = addSphere(headGroup, 0.14, skin, 0, 0, 0, 1, 1.12, 0.96);
    head.scale.x *= female ? 0.98 : 1.02;
    const jaw = addSphere(headGroup, 0.105, skin, 0, -0.075, 0.018, 1.04, 0.85, 0.98);
    jaw.scale.y *= 0.9;
    [-1, 1].forEach((side) => {
      addSphere(headGroup, 0.032, skin, side * 0.137, -0.005, 0.0, 0.55, 1, 0.7);
      const eye = addSphere(headGroup, 0.017, eyeMat, side * 0.055, 0.035, 0.128, 1, 1, 0.55);
      eye.scale.y *= 0.8;
      const brow = addBox(headGroup, 0.055, 0.009, 0.012, hair, side * 0.055, 0.075, 0.13);
      brow.rotation.z = side * 0.08;
      const earring = addSphere(headGroup, 0.012, gold, side * 0.135, -0.055, 0.0, 1, 1, 0.6);
      if (!female) earring.visible = false;
    });
    const nose = addBox(headGroup, 0.026, 0.05, 0.035, skin, 0, 0.0, 0.145);
    nose.rotation.x = 0.12;
    const mouth = addBox(headGroup, 0.052, 0.012, 0.012, lipMat, 0, -0.06, 0.132);
    mouth.rotation.x = 0.05;
    const hairCap = addSphere(headGroup, 0.148, hair, 0, 0.045, -0.012, 1.02, 0.86, 1.0);
    hairCap.scale.y *= 0.88;
    if (profile.hairStyle === "short") {
      const fringe = addBox(headGroup, 0.18, 0.045, 0.09, hair, 0, 0.112, 0.075);
      fringe.rotation.x = -0.2;
      [-1, 1].forEach((side) => addBox(headGroup, 0.03, 0.09, 0.1, hair, side * 0.135, 0.03, 0.01));
    } else if (profile.hairStyle === "fade") {
      const top = addBox(headGroup, 0.2, 0.055, 0.19, hair, 0, 0.125, 0.0);
      top.rotation.x = -0.06;
      [-1, 1].forEach((side) => addBox(headGroup, 0.025, 0.08, 0.11, hair, side * 0.14, 0.015, 0.0));
    } else if (profile.hairStyle === "ponytail") {
      addSphere(headGroup, 0.07, hair, 0, 0.06, -0.15, 1, 1.1, 1);
      const tail = addCylinder(headGroup, 0.035, 0.28, hair, 0, -0.08, -0.17);
      tail.rotation.x = -0.28;
      addBox(headGroup, 0.17, 0.05, 0.1, hair, 0, 0.115, 0.07).rotation.x = -0.18;
    } else if (profile.hairStyle === "long") {
      addBox(headGroup, 0.24, 0.28, 0.1, hair, 0, -0.06, -0.12);
      addBox(headGroup, 0.19, 0.05, 0.1, hair, 0, 0.12, 0.07).rotation.x = -0.18;
      [-1, 1].forEach((side) => addBox(headGroup, 0.055, 0.24, 0.09, hair, side * 0.145, -0.05, -0.02));
    } else if (profile.hairStyle === "bun") {
      addSphere(headGroup, 0.075, hair, 0, 0.12, -0.14, 1, 1, 1);
      addBox(headGroup, 0.19, 0.05, 0.1, hair, 0, 0.12, 0.07).rotation.x = -0.18;
      [-1, 1].forEach((side) => addBox(headGroup, 0.04, 0.12, 0.09, hair, side * 0.14, 0.0, 0.0));
    } else if (profile.hairStyle === "curly") {
      for (let i = 0; i < 7; i += 1) {
        const a = (i / 7) * Math.PI * 2;
        addSphere(headGroup, 0.055, hair, Math.cos(a) * 0.1, 0.09 + Math.sin(a) * 0.045, Math.sin(a) * 0.08, 1, 1, 1);
      }
      addBox(headGroup, 0.18, 0.05, 0.1, hair, 0, 0.12, 0.07).rotation.x = -0.2;
    } else if (profile.hairStyle === "bob") {
      addBox(headGroup, 0.25, 0.2, 0.12, hair, 0, -0.02, -0.08);
      addBox(headGroup, 0.2, 0.05, 0.1, hair, 0, 0.12, 0.07).rotation.x = -0.18;
      [-1, 1].forEach((side) => addBox(headGroup, 0.045, 0.2, 0.1, hair, side * 0.145, -0.03, 0.0));
    }
    if (profile.glasses) {
      [-1, 1].forEach((side) => {
        const lens = addTorus(headGroup, 0.052, gold, side * 0.055, 0.035, 0.137);
        lens.rotation.y = 0;
        lens.scale.z = 0.4;
      });
      addBox(headGroup, 0.055, 0.008, 0.008, gold, 0, 0.035, 0.145);
    }

    const arms = [];
    [-1, 1].forEach((side, index) => {
      const shoulder = new THREE.Group();
      shoulder.position.set(side * (female ? 0.205 : 0.235), 1.15, 0.01);
      group.add(shoulder);
      addSphere(shoulder, 0.075, suit, 0, 0.0, 0, 1, 0.9, 1);
      const upper = addCylinder(shoulder, 0.052, 0.28, suit, 0, -0.14, 0);
      upper.scale.z *= 0.95;
      const cuff = addCylinder(shoulder, 0.055, 0.045, accent, 0, -0.275, 0);
      const elbow = new THREE.Group();
      elbow.position.set(0, -0.28, 0);
      shoulder.add(elbow);
      const forearm = addCylinder(elbow, 0.047, 0.25, suit, 0, -0.125, 0);
      forearm.scale.z *= 0.92;
      addCylinder(elbow, 0.044, 0.035, shirt, 0, -0.245, 0);
      const hand = new THREE.Group();
      hand.position.set(0, -0.265, 0);
      elbow.add(hand);
      const palm = addBox(hand, 0.085, 0.11, 0.045, skin, 0, -0.05, 0.01);
      palm.rotation.x = 0.1;
      for (let f = 0; f < 4; f += 1) {
        addBox(hand, 0.016, 0.055, 0.025, skin, -0.03 + f * 0.02, -0.115, 0.025);
      }
      arms.push({ shoulder, elbow, hand, side, index });
    });

    const legs = [];
    if (standing) {
      [-1, 1].forEach((side, index) => {
        const hip = new THREE.Group();
        hip.position.set(side * 0.105, 0.58, 0);
        group.add(hip);
        addSphere(hip, 0.078, suit, 0, 0, 0, 1, 0.9, 1);
        addCylinder(hip, 0.072, 0.4, suit, 0, -0.2, 0);
        const knee = new THREE.Group();
        knee.position.set(0, -0.4, 0);
        hip.add(knee);
        addCylinder(knee, 0.058, 0.16, suit, 0, -0.08, 0);
        const shoe = addBox(knee, 0.145, 0.09, 0.28, dark, 0, -0.17, 0.05);
        shoe.rotation.x = -0.04;
        addBox(knee, 0.12, 0.02, 0.16, gold, 0, -0.125, 0.09);
        legs.push({ hip, knee, side, index });
      });
    } else {
      [-1, 1].forEach((side) => {
        const thigh = addCylinder(group, 0.078, 0.38, suit, side * 0.105, 0.54, 0.16);
        thigh.rotation.x = -Math.PI / 2;
        const knee = addSphere(group, 0.075, suit, side * 0.105, 0.54, 0.36, 1, 0.9, 1);
        const calf = addCylinder(group, 0.06, 0.42, suit, side * 0.105, 0.33, 0.4);
        calf.rotation.x = 0.1;
        const shoe = addBox(group, 0.14, 0.08, 0.28, dark, side * 0.105, 0.1, 0.47);
        shoe.rotation.x = -0.04;
        addBox(group, 0.12, 0.02, 0.16, gold, side * 0.105, 0.145, 0.5);
        knee.visible = true;
      });
    }

    let chair = null;
    if (!standing) {
      chair = new THREE.Group();
      chair.position.set(0, 0, -0.82);
      group.add(chair);
      const seat = addBox(chair, 0.56, 0.08, 0.5, officeMat(0x0a1422, { roughness: 0.72, metalness: 0.2 }), 0, 0.48, 0);
      seat.rotation.x = -0.02;
      const back = addBox(chair, 0.56, 0.76, 0.08, officeMat(0x0a1422, { roughness: 0.72, metalness: 0.2 }), 0, 0.84, -0.25);
      back.rotation.x = -0.08;
      addBox(chair, 0.5, 0.04, 0.06, gold, 0, 1.2, -0.27);
      [-1, 1].forEach((side) => {
        addBox(chair, 0.05, 0.05, 0.36, dark, side * 0.27, 0.68, -0.02);
        addBox(chair, 0.04, 0.18, 0.04, dark, side * 0.27, 0.58, 0.12);
      });
      addCylinder(chair, 0.04, 0.42, dark, 0, 0.28, -0.02);
      for (let i = 0; i < 5; i += 1) {
        const a = (i / 5) * Math.PI * 2;
        const leg = addBox(chair, 0.28, 0.035, 0.05, dark, Math.cos(a) * 0.16, 0.07, -0.02 + Math.sin(a) * 0.16);
        leg.rotation.y = -a;
        addSphere(chair, 0.035, dark, Math.cos(a) * 0.3, 0.04, -0.02 + Math.sin(a) * 0.3, 1, 0.7, 1);
      }
    }

    return { group, head: headGroup, torso, chest, arms, legs, chair, profile, female, standing };
  }

  function buildDesk(zone, employee, index) {
    const profile = officeProfile(employee);
    const group = new THREE.Group();
    group.position.set(0, 0, 0);
    group.userData.agentId = employee.id;
    group.userData.zone = zone.id;

    const accent = new THREE.Color(zone.color || profile.accent);
    const deskMat = officeMat(0x101b2c, { roughness: 0.3, metalness: 0.62 });
    const deskDark = officeMat(0x07101d, { roughness: 0.42, metalness: 0.55 });
    const gold = officeMat(0xd9b45b, { roughness: 0.24, metalness: 0.92, emissive: 0x4a340c, emissiveIntensity: 0.2 });
    const fabric = officeMat(0x0a1320, { roughness: 0.82, metalness: 0.08 });
    const screenState = makeScreenState(employee, profile);

    const top = addBox(group, 2.35, 0.1, 0.92, deskMat, 0, 0.94, 0.55);
    addBox(group, 2.4, 0.025, 0.98, gold, 0, 1.0, 0.55);
    addBox(group, 2.2, 0.04, 0.8, deskDark, 0, 0.88, 0.55);
    [-1, 1].forEach((side) => {
      addBox(group, 0.07, 0.78, 0.07, deskDark, side * 1.08, 0.47, 0.18);
      addBox(group, 0.07, 0.78, 0.07, deskDark, side * 1.08, 0.47, 0.9);
      addBox(group, 0.02, 0.7, 0.02, accent, side * 1.045, 0.46, 0.18);
    });
    addBox(group, 2.05, 0.06, 0.06, gold, 0, 0.13, 0.18);
    addBox(group, 0.5, 0.06, 0.06, accent, 0, 0.13, 0.9);

    const screenMaterials = [];
    const monitors = [
      { x: -0.62, y: 1.24, z: 0.31, w: 0.66, h: 0.36, ry: -0.16 },
      { x: 0, y: 1.30, z: 0.28, w: 0.8, h: 0.44, ry: 0 },
      { x: 0.62, y: 1.24, z: 0.31, w: 0.66, h: 0.36, ry: 0.16 },
    ];
    monitors.forEach((m) => {
      const frame = addBox(group, m.w + 0.05, m.h + 0.05, 0.055, deskDark, m.x, m.y, m.z);
      frame.rotation.y = m.ry;
      const screenMaterial = new THREE.MeshStandardMaterial({
        map: screenState.texture,
        emissive: accent,
        emissiveMap: screenState.texture,
        emissiveIntensity: 0.75,
        roughness: 0.3,
        metalness: 0.1,
        side: THREE.DoubleSide,
      });
      screenMaterials.push(screenMaterial);
      const screen = addPlane(group, m.w, m.h, screenMaterial, m.x, m.y, m.z + 0.032);
      screen.rotation.y = m.ry;
      addBox(group, 0.05, 0.18, 0.05, deskDark, m.x, m.y - m.h / 2 - 0.1, m.z - 0.03);
      addBox(group, m.w * 0.5, 0.025, 0.28, deskDark, m.x, 0.99, m.z + 0.1);
    });

    const keyboard = addBox(group, 0.62, 0.035, 0.2, deskDark, 0, 0.99, 0.7);
    keyboard.rotation.x = -0.03;
    addBox(group, 0.58, 0.006, 0.16, officeMat(0x1d2a3d, { roughness: 0.5, metalness: 0.35 }), 0, 1.012, 0.7);
    const mouse = addSphere(group, 0.045, deskDark, 0.42, 1.0, 0.7, 0.75, 0.5, 1.2);
    mouse.scale.y *= 0.7;
    addBox(group, 0.16, 0.02, 0.12, accent, -0.82, 1.0, 0.68);
    addCylinder(group, 0.055, 0.13, officeMat(0xf7f2e6, { roughness: 0.5, metalness: 0.1 }), 0.92, 1.06, 0.62);
    addTorus(group, 0.06, gold, 0.92, 1.06, 0.62).rotation.x = Math.PI / 2;
    addBox(group, 0.02, 0.08, 0.02, gold, 0.92, 1.0, 0.62);

    const plantPot = addCylinder(group, 0.09, 0.16, officeMat(0x1a2433, { roughness: 0.7 }), -1.0, 1.06, 0.88);
    for (let i = 0; i < 4; i += 1) {
      const leaf = addBox(group, 0.04, 0.22, 0.02, officeMat(0x2f7d5b, { roughness: 0.8 }), -1.0 + (i - 1.5) * 0.04, 1.22, 0.88);
      leaf.rotation.z = (i - 1.5) * 0.3;
    }

    const avatar = buildAvatar(employee, profile);
    group.add(avatar.group);

    const nameplateTexture = makeLabelTexture(shortEmployeeName(employee.name || employee.id), "LIVE WORKSTATION", `#${accent.getHexString()}`, 384, 120);
    let nameplate = null;
    if (nameplateTexture) {
      nameplate = new THREE.Sprite(new THREE.SpriteMaterial({ map: nameplateTexture, transparent: true, depthWrite: false }));
      nameplate.scale.set(2.7, 0.84, 1);
      nameplate.position.set(0, 2.28, -0.15);
      nameplate.visible = false;
      group.add(nameplate);
    }

    const labelCanvas = document.createElement("canvas");
    labelCanvas.width = 512;
    labelCanvas.height = 120;
    const labelCtx = labelCanvas.getContext("2d");
    const labelTexture = new THREE.CanvasTexture(labelCanvas);
    labelTexture.encoding = THREE.sRGBEncoding;
    sharpenOfficeTexture(labelTexture);
    const labelState = { canvas: labelCanvas, ctx: labelCtx, texture: labelTexture };
    sharpenOfficeTexture(labelTexture);
    let statusSprite = null;
    if (labelCtx) {
      statusSprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: labelTexture, transparent: true, depthWrite: false }));
      statusSprite.scale.set(2.5, 0.6, 1);
      statusSprite.position.set(0, 2.72, -0.1);
      group.add(statusSprite);
    }

    const ringMaterial = new THREE.MeshBasicMaterial({
      color: accent,
      transparent: true,
      opacity: 0.16,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.95, 1.35, 48, 1, 0, Math.PI * 1.7), ringMaterial);
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.14;
    group.add(ring);

    const holoMaterial = new THREE.MeshBasicMaterial({
      map: screenState.texture,
      transparent: true,
      opacity: 0.82,
      side: THREE.DoubleSide,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    const holo = addPlane(group, 1.05, 0.6, holoMaterial, 1.42, 1.5, 0.9);
    holo.rotation.y = -0.55;
    holo.rotation.x = -0.08;
    addBox(group, 1.1, 0.02, 0.03, gold, 1.42, 1.18, 0.9).rotation.y = -0.55;

    const wallMaterial = new THREE.MeshBasicMaterial({
      map: screenState.texture,
      transparent: true,
      opacity: 0.92,
      side: THREE.DoubleSide,
    });
    const wallScreen = addPlane(group, 2.1, 1.05, wallMaterial, 0, 1.95, -2.42);
    wallScreen.rotation.y = Math.PI;
    addBox(group, 2.2, 1.15, 0.04, deskDark, 0, 1.95, -2.47);
    addBox(group, 2.26, 0.025, 0.05, gold, 0, 2.52, -2.44);
    addBox(group, 2.26, 0.025, 0.05, gold, 0, 1.38, -2.44);

    const desk = {
      id: employee.id,
      name: employee.name || employee.id,
      zoneId: zone.id,
      zoneSub: zone.sub,
      group,
      avatar,
      screenState,
      screenMaterials,
      wallMaterial,
      holoMaterial,
      labelState,
      labelSprite: statusSprite,
      nameplate,
      light: null,
      ring,
      ringMaterial,
      energy: 0,
      phase: index * 1.7,
      status: "IDLE",
      accent,
      baseZ: 0,
    };
    group.userData.desk = desk;
    updateDeskLabel(desk);
    drawScreen(desk, 0);
    return desk;
  }


  function addServerRack(parent, x, z, accentColor, leds) {
    const rackMat = officeMat(0x0a1422, { roughness: 0.38, metalness: 0.72 });
    const panelMat = officeMat(0x030811, { roughness: 0.55, metalness: 0.4 });
    const gold = officeMat(0xd9b45b, { roughness: 0.3, metalness: 0.9 });
    addBox(parent, 0.82, 1.9, 0.58, rackMat, x, 1.0, z);
    addBox(parent, 0.72, 1.72, 0.04, panelMat, x, 1.0, z + 0.31);
    addBox(parent, 0.84, 0.025, 0.6, gold, x, 1.96, z);
    addBox(parent, 0.84, 0.025, 0.6, gold, x, 0.06, z);
    for (let row = 0; row < 7; row += 1) {
      addBox(parent, 0.62, 0.02, 0.02, officeMat(0x1a2a40, { roughness: 0.5, metalness: 0.4 }), x, 0.28 + row * 0.22, z + 0.34);
      for (let led = 0; led < 5; led += 1) {
        const color = led % 3 === 0 ? 0x5eead4 : led % 3 === 1 ? 0xf2d98c : 0x7dd3fc;
        const material = officeGlow(color, 1.4);
        addBox(parent, 0.035, 0.035, 0.02, material, x - 0.22 + led * 0.11, 0.28 + row * 0.22, z + 0.36);
        leds.push({ material, phase: Math.random() * Math.PI * 2, speed: 1.5 + Math.random() * 3 });
      }
    }
  }

  function addBookshelf(parent, x, z, width, height, accentColor) {
    const wood = officeMat(0x17110d, { roughness: 0.55, metalness: 0.25 });
    const gold = officeMat(0xd9b45b, { roughness: 0.3, metalness: 0.8 });
    addBox(parent, width, height, 0.36, wood, x, height / 2, z);
    for (let row = 0; row < 4; row += 1) {
      addBox(parent, width - 0.08, 0.025, 0.38, gold, x, 0.22 + row * (height - 0.3) / 4, z);
      const count = 7;
      for (let i = 0; i < count; i += 1) {
        const colors = [0x1f3b5a, 0x4a2b2b, 0x2f4a3a, 0x5a4a1f, 0x3a2f4a, 0x1f4a4a];
        const book = addBox(parent, (width - 0.2) / count - 0.015, 0.16 + (i % 3) * 0.025, 0.24, officeMat(colors[i % colors.length], { roughness: 0.75, metalness: 0.1 }), x - (width - 0.25) / 2 + i * (width - 0.2) / count, 0.34 + row * (height - 0.3) / 4, z + 0.04);
        book.rotation.z = (i % 2 ? -1 : 1) * 0.02;
      }
    }
    addBox(parent, 0.02, height * 0.7, 0.02, officeGlow(accentColor, 0.8), x + width / 2 - 0.02, height * 0.45, z + 0.19);
  }

  function addPlant(parent, x, z, scale = 1) {
    const pot = addCylinder(parent, 0.14 * scale, 0.22 * scale, officeMat(0x152238, { roughness: 0.7, metalness: 0.2 }), x, 0.11 * scale, z);
    pot.scale.z *= 0.9;
    const leafMat = officeMat(0x2f7d5b, { roughness: 0.78, metalness: 0.05 });
    for (let i = 0; i < 6; i += 1) {
      const a = (i / 6) * Math.PI * 2;
      const leaf = addBox(parent, 0.07 * scale, 0.4 * scale, 0.025 * scale, leafMat, x + Math.cos(a) * 0.08 * scale, 0.4 * scale, z + Math.sin(a) * 0.08 * scale);
      leaf.rotation.z = Math.cos(a) * 0.35;
      leaf.rotation.x = Math.sin(a) * 0.25;
    }
  }

  function addOfficeChair(parent, x, z, rotation = 0) {
    const fabric = officeMat(0x0a1422, { roughness: 0.78, metalness: 0.15 });
    const dark = officeMat(0x050b14, { roughness: 0.5, metalness: 0.45 });
    const gold = officeMat(0xd9b45b, { roughness: 0.3, metalness: 0.8 });
    const chair = new THREE.Group();
    chair.position.set(x, 0, z);
    chair.rotation.y = rotation;
    parent.add(chair);
    addBox(chair, 0.5, 0.08, 0.48, fabric, 0, 0.48, 0);
    addBox(chair, 0.5, 0.7, 0.08, fabric, 0, 0.82, -0.24);
    addBox(chair, 0.44, 0.03, 0.05, gold, 0, 1.17, -0.25);
    [-1, 1].forEach((side) => {
      addBox(chair, 0.045, 0.045, 0.32, dark, side * 0.25, 0.66, -0.02);
    });
    addCylinder(chair, 0.035, 0.4, dark, 0, 0.27, 0);
    for (let i = 0; i < 5; i += 1) {
      const a = (i / 5) * Math.PI * 2;
      const leg = addBox(chair, 0.26, 0.03, 0.04, dark, Math.cos(a) * 0.14, 0.06, Math.sin(a) * 0.14);
      leg.rotation.y = -a;
      addSphere(chair, 0.03, dark, Math.cos(a) * 0.27, 0.035, Math.sin(a) * 0.27, 1, 0.7, 1);
    }
    return chair;
  }

  function addCameraRig(parent, x, z) {
    const dark = officeMat(0x050b14, { roughness: 0.42, metalness: 0.6 });
    const gold = officeMat(0xd9b45b, { roughness: 0.28, metalness: 0.9 });
    const rig = new THREE.Group();
    rig.position.set(x, 0, z);
    parent.add(rig);
    addCylinder(rig, 0.04, 1.5, dark, 0, 0.75, 0);
    for (let i = 0; i < 3; i += 1) {
      const a = (i / 3) * Math.PI * 2;
      const leg = addBox(rig, 0.04, 1.1, 0.04, dark, Math.cos(a) * 0.25, 0.5, Math.sin(a) * 0.25);
      leg.rotation.z = Math.cos(a) * 0.28;
      leg.rotation.x = Math.sin(a) * 0.28;
    }
    addBox(rig, 0.46, 0.28, 0.32, dark, 0, 1.55, 0);
    addBox(rig, 0.5, 0.04, 0.36, gold, 0, 1.7, 0);
    const lens = addCylinder(rig, 0.13, 0.2, officeMat(0x02060d, { roughness: 0.2, metalness: 0.8 }), 0, 1.55, 0.25);
    lens.rotation.x = Math.PI / 2;
    addTorus(rig, 0.14, gold, 0, 1.55, 0.34);
    addSphere(rig, 0.025, officeGlow(0xff4d5e, 1.8), -0.16, 1.72, 0.06);
    return rig;
  }

  function addRingLight(parent, x, z) {
    const dark = officeMat(0x050b14, { roughness: 0.45, metalness: 0.6 });
    const gold = officeMat(0xd9b45b, { roughness: 0.3, metalness: 0.85 });
    addCylinder(parent, 0.035, 1.6, dark, x, 0.8, z);
    const ring = addTorus(parent, 0.38, officeGlow(0xf7f2e6, 1.2), x, 1.55, z);
    addTorus(parent, 0.4, gold, x, 1.55, z);
    addBox(parent, 0.08, 0.08, 0.04, gold, x, 1.55, z + 0.04);
    addCylinder(parent, 0.04, 0.18, dark, x, 0.06, z);
    for (let i = 0; i < 3; i += 1) {
      const a = (i / 3) * Math.PI * 2;
      const leg = addBox(parent, 0.26, 0.025, 0.04, dark, x + Math.cos(a) * 0.14, 0.04, z + Math.sin(a) * 0.14);
      leg.rotation.y = -a;
    }
    return ring;
  }

  function addConferenceTable(parent, x, z, rotation = 0) {
    const wood = officeMat(0x121a28, { roughness: 0.3, metalness: 0.55 });
    const gold = officeMat(0xd9b45b, { roughness: 0.28, metalness: 0.9 });
    const table = new THREE.Group();
    table.position.set(x, 0, z);
    table.rotation.y = rotation;
    parent.add(table);
    addBox(table, 2.6, 0.09, 1.05, wood, 0, 0.76, 0);
    addBox(table, 2.66, 0.025, 1.11, gold, 0, 0.82, 0);
    [-1, 1].forEach((side) => {
      addBox(table, 0.12, 0.7, 0.12, officeMat(0x07101d, { roughness: 0.4, metalness: 0.6 }), side * 1.0, 0.37, 0);
    });
    for (let i = 0; i < 4; i += 1) {
      const cx = -0.95 + i * 0.63;
      addOfficeChair(table, cx, 0.9, Math.PI);
      addOfficeChair(table, cx, -0.9, 0);
    }
    addBox(table, 0.45, 0.02, 0.3, officeGlow(0x5eead4, 0.5), 0, 0.86, 0);
    return table;
  }

  function makeBoardTexture(title, lines, accent) {
    const canvas = document.createElement("canvas");
    canvas.width = 512;
    canvas.height = 256;
    const ctx = canvas.getContext("2d");
    if (!ctx) return null;
    const gradient = ctx.createLinearGradient(0, 0, 0, 256);
    gradient.addColorStop(0, "rgba(5, 13, 25, 0.98)");
    gradient.addColorStop(1, "rgba(2, 7, 14, 0.98)");
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 512, 256);
    ctx.strokeStyle = accent;
    ctx.lineWidth = 4;
    ctx.strokeRect(4, 4, 504, 248);
    ctx.fillStyle = "#f7f2e6";
    ctx.direction = "rtl";
    ctx.textAlign = "right";
    ctx.font = "700 30px Vazirmatn, Tahoma, sans-serif";
    ctx.fillText(title, 486, 48, 450);
    ctx.font = "500 20px Vazirmatn, Tahoma, sans-serif";
    lines.forEach((line, i) => {
      ctx.fillStyle = i === 0 ? accent : "rgba(217,225,236,0.86)";
      ctx.fillText(line, 486, 96 + i * 34, 450);
    });
    const texture = new THREE.CanvasTexture(canvas);
    texture.encoding = THREE.sRGBEncoding;
    sharpenOfficeTexture(texture);
    return texture;
  }

  function buildRoom(zone, index) {
    const group = new THREE.Group();
    group.position.set(zone.x, 0, zone.z);
    group.lookAt(0, 0, 0);
    group.userData.zone = zone.id;
    const accent = new THREE.Color(zone.color);
    const detail = new THREE.Group();
    group.add(detail);
    const leds = [];
    const floorMat = new THREE.MeshStandardMaterial({
      color: 0x071426,
      roughness: 0.18,
      metalness: 0.88,
      envMapIntensity: 1.4,
    });
    const wallMat = new THREE.MeshStandardMaterial({
      color: 0x0b1c30,
      roughness: 0.42,
      metalness: 0.45,
      envMapIntensity: 0.9,
    });
    const gold = officeMat(0xd9b45b, { roughness: 0.26, metalness: 0.92, emissive: 0x3a2808, emissiveIntensity: 0.14 });
    const dark = officeMat(0x040a14, { roughness: 0.38, metalness: 0.62 });
    const accentMat = officeGlow(zone.color, 0.8);

    addBox(group, 6.4, 0.14, 5.2, floorMat, 0, 0.07, 0);
    addBox(group, 6.4, 0.03, 0.06, gold, 0, 0.15, 2.55);
    addBox(group, 6.4, 0.03, 0.06, gold, 0, 0.15, -2.55);
    addBox(group, 0.06, 0.03, 5.2, gold, 3.17, 0.15, 0);
    addBox(group, 0.06, 0.03, 5.2, gold, -3.17, 0.15, 0);
    addBox(group, 6.2, 3.1, 0.12, wallMat, 0, 1.62, -2.56);
    addBox(group, 0.12, 2.8, 2.3, wallMat, 3.1, 1.5, -1.35);
    addBox(group, 0.12, 2.8, 2.3, wallMat, -3.1, 1.5, -1.35);
    addBox(group, 6.2, 0.06, 0.1, gold, 0, 3.16, -2.55);
    addBox(group, 6.2, 0.05, 0.08, accentMat, 0, 0.2, -2.54);
    addBox(group, 0.05, 2.9, 0.08, accentMat, 3.06, 1.55, -2.54);
    addBox(group, 0.05, 2.9, 0.08, accentMat, -3.06, 1.55, -2.54);
    addBox(group, 4.2, 0.05, 0.08, officeGlow(0xf2d98c, 0.6), 0, 3.02, -0.4);

    const labelTexture = makeLabelTexture(zone.label, zone.sub, zone.color, 512, 150);
    if (labelTexture) {
      const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: labelTexture, transparent: true, depthWrite: false }));
      sprite.scale.set(3.6, 1.05, 1);
      sprite.position.set(0, 3.45, -2.35);
      group.add(sprite);
      group.userData.labelSprite = sprite;
    }

    const accentLight = new THREE.PointLight(accent, 0.65, 11, 2);
    accentLight.position.set(0, 2.75, 0.2);
    group.add(accentLight);

    if (zone.kind === "entrance") {
      const glass = new THREE.MeshStandardMaterial({ color: 0x0b2a3a, roughness: 0.08, metalness: 0.4, transparent: true, opacity: 0.42 });
      addBox(detail, 2.2, 2.9, 0.08, glass, -0.8, 1.45, -2.45);
      addBox(detail, 2.2, 2.9, 0.08, glass, 0.8, 1.45, -2.45);
      addBox(detail, 0.07, 2.9, 0.07, gold, 0, 1.45, -2.4);
      addBox(detail, 2.4, 0.07, 0.07, gold, 0, 2.95, -2.4);
      const arch = addTorus(detail, 1.25, gold, 0, 2.55, -2.42);
      arch.scale.y = 0.65;
      addBox(detail, 0.45, 0.9, 0.3, dark, -2.0, 0.45, 1.6);
      addBox(detail, 0.45, 0.9, 0.3, dark, 2.0, 0.45, 1.6);
      addBox(detail, 0.5, 0.04, 0.34, accentMat, -2.0, 0.92, 1.6);
      addBox(detail, 0.5, 0.04, 0.34, accentMat, 2.0, 0.92, 1.6);
      addPlant(detail, -2.45, 2.1, 1.2);
      addPlant(detail, 2.45, 2.1, 1.2);
      addBox(detail, 0.6, 1.15, 0.32, dark, 0, 0.58, 2.15);
      addBox(detail, 0.5, 0.04, 0.26, accentMat, 0, 1.18, 2.15);
      const logo = addTorus(detail, 1.35, officeGlow(0xd9b45b, 0.45), 0, 0.16, 0.4);
      logo.rotation.x = Math.PI / 2;
      addBox(detail, 1.6, 0.04, 0.04, gold, 0, 0.16, 1.0);
    } else if (zone.kind === "reception") {
      const counterMat = officeMat(0x0b1a2c, { roughness: 0.28, metalness: 0.65 });
      addBox(detail, 2.5, 0.95, 0.62, counterMat, -0.9, 0.5, 1.7);
      addBox(detail, 2.56, 0.04, 0.68, gold, -0.9, 1.0, 1.7);
      addBox(detail, 1.1, 0.04, 0.5, accentMat, -0.9, 1.04, 1.7);
      addBox(detail, 0.9, 0.55, 0.08, officeGlow(0xf2d98c, 0.5), -0.9, 1.5, 1.42);
      addOfficeChair(detail, -1.5, 2.2, 0);
      addOfficeChair(detail, -0.3, 2.2, 0);
      addPlant(detail, -2.5, 0.9, 1.1);
      addPlant(detail, 2.5, 0.9, 1.1);
      addBox(detail, 0.04, 1.6, 1.6, officeGlow(0x5eead4, 0.35), 2.7, 1.5, -1.3);
    } else if (zone.kind === "executive") {
      addBookshelf(detail, -2.2, -2.1, 1.7, 2.3, zone.color);
      addBookshelf(detail, 2.2, -2.1, 1.7, 2.3, zone.color);
      const sofa = new THREE.Group();
      sofa.position.set(2.0, 0, 1.5);
      sofa.rotation.y = -0.6;
      detail.add(sofa);
      addBox(sofa, 1.8, 0.35, 0.7, officeMat(0x0b1422, { roughness: 0.78, metalness: 0.1 }), 0, 0.38, 0);
      addBox(sofa, 1.8, 0.55, 0.16, officeMat(0x0b1422, { roughness: 0.78, metalness: 0.1 }), 0, 0.7, -0.3);
      [-1, 1].forEach((side) => addBox(sofa, 0.15, 0.45, 0.7, officeMat(0x0b1422, { roughness: 0.78, metalness: 0.1 }), side * 0.86, 0.55, 0));
      addBox(sofa, 1.6, 0.03, 0.06, gold, 0, 0.58, 0.32);
      const globe = new THREE.Group();
      globe.position.set(-2.35, 1.35, 1.35);
      detail.add(globe);
      addSphere(globe, 0.28, officeMat(0x0b3a4a, { roughness: 0.3, metalness: 0.65, emissive: 0x0a3b4a, emissiveIntensity: 0.35 }), 0, 0, 0);
      const ring = addTorus(globe, 0.34, gold, 0, 0, 0);
      ring.rotation.x = Math.PI / 2.6;
      addCylinder(globe, 0.04, 0.4, dark, 0, -0.42, 0);
      addBox(detail, 0.5, 0.04, 0.28, gold, -2.35, 0.9, 1.35);
    } else if (zone.kind === "engineering") {
      addServerRack(detail, -2.35, -1.7, zone.color, leds);
      addServerRack(detail, -1.45, -1.7, zone.color, leds);
      addServerRack(detail, 2.35, -1.7, zone.color, leds);
      const board = makeBoardTexture("وضعیت استقرار", ["CI · در حال اجرا", "تست‌ها · سبز", "آخرین انتشار · موفق"], "#7dd3fc");
      if (board) {
        const boardMat = new THREE.MeshBasicMaterial({ map: board, transparent: true, opacity: 0.92 });
        const screen = addPlane(detail, 2.0, 1.0, boardMat, 1.55, 2.0, -2.44);
        screen.rotation.y = Math.PI;
      }
      addBox(detail, 0.04, 1.2, 1.8, officeGlow(0x7dd3fc, 0.3), 2.9, 1.8, -0.8);
    } else if (zone.kind === "video") {
      addCameraRig(detail, -2.35, 1.5);
      addRingLight(detail, 2.3, 1.5);
      const green = officeMat(0x0a3a2a, { roughness: 0.8, metalness: 0.05, emissive: 0x0a3a2a, emissiveIntensity: 0.25 });
      addBox(detail, 2.2, 2.3, 0.08, green, 0, 1.3, -2.42);
      addBox(detail, 2.3, 0.04, 0.1, gold, 0, 2.46, -2.4);
      [-1, 1].forEach((side) => {
        const light = addBox(detail, 0.42, 0.8, 0.12, officeGlow(0xf7f2e6, 0.9), side * 2.55, 2.1, -1.2);
        light.rotation.z = side * 0.2;
        addCylinder(detail, 0.025, 1.6, dark, side * 2.55, 0.8, -1.2);
      });
      addBox(detail, 0.4, 0.04, 0.28, accentMat, 1.2, 1.04, 0.8);
    } else if (zone.kind === "social") {
      addRingLight(detail, -2.3, 1.4);
      addCylinder(detail, 0.04, 1.3, dark, -2.3, 0.65, 1.4);
      const mic = addCylinder(detail, 0.06, 0.28, officeMat(0x0a1422, { roughness: 0.3, metalness: 0.7 }), -2.3, 1.45, 1.4);
      mic.rotation.z = 0.2;
      addSphere(detail, 0.075, officeGlow(0xf2d98c, 0.8), -2.25, 1.62, 1.4);
      for (let i = 0; i < 3; i += 1) {
        addBox(detail, 0.16, 0.3, 0.03, officeMat(0x050b14, { roughness: 0.4, metalness: 0.5 }), 2.2 + i * 0.22, 1.25 + i * 0.18, -2.35);
        addBox(detail, 0.13, 0.22, 0.01, officeGlow(i % 2 ? 0x5eead4 : 0xf2d98c, 0.7), 2.2 + i * 0.22, 1.25 + i * 0.18, -2.32);
      }
      const board = makeBoardTexture("مرکز فرمان شبکه‌ها", ["تلگرام · متصل", "یوتیوب · آماده", "اینستاگرام · در نوبت"], "#fbbf24");
      if (board) {
        const mat = new THREE.MeshBasicMaterial({ map: board, transparent: true, opacity: 0.92 });
        const screen = addPlane(detail, 2.1, 1.05, mat, 0.2, 2.0, -2.44);
        screen.rotation.y = Math.PI;
      }
    } else if (zone.kind === "library") {
      addBookshelf(detail, -2.25, -2.1, 1.8, 2.4, zone.color);
      addBookshelf(detail, 0, -2.1, 1.8, 2.4, zone.color);
      addBookshelf(detail, 2.25, -2.1, 1.8, 2.4, zone.color);
      const globe = new THREE.Group();
      globe.position.set(-2.3, 1.2, 1.4);
      detail.add(globe);
      addSphere(globe, 0.32, officeMat(0x0b3a4a, { roughness: 0.25, metalness: 0.7, emissive: 0x0a3b4a, emissiveIntensity: 0.4 }), 0, 0, 0);
      const ring = addTorus(globe, 0.38, officeGlow(0x5eead4, 0.6), 0, 0, 0);
      ring.rotation.x = Math.PI / 2.8;
      addCylinder(globe, 0.04, 0.45, dark, 0, -0.48, 0);
      addBox(detail, 0.6, 0.04, 0.3, gold, -2.3, 0.78, 1.4);
      addBox(detail, 0.6, 0.4, 0.4, officeMat(0x121a28, { roughness: 0.35, metalness: 0.5 }), 2.3, 0.2, 1.4);
    } else if (zone.kind === "meeting") {
      addConferenceTable(detail, 0.0, 0.7, 0.0);
      const board = makeBoardTexture("جلسهٔ هماهنگی", ["دستور جلسه · نقشهٔ هفته", "مالک · مدیر دفتر", "خروجی · گزارش زنده"], "#fca5a5");
      if (board) {
        const mat = new THREE.MeshBasicMaterial({ map: board, transparent: true, opacity: 0.92 });
        const screen = addPlane(detail, 2.3, 1.15, mat, 0, 2.0, -2.44);
        screen.rotation.y = Math.PI;
      }
      addBox(detail, 0.04, 1.4, 2.0, officeGlow(0xfca5a5, 0.3), 2.9, 1.7, -0.6);
    }

    group.userData.detail = detail;
    group.userData.leds = leds;
    group.userData.accentLight = accentLight;
    group.userData.zoneData = zone;
    office3d.roomLayer.add(group);
    office3d.rooms.set(zone.id, group);
    return group;
  }

  function makeEnvTexture() {
    const faces = [];
    for (let face = 0; face < 6; face += 1) {
      const canvas = document.createElement("canvas");
      canvas.width = 64;
      canvas.height = 64;
      const ctx = canvas.getContext("2d");
      const gradient = ctx.createLinearGradient(0, 0, 64, 64);
      gradient.addColorStop(0, face % 2 ? "#0b1d33" : "#050d1a");
      gradient.addColorStop(0.55, "#071322");
      gradient.addColorStop(1, "#02060d");
      ctx.fillStyle = gradient;
      ctx.fillRect(0, 0, 64, 64);
      const glow = ctx.createRadialGradient(18 + face * 3, 20, 1, 18 + face * 3, 20, 28);
      glow.addColorStop(0, face % 3 === 0 ? "rgba(242,217,140,0.8)" : "rgba(94,234,212,0.55)");
      glow.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, 64, 64);
      faces.push(canvas);
    }
    const texture = new THREE.CubeTexture(faces);
    texture.needsUpdate = true;
    texture.encoding = THREE.sRGBEncoding;
    return texture;
  }

  function buildOfficeEnvironment() {
    const scene = office3d.scene;
    const floorMat = new THREE.MeshStandardMaterial({
      color: 0x030a14,
      roughness: 0.12,
      metalness: 0.9,
      envMapIntensity: 1.6,
    });
    const floor = new THREE.Mesh(new THREE.CircleGeometry(27, 96), floorMat);
    floor.rotation.x = -Math.PI / 2;
    scene.add(floor);

    const gold = officeMat(0xd9b45b, { roughness: 0.25, metalness: 0.92, emissive: 0x3a2808, emissiveIntensity: 0.2 });
    const turquoise = officeGlow(0x5eead4, 0.55);
    [5.5, 9.5, 14.5, 20.0].forEach((radius, index) => {
      const ring = new THREE.Mesh(new THREE.RingGeometry(radius - 0.025, radius + 0.025, 96), index % 2 ? gold : turquoise);
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = 0.012;
      scene.add(ring);
    });

    OFFICE_ZONES.forEach((zone) => {
      const length = Math.hypot(zone.x, zone.z);
      const path = addBox(scene, length, 0.018, 0.07, turquoise, zone.x / 2, 0.022, zone.z / 2);
      path.rotation.y = -Math.atan2(zone.z, zone.x);
      for (let step = 0.18; step < 0.95; step += 0.12) {
        addSphere(scene, 0.045, gold, zone.x * step, 0.035, zone.z * step, 1, 0.3, 1);
      }
    });

    const platform = new THREE.Group();
    scene.add(platform);
    const base = new THREE.Mesh(new THREE.CylinderGeometry(2.5, 2.8, 0.18, 64), officeMat(0x050d1a, { roughness: 0.2, metalness: 0.8 }));
    base.position.y = 0.09;
    platform.add(base);
    const platformRim = new THREE.Mesh(new THREE.TorusGeometry(2.5, 0.035, 8, 80), gold);
    platformRim.rotation.x = Math.PI / 2;
    platformRim.position.y = 0.2;
    platform.add(platformRim);
    const halo = new THREE.Mesh(new THREE.RingGeometry(2.7, 2.95, 80), officeGlow(0x5eead4, 0.5));
    halo.rotation.x = -Math.PI / 2;
    halo.position.y = 0.03;
    platform.add(halo);

    const core = new THREE.Group();
    core.position.set(0, 2.55, 0);
    scene.add(core);
    const coreMaterial = new THREE.MeshStandardMaterial({
      color: 0x061524,
      emissive: 0xd9b45b,
      emissiveIntensity: 0.55,
      metalness: 0.8,
      roughness: 0.2,
      wireframe: true,
    });
    const inner = new THREE.Mesh(new THREE.IcosahedronGeometry(0.66, 1), coreMaterial);
    core.add(inner);
    const innerGlow = new THREE.Mesh(new THREE.IcosahedronGeometry(0.32, 1), new THREE.MeshBasicMaterial({ color: 0x5eead4, transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending }));
    core.add(innerGlow);
    const rings = [];
    [1.05, 1.35, 1.65].forEach((radius, index) => {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(radius, 0.012, 8, 80), new THREE.MeshBasicMaterial({
        color: index === 1 ? 0x5eead4 : 0xd9b45b,
        transparent: true,
        opacity: 0.48 - index * 0.08,
        blending: THREE.AdditiveBlending,
      }));
      ring.rotation.x = Math.PI / (2.2 + index * 0.4);
      ring.rotation.y = index * 0.5;
      core.add(ring);
      rings.push(ring);
    });
    core.add(new THREE.PointLight(0xd9b45b, 1.2, 16, 2));

    const particleCount = 180;
    const positions = new Float32Array(particleCount * 3);
    for (let i = 0; i < particleCount; i += 1) {
      const radius = 2.2 + Math.random() * 8;
      const angle = Math.random() * Math.PI * 2;
      positions[i * 3] = Math.cos(angle) * radius;
      positions[i * 3 + 1] = 0.4 + Math.random() * 5.5;
      positions[i * 3 + 2] = Math.sin(angle) * radius;
    }
    const particleGeometry = new THREE.BufferGeometry();
    particleGeometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    const particles = new THREE.Points(particleGeometry, new THREE.PointsMaterial({
      color: 0x8fb7d8,
      size: 0.045,
      transparent: true,
      opacity: 0.55,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    }));
    scene.add(particles);
    office3d.core = { group: core, inner, innerGlow, rings, material: coreMaterial, particles };

    scene.add(new THREE.AmbientLight(0x263a55, 0.78));
    scene.add(new THREE.HemisphereLight(0xa8c8ea, 0x0c1a2b, 1.55));
    const key = new THREE.DirectionalLight(0xf2d98c, 1.85);
    key.position.set(8, 16, 12);
    scene.add(key);
    office3d.keyLight = key;
    const rim = new THREE.DirectionalLight(0x5eead4, 0.98);
    rim.position.set(-12, 9, -10);
    scene.add(rim);
    office3d.fillLight = rim;
    const studioFill = new THREE.DirectionalLight(0xffffff, 0.62);
    studioFill.position.set(-9, 13, 14);
    scene.add(studioFill);
    const overhead = new THREE.PointLight(0xf7f2e6, 0.85, 46, 2);
    overhead.position.set(0, 19, 4);
    scene.add(overhead);
  }

  function disposeDesk(desk) {
    if (!desk?.group) return;
    desk.group.traverse((node) => {
      if (node.geometry && !node.geometry.userData.shared) node.geometry.dispose();
      const materials = Array.isArray(node.material) ? node.material : node.material ? [node.material] : [];
      materials.forEach((material) => {
        if (material.map) material.map.dispose();
        material.dispose();
      });
    });
    if (desk.group.parent) desk.group.parent.remove(desk.group);
  }

  function walkerLoopFor(zone, index) {
    const angle = Math.atan2(zone.z, zone.x);
    const managerZone = OFFICE_ZONE_MAP.get("executive");
    const meetingZone = OFFICE_ZONE_MAP.get("meeting");
    const managerAngle = managerZone ? Math.atan2(managerZone.z, managerZone.x) : angle;
    const meetingAngle = meetingZone ? Math.atan2(meetingZone.z, meetingZone.x) : angle + 0.6;
    const drift = (index % 5) * 0.05;
    const at = (radius, a) => new THREE.Vector3(Math.cos(a) * radius, 0, Math.sin(a) * radius);
    return [
      at(8.4 + drift, angle),
      at(6.6, angle + 0.24),
      at(5.4, angle + 0.5),
      at(6.1, managerAngle - 0.22),
      at(8.2, managerAngle),
      at(6.2, managerAngle + 0.28),
      at(5.2, meetingAngle - 0.2),
      at(6.4, meetingAngle + 0.1),
      at(5.6, angle - 0.4),
      at(6.9, angle - 0.16),
    ];
  }

  function disposeWalker(walker) {
    if (!walker?.group) return;
    walker.group.traverse((node) => {
      if (node.geometry && !node.geometry.userData.shared) node.geometry.dispose();
      const materials = Array.isArray(node.material) ? node.material : node.material ? [node.material] : [];
      materials.forEach((material) => {
        if (material.map) material.map.dispose();
        material.dispose();
      });
    });
    if (walker.group.parent) walker.group.parent.remove(walker.group);
  }

  function buildWalkers() {
    if (!office3d.ready || !office3d.walkerLayer) return;
    office3d.walkers.forEach((walker) => disposeWalker(walker));
    office3d.walkers.clear();
    const roster = state.employees.length ? state.employees : FALLBACK_EMPLOYEES;
    const employeeZones = OFFICE_ZONES.filter((zone) => zone.employeeId);
    employeeZones.forEach((zone, index) => {
      const employee = roster.find((item) => item.id === zone.employeeId) || agentMeta(zone.employeeId);
      const avatar = buildAvatar(employee, officeProfile(employee), { standing: true });
      const group = new THREE.Group();
      group.add(avatar.group);
      group.position.set(0, 0.06, 0);
      group.userData.agentId = employee.id;
      group.userData.isWalker = true;
      group.visible = false;
      const path = walkerLoopFor(zone, index);
      group.position.x = path[0].x;
      group.position.z = path[0].z;
      office3d.walkerLayer.add(group);
      office3d.pickables.push(group);
      office3d.walkers.set(employee.id, {
        id: employee.id,
        employee,
        group,
        avatar,
        path,
        target: 1 % path.length,
        speed: 1.25 + (index % 4) * 0.12,
        phase: index * 0.9,
        walkPhase: index * 1.7,
        walking: false,
      });
    });
  }

  function updateWalkers(time, delta) {
    office3d.walkers.forEach((walker) => {
      const desk = office3d.desks.get(walker.id);
      const raw = office3d.statuses.get(walker.id)
        || normalizeOfficeStatus(state.liveEmployees.get(walker.id)?.raw_status || "IDLE");
      const meta = officeStatusMeta(raw);
      const walking = !meta.active && raw !== "OFFLINE" && raw !== "ERROR";
      walker.walking = walking;
      walker.group.visible = walking;
      if (desk?.avatar?.group) {
        desk.avatar.group.visible = true;
        desk.avatar.group.children.forEach((child) => {
          if (desk.avatar.chair && child === desk.avatar.chair) return;
          child.visible = !walking;
        });
      }
      if (!walking) return;

      const path = walker.path;
      const target = path[walker.target];
      const position = walker.group.position;
      const dx = target.x - position.x;
      const dz = target.z - position.z;
      const distance = Math.hypot(dx, dz);
      const step = walker.speed * delta;
      if (distance <= step) {
        position.x = target.x;
        position.z = target.z;
        walker.target = (walker.target + 1) % path.length;
      } else {
        position.x += (dx / distance) * step;
        position.z += (dz / distance) * step;
      }

      const desiredYaw = Math.atan2(dx, dz);
      let deltaYaw = desiredYaw - walker.group.rotation.y;
      deltaYaw = Math.atan2(Math.sin(deltaYaw), Math.cos(deltaYaw));
      walker.group.rotation.y += deltaYaw * Math.min(1, delta * 6);

      walker.walkPhase += delta * walker.speed * 4.2;
      const swing = Math.sin(walker.walkPhase);
      walker.avatar.legs.forEach((leg, legIndex) => {
        const legSwing = legIndex === 0 ? swing : -swing;
        leg.hip.rotation.x = legSwing * 0.48;
        leg.knee.rotation.x = Math.max(0, -legSwing) * 0.55;
      });
      walker.avatar.arms.forEach((arm, armIndex) => {
        const armSwing = armIndex === 0 ? -swing : swing;
        arm.shoulder.rotation.x = armSwing * 0.38;
        arm.shoulder.rotation.z = arm.side * 0.06;
        arm.elbow.rotation.x = -0.22;
      });
      walker.avatar.head.rotation.y = Math.sin(time * 0.7 + walker.phase) * 0.14;
      walker.avatar.torso.scale.y = 1 + Math.sin(time * 2.4 + walker.phase) * 0.006;
      walker.avatar.chest.scale.y = 0.62 + Math.sin(time * 2.4 + walker.phase) * 0.006;
    });
  }

  function buildOfficeDesks() {
    if (!office3d.ready) return;
    office3d.desks.forEach((desk) => disposeDesk(desk));
    office3d.desks.clear();
    office3d.pickables = [];
    const roster = state.employees.length ? state.employees : FALLBACK_EMPLOYEES;
    const employeeZones = OFFICE_ZONES.filter((zone) => zone.employeeId);
    employeeZones.forEach((zone, index) => {
      const room = office3d.rooms.get(zone.id);
      if (!room) return;
      const employee = roster.find((item) => item.id === zone.employeeId) || agentMeta(zone.employeeId);
      const desk = buildDesk(zone, employee, index);
      room.add(desk.group);
      office3d.desks.set(employee.id, desk);
      office3d.pickables.push(desk.group);
      const raw = office3d.statuses.get(employee.id) || normalizeOfficeStatus(employee.status || "IDLE");
      desk.status = raw;
      updateDeskLabel(desk);
    });
    buildWalkers();
  }

  function buildRooms() {
    office3d.rooms.clear();
    OFFICE_ZONES.forEach((zone, index) => buildRoom(zone, index));
    buildOfficeDesks();
  }

  function webglSupported() {
    try {
      const canvas = document.createElement("canvas");
      return Boolean(window.WebGLRenderingContext && (canvas.getContext("webgl2") || canvas.getContext("webgl") || canvas.getContext("experimental-webgl")));
    } catch {
      return false;
    }
  }

  function renderOffice2DFallback(reason) {
    const box = $("#office3dFallback2d");
    if (!box) return;
    const cards = OFFICE_ZONES.map((zone) => {
      const employee = zone.employeeId ? agentMeta(zone.employeeId) : null;
      const raw = zone.employeeId ? (office3d.statuses.get(zone.employeeId) || normalizeOfficeStatus(state.liveEmployees.get(zone.employeeId)?.raw_status || "IDLE")) : "AVAILABLE";
      const meta = officeStatusMeta(raw);
      return `<div class="office3d-zone-card">
        <strong>${escapeHtml(zone.label)}</strong>
        <small>${employee ? escapeHtml(shortEmployeeName(employee.name)) : escapeHtml(zone.sub)}</small>
        <span class="zone-status" style="color:${meta.color};border-color:${meta.color}44;background:${meta.color}14">${escapeHtml(meta.label)}</span>
      </div>`;
    }).join("");
    box.innerHTML = `<h3>نمای ۲بعدی دفتر هوشمند</h3><p>${escapeHtml(reason || "WebGL در این مرورگر در دسترس نیست؛ گزارش‌ها و وضعیت کارمندان در نمای دو‌بعدی نمایش داده می‌شوند.")}</p><div class="office3d-zone-grid">${cards}</div>`;
    box.hidden = false;
  }

  function failOffice3D(reason) {
    office3d.failed = true;
    office3d.ready = false;
    office3d.visible = true;
    if (office3d.renderer?.domElement) office3d.renderer.domElement.style.display = "none";
    const joystick = $("#office3dJoystick");
    if (joystick) joystick.hidden = true;
    const badge = $("#office3dStatus");
    if (badge) badge.textContent = "نمای ۲بعدی";
    renderOffice2DFallback(reason);
  }

  function applyQuality(name) {
    const quality = QUALITY_PRESETS[name] || QUALITY_PRESETS.balanced;
    office3d.quality = QUALITY_PRESETS[name] ? name : "balanced";
    office3d.targetFPS = Math.min(quality.fps, RENDER_POLICY.maxFps);
    const fps = $("#office3dFps");
    if (fps) {
      fps.textContent = quality.label;
      fps.title = RENDER_POLICY.label;
    }
    const select = $("#office3dQuality");
    if (select) select.value = office3d.quality;
    if (!office3d.ready || !office3d.renderer) return;
    office3d.renderer.setPixelRatio(clampPixelRatio(quality.pixelRatio));
    office3d.renderer.setSize(
      office3d.renderer.domElement.clientWidth || 640,
      office3d.renderer.domElement.clientHeight || 460,
      false,
    );
    office3d.renderer.toneMappingExposure = quality.fog ? 1.32 : 1.18;
    if (office3d.scene) {
      office3d.scene.fog = quality.fog ? new THREE.Fog(0x02060d, 38, 82) : null;
    }
    const container = $("#office3dContainer");
    if (container) container.classList.toggle("is-hq", office3d.quality === "high");
    office3d.rooms.forEach((room) => {
      if (room.userData.detail) room.userData.detail.visible = true;
    });
    resizeOffice3D();
  }

  function teleportToZone(zoneId) {
    if (!office3d.ready) return;
    const zone = OFFICE_ZONE_MAP.get(zoneId);
    if (!zone) return;
    const target = new THREE.Vector3(zone.x, 1.45, zone.z);
    let position;
    if (zone.id === "entrance") {
      position = new THREE.Vector3(0, 10.5, 25);
      target.set(0, 1.4, 13.5);
    } else if (zone.id === "reception") {
      position = new THREE.Vector3(-5.2, 7.0, 16.8);
      target.set(-8.6, 1.4, 10.6);
    } else {
      const towardCenter = new THREE.Vector3(-zone.x, 0, -zone.z).normalize();
      position = target.clone().add(towardCenter.multiplyScalar(7.2)).add(new THREE.Vector3(0, 4.6, 0));
    }
    office3d.tween = {
      fromPos: office3d.camera.position.clone(),
      toPos: position,
      fromTarget: office3d.controls.target.clone(),
      toTarget: target,
      t: 0,
      duration: 0.95,
    };
    if (office3d.controls) office3d.controls.autoRotate = false;
    office3d.activeZone = zone.id;
    const bar = $("#office3dTeleportBar");
    if (bar) {
      bar.querySelectorAll("button").forEach((button) => {
        button.classList.toggle("is-active", button.dataset.officeZone === zone.id);
      });
    }
  }

  function bindJoystick() {
    const joystick = $("#office3dJoystick");
    if (!joystick) return;
    const touch = window.matchMedia("(pointer: coarse)").matches || navigator.maxTouchPoints > 0;
    joystick.hidden = !touch;
    const knob = joystick.querySelector(".office3d-joystick-knob");
    const radius = 32;
    const reset = () => {
      office3d.joystick.active = false;
      office3d.joystick.dx = 0;
      office3d.joystick.dy = 0;
      office3d.joystick.pointerId = null;
      if (knob) knob.style.transform = "translate(0px, 0px)";
    };
    joystick.addEventListener("pointerdown", (event) => {
      event.preventDefault();
      event.stopPropagation();
      joystick.setPointerCapture(event.pointerId);
      office3d.joystick.active = true;
      office3d.joystick.pointerId = event.pointerId;
      if (office3d.controls) office3d.controls.autoRotate = false;
      if (office3d.tween) office3d.tween = null;
      const rect = joystick.getBoundingClientRect();
      const move = (ev) => {
        const dx = Math.max(-radius, Math.min(radius, ev.clientX - (rect.left + rect.width / 2)));
        const dy = Math.max(-radius, Math.min(radius, ev.clientY - (rect.top + rect.height / 2)));
        office3d.joystick.dx = dx / radius;
        office3d.joystick.dy = dy / radius;
        if (knob) knob.style.transform = `translate(${dx}px, ${dy}px)`;
      };
      move(event);
      const onMove = (ev) => move(ev);
      const onUp = () => {
        joystick.removeEventListener("pointermove", onMove);
        joystick.removeEventListener("pointerup", onUp);
        joystick.removeEventListener("pointercancel", onUp);
        reset();
      };
      joystick.addEventListener("pointermove", onMove);
      joystick.addEventListener("pointerup", onUp);
      joystick.addEventListener("pointercancel", onUp);
    });
  }

  function updateTeleportActive(zoneId) {
    const bar = $("#office3dTeleportBar");
    if (!bar) return;
    bar.querySelectorAll("button").forEach((button) => {
      button.classList.toggle("is-active", button.dataset.officeZone === zoneId);
    });
  }

  function updateRoomUi(zone) {
    const overlay = $("#office3dOverlay");
    if (overlay) {
      overlay.classList.toggle("office3d-overlay-room", Boolean(zone));
      overlay.textContent = zone
        ? `گشت‌وگذار آزاد در ${zone.label} · با انگشت بچرخانید · جوی‌استیک برای حرکت · برای گفتگو روی کارمند بزنید`
        : "اتاق را از نوار بالا انتخاب کنید و «ورود به اتاق و گشت‌وگذار آزاد» را بزنید · روی هر کارمند بزنید تا گفتگوی مستقیم باز شود";
    }
    const hud = $("#office3dRoomHud");
    if (hud) hud.hidden = !zone;
    const name = $("#office3dRoomName");
    if (name && zone) name.textContent = zone.label;
    const enter = $("#office3dEnterRoom");
    if (enter) enter.hidden = Boolean(zone);
    const exit = $("#office3dRoomExit");
    if (exit) exit.hidden = !zone;
    const joystick = $("#office3dJoystick");
    if (joystick) {
      const touch = window.matchMedia("(pointer: coarse)").matches || navigator.maxTouchPoints > 0;
      joystick.hidden = !(touch || zone);
    }
  }

  async function enterCinemaMode({ record = true } = {}) {
    const container = $("#office3dContainer");
    if (!container) return;
    container.classList.add("is-cinema");
    try {
      if (!document.fullscreenElement && container.requestFullscreen) {
        await container.requestFullscreen();
      }
    } catch {
      /* CSS fullscreen still gives a full-view experience */
    }
    resizeOffice3D();
    if (record) pushNav({ fullscreen: true });
  }

  async function exitCinemaMode({ record = true } = {}) {
    const container = $("#office3dContainer");
    const wasCinema = Boolean(document.fullscreenElement || container?.classList.contains("is-cinema"));
    if (container) container.classList.remove("is-cinema");
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
    } catch {
      /* already out */
    }
    resizeOffice3D();
    if (record && wasCinema) {
      if (window.history.state?.fullscreen) window.history.back();
      else syncNav({ fullscreen: false });
    }
  }

  function enterRoom(zoneId, { record = true } = {}) {
    const zone = OFFICE_ZONE_MAP.get(zoneId);
    if (!zone) return;
    if (office3d.failed || office3d.mode !== "3d") {
      toast("اتاق سه‌بعدی در دسترس نیست؛ نمای جایگزین فعال است.", "error");
      return;
    }
    if (!office3d.ready) {
      openOffice3D();
      if (!office3d.ready) {
        toast("راه‌اندازی نمای سه‌بعدی ممکن نشد.", "error");
        return;
      }
    }
    const room = office3d.rooms.get(zone.id);
    if (!room) return;
    const mode = office3d.roomMode;
    if (mode.active && mode.zoneId === zone.id && !mode.tween) {
      if (record) syncNav({ room: zone.id });
      return;
    }
    const wasActive = mode.active;
    room.updateMatrixWorld(true);
    mode.active = true;
    mode.zoneId = zone.id;
    mode.tween = null;
    office3d.activeZone = zone.id;
    const container = $("#office3dContainer");
    if (container) container.classList.add("is-room");
    if (office3d.controls) {
      office3d.controls.enabled = false;
      office3d.controls.autoRotate = false;
    }
    const spawnDef = ROOM_SPAWNS[zone.id] || ROOM_SPAWNS.entrance;
    const spawn = room.localToWorld(new THREE.Vector3(...spawnDef.pos));
    const look = room.localToWorld(new THREE.Vector3(...spawnDef.look));
    const forward = new THREE.Vector3();
    office3d.camera.getWorldDirection(forward);
    mode.tween = {
      fromPos: office3d.camera.position.clone(),
      toPos: spawn,
      fromLook: office3d.camera.position.clone().add(forward.multiplyScalar(6)),
      toLook: look,
      t: 0,
      duration: wasActive ? 0.72 : 1.05,
    };
    updateRoomUi(zone);
    updateTeleportActive(zone.id);
    office3d.visible = true;
    resumeOffice3D();
    if (record) pushNav({ room: zone.id });
  }

  function exitRoom({ record = true } = {}) {
    const mode = office3d.roomMode;
    if (!mode?.active) {
      if (record && window.history.state?.room) window.history.back();
      return;
    }
    mode.active = false;
    mode.zoneId = "";
    mode.tween = null;
    mode.yaw = 0;
    mode.pitch = 0;
    office3d.roomLook = null;
    const container = $("#office3dContainer");
    if (container) container.classList.remove("is-room");
    if (office3d.controls) {
      office3d.controls.enabled = true;
      office3d.controls.autoRotate = false;
    }
    if (office3d.camera && office3d.controls && window.THREE) {
      office3d.tween = {
        fromPos: office3d.camera.position.clone(),
        toPos: new THREE.Vector3(0, 15, 24),
        fromTarget: office3d.controls.target.clone(),
        toTarget: new THREE.Vector3(0, 1.6, 0),
        t: 0,
        duration: 0.95,
      };
    }
    updateRoomUi(null);
    if (record) {
      if (window.history.state?.room) window.history.back();
      else syncNav({ room: "" });
    }
  }

  function clampRoomCamera(nextPosition) {
    const mode = office3d.roomMode;
    const room = office3d.rooms.get(mode.zoneId);
    if (!room) return;
    const local = room.worldToLocal(nextPosition.clone());
    local.x = Math.max(-2.45, Math.min(2.45, local.x));
    local.z = Math.max(-2.08, Math.min(2.26, local.z));
    const deskMinX = -1.3;
    const deskMaxX = 1.3;
    const deskMinZ = -1.18;
    const deskMaxZ = 1.12;
    if (local.x > deskMinX && local.x < deskMaxX && local.z > deskMinZ && local.z < deskMaxZ) {
      const previous = room.worldToLocal(office3d.camera.position.clone());
      if (previous.z >= deskMaxZ) local.z = deskMaxZ;
      else if (previous.z <= deskMinZ) local.z = deskMinZ;
      else if (previous.x >= deskMaxX) local.x = deskMaxX;
      else if (previous.x <= deskMinX) local.x = deskMinX;
      else {
        local.x = previous.x;
        local.z = previous.z;
      }
    }
    local.y = 1.62;
    office3d.camera.position.copy(room.localToWorld(local));
  }

  function bindOfficeUi() {
    if (office3d.uiBound) return;
    office3d.uiBound = true;
    $("#office3dReception")?.addEventListener("click", () => {
      if (office3d.roomMode.active) {
        exitRoom();
        return;
      }
      teleportToZone("reception");
    });
    $("#office3dFullscreen")?.addEventListener("click", async () => {
      const container = $("#office3dContainer");
      if (document.fullscreenElement || container?.classList.contains("is-cinema")) {
        await exitCinemaMode();
      } else {
        await enterCinemaMode();
      }
    });
    $("#office3dEnterRoom")?.addEventListener("click", () => {
      const zoneId = office3d.activeZone || "executive";
      enterRoom(zoneId);
    });
    $("#office3dRoomExit")?.addEventListener("click", () => {
      if (window.history.state?.room) window.history.back();
      else exitRoom();
    });
    $("#office3dRoomExitHud")?.addEventListener("click", () => {
      if (window.history.state?.room) window.history.back();
      else exitRoom();
    });
    $("#office3dModeToggle")?.addEventListener("click", () => setView("chat"));
    $("#office3dQuality")?.addEventListener("change", (event) => applyQuality(event.target.value));
    document.addEventListener("fullscreenchange", () => {
      resizeOffice3D();
      const container = $("#office3dContainer");
      if (document.fullscreenElement) {
        container?.classList.add("is-cinema");
      } else if (container?.classList.contains("is-cinema") && !state.navApplying) {
        container.classList.remove("is-cinema");
        if (window.history.state?.fullscreen) window.history.back();
        else syncNav({ fullscreen: false });
      }
    });
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) {
        pauseOffice3D();
        stopOfficeSync();
      } else if (office3d.visible && office3d.mode === "3d") {
        resumeOffice3D();
        startOfficeSync();
      }
    });
    bindJoystick();
    const bar = $("#office3dTeleportBar");
    if (bar) {
      bar.innerHTML = OFFICE_ZONES.map((zone) => `<button type="button" data-office-zone="${zone.id}">${escapeHtml(zone.label)}</button>`).join("");
      bar.querySelectorAll("button").forEach((button) => {
        button.addEventListener("click", () => {
          const zoneId = button.dataset.officeZone;
          if (office3d.roomMode.active) enterRoom(zoneId);
          else teleportToZone(zoneId);
        });
      });
    }
  }

  function initOffice3D() {
    const container = $("#office3dContainer");
    const badge = $("#office3dStatus");
    if (!container || office3d.ready) return;
    if (office3d.failed) {
      renderOffice2DFallback("نمای سه‌بعدی در این نشست در دسترس نیست؛ نمای دو‌بعدی فعال است.");
      return;
    }
    if (!window.THREE) {
      failOffice3D("کتابخانهٔ Three.js بارگذاری نشد؛ اتصال اینترنت را بررسی کنید. گزارش کارمندان در پایین همین صفحه در دسترس است.");
      return;
    }
    if (!webglSupported()) {
      failOffice3D("WebGL در این مرورگر غیرفعال است؛ نمای دو‌بعدی جایگزین فعال شد.");
      return;
    }

    const width = container.clientWidth || 640;
    const height = container.clientHeight || 460;
    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({
        antialias: RENDER_POLICY.antialias !== false,
        alpha: false,
        powerPreference: "high-performance",
        stencil: false,
        precision: RENDER_POLICY.precision || "highp",
      });
    } catch (error) {
      failOffice3D("ساخت WebGL ناموفق بود؛ نمای دو‌بعدی جایگزین فعال شد.");
      return;
    }
    if (renderer.capabilities?.getMaxAnisotropy) {
      office3d.maxAnisotropy = renderer.capabilities.getMaxAnisotropy();
    }
    renderer.setPixelRatio(clampPixelRatio(QUALITY_PRESETS[office3d.quality].pixelRatio));
    renderer.setSize(width, height, false);
    renderer.outputEncoding = THREE.sRGBEncoding;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.32;
    renderer.domElement.style.display = "block";
    renderer.domElement.style.width = "100%";
    renderer.domElement.style.height = "100%";
    renderer.domElement.style.touchAction = "none";
    container.insertBefore(renderer.domElement, container.firstChild);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x02060d);
    scene.fog = new THREE.Fog(0x02060d, 34, 62);
    scene.environment = makeEnvTexture();

    const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 140);
    camera.position.set(0, 16, 26);

    office3d.scene = scene;
    office3d.camera = camera;
    office3d.renderer = renderer;
    office3d.raycaster = new THREE.Raycaster();
    office3d.pointer = new THREE.Vector2();
    office3d.clock = new THREE.Clock();
    office3d.roomLayer = new THREE.Group();
    scene.add(office3d.roomLayer);
    office3d.walkerLayer = new THREE.Group();
    scene.add(office3d.walkerLayer);
    office3d.ready = true;

    if (window.THREE.OrbitControls) {
      const controls = new THREE.OrbitControls(camera, renderer.domElement);
      controls.target.set(0, 1.5, 0);
      controls.enableDamping = true;
      controls.dampingFactor = 0.075;
      controls.rotateSpeed = 0.55;
      controls.zoomSpeed = 0.7;
      controls.panSpeed = 0.65;
      controls.enablePan = true;
      controls.screenSpacePanning = true;
      controls.minDistance = 7;
      controls.maxDistance = 44;
      controls.minPolarAngle = 0.28;
      controls.maxPolarAngle = Math.PI / 2.15;
      controls.autoRotate = true;
      controls.autoRotateSpeed = 0.18;
      controls.touches = { ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_PAN };
      controls.update();
      office3d.controls = controls;
    }

    try {
      buildOfficeEnvironment();
      buildRooms();
    } catch (error) {
      console.error("3D scene build failed", error);
      failOffice3D("ساخت صحنهٔ سه‌بعدی ناموفق بود؛ نمای دو‌بعدی فعال شد. " + (error?.message || ""));
      return;
    }
    bindOfficeUi();
    applyQuality(office3d.quality);

    const dom = renderer.domElement;
    dom.addEventListener("pointerdown", (event) => {
      office3d.pointerStart = { x: event.clientX, y: event.clientY, t: Date.now() };
      if (office3d.controls?.autoRotate !== undefined) office3d.controls.autoRotate = false;
      if (office3d.tween) office3d.tween = null;
      if (office3d.roomMode.active) {
        office3d.roomLook = { pointerId: event.pointerId, lastX: event.clientX, lastY: event.clientY };
        try { dom.setPointerCapture(event.pointerId); } catch { /* ignore */ }
      }
    });
    dom.addEventListener("pointerup", (event) => {
      const start = office3d.pointerStart;
      office3d.pointerStart = null;
      office3d.roomLook = null;
      if (!start) return;
      const moved = Math.hypot(event.clientX - start.x, event.clientY - start.y);
      if (moved > 14 || Date.now() - start.t > 900) return;
      const agentId = pickOfficeAgent(event.clientX, event.clientY);
      if (agentId) openEmployeeModal(agentId);
    });
    dom.addEventListener("pointercancel", () => {
      office3d.pointerStart = null;
      office3d.roomLook = null;
    });
    dom.addEventListener("pointerleave", () => {
      office3d.pointerStart = null;
      office3d.roomLook = null;
      dom.style.cursor = "";
    });
    dom.addEventListener("pointermove", (event) => {
      if (office3d.roomMode.active && office3d.roomLook && office3d.roomLook.pointerId === event.pointerId) {
        const look = office3d.roomLook;
        const dx = event.clientX - look.lastX;
        const dy = event.clientY - look.lastY;
        look.lastX = event.clientX;
        look.lastY = event.clientY;
        office3d.roomMode.yaw -= dx * 0.0042;
        office3d.roomMode.pitch = Math.max(-1.15, Math.min(1.05, office3d.roomMode.pitch - dy * 0.0034));
        return;
      }
      if (event.pointerType === "touch") return;
      if (office3d.hoverPending) return;
      office3d.hoverPending = window.requestAnimationFrame(() => {
        office3d.hoverPending = null;
        const agentId = pickOfficeAgent(event.clientX, event.clientY);
        dom.style.cursor = agentId ? "pointer" : "grab";
      });
    });
    dom.addEventListener("wheel", () => { if (office3d.tween) office3d.tween = null; }, { passive: true });

    if (window.ResizeObserver) {
      office3d.observer = new ResizeObserver(() => resizeOffice3D());
      office3d.observer.observe(container);
    } else if (!office3d.resizeBound) {
      office3d.resizeBound = true;
      window.addEventListener("resize", resizeOffice3D);
    }

    if (badge) badge.textContent = "زنده";
    office3d.visible = true;
    office3d.mode = "3d";
    resumeOffice3D();
    resizeOffice3D();
    startOfficeSync();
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

  function animateDesk(desk, time, delta) {
    const meta = officeStatusMeta(desk.status);
    const active = meta.active;
    const typing = normalizeOfficeStatus(desk.status) === "WORKING";
    const thinking = normalizeOfficeStatus(desk.status) === "THINKING";
    const error = normalizeOfficeStatus(desk.status) === "ERROR";
    const offline = normalizeOfficeStatus(desk.status) === "OFFLINE";
    const target = offline ? 0 : active ? 1 : meta.glow;
    desk.energy += (target - desk.energy) * Math.min(1, delta * 4.2);
    const pulse = 0.5 + 0.5 * Math.sin(time * (error ? 8 : 3.1) + desk.phase);

    if (desk.light) {
      desk.light.color.set(meta.color);
      desk.light.intensity = 0.12 + desk.energy * (1.2 + pulse * 1.25);
    }
    desk.ringMaterial.color.set(meta.color);
    desk.ringMaterial.opacity = 0.1 + desk.energy * (0.34 + pulse * 0.3);
    desk.ring.rotation.z = time * (0.18 + desk.energy * 0.8) * (desk.phase % 2 > 1 ? -1 : 1);
    desk.screenMaterials.forEach((material) => {
      material.emissiveIntensity = 0.35 + desk.energy * (1.0 + pulse * 0.8);
    });
    desk.holoMaterial.opacity = 0.35 + desk.energy * (0.5 + pulse * 0.2);
    desk.wallMaterial.opacity = 0.4 + desk.energy * (0.5 + pulse * 0.12);

    const avatar = desk.avatar;
    if (avatar) {
      avatar.arms.forEach((arm, index) => {
        const base = typing ? -1.02 : thinking ? -0.68 : offline ? -0.18 : -0.42;
        const swing = typing ? Math.sin(time * 7.2 + desk.phase + index * 1.9) * 0.11 : Math.sin(time * 1.25 + index) * 0.025;
        arm.shoulder.rotation.x = base + swing;
        arm.shoulder.rotation.z = arm.side * (typing ? 0.12 : 0.04);
        arm.elbow.rotation.x = typing ? -0.48 + Math.sin(time * 8.1 + index) * 0.13 : thinking ? -0.92 : -0.6;
        arm.hand.rotation.x = typing ? Math.sin(time * 9 + index * 2) * 0.18 : 0;
      });
      avatar.head.rotation.x = typing ? 0.1 : thinking ? -0.14 : offline ? 0.18 : Math.sin(time * 0.65 + desk.phase) * 0.04;
      avatar.head.rotation.y = active ? 0 : Math.sin(time * 0.48 + desk.phase) * 0.16;
      avatar.head.rotation.z = error ? Math.sin(time * 9) * 0.06 : 0;
      avatar.torso.scale.y = 1 + Math.sin(time * 2.1 + desk.phase) * 0.008;
      avatar.chest.scale.y = 0.62 + Math.sin(time * 2.1 + desk.phase) * 0.008;
      avatar.chair.rotation.y = active ? Math.sin(time * 0.8 + desk.phase) * 0.025 : 0;
    }

    if (!desk.alert) {
      desk.alert = addSphere(desk.group, 0.09, officeGlow(0xff5a70, 2.2), 1.2, 2.48, -0.2);
    }
    desk.alert.visible = error && pulse > 0.25;

    if (desk.status !== desk._screenStatus) {
      desk._screenStatus = desk.status;
      updateDeskLabel(desk);
    }
    drawScreen(desk, time);
  }

  function animateOffice3D(now) {
    if (!office3d.ready || !office3d.visible || office3d.paused || office3d.mode !== "3d") {
      office3d.raf = 0;
      return;
    }
    office3d.raf = window.requestAnimationFrame(animateOffice3D);
    const timestamp = typeof now === "number" ? now : performance.now();
    const interval = 1000 / office3d.targetFPS;
    if (timestamp - office3d.lastFrameAt < interval) return;
    office3d.lastFrameAt = timestamp;
    const time = office3d.clock.getElapsedTime();
    const previous = office3d.prevFrameAt || timestamp;
    const delta = Math.min(0.12, Math.max(0.001, (timestamp - previous) / 1000));
    office3d.prevFrameAt = timestamp;

    const roomMode = office3d.roomMode;
    if (roomMode.active && roomMode.tween) {
      const tween = roomMode.tween;
      tween.t = Math.min(1, tween.t + delta / tween.duration);
      const eased = tween.t < 0.5 ? 2 * tween.t * tween.t : 1 - Math.pow(-2 * tween.t + 2, 2) / 2;
      office3d.camera.position.lerpVectors(tween.fromPos, tween.toPos, eased);
      const lookAt = new THREE.Vector3().lerpVectors(tween.fromLook, tween.toLook, eased);
      office3d.camera.lookAt(lookAt);
      if (tween.t >= 1) {
        office3d.camera.rotation.order = "YXZ";
        roomMode.yaw = office3d.camera.rotation.y;
        roomMode.pitch = office3d.camera.rotation.x;
        roomMode.tween = null;
      }
    } else if (office3d.tween) {
      const tween = office3d.tween;
      tween.t = Math.min(1, tween.t + delta / tween.duration);
      const eased = tween.t < 0.5 ? 2 * tween.t * tween.t : 1 - Math.pow(-2 * tween.t + 2, 2) / 2;
      office3d.camera.position.lerpVectors(tween.fromPos, tween.toPos, eased);
      office3d.controls?.target.lerpVectors(tween.fromTarget, tween.toTarget, eased);
      if (tween.t >= 1) office3d.tween = null;
    }

    if (office3d.joystick.active && (office3d.joystick.dx || office3d.joystick.dy) && !roomMode.tween) {
      if (roomMode.active) {
        const forward = new THREE.Vector3(-Math.sin(roomMode.yaw), 0, -Math.cos(roomMode.yaw));
        const right = new THREE.Vector3(Math.cos(roomMode.yaw), 0, -Math.sin(roomMode.yaw));
        const speed = 3.4 * delta;
        const move = forward.multiplyScalar(-office3d.joystick.dy * speed).add(right.multiplyScalar(office3d.joystick.dx * speed));
        clampRoomCamera(office3d.camera.position.clone().add(move));
      } else {
        const forward = new THREE.Vector3();
        office3d.camera.getWorldDirection(forward);
        forward.y = 0;
        forward.normalize();
        const right = new THREE.Vector3().crossVectors(forward, new THREE.Vector3(0, 1, 0)).normalize();
        const speed = 6.2 * delta;
        const move = forward.multiplyScalar(-office3d.joystick.dy * speed).add(right.multiplyScalar(office3d.joystick.dx * speed));
        office3d.camera.position.add(move);
        if (office3d.controls) {
          office3d.controls.target.add(move);
          const target = office3d.controls.target;
          const distance = Math.hypot(target.x, target.z);
          if (distance > 18) {
            const scale = 18 / distance;
            const correction = new THREE.Vector3(target.x * (scale - 1), 0, target.z * (scale - 1));
            office3d.controls.target.add(correction);
            office3d.camera.position.add(correction);
          }
        }
      }
    }

    if (roomMode.active && !roomMode.tween) {
      office3d.camera.rotation.order = "YXZ";
      office3d.camera.rotation.set(roomMode.pitch, roomMode.yaw, 0);
    }

    const quality = QUALITY_PRESETS[office3d.quality] || QUALITY_PRESETS.balanced;
    office3d.rooms.forEach((room) => {
      const distance = office3d.camera.position.distanceTo(room.position);
      room.visible = distance < 52;
      if (room.userData.detail) room.userData.detail.visible = distance < quality.detail;
      if (room.userData.labelSprite) room.userData.labelSprite.visible = distance > 11;
      if (room.userData.accentLight) {
        const activeLight = distance < 26;
        room.userData.accentLight.visible = activeLight;
        room.userData.accentLight.intensity = activeLight ? 0.85 : 0;
      }
      (room.userData.leds || []).forEach((led) => {
        led.material.emissiveIntensity = 0.5 + 1.5 * (0.5 + 0.5 * Math.sin(time * led.speed + led.phase));
      });
    });

    office3d.desks.forEach((desk) => {
      const room = office3d.rooms.get(desk.zoneId);
      if (room && !room.visible) return;
      animateDesk(desk, time, delta);
    });

    updateWalkers(time, delta);

    if (office3d.core) {
      const { group, inner, innerGlow, rings, material, particles } = office3d.core;
      inner.rotation.y = time * 0.38;
      inner.rotation.x = time * 0.21;
      innerGlow.rotation.y = -time * 0.5;
      innerGlow.scale.setScalar(1 + Math.sin(time * 2.2) * 0.08);
      rings.forEach((ring, index) => {
        ring.rotation.z = time * (0.22 + index * 0.12) * (index % 2 ? -1 : 1);
        ring.rotation.y = time * 0.08 + index * 0.5;
      });
      group.position.y = 2.55 + Math.sin(time * 0.85) * 0.08;
      material.emissiveIntensity = 0.42 + Math.sin(time * 1.7) * 0.16;
      if (particles) particles.rotation.y = time * 0.025;
    }

    if (office3d.controls && !office3d.roomMode.active) office3d.controls.update();
    office3d.renderer.render(office3d.scene, office3d.camera);

    office3d.fpsFrames += 1;
    if (!office3d.fpsAt) office3d.fpsAt = timestamp;
    if (timestamp - office3d.fpsAt >= 1000) {
      const fps = Math.round((office3d.fpsFrames * 1000) / (timestamp - office3d.fpsAt));
      const label = $("#office3dFps");
      if (label) label.textContent = `${toFa(fps)} FPS · ${office3d.quality === "high" ? "بالا" : office3d.quality === "low" ? "سبک" : "متعادل"}`;
      office3d.fpsFrames = 0;
      office3d.fpsAt = timestamp;
    }
  }

  function setOfficeEmployeeStatus(agentId, status) {
    if (!agentId) return;
    const raw = normalizeOfficeStatus(status);
    const changed = office3d.statuses.get(agentId) !== raw;
    office3d.statuses.set(agentId, raw);
    const desk = office3d.desks.get(agentId);
    if (desk) {
      desk.status = raw;
      updateDeskLabel(desk);
    }
    if (office3d.failed) renderOffice2DFallback("نمای دو‌بعدی فعال است.");
    const badge = $("#office3dStatus");
    if (badge) {
      const activeCount = [...office3d.statuses.values()].filter((value) => officeStatusMeta(value).active).length;
      const errorCount = [...office3d.statuses.values()].filter((value) => normalizeOfficeStatus(value) === "ERROR").length;
      badge.textContent = errorCount ? `${toFa(errorCount)} هشدار` : activeCount ? `${toFa(activeCount)} کارمند در حال کار` : "زنده";
    }
  }

  function applyEmployeePresence(items) {
    if (!Array.isArray(items)) return;
    items.forEach((item) => {
      if (!item?.id) return;
      const raw = normalizeOfficeStatus(item.status);
      const ui = OFFICE_UI_STATUS[raw] || "idle";
      setEmployeeLive(item.id, ui, item.activity || "", Number(item.progress || 0), raw);
    });
  }

  async function syncOfficePresence() {
    try {
      const data = await api("/api/employees", { timeout: 8000 });
      applyEmployeePresence(data.employees || []);
    } catch {
      /* polling is best-effort; the UI keeps the last real state */
    }
    try {
      const tasks = await api("/api/tasks?limit=6", { timeout: 8000 });
      state.liveTasks = tasks.tasks || [];
    } catch {
      /* task polling is best-effort */
    }
  }

  function startOfficeSync() {
    if (office3d.pollTimer) return;
    syncOfficePresence();
    office3d.pollTimer = window.setInterval(syncOfficePresence, 3000);
    if (window.EventSource && !office3d.stream) {
      try {
        const stream = new EventSource("/api/employees/stream");
        office3d.stream = stream;
        stream.onmessage = (event) => {
          try {
            const payload = JSON.parse(event.data);
            if (payload?.employees) applyEmployeePresence(payload.employees);
          } catch {
            /* ignore malformed SSE frames */
          }
        };
      } catch {
        office3d.stream = null;
      }
    }
  }

  function stopOfficeSync() {
    if (office3d.pollTimer) {
      window.clearInterval(office3d.pollTimer);
      office3d.pollTimer = 0;
    }
    if (office3d.stream) {
      try { office3d.stream.close(); } catch { /* ignore */ }
      office3d.stream = null;
    }
  }

  function pauseOffice3D() {
    office3d.paused = true;
    if (office3d.raf) {
      window.cancelAnimationFrame(office3d.raf);
      office3d.raf = 0;
    }
  }

  function resumeOffice3D() {
    if (!office3d.ready || !office3d.visible || office3d.mode !== "3d") return;
    office3d.paused = false;
    if (!office3d.raf) {
      office3d.lastFrameAt = performance.now();
      office3d.prevFrameAt = performance.now();
      office3d.raf = window.requestAnimationFrame(animateOffice3D);
    }
  }

  function openOffice3D() {
    if (new URLSearchParams(window.location.search).get("office2d") === "1") {
      failOffice3D("نمای دو‌بعدی به‌صورت دستی فعال شد؛ برای بازگشت به سه‌بعدی پارامتر office2d را بردارید.");
      return;
    }
    if (office3d.failed) {
      office3d.visible = true;
      renderOffice2DFallback("نمای دو‌بعدی فعال است.");
      return;
    }
    try {
      initOffice3D();
    } catch (error) {
      console.error("3D init failed", error);
      failOffice3D("راه‌اندازی نمای سه‌بعدی ناموفق بود؛ نمای دو‌بعدی فعال شد. " + (error?.message || ""));
      return;
    }
    if (!office3d.ready) return;
    office3d.visible = true;
    office3d.mode = "3d";
    resumeOffice3D();
    resizeOffice3D();
    startOfficeSync();
  }

  // ------------------------------ employee direct chat modal ------------------------------

  function employeePortraitSvg(agentId) {
    const profile = AVATAR_PROFILES[agentId] || AVATAR_PROFILES.manager;
    const female = profile.gender === "female";
    const hair = profile.hair || "#1b1b1b";
    const skin = profile.skin || "#c98f6a";
    const suit = profile.suit || "#0a1525";
    const shirt = profile.shirt || "#f7f2e6";
    const accent = profile.accent || "#d9b45b";
    const longHair = ["long", "bob", "ponytail"].includes(profile.hairStyle);
    const backHair = longHair
      ? `<path d="M82 62 q-8 54 2 86 q10 14 26 12 q-10 -40 -4 -96z" fill="${hair}"/><path d="M138 62 q8 54 -2 86 q-10 14 -26 12 q10 -40 4 -96z" fill="${hair}"/>`
      : "";
    const bun = profile.hairStyle === "bun" ? `<circle cx="110" cy="42" r="15" fill="${hair}"/>` : "";
    const ponytail = profile.hairStyle === "ponytail" ? `<path d="M136 62 q30 18 24 56 q-4 24 -20 28 q12 -34 -10 -74z" fill="${hair}"/>` : "";
    const curly = profile.hairStyle === "curly"
      ? `<g fill="${hair}"><circle cx="90" cy="60" r="13"/><circle cx="110" cy="50" r="15"/><circle cx="130" cy="60" r="13"/><circle cx="96" cy="76" r="10"/><circle cx="124" cy="76" r="10"/></g>`
      : "";
    const fringe = profile.hairStyle === "curly" ? "" : `<path d="M86 64 q2 -36 24 -36 q24 0 26 38 q-10 -16 -26 -14 q-16 2 -24 12z" fill="${hair}"/>`;
    const glasses = profile.glasses
      ? `<g fill="none" stroke="${accent}" stroke-width="2.6"><circle cx="99" cy="104" r="9"/><circle cx="121" cy="104" r="9"/><path d="M108 104h4"/></g>`
      : "";
    const tie = !female
      ? `<path d="M110 156 l6 9 -6 30 -6 -30z" fill="${accent}"/><path d="M104 151 h12 l-6 8z" fill="#f2d98c"/>`
      : "";
    const hoodie = profile.hoodie
      ? `<path d="M88 150 q22 14 44 0 q-4 12 -22 12 q-18 0 -22 -12z" fill="${suit}"/>`
      : "";
    const earrings = female
      ? `<circle cx="83" cy="116" r="2.8" fill="#f2d98c"/><circle cx="137" cy="116" r="2.8" fill="#f2d98c"/>`
      : "";
    return `<svg viewBox="0 0 220 360" role="img" aria-label="${escapeAttr(agentId)}">
      <defs>
        <radialGradient id="portrait-bg-${escapeAttr(agentId)}" cx="50%" cy="16%" r="82%">
          <stop offset="0%" stop-color="${accent}" stop-opacity="0.28"/>
          <stop offset="55%" stop-color="#071426" stop-opacity="0.62"/>
          <stop offset="100%" stop-color="#020610"/>
        </radialGradient>
        <linearGradient id="portrait-coat-${escapeAttr(agentId)}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="${suit}" stop-opacity="0.98"/>
          <stop offset="100%" stop-color="#03070f" stop-opacity="0.98"/>
        </linearGradient>
      </defs>
      <rect width="220" height="360" fill="url(#portrait-bg-${escapeAttr(agentId)})"/>
      <circle cx="110" cy="208" r="104" fill="${accent}" opacity="0.05"/>
      <ellipse cx="110" cy="336" rx="60" ry="10" fill="#000" opacity="0.45"/>
      <rect x="93" y="262" width="15" height="62" rx="7" fill="${suit}"/>
      <rect x="112" y="262" width="15" height="62" rx="7" fill="${suit}"/>
      <rect x="88" y="318" width="24" height="13" rx="5" fill="#040a14"/>
      <rect x="108" y="318" width="24" height="13" rx="5" fill="#040a14"/>
      <path d="M87 152 q23 -14 46 0 l7 106 q-30 12 -60 0z" fill="url(#portrait-coat-${escapeAttr(agentId)})" stroke="${accent}" stroke-opacity="0.16"/>
      <path d="M101 143 h18 l5 60 h-28z" fill="${shirt}" opacity="0.92"/>
      ${tie}
      ${hoodie}
      <path d="M87 154 l-9 4 5 -12z" fill="${accent}" opacity="0.75"/>
      <path d="M133 154 l9 4 -5 -12z" fill="${accent}" opacity="0.75"/>
      <rect x="67" y="158" width="17" height="88" rx="8.5" fill="${suit}" stroke="${accent}" stroke-opacity="0.12"/>
      <rect x="136" y="158" width="17" height="88" rx="8.5" fill="${suit}" stroke="${accent}" stroke-opacity="0.12"/>
      <circle cx="75.5" cy="250" r="8.5" fill="${skin}"/>
      <circle cx="144.5" cy="250" r="8.5" fill="${skin}"/>
      <rect x="102" y="126" width="16" height="18" rx="6" fill="${skin}"/>
      ${backHair}
      ${ponytail}
      <ellipse cx="110" cy="96" rx="27" ry="31" fill="${skin}"/>
      <ellipse cx="110" cy="108" rx="20" ry="18" fill="${skin}"/>
      <circle cx="83" cy="98" r="5" fill="${skin}"/>
      <circle cx="137" cy="98" r="5" fill="${skin}"/>
      ${bun}
      ${curly}
      ${fringe}
      <ellipse cx="100" cy="98" rx="2.6" ry="3.2" fill="#141c26"/>
      <ellipse cx="120" cy="98" rx="2.6" ry="3.2" fill="#141c26"/>
      <path d="M94 90 q6 -4 12 -1" stroke="${hair}" stroke-width="2.4" fill="none" stroke-linecap="round"/>
      <path d="M114 89 q6 -3 12 1" stroke="${hair}" stroke-width="2.4" fill="none" stroke-linecap="round"/>
      <path d="M110 100 l0 8 q-3 2 -5 1" stroke="#a06a4d" stroke-width="1.8" fill="none" stroke-linecap="round"/>
      <path d="M104 114 q6 4 12 0" stroke="#8d4a46" stroke-width="2.4" fill="none" stroke-linecap="round"/>
      ${glasses}
      ${earrings}
      <path d="M92 262 l36 0" stroke="${accent}" stroke-width="1.2" opacity="0.4"/>
    </svg>`;
  }

  function employeeChatMessageHtml(employee, message) {
    const mine = message.role === "user";
    const content = mine
      ? escapeHtml(message.content || "").replace(/\n/g, "<br>")
      : `<div class="markdown">${renderMarkdown(message.content || "")}</div>`;
    const actions = mine ? "" : `<div class="employee-chat-actions"><button type="button" data-speak="${escapeAttr(message.content || "")}">شنیدن</button><button type="button" data-copy="${escapeAttr(message.content || "")}">کپی</button></div>`;
    return `<article class="employee-chat-bubble ${mine ? "is-user" : "is-employee"}">
      <div class="employee-chat-meta"><strong>${mine ? "شما" : escapeHtml(employee.name)}</strong><span>${fmtMessageTime(message.created_at)}</span></div>
      <div class="employee-chat-text">${content}</div>
      ${actions}
    </article>`;
  }

  function renderEmployeeChat(messages, employee) {
    const stream = $("#employeeChatStream");
    if (!stream) return;
    if (!messages?.length) {
      stream.innerHTML = `<div class="employee-chat-empty">
        <strong>گفتگوی مستقیم با ${escapeHtml(shortEmployeeName(employee.name))}</strong>
        همین‌جا می‌توانی وضعیت کارها را بپرسی، گزارش بخواهی یا دستور تازه بدهی. پاسخ از حافظهٔ مستقل همین کارمند می‌آید.
        <div class="employee-chat-suggestions">
          <button type="button" data-employee-suggest="وضعیت کارهای امروزت چیست؟">وضعیت کارها</button>
          <button type="button" data-employee-suggest="آخرین گزارش کارت را خلاصه کن.">آخرین گزارش</button>
          <button type="button" data-employee-suggest="برای کار بعدی چه پیشنهادی داری؟">پیشنهاد بعدی</button>
        </div>
      </div>`;
      return;
    }
    stream.innerHTML = messages.map((message) => employeeChatMessageHtml(employee, message)).join("");
    stream.scrollTop = stream.scrollHeight;
  }

  function appendEmployeeChatMessage(employee, message) {
    const stream = $("#employeeChatStream");
    if (!stream) return "";
    const empty = stream.querySelector(".employee-chat-empty");
    if (empty) empty.remove();
    const wrapper = document.createElement("div");
    wrapper.innerHTML = employeeChatMessageHtml(employee, message);
    const node = wrapper.firstElementChild;
    if (!node) return "";
    const id = uid("empbubble");
    node.dataset.bubbleId = id;
    stream.appendChild(node);
    stream.scrollTop = stream.scrollHeight;
    return id;
  }

  function appendEmployeeTyping() {
    const stream = $("#employeeChatStream");
    if (!stream) return "";
    const node = document.createElement("article");
    node.className = "employee-chat-bubble is-employee employee-chat-typing";
    const id = uid("emptyping");
    node.dataset.bubbleId = id;
    node.innerHTML = typingHtml();
    stream.appendChild(node);
    stream.scrollTop = stream.scrollHeight;
    return id;
  }

  function removeEmployeeBubble(id) {
    if (!id) return;
    $("#employeeChatStream")?.querySelector(`[data-bubble-id="${id}"]`)?.remove();
  }

  async function loadEmployeeChat(agentId) {
    loadEmployeeReports(agentId);
    try {
      const data = await api(`/api/employees/${agentId}/chat`, { timeout: 20000 });
      if (state.employeeChat.agentId !== agentId) return;
      state.employeeChat.conversationId = data.conversation?.id || "";
      state.employeeChat.messages = data.messages || [];
      const employee = agentMeta(agentId);
      renderEmployeeChat(state.employeeChat.messages, employee);
      const status = $("#employeeChatStatus");
      if (status) {
        status.textContent = state.employeeChat.messages.length
          ? `${toFa(state.employeeChat.messages.length)} پیام در حافظهٔ مستقل ${shortEmployeeName(employee.name)}`
          : "";
      }
    } catch (error) {
      const stream = $("#employeeChatStream");
      if (stream) {
        stream.innerHTML = `<div class="employee-chat-empty"><strong>تاریخچه در دسترس نیست</strong>${escapeHtml(error.message || "خواندن گفتگو ممکن نشد.")}</div>`;
      }
    }
  }

  async function sendEmployeeChat(agentId, mode) {
    const chat = state.employeeChat;
    if (chat.busy || chat.agentId !== agentId) return;
    const input = $("#employeeChatInput");
    const status = $("#employeeChatStatus");
    const form = $("#employeeChatForm");
    const sendBtn = form?.querySelector(".composer-send");
    const content = String(input?.value || "").trim();
    if (!content) {
      input?.focus();
      return;
    }
    const employee = agentMeta(agentId);
    chat.busy = true;
    if (sendBtn) sendBtn.disabled = true;
    if (input) input.value = "";
    if (status) status.textContent = mode === "task" ? "در حال ثبت دستور کاری…" : "در حال نوشتن پاسخ…";
    appendEmployeeChatMessage(employee, { role: "user", content, created_at: new Date().toISOString() });
    const pendingId = appendEmployeeTyping();
    try {
      const data = await api(`/api/employees/${agentId}/chat`, {
        method: "POST",
        body: { content, mode: mode === "task" ? "task" : "instant" },
        timeout: 60000,
      });
      removeEmployeeBubble(pendingId);
      if (data.reply?.content) {
        appendEmployeeChatMessage(employee, data.reply);
        chat.messages.push(data.reply);
      }
      if (status) {
        status.textContent = mode === "task"
          ? (data.task_id ? "دستور در صف اجرا ثبت شد؛ گزارش در دفتر زنده می‌رسد." : "دستور ثبت شد.")
          : (data.provider ? `پاسخ زنده از ${shortEmployeeName(employee.name)}` : "پاسخ رسید.");
      }
      if (mode === "task") {
        toast("دستور کاری ثبت شد و کارگر ابری آن را اجرا می‌کند.", "success", 5000);
        loadHistory();
      }
    } catch (error) {
      removeEmployeeBubble(pendingId);
      appendEmployeeChatMessage(employee, {
        role: "assistant",
        content: `پاسخی دریافت نشد: ${error.message || "اتصال به سرویس هوش مصنوعی برقرار نشد."}`,
        created_at: new Date().toISOString(),
      });
      if (status) status.textContent = error.message || "ارسال پیام ممکن نشد.";
      toast(error.message || "ارسال پیام ممکن نشد.", "error");
    } finally {
      chat.busy = false;
      if (sendBtn) sendBtn.disabled = false;
      input?.focus();
    }
  }

  function bindEmployeeChat(agentId) {
    const form = $("#employeeChatForm");
    const input = $("#employeeChatInput");
    const status = $("#employeeChatStatus");
    form?.addEventListener("submit", (event) => {
      event.preventDefault();
      sendEmployeeChat(agentId, state.employeeChat.mode);
    });
    input?.addEventListener("keydown", (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
        event.preventDefault();
        form?.requestSubmit();
      }
    });
    $("#employeeChatModes")?.addEventListener("click", (event) => {
      const button = event.target.closest("[data-employee-mode]");
      if (!button) return;
      const mode = button.dataset.employeeMode === "task" ? "task" : "chat";
      state.employeeChat.mode = mode;
      $$("[data-employee-mode]", $("#employeeChatModes")).forEach((item) => {
        item.classList.toggle("is-active", item.dataset.employeeMode === mode);
      });
      const hint = $("#employeeChatHint");
      if (hint) {
        hint.textContent = mode === "task"
          ? "دستور به کارگر ابری سپرده می‌شود"
          : "پاسخ مستقیم و زنده از خود کارمند";
      }
      input?.focus();
    });
    $("#employeeChatVoice")?.addEventListener("click", () => {
      startVoice({
        input,
        form,
        status,
        button: $("#employeeChatVoice"),
        label: "پیام صوتی مستقیم",
        autoSend: true,
        scope: "employee",
      });
    });
  }

  function closeEmployeeModal({ record = true } = {}) {
    if (!els.employeeModal) return;
    const hadModal = Boolean(state.employeeChatId);
    els.employeeModal.hidden = true;
    document.body.style.overflow = "";
    state.employeeChatId = "";
    state.employeeChat = { agentId: "", conversationId: "", mode: "chat", busy: false, messages: [] };
    if (record && hadModal) {
      if (window.history.state?.modal) window.history.back();
      else syncNav({ modal: "" });
    }
  }

  async function openEmployeeModal(agentId, { record = true } = {}) {
    const employee = agentMeta(agentId);
    const stats = employeeStatsMap().get(agentId) || {
      steps: 0,
      completed: 0,
      tools_ok: 0,
      tools_failed: 0,
      duration_ms: 0,
    };
    const live = state.liveEmployees.get(agentId) || { status: "idle", activity: "", progress: 0 };
    const liveInfo = EMPLOYEE_STATUS[live.status] || EMPLOYEE_STATUS.idle;
    const progress = employeeProgress(employee, stats);
    const toolList = (employee.tools || []).length
      ? employee.tools.map((tool) => `<li><span>${escapeHtml(toolLabel(tool))}</span><code>${escapeHtml(tool)}</code></li>`).join("")
      : '<li><span>ابزار اختصاصی ثبت نشده است</span><code>—</code></li>';
    const skillList = (employee.skills || []).length
      ? employee.skills.map((skill) => `<span class="schedule-chip">${escapeHtml(skill)}</span>`).join("")
      : '<span class="muted small">مهارتی ثبت نشده است.</span>';

    state.employeeChatId = agentId;
    state.employeeChat = { agentId, conversationId: "", mode: "chat", busy: false, messages: [] };
    els.employeeModalBody.innerHTML = `
      <div class="employee-modal-head" style="--accent:${escapeAttr(employee.accent || "#d9b45b")}">
        <span class="employee-avatar employee-modal-avatar">${agentBadge(agentId)}</span>
        <div>
          <span class="eyebrow">گفتگوی مستقیم · ${escapeHtml(employee.department || "دفتر")}</span>
          <h2>${escapeHtml(employee.name)}</h2>
          <p class="muted small">${escapeHtml(employee.role || "")}</p>
        </div>
        <span style="margin-inline-start:auto">${statusPill(live.status, EMPLOYEE_STATUS)}</span>
      </div>
      <div class="employee-direct">
        <aside class="employee-direct-side">
          <div class="employee-portrait">${employeePortraitSvg(agentId)}</div>
          <div class="employee-direct-meta">
            <div class="row"><span>وضعیت</span><strong>${escapeHtml(liveInfo.label)}</strong></div>
            <div class="row"><span>فعالیت</span><strong>${escapeHtml(truncate(live.activity || "بدون فعالیت فعال", 44))}</strong></div>
            <div class="row"><span>گام‌های ثبت‌شده</span><strong>${toFa(stats.steps || 0)}</strong></div>
            <div class="row"><span>ابزار موفق</span><strong>${toFa(stats.tools_ok || 0)}</strong></div>
          </div>
          <div class="employee-progress">
            <div class="employee-progress-head"><span>پیشرفت</span><span>${toFa(progress)}٪</span></div>
            <div class="employee-progress-track"><span class="employee-progress-fill" style="width:${progress}%"></span></div>
          </div>
          <p class="employee-direct-note">این گفتگو حافظهٔ مستقل ${escapeHtml(shortEmployeeName(employee.name))} را دارد و به گفتگوی مدیر وصل نیست.</p>
        </aside>
        <section class="employee-direct-chat">
          <div class="employee-chat-stream" id="employeeChatStream">
            <p class="muted small">در حال خواندن تاریخچهٔ گفتگو…</p>
          </div>
          <div class="employee-chat-status" id="employeeChatStatus"></div>
          <form class="employee-chat-form" id="employeeChatForm" autocomplete="off">
            <button class="composer-voice" id="employeeChatVoice" type="button" title="پیام صوتی زنده" aria-label="میکروفون">
              <span aria-hidden="true">◉</span>
            </button>
            <label class="sr-only" for="employeeChatInput">پیام مستقیم</label>
            <textarea id="employeeChatInput" rows="2" maxlength="8000" placeholder="پیام مستقیم به ${escapeAttr(shortEmployeeName(employee.name))}… (Ctrl + Enter برای ارسال)"></textarea>
            <button class="composer-send" type="submit" aria-label="ارسال پیام">↗</button>
          </form>
          <div class="employee-chat-foot">
            <div class="employee-chat-modes" id="employeeChatModes">
              <button type="button" data-employee-mode="chat" class="is-active">گفتگو</button>
              <button type="button" data-employee-mode="task">دستور کاری</button>
            </div>
            <span class="employee-chat-hint" id="employeeChatHint">پاسخ مستقیم و زنده از خود کارمند</span>
          </div>
        </section>
      </div>
      <details class="employee-details">
        <summary>پرونده، مهارت‌ها و گزارش‌های اخیر</summary>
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
        </section>
      </details>`;
    els.employeeModal.hidden = false;
    document.body.style.overflow = "hidden";
    bindEmployeeChat(agentId);
    loadEmployeeChat(agentId);
    if (record && window.history.state?.modal !== agentId) pushNav({ modal: agentId });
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
      target.status.textContent = "در حال ارسال پیام صوتی…";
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
