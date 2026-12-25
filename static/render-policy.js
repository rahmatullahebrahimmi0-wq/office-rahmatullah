/*
 * سیاست رندر موبایل — بندهای ۲۲.۳ و ۲۲.۴
 *
 * - سقف نسبت پیکسل: min(dpr, 2)
 * - سقف بافت روی موبایل: ۱۰۲۴ (هرگز ۴۰۹۶)
 * - بافت قهرمان دسکتاپ: ۲۰۴۸، LOD دوم: ۵۱۲
 * - قفل ۳۰ فریم روی گوشی (و قفل سخت برای Samsung Galaxy S22)
 *
 * این فایل عمداً خالص و بدون DOM است تا از Node هم قابل تست باشد.
 */
(function (global) {
  "use strict";

  const VERSION = 1;

  const LIMITS = {
    pixelRatioCap: 2,
    mobileFps: 30,
    desktopFpsCap: 60,
    mobileMaxTexture: 1024,
    desktopMaxTexture: 2048,
    lodTexture: 512,
    minTexture: 64,
  };

  const QUALITY_FPS = { low: 24, balanced: 30, high: 45 };
  const QUALITY_DETAIL = { low: 13, balanced: 21, high: 48 };

  // مدل‌های S22 سامسونگ: به‌جای حدس از روی نام تجاری، شمارهٔ مدل بررسی می‌شود.
  const S22_MODELS = ["SM-S901", "SM-S906", "SM-S908"];

  function isMobileUserAgent(ua) {
    return /Android|iPhone|iPad|iPod|Mobile|Silk|Kindle|Opera Mini/i.test(ua || "");
  }

  function detectDevice(input) {
    const ua = String(input.userAgent || "");
    if (S22_MODELS.some((model) => ua.indexOf(model) !== -1)) return "samsung-galaxy-s22";
    if (/iPhone|iPod/i.test(ua)) return "iphone";
    if (/iPad/i.test(ua)) return "ipad";
    if (/Android/i.test(ua)) return "android";
    if (isMobileUserAgent(ua)) return "mobile";
    return "desktop";
  }

  function isMobileClass(input, device) {
    if (input.isMobile === true) return true;
    if (input.isMobile === false) return false;
    if (device !== "desktop") return true;
    const coarse = input.coarsePointer === true || Number(input.maxTouchPoints || 0) > 0;
    const narrow = Number(input.screenWidth || 0) > 0 && Number(input.screenWidth) <= 820;
    return coarse && narrow;
  }

  function resolveRenderPolicy(input) {
    const source = input || {};
    const device = detectDevice(source);
    const mobile = isMobileClass(source, device);
    const dpr = Number(source.devicePixelRatio) > 0 ? Number(source.devicePixelRatio) : 1;
    const quality = QUALITY_FPS[source.quality] ? source.quality : "balanced";
    const locked = device === "samsung-galaxy-s22";

    const qualityFps = QUALITY_FPS[quality];
    const maxFps = mobile
      ? Math.min(LIMITS.mobileFps, qualityFps)
      : Math.min(qualityFps, LIMITS.desktopFpsCap);

    const maxTextureSize = mobile ? LIMITS.mobileMaxTexture : LIMITS.desktopMaxTexture;

    return {
      version: VERSION,
      tier: mobile ? "mobile" : "desktop",
      device,
      quality,
      pixelRatio: Math.min(dpr, LIMITS.pixelRatioCap),
      maxPixelRatio: LIMITS.pixelRatioCap,
      maxFps,
      lockedFps: locked ? LIMITS.mobileFps : 0,
      maxTextureSize,
      lodTextureSize: LIMITS.lodTexture,
      anisotropy: mobile ? 4 : 4,
      detail: QUALITY_DETAIL[quality],
      shadows: !mobile && quality === "high",
      fog: mobile ? true : quality !== "high",
      precision: mobile ? "mediump" : "highp",
      antialias: !mobile,
      label: mobile
        ? `${maxFps} FPS · بافت ${maxTextureSize} · ${locked ? "S22 قفل" : "موبایل"}`
        : `${maxFps} FPS · بافت ${maxTextureSize} · دسکتاپ`,
    };
  }

  function clampTextureSize(size, policy) {
    const limit = policy && policy.maxTextureSize ? policy.maxTextureSize : LIMITS.mobileMaxTexture;
    const value = Math.floor(Number(size));
    if (!Number.isFinite(value) || value <= 0) return Math.min(limit, LIMITS.minTexture);
    return Math.max(LIMITS.minTexture, Math.min(value, limit));
  }

  function clampPixelRatio(ratio, policy) {
    const limit = policy && policy.maxPixelRatio ? policy.maxPixelRatio : LIMITS.pixelRatioCap;
    const value = Number(ratio);
    if (!Number.isFinite(value) || value <= 0) return 1;
    return Math.min(value, limit);
  }

  const api = {
    VERSION,
    LIMITS,
    S22_MODELS,
    detectDevice,
    resolveRenderPolicy,
    clampTextureSize,
    clampPixelRatio,
  };

  global.OfficeRenderPolicy = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
