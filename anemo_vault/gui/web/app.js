(function () {
  "use strict";

  // ---- Crisp Inline SVG Icon Library ----
  const svg = (inner, vb = "0 0 24 24") =>
    `<svg width="16" height="16" viewBox="${vb}" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${inner}</svg>`;

  const ICONS = {
    home: svg('<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V9.5"/>'),
    vault: svg('<path d="M12 2.5 4.5 5.8v5.9c0 4.9 3.2 9.4 7.5 10.8 4.3-1.4 7.5-5.9 7.5-10.8V5.8L12 2.5Z"/><circle cx="12" cy="11" r="2.2"/><path d="M12 13.2v3"/>'),
    folder: svg('<path d="M3 6a2 2 0 0 1 2-2h4.2l2 2H19a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6Z"/>'),
    folderPlus: svg('<path d="M3 6a2 2 0 0 1 2-2h4.2l2 2H19a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6Z"/><path d="M12 10v5M9.5 12.5h5"/>'),
    file: svg('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z"/><path d="M14 3v5h5"/>'),
    archive: svg('<rect x="3" y="4" width="18" height="4" rx="1"/><path d="M5 8v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>'),
    image: svg('<rect x="3" y="4" width="18" height="16" rx="2.5"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="m21 16-5-5-7 7"/>'),
    video: svg('<rect x="2.5" y="5" width="14" height="14" rx="2.5"/><path d="m16.5 10 5-3v10l-5-3z"/>'),
    audio: svg('<path d="M9 18V6l11-2v12"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>'),
    pdf: svg('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z"/><path d="M9 13h6M9 17h4"/>'),
    text: svg('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z"/><path d="M9 12h6M9 16h6"/>'),
    lock: svg('<rect x="4" y="11" width="16" height="10" rx="2.5"/><path d="M8 11V7.5a4 4 0 0 1 8 0V11"/>'),
    unlock: svg('<rect x="4" y="11" width="16" height="10" rx="2.5"/><path d="M8 11V7.5a4 4 0 0 1 7.6-1.7"/>'),
    plus: svg('<path d="M12 5v14M5 12h14"/>'),
    minus: svg('<path d="M5 12h14"/>'),
    close: svg('<path d="m6 6 12 12M18 6 6 18"/>'),
    upload: svg('<path d="M12 16V4m0 0-4 4m4-4 4 4"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/>'),
    download: svg('<path d="M12 4v12m0 0-4-4m4 4 4-4"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/>'),
    search: svg('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>'),
    grid: svg('<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>'),
    list: svg('<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>'),
    hash: svg('<path d="M4 9h16M4 15h16M10 3 8 21M16 3l-2 18"/>'),
    eye: svg('<path d="M2 12s3.8-6.5 10-6.5S22 12 22 12s-3.8 6.5-10 6.5S2 12 2 12Z"/><circle cx="12" cy="12" r="2.8"/>'),
    activity: svg('<path d="M3 12h4l3-7 4 14 3-7h4"/>'),
    share: svg('<path d="M4 12v7a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7"/><path d="m16 6-4-4-4 4"/><path d="M12 2v13"/>'),
    key: svg('<circle cx="7.5" cy="15.5" r="3.5"/><path d="m10.5 12.5 8.5-8.5m-3 3 2.5 2.5"/>'),
    wrench: svg('<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76Z"/>'),
    layers: svg('<path d="m12 3 9 4.5-9 4.5-9-4.5L12 3Z"/><path d="m3 12 9 4.5 9-4.5"/><path d="m3 16.5 9 4.5 9-4.5"/>'),
    settings: svg('<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.78 1 1.43 1.09H21a2 2 0 1 1 0 4h-.09c-.65.09-1.17.49-1.51 1.01Z"/>'),
    trash: svg('<path d="M3 6h18M8 6V4h8v2m-9 0 1 14h8l1-14"/>'),
    edit: svg('<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5Z"/>'),
    move: svg('<path d="M5 12h14m-4-4 4 4-4 4"/>'),
    check: svg('<path d="m5 12 4.5 4.5L19 7"/>'),
    copy: svg('<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>'),
    refresh: svg('<path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 3v6h-6"/>'),
    chevLeft: svg('<path d="m15 18-6-6 6-6"/>'),
    chevRight: svg('<path d="m9 18 6-6-6-6"/>'),
    arrowUp: svg('<path d="M12 19V5m0 0-6 6m6-6 6 6"/>'),
    rotateCw: svg('<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>'),
    extLink: svg('<path d="M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>'),
    play: svg('<polygon points="6 4 20 12 6 20 6 4"/>'),
    pause: svg('<rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/>'),
    stop: svg('<rect x="5" y="5" width="14" height="14" rx="2"/>'),
    zap: svg('<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>'),
    globe: svg('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>'),
    save: svg('<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2Z"/><path d="M17 21v-8H7v8M7 3v5h8"/>'),
    volume: svg('<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>'),
    volumeMute: svg('<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/>'),
    repeat: svg('<polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/>'),
    maximize: svg('<path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3"/>'),
    minimize: svg('<path d="M8 3v3a2 2 0 0 1-2 2H3m18 0h-3a2 2 0 0 1-2-2V3m0 18v-3a2 2 0 0 1 2-2h3M3 16h3a2 2 0 0 1 2 2v3"/>'),
    skipBack: svg('<polygon points="19 20 9 12 19 4 19 20"/><line x1="5" y1="19" x2="5" y2="5"/>'),
    skipFwd: svg('<polygon points="5 4 15 12 5 20 5 4"/><line x1="19" y1="5" x2="19" y2="19"/>'),
    rewind: svg('<polygon points="11 19 2 12 11 5 11 19"/><polygon points="22 19 13 12 22 5 22 19"/>'),
    fastFwd: svg('<polygon points="13 19 22 12 13 5 13 19"/><polygon points="2 19 11 12 2 5 2 19"/>'),
    pip: svg('<rect x="3" y="4" width="18" height="14" rx="2"/><rect x="11" y="10" width="8" height="6" rx="1"/>'),
    keyboard: svg('<rect x="2" y="5" width="20" height="14" rx="2.5"/><path d="M6 9h.01M10 9h.01M14 9h.01M18 9h.01M6 13h.01M18 13h.01M9 15h6"/>'),
  };

  // ---- Application State ----
  const state = {
    boot: null,
    i18n: {},
    theme: "dark",
    themes: {},
    themesLight: {},
    mainAccent: "",
    specialThemeMode: "dark",
    tabs: [],
    activeTabId: "home",
    viewerWinId: new URLSearchParams(window.location.search).get("viewer_win") || "",
    inlineViewer: null,
    isTrueFullscreen: false,
    fsBusy: false,
    fsMeta: null,
    fsCleanup: null,
    sidebarCollapsed: false,
    lastActivity: Date.now(),
    dragDepth: 0,
    explorerState: {},
    viewerState: {},
    nav: { stack: [], idx: -1, busy: false },
    activePlayer: null,
    activeViewerCleanup: null,
    p2pSendItems: [],
    p2pTab: "send",
    p2pSendTimer: null,
    p2pRecvTimer: null,
    p2pLanTimer: null,
    p2pLanPeers: [],
    p2pForm: {
      pin: "", upnp: true, relay: "", pub: "", relayAuth: "", tlsCa: "", advOpen: false,
      rTicket: "", rPin: "", rDest: "", rAuth: "", rTlsCa: "", rAdvOpen: false,
    },
    recMode: "smart",
    recInfo: null,
    recTimer: null,
    recEstTimer: null,
    recEstTotal: 0,
    recCfg: {
      clues: "", use_leet: true, include_common: true, wordlist: "", mask_wordlist: "",
      mutate_dict: false, mask: "", cs_digits: true, cs_lower: true,
      cs_upper: false, cs_sym: false, custom_chars: "", min_len: 1, max_len: 4,
      workers: 2, bg_prio: true,
    },
    activeMediaKeepKeys: new Set(),
    viewerLoadSeq: 0,
    activeModalCleanup: null,
    taskModalOpenCount: 0,
    searchSeq: 0,
    searchDebounce: null,
    ipcBusy: false,
    wv2BannerDismissed: false,
    bgViewers: {},
    activeViewerTabId: null,
  };

  // ---- Bounded RAM-Controlled Media Preload Cache ----
  const mediaCache = new Map(); // `${sid}:${entryId}` -> { blobUrl, img, kind, bytes }
  const mediaInflight = new Set();
  const videoThumbCache = new Map(); // `${sid}:${entryId}` -> dataUrl
  const _videoThumbQueue = [];
  let _videoThumbBusy = false;
  let _videoThumbObs = null;

  function clearMediaCache(sidFilter = null) {
    for (const [key, rec] of [...mediaCache.entries()]) {
      if (sidFilter && !key.startsWith(`${sidFilter}:`)) continue;
      if (rec && rec.blobUrl) {
        try { URL.revokeObjectURL(rec.blobUrl); } catch (_) {}
      }
      mediaCache.delete(key);
    }
    for (const key of [...videoThumbCache.keys()]) {
      if (sidFilter && !key.startsWith(`${sidFilter}:`)) continue;
      videoThumbCache.delete(key);
    }
    for (let i = _videoThumbQueue.length - 1; i >= 0; i--) {
      if (!sidFilter || _videoThumbQueue[i].key.startsWith(`${sidFilter}:`)) {
        _videoThumbQueue.splice(i, 1);
      }
    }
  }

  function _captureVideoThumb(sid, eid, key) {
    return new Promise((resolve) => {
      if (!state.boot || !state.boot.media_base) { resolve(null); return; }
      const v = document.createElement("video");
      v.muted = true;
      v.playsInline = true;
      v.preload = "metadata";
      let done = false;
      let timer = null;
      const finish = (dataUrl) => {
        if (done) return;
        done = true;
        if (timer) clearTimeout(timer);
        try { v.pause(); } catch (_) {}
        try { v.removeAttribute("src"); v.load(); } catch (_) {}
        resolve(dataUrl);
      };
      const snap = () => {
        if (done) return;
        try {
          const vw = v.videoWidth || 0;
          const vh = v.videoHeight || 0;
          if (!vw || !vh) { finish(null); return; }
          const maxW = 220;
          const scale = Math.min(1, maxW / vw);
          const cw = Math.max(1, Math.round(vw * scale));
          const ch = Math.max(1, Math.round(vh * scale));
          const canvas = document.createElement("canvas");
          canvas.width = cw;
          canvas.height = ch;
          const ctx = canvas.getContext("2d");
          if (!ctx) { finish(null); return; }
          ctx.drawImage(v, 0, 0, cw, ch);
          let dataUrl = "";
          try { dataUrl = canvas.toDataURL("image/webp", 0.78); } catch (_) {}
          if (!dataUrl || !dataUrl.startsWith("data:image/")) {
            dataUrl = canvas.toDataURL("image/png");
          }
          finish(dataUrl || null);
        } catch (_) {
          finish(null);
        }
      };
      v.onloadedmetadata = () => {
        const dur = v.duration;
        const target = (Number.isFinite(dur) && dur > 1.2) ? Math.min(1.0, dur * 0.1) : 0;
        if (target > 0) {
          v.onseeked = snap;
          try { v.currentTime = target; } catch (_) { snap(); }
        } else {
          if (v.readyState >= 2) snap();
          else v.onloadeddata = snap;
        }
      };
      v.onerror = () => finish(null);
      timer = setTimeout(() => finish(null), 4000);
      v.src = `${state.boot.media_base}/media/${sid}/${eid}`;
    });
  }

  async function _drainVideoThumbQueue() {
    if (_videoThumbBusy) return;
    _videoThumbBusy = true;
    try {
      while (_videoThumbQueue.length > 0) {
        const job = _videoThumbQueue.shift();
        if (!job || !job.el || !job.el.isConnected) continue;
        if (videoThumbCache.has(job.key)) {
          const cached = videoThumbCache.get(job.key);
          if (cached) job.el.innerHTML = `<img src="${cached}" alt="">`;
          continue;
        }
        const dataUrl = await _captureVideoThumb(job.sid, job.eid, job.key);
        if (dataUrl) {
          while (videoThumbCache.size >= 120) {
            videoThumbCache.delete(videoThumbCache.keys().next().value);
          }
          videoThumbCache.set(job.key, dataUrl);
          if (job.el.isConnected) {
            job.el.innerHTML = `<img src="${dataUrl}" alt="">`;
          }
        }
      }
    } finally {
      _videoThumbBusy = false;
    }
  }

  function hydrateVideoThumbs(container) {
    if (_videoThumbObs) {
      try { _videoThumbObs.disconnect(); } catch (_) {}
      _videoThumbObs = null;
    }
    if (!container || !state.boot || !state.boot.media_base) return;
    const nodes = container.querySelectorAll("[data-vthumb-sid][data-vthumb-eid]");
    if (!nodes.length) return;
    const enqueue = (el) => {
      const sid = el.getAttribute("data-vthumb-sid");
      const eid = el.getAttribute("data-vthumb-eid");
      if (!sid || !eid) return;
      const key = `${sid}:${eid}`;
      if (videoThumbCache.has(key)) {
        const cached = videoThumbCache.get(key);
        if (cached) el.innerHTML = `<img src="${cached}" alt="">`;
        return;
      }
      if (!_videoThumbQueue.some((j) => j.el === el)) {
        _videoThumbQueue.push({ el, sid, eid, key });
      }
      _drainVideoThumbQueue();
    };
    if (typeof IntersectionObserver !== "function") {
      for (const el of nodes) enqueue(el);
      return;
    }
    _videoThumbObs = new IntersectionObserver((entries, obs) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        obs.unobserve(entry.target);
        enqueue(entry.target);
      }
    }, { rootMargin: "120px" });
    for (const el of nodes) {
      const sid = el.getAttribute("data-vthumb-sid");
      const eid = el.getAttribute("data-vthumb-eid");
      const key = `${sid}:${eid}`;
      if (videoThumbCache.has(key)) {
        const cached = videoThumbCache.get(key);
        if (cached) el.innerHTML = `<img src="${cached}" alt="">`;
      } else {
        _videoThumbObs.observe(el);
      }
    }
  }

  function evictMediaCache(keepKeys, maxCount) {
    for (const [key, rec] of [...mediaCache.entries()]) {
      if (mediaCache.size <= maxCount && keepKeys.has(key)) continue;
      if (!keepKeys.has(key)) {
        if (rec && rec.blobUrl) {
          try { URL.revokeObjectURL(rec.blobUrl); } catch (_) {}
        }
        mediaCache.delete(key);
      }
    }
    while (mediaCache.size > maxCount) {
      const oldestKey = mediaCache.keys().next().value;
      const rec = mediaCache.get(oldestKey);
      if (rec && rec.blobUrl) {
        try { URL.revokeObjectURL(rec.blobUrl); } catch (_) {}
      }
      mediaCache.delete(oldestKey);
    }
  }

  function scheduleMediaPreload(vs) {
    if (!vs || !state.boot || !state.boot.media_base) return;
    const settings = state.boot.settings || {};
    if (settings.media_preload_enabled === false) {
      clearMediaCache();
      return;
    }
    const maxCount = Math.max(1, Math.min(12, Number(settings.media_preload_count ?? 3)));
    const curEnt = vs.items[vs.idx];
    const keepKeys = new Set();
    if (curEnt) keepKeys.add(`${vs.sid}:${curEnt.id}`);

    const targets = [];
    for (let dist = 1; targets.length < maxCount && (vs.idx + dist < vs.items.length || vs.idx - dist >= 0); dist++) {
      for (const ni of [vs.idx + dist, vs.idx - dist]) {
        if (targets.length >= maxCount) break;
        if (ni < 0 || ni >= vs.items.length) continue;
        const cand = vs.items[ni];
        if (!cand || (cand.kind !== "image" && cand.kind !== "audio" && cand.kind !== "video")) continue;
        const key = `${vs.sid}:${cand.id}`;
        if (!keepKeys.has(key)) {
          keepKeys.add(key);
          targets.push({ ent: cand, key });
        }
      }
    }

    state.activeMediaKeepKeys = keepKeys;
    evictMediaCache(keepKeys, maxCount);

    for (const { ent, key } of targets) {
      if (mediaCache.has(key) || mediaInflight.has(key)) continue;
      const url = `${state.boot.media_base}/media/${vs.sid}/${ent.id}`;
      mediaInflight.add(key);

      if (ent.kind === "video" && Number(ent.size || 0) > 48 * 1024 * 1024) {
        // Large video: warm backend decryption chunk cache without blowing up browser Blob RAM
        fetch(url, { headers: { Range: "bytes=0-2097151" } })
          .then((r) => r.arrayBuffer().catch(() => null))
          .catch(() => {})
          .finally(() => mediaInflight.delete(key));
        continue;
      }

      fetch(url)
        .then((r) => (r.ok ? r.blob() : null))
        .then((blob) => {
          if (!blob) return;
          const stillWanted = (state.boot?.settings?.media_preload_enabled !== false) && state.activeMediaKeepKeys.has(key);
          if (!stillWanted) return;
          const blobUrl = URL.createObjectURL(blob);
          const rec = { blobUrl, img: null, kind: ent.kind, bytes: blob.size };
          if (ent.kind === "image") {
            const img = new Image();
            img.src = blobUrl;
            if (img.decode) img.decode().catch(() => {});
            rec.img = img;
          }
          mediaCache.set(key, rec);
          evictMediaCache(state.activeMediaKeepKeys, maxCount);
        })
        .catch(() => {})
        .finally(() => mediaInflight.delete(key));
    }
  }

  const $ = (sel, root = document) => root.querySelector(sel);
  const esc = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const T = (k, vars) => {
    let s = state.i18n[k] ?? k;
    if (vars) {
      for (const [vk, vv] of Object.entries(vars)) s = s.replaceAll(`{${vk}}`, String(vv));
    }
    return s;
  };
  const api = () => window.pywebview && window.pywebview.api;

  function toast(msg, kind = "info") {
    const root = $("#toast-root");
    const el = document.createElement("div");
    el.className = `toast ${kind === "ok" ? "ok" : kind === "err" ? "err" : ""}`;
    el.innerHTML = `${kind === "ok" ? ICONS.check : kind === "err" ? ICONS.close : ICONS.vault}<span>${esc(msg)}</span>`;
    root.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transform = "translateY(8px)";
      el.style.transition = "all 0.2s ease";
      setTimeout(() => el.remove(), 220);
    }, 3000);
  }

  async function safeCall(fn, fallbackMsg = null) {
    try {
      return await fn();
    } catch (err) {
      const msg = (err && err.message) ? err.message : String(err || fallbackMsg || T("error"));
      toast(`${T("error")}: ${msg}`, "err");
      return null;
    }
  }

  function applyLanguageMeta(lang) {
    const l = lang || "en";
    document.documentElement.lang = l;
    document.documentElement.dir = l === "fa" ? "rtl" : "ltr";
  }

  const MAIN_THEME_KEYS = ["dark", "light"];
  const SPECIAL_THEME_KEYS = ["hacker", "sakura", "lunar", "bozkir"];
  const ACCENT_PRESETS = [
    "#3b82f6", "#6366f1", "#8b5cf6", "#ec4899",
    "#ef4444", "#f97316", "#eab308", "#10b981",
  ];

  function _hexToRgb(hex) {
    const h = String(hex || "").replace("#", "");
    if (!/^[0-9a-fA-F]{6}$/.test(h)) return null;
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }
  function _rgbToHex(r, g, b) {
    const c = (n) => Math.max(0, Math.min(255, Math.round(n))).toString(16).padStart(2, "0");
    return `#${c(r)}${c(g)}${c(b)}`;
  }
  function _mixHex(hex, targetHex, amt) {
    const a = _hexToRgb(hex), b = _hexToRgb(targetHex);
    if (!a || !b) return hex;
    return _rgbToHex(a[0] + (b[0] - a[0]) * amt, a[1] + (b[1] - a[1]) * amt, a[2] + (b[2] - a[2]) * amt);
  }
  function _accentContrast(hex) {
    const rgb = _hexToRgb(hex);
    if (!rgb) return "#ffffff";
    const lum = (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255;
    return lum > 0.62 ? "#09090b" : "#ffffff";
  }

  function _effectivePalette(themeKey) {
    const isSpecial = SPECIAL_THEME_KEYS.includes(themeKey);
    const base = (isSpecial && state.specialThemeMode === "light" && state.themesLight[themeKey])
      ? state.themesLight[themeKey]
      : (state.themes[themeKey] || state.themes.dark);
    if (!base) return null;
    const t = { ...base };
    if (MAIN_THEME_KEYS.includes(themeKey) && /^#[0-9a-fA-F]{6}$/.test(state.mainAccent || "")) {
      const ac = state.mainAccent.toLowerCase();
      t.accent = ac;
      t.accent_fg = _accentContrast(ac);
      t.accent_hover = _mixHex(ac, t.is_dark === false ? "#000000" : "#ffffff", 0.14);
      t.accent_press = _mixHex(ac, "#000000", 0.18);
      t.sel = _mixHex(t.bg, ac, t.is_dark === false ? 0.16 : 0.28);
    }
    return t;
  }

  function applyTheme(themeKey) {
    const t = _effectivePalette(themeKey);
    if (!t) return;
    state.theme = themeKey;
    document.body.setAttribute("data-theme", themeKey);
    document.body.setAttribute("data-theme-mode", t.is_dark === false ? "light" : "dark");
    const r = document.documentElement.style;
    const map = {
      "--bg": t.bg, "--panel": t.panel, "--card": t.card, "--field": t.field,
      "--border": t.border, "--hover": t.hover, "--fg": t.fg, "--dim": t.dim,
      "--sel": t.sel, "--accent": t.accent, "--accent-fg": t.accent_fg,
      "--accent-hover": t.accent_hover, "--accent-press": t.accent_press,
      "--red": t.red, "--yellow": t.yellow, "--green": t.green, "--media-bg": t.media_bg || t.bg,
    };
    for (const [k, v] of Object.entries(map)) {
      if (v) r.setProperty(k, v);
    }
    for (const dot of document.querySelectorAll(".theme-dot")) {
      dot.classList.toggle("active", dot.getAttribute("data-qtheme") === themeKey);
    }
  }

  function applyScale(pct) {
    const clamped = Math.max(75, Math.min(175, Number(pct) || 100));
    document.documentElement.style.fontSize = `${(14 * clamped) / 100}px`;
  }

  // ---- Custom In-App Modals (Zero browser popups: no alert/confirm/prompt) ----
  function openModal({ title, bodyHtml, footHtml, wide = false, onMount, onClose }) {
    if (state.activeModalCleanup) {
      try { state.activeModalCleanup(); } catch (_) {}
      state.activeModalCleanup = null;
    }
    const prevFocus = document.activeElement;
    const root = $("#modal-root");
    root.innerHTML = `
      <div class="modal-box ${wide ? "wide" : ""}" role="dialog" aria-modal="true" aria-labelledby="m-title">
        <div class="modal-head">
          <span id="m-title">${esc(title)}</span>
          <button class="icon-btn icon-btn-xs" id="m-close-x" type="button" aria-label="Close">${ICONS.close}</button>
        </div>
        <div class="modal-body">${bodyHtml}</div>
        ${footHtml ? `<div class="modal-foot">${footHtml}</div>` : ""}
      </div>
    `;
    root.classList.remove("hidden");
    const box = $(".modal-box", root);
    const FOCUSABLE_SEL = 'button:not([disabled]), [href], input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
    let closed = false;
    const onKey = (ev) => {
      if (ev.key === "Escape") {
        close(null);
        return;
      }
      if (ev.key === "Tab") {
        const focusables = [...box.querySelectorAll(FOCUSABLE_SEL)].filter(
          (el) => el.offsetParent !== null || el === document.activeElement
        );
        if (!focusables.length) {
          ev.preventDefault();
          return;
        }
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (ev.shiftKey) {
          if (document.activeElement === first || !box.contains(document.activeElement)) {
            ev.preventDefault();
            last.focus();
          }
        } else if (document.activeElement === last || !box.contains(document.activeElement)) {
          ev.preventDefault();
          first.focus();
        }
      }
    };
    const cleanup = () => {
      document.removeEventListener("keydown", onKey);
      if (state.activeModalCleanup === cleanup) state.activeModalCleanup = null;
    };
    const restoreFocus = () => {
      if (prevFocus && typeof prevFocus.focus === "function" && prevFocus.isConnected) {
        try { prevFocus.focus(); } catch (_) {}
      }
    };
    const close = (val) => {
      if (closed) return;
      closed = true;
      cleanup();
      root.classList.add("hidden");
      root.innerHTML = "";
      requestAnimationFrame(() => {
        if (root.classList.contains("hidden")) restoreFocus();
      });
      if (onClose) onClose(val);
    };
    state.activeModalCleanup = () => {
      if (closed) return;
      closed = true;
      cleanup();
      if (onClose) onClose(null);
    };
    document.addEventListener("keydown", onKey);
    $("#m-close-x", box).onclick = () => close(null);
    if (onMount) onMount(box, close);
    if (!box.contains(document.activeElement)) {
      const firstFocusable = box.querySelector(FOCUSABLE_SEL);
      if (firstFocusable) firstFocusable.focus();
    }
    return close;
  }

  function showNotice(title, message) {
    return new Promise((resolve) => {
      openModal({
        title,
        bodyHtml: `<p style="white-space:pre-wrap; word-break:break-word; color:var(--fg);">${esc(message)}</p>`,
        footHtml: `<button class="btn btn-primary" id="m-ok" type="button">${esc(T("ok"))}</button>`,
        onMount: (box, close) => {
          const okBtn = $("#m-ok", box);
          okBtn.onclick = () => close(true);
          okBtn.focus();
        },
        onClose: () => resolve(true),
      });
    });
  }

  function showQuestion(title, message, { confirmText, cancelText, danger = false } = {}) {
    return new Promise((resolve) => {
      let settled = false;
      openModal({
        title,
        bodyHtml: `<p style="white-space:pre-wrap; word-break:break-word;">${esc(message)}</p>`,
        footHtml: `
          <button class="btn" id="m-cancel" type="button">${esc(cancelText || T("cancel"))}</button>
          <button class="btn ${danger ? "btn-danger" : "btn-primary"}" id="m-yes" type="button">${esc(confirmText || T("ok"))}</button>
        `,
        onMount: (box, close) => {
          $("#m-cancel", box).onclick = () => { settled = true; close(false); resolve(false); };
          $("#m-yes", box).onclick = () => { settled = true; close(true); resolve(true); };
          $("#m-yes", box).focus();
        },
        onClose: () => { if (!settled) resolve(false); },
      });
    });
  }

  function showInputModal(title, label, defaultVal = "") {
    return new Promise((resolve) => {
      let settled = false;
      openModal({
        title,
        bodyHtml: `
          <label class="form-label" style="display:block; margin-bottom:7px;">${esc(label)}</label>
          <input class="input" id="m-inp" value="${esc(defaultVal)}" />
        `,
        footHtml: `
          <button class="btn" id="m-cancel" type="button">${esc(T("cancel"))}</button>
          <button class="btn btn-primary" id="m-ok" type="button">${esc(T("ok"))}</button>
        `,
        onMount: (box, close) => {
          const inp = $("#m-inp", box);
          const submit = () => { settled = true; const v = inp.value; close(v); resolve(v); };
          $("#m-cancel", box).onclick = () => { settled = true; close(null); resolve(null); };
          $("#m-ok", box).onclick = submit;
          inp.addEventListener("keydown", (e) => {
            if (e.key === "Enter") { e.preventDefault(); e.stopPropagation(); submit(); }
          });
          inp.focus();
          inp.select();
        },
        onClose: () => { if (!settled) resolve(null); },
      });
    });
  }

  function renderPwGenRow(prefix) {
    return `
      <div class="pw-gen-row">
        <select class="select pw-gen-len" id="${prefix}-pw-len" aria-label="Length">
          <option value="16">16</option>
          <option value="20" selected>20</option>
          <option value="24">24</option>
          <option value="32">32</option>
        </select>
        <button class="btn btn-sm" id="${prefix}-pw-gen" type="button">${ICONS.key}<span>${esc(T("gen_pw"))}</span></button>
        <button class="btn btn-sm" id="${prefix}-pw-copy" type="button">${ICONS.copy}<span>${esc(T("copy"))}</span></button>
      </div>
    `;
  }

  function bindPwGenControls(box, prefix, { pw1, pw2, showChk, bar, lvlEl, errEl }) {
    const lenSel = $(`#${prefix}-pw-len`, box);
    const genBtn = $(`#${prefix}-pw-gen`, box);
    const copyBtn = $(`#${prefix}-pw-copy`, box);
    const cols = ["#f87171", "#ff8040", "#fbbf24", "#8cd964", "#34d399"];
    if (genBtn) {
      genBtn.onclick = async () => {
        try {
          const n = lenSel ? (Number(lenSel.value) || 20) : 20;
          const res = await api().generate_password(n);
          if (!box.isConnected || !res || !res.ok) return;
          pw1.value = res.password;
          if (pw2) pw2.value = res.password;
          if (showChk) {
            showChk.checked = true;
            pw1.type = "text";
            if (pw2) pw2.type = "text";
          }
          if (bar) {
            bar.style.width = `${Math.min(100, (res.level + 1) * 20)}%`;
            bar.style.backgroundColor = cols[res.level] || cols[0];
          }
          if (lvlEl) {
            lvlEl.textContent = `${T("strength")}: ${res.label} (${res.bits} bits)`;
          }
          if (errEl) errEl.textContent = "";
        } catch (err) {
          if (errEl) errEl.textContent = String(err || T("error"));
        }
      };
    }
    if (copyBtn) {
      copyBtn.onclick = async () => {
        if (!pw1.value) {
          if (errEl) errEl.textContent = T("pw_empty");
          return;
        }
        try {
          const r = await api().copy_to_clipboard(pw1.value, true);
          if (r && r.ok) {
            toast(T("copied"), "ok");
            return;
          }
        } catch (_) {}
        try {
          await navigator.clipboard.writeText(pw1.value);
          toast(T("copied"), "ok");
        } catch (_) {
          toast(T("clip_unavail"), "warn");
        }
      };
    }
  }

  function showPasswordModal({ title, confirm = false, showHint = false, hintText = "", requireOld = false } = {}) {
    return new Promise((resolve) => {
      let settled = false;
      let strengthTimer = null;
      let reqSeq = 0;
      const bodyHtml = `
        ${hintText ? `<div class="card" style="padding:10px 12px; margin-bottom:12px;"><span style="color:var(--dim); font-size:0.84rem;">${esc(T("pw_hint"))}</span> <strong>${esc(hintText)}</strong></div>` : ""}
        ${requireOld ? `
          <div style="margin-bottom:11px;">
            <label class="form-label" style="display:block; margin-bottom:5px;">${esc(T("old_pw"))}</label>
            <input type="password" class="input" id="m-pw-old" />
          </div>` : ""}
        <div style="margin-bottom:11px;">
          <label class="form-label" style="display:block; margin-bottom:5px;">${esc(confirm && requireOld ? T("new_pw") : T("password"))}</label>
          <input type="password" class="input" id="m-pw1" />
          ${confirm ? `
            <div class="pw-strength-track"><div class="pw-strength-fill" id="m-pw-bar"></div></div>
            <div style="font-size:0.78rem; color:var(--dim); margin-top:5px;" id="m-pw-lvl">${esc(T("strength"))}: -</div>
            ${renderPwGenRow("m")}
          ` : ""}
        </div>
        ${confirm ? `
          <div style="margin-bottom:11px;">
            <label class="form-label" style="display:block; margin-bottom:5px;">${esc(T("password2"))}</label>
            <input type="password" class="input" id="m-pw2" />
          </div>` : ""}
        ${showHint ? `
          <div style="margin-bottom:11px;">
            <label class="form-label" style="display:block; margin-bottom:5px;">${esc(T("pw_hint_opt"))}</label>
            <input type="text" class="input" id="m-hint" />
          </div>` : ""}
        <label class="check-label" style="margin-top:4px;">
          <input type="checkbox" id="m-show-pw" /> <span>${esc(T("show_pw"))}</span>
        </label>
        ${confirm ? `<div style="margin-top:10px; font-size:0.8rem; color:var(--yellow);">${esc(T("pw_warn"))}</div>` : ""}
        <div id="m-pw-err" style="margin-top:8px; color:var(--red); font-size:0.84rem;"></div>
      `;
      openModal({
        title: title || T("password"),
        bodyHtml,
        footHtml: `
          <button class="btn" id="m-cancel" type="button">${esc(T("cancel"))}</button>
          <button class="btn btn-primary" id="m-ok" type="button">${esc(T("ok"))}</button>
        `,
        onMount: (box, close) => {
          const pw1 = $("#m-pw1", box);
          const pw2 = $("#m-pw2", box);
          const pwOld = $("#m-pw-old", box);
          const errEl = $("#m-pw-err", box);
          $("#m-show-pw", box).onchange = (e) => {
            const t = e.target.checked ? "text" : "password";
            pw1.type = t;
            if (pw2) pw2.type = t;
            if (pwOld) pwOld.type = t;
          };
          if (confirm) {
            const bar = $("#m-pw-bar", box);
            const lvlEl = $("#m-pw-lvl", box);
            const cols = ["#f87171", "#ff8040", "#fbbf24", "#8cd964", "#34d399"];
            bindPwGenControls(box, "m", { pw1, pw2, showChk: $("#m-show-pw", box), bar, lvlEl, errEl });
            pw1.addEventListener("input", () => {
              if (strengthTimer) clearTimeout(strengthTimer);
              const val = pw1.value;
              const seq = ++reqSeq;
              strengthTimer = setTimeout(async () => {
                try {
                  const res = await api().check_password_strength(val);
                  if (seq !== reqSeq || !box.isConnected || !res) return;
                  bar.style.width = `${Math.min(100, (res.level + 1) * 20)}%`;
                  bar.style.backgroundColor = cols[res.level] || cols[0];
                  lvlEl.textContent = `${T("strength")}: ${res.label} (${res.bits} bits)`;
                } catch (_) {}
              }, 150);
            });
          }
          const submit = () => {
            if (!pw1.value) { errEl.textContent = T("pw_empty"); return; }
            if (confirm && pw1.value !== pw2.value) { errEl.textContent = T("pw_mismatch"); return; }
            settled = true;
            const out = {
              password: pw1.value,
              oldPassword: pwOld ? pwOld.value : "",
              hint: $("#m-hint", box) ? $("#m-hint", box).value : "",
            };
            close(out);
            resolve(out);
          };
          $("#m-cancel", box).onclick = () => { settled = true; close(null); resolve(null); };
          $("#m-ok", box).onclick = submit;
          box.addEventListener("keydown", (e) => {
            if (e.key === "Enter") { e.preventDefault(); e.stopPropagation(); submit(); }
          });
          (pwOld || pw1).focus();
        },
        onClose: () => {
          if (strengthTimer) { clearTimeout(strengthTimer); strengthTimer = null; }
          reqSeq++;
          if (!settled) resolve(null);
        },
      });
    });
  }

  function runTaskModal(title, taskId) {
    return new Promise((resolve) => {
      let timer = null;
      let doneFlag = false;
      state.taskModalOpenCount++;
      openModal({
        title,
        bodyHtml: `
          <div id="m-task-lbl" style="font-size:0.88rem; margin-bottom:10px; color:var(--dim); overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">...</div>
          <div class="progress-track"><div class="progress-fill" id="m-task-bar"></div></div>
          <div id="m-task-pct" style="font-size:0.82rem; color:var(--dim); margin-top:7px; text-align:right;">0%</div>
        `,
        footHtml: `<button class="btn btn-danger" id="m-task-cancel" type="button">${esc(T("cancel"))}</button>`,
        onMount: (box, close) => {
          $("#m-task-cancel", box).onclick = async () => { await api().cancel_task(taskId); };
          const tick = async () => {
            if (doneFlag) return;
            const st = await api().poll_task(taskId);
            const lblEl = $("#m-task-lbl", box);
            const barEl = $("#m-task-bar", box);
            const pctEl = $("#m-task-pct", box);
            if (lblEl) lblEl.textContent = st.label || title;
            if (barEl) barEl.style.width = `${st.pct || 0}%`;
            if (pctEl) pctEl.textContent = `${st.pct || 0}%`;
            if (st.status === "running") {
              timer = setTimeout(tick, 110);
            } else {
              doneFlag = true;
              close(st);
              resolve(st);
            }
          };
          tick();
        },
        onClose: () => {
          state.taskModalOpenCount = Math.max(0, state.taskModalOpenCount - 1);
          if (timer) clearTimeout(timer);
          if (!doneFlag) {
            doneFlag = true;
            api().cancel_task(taskId).catch(() => {});
            resolve({ status: "cancelled" });
          }
        },
      });
    });
  }

  // ---- Tab, Navigation History & Session Management ----
  function updateNavButtons() {
    const b = $("#hdr-nav-back");
    const f = $("#hdr-nav-fwd");
    if (b) {
      b.disabled = state.nav.busy || state.nav.idx <= 0;
      b.title = `${T("nav_back")} (Alt+← / Mouse4)`;
    }
    if (f) {
      f.disabled = state.nav.busy || state.nav.idx < 0 || state.nav.idx >= state.nav.stack.length - 1;
      f.title = `${T("nav_forward")} (Alt+→ / Mouse5)`;
    }
  }

  function snapshotForTab(tabId) {
    const tab = state.tabs.find((t) => t.id === tabId);
    if (!tab) return null;
    if (tab.kind === "explorer") {
      const es = state.explorerState[tab.id];
      return {
        kind: "explorer",
        sid: tab.sid,
        vaultPath: es?.session?.path || "",
        cwd: es?.cwd || "",
      };
    }
    if (tab.kind === "viewer") {
      const vs = state.viewerState[tab.id];
      const ent = vs?.items?.[vs.idx];
      const expTab = state.tabs.find((t) => t.kind === "explorer" && t.sid === tab.sid);
      const expState = expTab ? state.explorerState[expTab.id] : null;
      return {
        kind: "viewer",
        sid: tab.sid,
        vaultPath: vs?.vaultPath || expState?.session?.path || "",
        cwd: vs?.cwd ?? expState?.cwd ?? "",
        entryId: ent ? ent.id : 0,
        entryPath: ent ? ent.path : "",
      };
    }
    return { kind: tab.kind };
  }

  function sameNavSnapshot(a, b) {
    if (!a || !b || a.kind !== b.kind) return false;
    if (a.kind === "explorer") {
      return (a.vaultPath || "").toLowerCase() === (b.vaultPath || "").toLowerCase() && (a.cwd || "") === (b.cwd || "");
    }
    if (a.kind === "viewer") {
      return (a.vaultPath || "").toLowerCase() === (b.vaultPath || "").toLowerCase() && (a.entryPath || "") === (b.entryPath || "");
    }
    return true;
  }

  function pushHistory(snap) {
    if (!snap || state.nav.busy) return;
    const cur = state.nav.stack[state.nav.idx];
    if (sameNavSnapshot(cur, snap)) return;
    if (state.nav.idx < state.nav.stack.length - 1) {
      state.nav.stack = state.nav.stack.slice(0, state.nav.idx + 1);
    }
    state.nav.stack.push(snap);
    if (state.nav.stack.length > 80) {
      state.nav.stack.shift();
    }
    state.nav.idx = state.nav.stack.length - 1;
    updateNavButtons();
  }

  async function navigateHistory(delta) {
    if (state.nav.busy) return;
    const nextIdx = state.nav.idx + delta;
    if (nextIdx < 0 || nextIdx >= state.nav.stack.length) return;
    const target = state.nav.stack[nextIdx];
    if (!target) return;

    if (state.isTrueFullscreen) await setTrueFullscreen(false);
    state.nav.busy = true;
    updateNavButtons();
    try {
      if (target.kind === "home") {
        selectTab("home", { skipNavPush: true });
        state.nav.idx = nextIdx;
        return;
      }
      if (target.kind === "vault_mgr" || target.kind === "p2p" || target.kind === "recovery" || target.kind === "settings") {
        const titleMap = { vault_mgr: "vault_mgr", p2p: "p2p_share", recovery: "rec_btn_short", settings: "settings" };
        openSingletonTab(target.kind, titleMap[target.kind], { skipNavPush: true });
        state.nav.idx = nextIdx;
        return;
      }

      if (target.kind === "explorer" || target.kind === "viewer") {
        let expTab = state.tabs.find((t) => {
          if (t.kind !== "explorer") return false;
          const es = state.explorerState[t.id];
          if (target.vaultPath && es?.session?.path) {
            return es.session.path.toLowerCase() === target.vaultPath.toLowerCase();
          }
          return t.sid === target.sid;
        });

        if (!expTab) {
          if (!target.vaultPath) {
            toast(T("not_vault"), "err");
            return;
          }
          const sess = await flowOpenVaultPath(target.vaultPath, { skipNavPush: true });
          if (!sess) {
            // User cancelled password dialog or wrong password aborted -> keep current history position
            return;
          }
          const vpLow = (sess.path || target.vaultPath).toLowerCase();
          for (const item of state.nav.stack) {
            if ((item.vaultPath || "").toLowerCase() === vpLow) {
              item.sid = sess.sid;
            }
          }
          target.sid = sess.sid;
          expTab = state.tabs.find((t) => t.kind === "explorer" && t.sid === sess.sid);
        }

        if (!expTab) return;
        const es = state.explorerState[expTab.id];
        es.cwd = target.cwd || "";
        es.search = "";
        es.selected.clear();

        if (target.kind === "explorer") {
          selectTab(expTab.id, { skipNavPush: true });
          state.nav.idx = nextIdx;
          return;
        }

        // Restoring Viewer target
        await loadExplorerData(expTab.id);
        const existingViewer = state.tabs.find((t) => t.kind === "viewer" && t.sid === expTab.sid);
        let items = es.items || [];
        let fIdx = items.findIndex((x) => !x.is_dir && x.path === target.entryPath);
        if (fIdx < 0 && target.entryId) {
          fIdx = items.findIndex((x) => !x.is_dir && x.id === target.entryId);
        }
        if (fIdx < 0) {
          // Entry may not be in current items (e.g., locked/modified) -> open explorer cwd instead
          selectTab(expTab.id, { skipNavPush: true });
          state.nav.idx = nextIdx;
          return;
        }
        if (existingViewer) {
          const vs = state.viewerState[existingViewer.id];
          vs.items = items.filter((it) => !it.is_dir);
          vs.idx = Math.max(0, vs.items.findIndex((x) => x.path === items[fIdx].path));
          vs.cwd = es.cwd;
          vs.vaultPath = es.session.path;
          vs.zoom = 1.0; vs.rot = 0; vs.panX = 0; vs.panY = 0; vs.pdfPage = 0; vs.pdfPages = 0; vs.pdfPw = "";
          await selectTab(existingViewer.id, { skipNavPush: true });
        } else {
          openViewerTab(expTab.sid, items, fIdx, { skipNavPush: true });
        }
        state.nav.idx = nextIdx;
      }
    } finally {
      state.nav.busy = false;
      updateNavButtons();
    }
  }

  function initTabs() {
    state.tabs = [{ id: "home", kind: "home", title: T("home_tab"), titleKey: "home_tab", closable: false }];
    state.activeTabId = "home";
    state.nav = { stack: [{ kind: "home" }], idx: 0, busy: false };
    updateNavButtons();
  }

  function openSingletonTab(kind, titleKey, opts = {}) {
    let tab = state.tabs.find((t) => t.kind === kind);
    if (!tab) {
      tab = { id: kind, kind, title: T(titleKey), titleKey, closable: true };
      state.tabs.push(tab);
    }
    selectTab(tab.id, opts);
  }

  function openExplorerTab(session, initialCwd = "", opts = {}) {
    let tab = state.tabs.find((t) => t.kind === "explorer" && t.sid === session.sid);
    if (!tab) {
      const id = `exp_${session.sid}`;
      tab = { id, kind: "explorer", sid: session.sid, title: session.name, closable: true };
      state.tabs.push(tab);
      state.explorerState[id] = {
        sid: session.sid,
        cwd: initialCwd || "",
        search: "",
        tree: [""],
        items: [],
        selected: new Set(),
        lastSelectedIdx: -1,
        sortKey: state.boot.settings.sort_key || "name",
        sortRev: !!state.boot.settings.sort_rev,
        dirsFirst: state.boot.settings.dirs_first !== false,
        viewMode: state.boot.settings.view_mode || "list",
        gridSize: state.boot.settings.grid_size || "medium",
        session,
      };
    }
    selectTab(tab.id, opts);
  }

  async function openNestedArchiveFlow(parentSid, ent) {
    const existingTab = state.tabs.find((t) => {
      if (t.kind !== "explorer") return false;
      const es = state.explorerState[t.id];
      return es && es.session && es.session.parent_sid === parentSid && es.session.name === ent.name;
    });
    if (existingTab) {
      await selectTab(existingTab.id);
      return;
    }
    const promptAndOpen = async (hintText) => {
      while (true) {
        const res = await showPasswordModal({ title: `${T("open_vault")} — ${ent.name}`, hintText });
        if (!res) return;
        const openRes = await api().open_nested_archive(parentSid, ent.id, res.password);
        if (openRes.ok) {
          openExplorerTab(openRes.session, "");
          return;
        }
        if (openRes.wrong_password) {
          await showNotice(T("open_vault"), T("wrong_pw"));
          continue;
        }
        await showNotice(T("open_vault"), openRes.error || T("corrupt"));
        return;
      }
    };
    const openRes = await api().open_nested_archive(parentSid, ent.id, null);
    if (openRes.ok) {
      openExplorerTab(openRes.session, "");
      return;
    }
    if (openRes.need_password) {
      await promptAndOpen(openRes.hint || "");
      return;
    }
    await showNotice(T("open_vault"), openRes.error || T("corrupt"));
  }

  async function openMediaEntry(sid, items, idx, opts = {}) {
    const target = items[idx];
    if (target && target.kind === "archive") {
      await openNestedArchiveFlow(sid, target);
      return;
    }
    const fileItems = items.filter((it) => !it.is_dir && it.kind !== "archive");
    if (!fileItems.length) return;
    const fIdx = Math.max(0, fileItems.findIndex((x) => x.id === target.id));
    const mode = (state.boot && state.boot.settings && state.boot.settings.viewer_open_mode) || "tab";

    if (mode === "window" && !state.viewerWinId && !opts.forceTab) {
      const res = await api().open_media_window(sid, fileItems, fIdx, fileItems[fIdx].name);
      if (!res || !res.ok) {
        toast((res && res.error) || "Window error", "err");
        return;
      }
      if (res.browser_popup && res.url) {
        const pop = window.open(res.url, "_blank", "width=1080,height=720");
        if (!pop) {
          return openMediaEntry(sid, items, idx, { ...opts, forceTab: true });
        }
      }
      return;
    }

    if (mode === "inline" && !state.viewerWinId && !opts.forceTab) {
      const expTab = state.tabs.find((t) => t.kind === "explorer" && t.sid === sid);
      const expState = expTab ? state.explorerState[expTab.id] : null;
      state.inlineViewer = {
        sid,
        vaultPath: expState?.session?.path || "",
        cwd: expState?.cwd || "",
        items: fileItems,
        idx: fIdx,
        zoom: 1.0,
        rot: 0,
        panX: 0,
        panY: 0,
        pdfPages: 0,
        pdfPage: 0,
        pdfScale: 1.5,
        pdfPw: "",
        textVal: "",
        textReadOnly: true,
      };
      const ws = $("#workspace");
      let ov = $("#inline-viewer-overlay", ws);
      if (!ov) {
        ov = document.createElement("div");
        ov.id = "inline-viewer-overlay";
        ov.className = "inline-viewer-overlay";
        ws.appendChild(ov);
      }
      const fakeTab = { id: "__inline__", kind: "viewer", sid, title: fileItems[fIdx].name, closable: true };
      renderViewer(ov, fakeTab, { isInline: true });
      return;
    }

    openViewerTab(sid, items, idx, opts);
  }

  async function closeInlineViewer(sidFilter = null) {
    if (!state.inlineViewer) return;
    if (sidFilter && state.inlineViewer.sid !== sidFilter) return;
    if (state.isTrueFullscreen) await setTrueFullscreen(false);
    cleanupActiveViewer();
    state.inlineViewer = null;
    const ov = $("#inline-viewer-overlay");
    if (ov) ov.remove();
  }

  function openViewerTab(sid, items, idx, opts = {}) {
    const fileItems = items.filter((it) => !it.is_dir);
    if (!fileItems.length) return;
    const target = items[idx];
    const fIdx = Math.max(0, fileItems.findIndex((x) => x.id === target.id));
    const expTab = state.tabs.find((t) => t.kind === "explorer" && t.sid === sid);
    const expState = expTab ? state.explorerState[expTab.id] : null;
    const id = `view_${sid}_${Date.now()}`;
    const tab = { id, kind: "viewer", sid, title: fileItems[fIdx].name, closable: true };
    state.tabs.push(tab);
    state.viewerState[id] = {
      sid,
      vaultPath: expState?.session?.path || "",
      cwd: expState?.cwd || "",
      items: fileItems,
      idx: fIdx,
      zoom: 1.0,
      rot: 0,
      panX: 0,
      panY: 0,
      pdfPages: 0,
      pdfPage: 0,
      pdfScale: 1.5,
      pdfPw: "",
      textVal: "",
      textReadOnly: true,
    };
    selectTab(id, opts);
  }

  async function selectTab(id, opts = {}) {
    if (state.isTrueFullscreen) await setTrueFullscreen(false);
    if (state.inlineViewer) await closeInlineViewer();
    state.activeTabId = id;
    if (!opts.skipNavPush) {
      pushHistory(snapshotForTab(id));
    }
    renderChrome();
    renderWorkspace();
    updateNavButtons();
  }

  async function closeTab(id) {
    const idx = state.tabs.findIndex((t) => t.id === id);
    if (idx < 0 || !state.tabs[idx].closable) return;
    const tab = state.tabs[idx];
    if (state.isTrueFullscreen && (tab.kind === "viewer" || tab.kind === "explorer")) {
      await setTrueFullscreen(false);
    }
    if (tab.kind === "explorer") {
      const childExpIds = state.tabs
        .filter((t) => t.kind === "explorer" && t.id !== id && state.explorerState[t.id]?.session?.parent_sid === tab.sid)
        .map((t) => t.id);
      const childSids = childExpIds.map((cid) => state.explorerState[cid]?.sid).filter(Boolean);
      const allSids = new Set([tab.sid, ...childSids]);
      for (const s of allSids) {
        await closeInlineViewer(s);
        clearMediaCache(s);
      }
      await api().close_session(tab.sid);
      delete state.explorerState[id];
      for (const cid of childExpIds) delete state.explorerState[cid];
      for (const t of state.tabs) {
        if (t.kind === "viewer" && allSids.has(t.sid)) {
          destroyBgViewer(t.id);
          delete state.viewerState[t.id];
        }
      }
      state.tabs = state.tabs.filter((t) => !(
        (t.kind === "viewer" && allSids.has(t.sid)) ||
        childExpIds.includes(t.id)
      ));
    } else if (tab.kind === "viewer") {
      destroyBgViewer(id);
      delete state.viewerState[id];
      const otherViewerSameSid = state.tabs.some((t) => t.id !== id && t.kind === "viewer" && t.sid === tab.sid)
        || (state.inlineViewer && state.inlineViewer.sid === tab.sid);
      if (!otherViewerSameSid) clearMediaCache(tab.sid);
    }
    const curIdx = state.tabs.findIndex((t) => t.id === id);
    if (curIdx >= 0) state.tabs.splice(curIdx, 1);
    const wasActive = (state.activeTabId === id || !state.tabs.some((t) => t.id === state.activeTabId));
    if (wasActive) {
      const next = state.tabs[Math.max(0, curIdx - 1)] || state.tabs[0];
      state.activeTabId = next.id;
      pushHistory(snapshotForTab(next.id));
    }
    renderChrome();
    if (wasActive) renderWorkspace();
    updateNavButtons();
  }

  function tabIconFor(kind) {
    if (kind === "home") return ICONS.home;
    if (kind === "explorer") return ICONS.unlock;
    if (kind === "viewer") return ICONS.eye;
    if (kind === "vault_mgr") return ICONS.layers;
    if (kind === "p2p") return ICONS.share;
    if (kind === "recovery") return ICONS.wrench;
    if (kind === "settings") return ICONS.settings;
    return ICONS.file;
  }

  function renderTabStrip() {
    const strip = $("#tab-strip");
    if (!strip) return;
    strip.innerHTML = "";
    for (const tab of state.tabs) {
      const label = tab.titleKey ? T(tab.titleKey) : tab.title;
      tab.title = label;
      const el = document.createElement("div");
      const playing = isTabPlayingMedia(tab.id);
      el.className = `tab-pill ${tab.id === state.activeTabId ? "active" : ""} ${playing ? "is-playing" : ""}`;
      el.dataset.tabId = tab.id;
      el.setAttribute("role", "tab");
      el.setAttribute("aria-selected", tab.id === state.activeTabId ? "true" : "false");
      el.title = label;
      el.innerHTML = `
        <span class="tab-pill-ico">${tabIconFor(tab.kind)}</span>
        <span class="tab-pill-title">${esc(label)}</span>
        <span class="tab-pill-playing ${playing ? "" : "hidden"}" title="${esc(T("playing_badge"))}" aria-label="${esc(T("playing_badge"))}"><i></i><i></i><i></i></span>
        ${tab.closable ? `<button class="tab-pill-close" type="button" title="${esc(T("close_lbl"))}">${ICONS.close}</button>` : ""}
      `;
      el.onclick = (e) => {
        if (e.target.closest(".tab-pill-close")) {
          e.stopPropagation();
          closeTab(tab.id);
        } else {
          selectTab(tab.id);
        }
      };
      el.addEventListener("auxclick", (e) => {
        if (e.button === 1 && tab.closable) {
          e.preventDefault();
          closeTab(tab.id);
        }
      });
      strip.appendChild(el);
    }
  }

  // ---- WebView2 Fallback Recommendation Banner ----
  function renderWv2Banner() {
    const bar = $("#wv2-banner");
    if (!bar) return;
    const show = Boolean(state.boot && state.boot.webview2_fallback && !state.wv2BannerDismissed && !state.viewerWinId);
    bar.classList.toggle("hidden", !show);
    if (!show) {
      bar.innerHTML = "";
      return;
    }
    bar.innerHTML = `
      <span class="wv2-banner-text">${esc(T("wv2_fallback_notice"))}</span>
      <span class="wv2-banner-actions">
        <button class="btn btn-sm btn-primary" id="wv2-dl-btn" type="button">${esc(T("wv2_install_btn"))}</button>
        <button class="icon-btn icon-btn-xs" id="wv2-dismiss-btn" type="button" title="${esc(T("close_lbl"))}" aria-label="${esc(T("close_lbl"))}">${ICONS.close}</button>
      </span>
    `;
    const dl = $("#wv2-dl-btn", bar);
    if (dl) {
      dl.onclick = () => api().open_external_url("webview2_download");
    }
    const dis = $("#wv2-dismiss-btn", bar);
    if (dis) {
      dis.onclick = () => {
        state.wv2BannerDismissed = true;
        bar.classList.add("hidden");
        bar.innerHTML = "";
      };
    }
  }

  // ---- Sidebar & Frosted Context Header ----
  function renderChrome() {
    renderTabStrip();
    renderWv2Banner();
    const activeTab = state.tabs.find((t) => t.id === state.activeTabId) || state.tabs[0];
    const actKind = activeTab ? activeTab.kind : "home";

    if (state.boot && $("#brand-ver")) {
      $("#brand-ver").textContent = state.boot.app_ver.replace(/^AnemoVault\s*/i, "") || "v0.7";
    }

    const navMap = {
      "#nav-home": { icon: ICONS.home, label: T("home_tab"), kind: "home" },
      "#nav-mgr": { icon: ICONS.layers, label: T("vault_mgr"), kind: "vault_mgr" },
      "#nav-p2p": { icon: ICONS.share, label: T("p2p_share"), kind: "p2p" },
      "#nav-recovery": { icon: ICONS.wrench, label: T("rec_btn_short"), kind: "recovery" },
      "#nav-settings": { icon: ICONS.settings, label: T("settings"), kind: "settings" },
    };
    for (const [sel, cfg] of Object.entries(navMap)) {
      const btn = $(sel);
      if (!btn) continue;
      btn.innerHTML = `${cfg.icon}<span class="sb-nav-label">${esc(cfg.label)}</span>`;
      btn.title = cfg.label;
      btn.classList.toggle("active", actKind === cfg.kind);
    }

    const hBtn = $("#sb-tool-hash");
    const sBtn = $("#sb-tool-stego");
    const dBtn = $("#sb-tool-diag");
    if (hBtn) { hBtn.innerHTML = `${ICONS.hash}<span class="sb-hide-collapsed">SHA</span>`; hBtn.title = T("hash_tool"); }
    if (sBtn) { sBtn.innerHTML = `${ICONS.eye}<span class="sb-hide-collapsed">Stego</span>`; sBtn.title = T("stego_btn"); }
    if (dBtn) { dBtn.innerHTML = `${ICONS.activity}<span class="sb-hide-collapsed">Diag</span>`; dBtn.title = T("media_diag"); }

    // Active Vaults & Viewer sessions in sidebar
    const sbLbl = $("#sb-sessions-lbl");
    if (sbLbl) sbLbl.textContent = T("active_vaults");
    const quickOpen = $("#sb-quick-open");
    if (quickOpen) quickOpen.title = T("open_vault");
    const dropTitle = $("#drop-title");
    if (dropTitle) dropTitle.textContent = T("drop_title");
    const dropSub = $("#drop-sub");
    if (dropSub) dropSub.textContent = T("drop_sub");
    const lockAllBtn = $("#sb-lock-all");
    if (lockAllBtn) {
      const hasOpenVaults = state.tabs.some((t) => t.kind === "explorer" || t.kind === "viewer");
      lockAllBtn.classList.toggle("hidden", !hasOpenVaults);
      lockAllBtn.title = `${T("lock_all")} (Ctrl+Shift+L)`;
    }
    const panicBtn = $("#hdr-panic");
    if (panicBtn) {
      const panicEnabled = !state.viewerWinId && (state.boot?.settings?.panic_button_enabled !== false);
      panicBtn.classList.toggle("hidden", !panicEnabled);
      panicBtn.innerHTML = `${ICONS.zap}<span>${esc(T("panic_btn"))}</span>`;
      panicBtn.title = `${T("panic_btn")} (Ctrl+Shift+X)`;
    }
    const sbToggle = $("#sidebar-toggle");
    if (sbToggle) {
      sbToggle.title = T("toggle_sidebar");
      sbToggle.setAttribute("aria-label", T("toggle_sidebar"));
    }
    const ramBox = $("#sb-ram-box");
    if (ramBox) ramBox.title = T("mem_usage");
    const themeDotTitles = {
      dark: T("th_dark"),
      light: T("th_light"),
      hacker: T("th_hacker"),
      sakura: T("th_sakura"),
      lunar: T("th_lunar"),
      bozkir: T("th_bozkir"),
    };
    for (const dot of document.querySelectorAll(".theme-dot")) {
      const tk = dot.getAttribute("data-qtheme");
      if (tk && themeDotTitles[tk]) dot.title = themeDotTitles[tk];
    }

    const sessWrap = $("#sidebar-sessions");
    const sessionTabs = state.tabs.filter((t) => t.kind === "explorer" || t.kind === "viewer");
    if (!sessionTabs.length) {
      sessWrap.innerHTML = `<div class="sb-empty-sessions sb-hide-collapsed">—</div>`;
    } else {
      sessWrap.innerHTML = "";
      for (const tab of sessionTabs) {
        const row = document.createElement("div");
        const playing = isTabPlayingMedia(tab.id);
        row.className = `sb-session-item ${tab.id === state.activeTabId ? "active" : ""} ${playing ? "is-playing" : ""}`;
        row.dataset.tabId = tab.id;
        row.title = tab.title;
        const es = tab.kind === "explorer" ? state.explorerState[tab.id] : null;
        const sub = es ? es.session.format_label : T("viewer_lbl");
        const ico = tab.kind === "viewer" ? ICONS.eye : ICONS.unlock;
        row.innerHTML = `
          <span class="sb-session-ico">${ico}</span>
          <div class="sb-session-meta">
            <div class="sb-session-name">${esc(tab.title)}</div>
            <div class="sb-session-sub">${esc(sub)}</div>
          </div>
          <span class="sb-session-playing ${playing ? "" : "hidden"}" title="${esc(T("playing_badge"))}" aria-label="${esc(T("playing_badge"))}"><i></i><i></i><i></i></span>
          <button class="sb-session-close" type="button" title="${esc(T("close_lbl"))}">${ICONS.close}</button>
        `;
        row.onclick = (e) => {
          if (e.target.closest(".sb-session-close")) {
            e.stopPropagation();
            closeTab(tab.id);
          } else {
            selectTab(tab.id);
          }
        };
        sessWrap.appendChild(row);
      }
    }

    // RAM indicator in footer
    if (state.boot && state.boot.ram) {
      const r = state.boot.ram;
      const availGb = (r.avail / (1024 ** 3)).toFixed(1);
      $("#sb-ram-text").textContent = `RAM ${availGb}G (${r.pct}%)`;
    }

    renderContextHeader(activeTab);
  }

  function renderContextHeader(tab) {
    const left = $("#ctx-left");
    const right = $("#ctx-right");
    left.innerHTML = "";
    right.innerHTML = "";
    if (!tab) return;

    if (tab.kind === "home") {
      left.innerHTML = `
        <span class="ctx-title">${esc(T("home_tab"))}</span>
        <span class="badge">${esc(T("subtitle"))}</span>
      `;
      right.innerHTML = `
        <button class="btn btn-sm" id="hdr-open">${ICONS.unlock}<span>${esc(T("open_vault"))}</span></button>
        <button class="btn btn-sm btn-primary" id="hdr-new">${ICONS.plus}<span>${esc(T("new_vault"))}</span></button>
      `;
      $("#hdr-open").onclick = () => flowOpenVaultPicker();
      $("#hdr-new").onclick = () => flowNewVault();
    } else if (tab.kind === "explorer") {
      const es = state.explorerState[tab.id];
      const ro = es && es.session.read_only;
      left.innerHTML = `
        <span class="ctx-title">${esc(tab.title)}</span>
        ${es ? `<span class="badge badge-accent">${esc(es.session.format_label)}</span>` : ""}
        ${es && es.session.is_nested ? `<span class="badge">${esc(T("nested_archive_badge"))}</span>` : ""}
        ${ro ? `<span class="badge badge-warn">${esc(T("read_only"))}</span>` : ""}
      `;
      right.innerHTML = `
        <button class="btn btn-sm" id="hdr-ver">${ICONS.check}<span>${esc(T("verify"))}</span></button>
        <button class="btn btn-sm btn-danger" id="hdr-lock">${ICONS.lock}<span>${esc(T("lock_close"))}</span></button>
      `;
      $("#hdr-ver").onclick = () => explorerVerify(tab);
      $("#hdr-lock").onclick = () => closeTab(tab.id);
    } else if (tab.kind === "viewer") {
      const vs = state.viewerState[tab.id];
      left.innerHTML = `
        <span class="ctx-title">${esc(tab.title)}</span>
        ${vs ? `<span class="badge">${vs.idx + 1} / ${vs.items.length}</span>` : ""}
      `;
      right.innerHTML = `
        <button class="btn btn-sm" id="hdr-back-exp">${ICONS.chevLeft}<span>${esc(T("vault_lbl"))}</span></button>
        <button class="btn btn-sm" id="hdr-close-vw">${ICONS.close}</button>
      `;
      $("#hdr-back-exp").onclick = () => {
        const exp = state.tabs.find((t) => t.kind === "explorer" && t.sid === tab.sid);
        if (exp) selectTab(exp.id);
      };
      $("#hdr-close-vw").onclick = () => closeTab(tab.id);
    } else {
      const titles = {
        vault_mgr: T("vault_mgr"),
        p2p: T("p2p_share"),
        recovery: T("rec_title"),
        settings: T("settings"),
      };
      left.innerHTML = `<span class="ctx-title">${esc(titles[tab.kind] || tab.title)}</span>`;
    }
  }

  function isTabPlayingMedia(tabId) {
    const bgRec = state.bgViewers && state.bgViewers[tabId];
    const bgEl = bgRec && bgRec.player && bgRec.player.mediaEl;
    if (bgEl && !bgEl.paused && !bgEl.ended) return true;
    if (state.activeViewerTabId === tabId) {
      const apEl = state.activePlayer && state.activePlayer.mediaEl;
      if (apEl && !apEl.paused && !apEl.ended) return true;
    }
    return false;
  }

  function hasAnyPlayingMedia() {
    const apEl = state.activePlayer && state.activePlayer.mediaEl;
    if (apEl && !apEl.paused && !apEl.ended) return true;
    for (const rec of Object.values(state.bgViewers || {})) {
      const el = rec && rec.player && rec.player.mediaEl;
      if (el && !el.paused && !el.ended) return true;
    }
    return false;
  }

  function updateTabPlayingIndicators() {
    for (const el of document.querySelectorAll("#tab-strip .tab-pill[data-tab-id]")) {
      const tid = el.dataset.tabId;
      const playing = isTabPlayingMedia(tid);
      el.classList.toggle("is-playing", playing);
      const ind = el.querySelector(".tab-pill-playing");
      if (ind) ind.classList.toggle("hidden", !playing);
    }
    for (const el of document.querySelectorAll("#sidebar-sessions .sb-session-item[data-tab-id]")) {
      const tid = el.dataset.tabId;
      const playing = isTabPlayingMedia(tid);
      el.classList.toggle("is-playing", playing);
      const ind = el.querySelector(".sb-session-playing");
      if (ind) ind.classList.toggle("hidden", !playing);
    }
  }

  function destroyBgViewer(tabId, opts = {}) {
    const rec = state.bgViewers && state.bgViewers[tabId];
    if (!rec) return;
    if (typeof rec.cleanup === "function") {
      try { rec.cleanup(); } catch (_) {}
    }
    if (state.activeViewerTabId === tabId) {
      state.activePlayer = null;
      state.activeViewerCleanup = null;
      state.activeViewerTabId = null;
    }
    if (!opts.keepSlot && rec.slotEl && rec.slotEl.parentNode) {
      rec.slotEl.remove();
    }
    delete state.bgViewers[tabId];
    updateTabPlayingIndicators();
  }

  function destroyAllBgViewers() {
    for (const tid of Object.keys(state.bgViewers || {})) {
      destroyBgViewer(tid);
    }
  }

  function pauseBackgroundViewers(exceptTabId = null) {
    for (const [tid, rec] of Object.entries(state.bgViewers || {})) {
      if (tid === exceptTabId) continue;
      const el = rec && rec.player && rec.player.mediaEl;
      if (el && !el.paused && !el.ended) {
        try { el.pause(); } catch (_) {}
      }
    }
    updateTabPlayingIndicators();
  }

  function cleanupActiveViewer() {
    if (typeof state.activeViewerCleanup === "function") {
      try { state.activeViewerCleanup(); } catch (_) {}
      state.activeViewerCleanup = null;
    }
    state.activePlayer = null;
    state.activeViewerTabId = null;
  }

  function detachFsTopbar() {
    if (typeof state.fsCleanup === "function") {
      try { state.fsCleanup(); } catch (_) {}
      state.fsCleanup = null;
    }
  }

  function attachFsTopbar(stageEl) {
    detachFsTopbar();
    if (!stageEl || !state.isTrueFullscreen || !state.fsMeta) return;
    const meta = state.fsMeta;
    let bar = $(".av-fs-topbar", stageEl);
    if (!bar) {
      bar = document.createElement("div");
      bar.className = "av-fs-topbar";
      stageEl.appendChild(bar);
    }
    bar.innerHTML = `
      <div class="av-fs-topbar-left">
        <span class="av-fs-topbar-title">${esc(meta.title || "")}</span>
        ${meta.countText ? `<span class="badge">${esc(meta.countText)}</span>` : ""}
      </div>
      <div class="av-fs-topbar-actions">
        <button class="btn btn-sm" id="av-fs-exit" type="button" title="${esc(T("exit_fullscreen"))} (F)">${ICONS.minimize}<span>${esc(T("exit_fullscreen"))}</span></button>
        <button class="btn btn-sm btn-danger" id="av-fs-close" type="button" title="${esc(T("close_media"))}">${ICONS.close}<span>${esc(T("close_media"))}</span></button>
      </div>
    `;
    let hideTimer = 0;
    const hideBar = (delayMs = 0) => {
      clearTimeout(hideTimer);
      if (delayMs <= 0) {
        bar.classList.remove("visible");
      } else {
        hideTimer = setTimeout(() => { bar.classList.remove("visible"); }, delayMs);
      }
    };
    const showBar = (hold = false) => {
      bar.classList.add("visible");
      clearTimeout(hideTimer);
      if (!hold) {
        hideTimer = setTimeout(() => { bar.classList.remove("visible"); }, 1800);
      }
    };
    const onMove = (ev) => {
      const inTopStrip = ev.clientY <= 28;
      const flickUp = ev.clientY <= 115 && (ev.movementY || 0) <= -7;
      const overBar = bar.matches(":hover");
      if (overBar) {
        showBar(true);
      } else if (inTopStrip || flickUp) {
        showBar(false);
      } else if (bar.classList.contains("visible") && ev.clientY > 68) {
        hideBar(140);
      }
    };
    const onLeave = () => {
      hideBar(120);
    };
    const onBarEnter = () => showBar(true);
    const onBarLeave = (ev) => {
      if (ev.clientY > 56) hideBar(120);
      else showBar(false);
    };
    stageEl.addEventListener("mousemove", onMove);
    stageEl.addEventListener("mouseleave", onLeave);
    bar.addEventListener("mouseenter", onBarEnter);
    bar.addEventListener("mouseleave", onBarLeave);

    $("#av-fs-exit", bar).onclick = () => setTrueFullscreen(false);
    $("#av-fs-close", bar).onclick = () => {
      if (meta.onCloseMedia) meta.onCloseMedia();
    };

    state.fsCleanup = () => {
      clearTimeout(hideTimer);
      stageEl.removeEventListener("mousemove", onMove);
      stageEl.removeEventListener("mouseleave", onLeave);
      bar.removeEventListener("mouseenter", onBarEnter);
      bar.removeEventListener("mouseleave", onBarLeave);
      if (bar && bar.parentNode) bar.remove();
    };
  }

  async function setTrueFullscreen(enable, stageEl = null, meta = null) {
    if (state.fsBusy) return;
    state.fsBusy = true;
    try {
      const want = !!enable;
      if (want) {
        const targetStage = stageEl || $("#vw-stage");
        if (!targetStage) return;
        state.isTrueFullscreen = true;
        if (meta) state.fsMeta = meta;
        document.body.classList.add("av-true-fullscreen");
        targetStage.classList.add("av-true-fs");
        attachFsTopbar(targetStage);
        if (api() && api().set_window_fullscreen) {
          const fsRes = await api().set_window_fullscreen(true, state.viewerWinId).catch(() => null);
          if (fsRes && fsRes.browser_fallback && targetStage.requestFullscreen) {
            try { await targetStage.requestFullscreen(); } catch (_) {}
          }
        }
      } else {
        detachFsTopbar();
        for (const el of document.querySelectorAll(".viewer-stage.av-true-fs")) {
          el.classList.remove("av-true-fs");
        }
        document.body.classList.remove("av-true-fullscreen");
        if (state.isTrueFullscreen && api() && api().set_window_fullscreen) {
          const fsRes = await api().set_window_fullscreen(false, state.viewerWinId).catch(() => null);
          if (fsRes && fsRes.browser_fallback && document.fullscreenElement && document.exitFullscreen) {
            try { await document.exitFullscreen(); } catch (_) {}
          }
        }
        state.isTrueFullscreen = false;
        state.fsMeta = null;
      }
      if (state.activePlayer && typeof state.activePlayer.syncUi === "function") {
        state.activePlayer.syncUi();
      }
    } finally {
      state.fsBusy = false;
    }
  }

  function renderWorkspace() {
    clearTimeout(state.p2pSendTimer); state.p2pSendTimer = null;
    clearTimeout(state.p2pRecvTimer); state.p2pRecvTimer = null;
    clearTimeout(state.p2pLanTimer); state.p2pLanTimer = null;
    clearTimeout(state.recTimer); state.recTimer = null;
    clearTimeout(state.recEstTimer); state.recEstTimer = null;
    const ws = $("#workspace");
    const tab = state.tabs.find((t) => t.id === state.activeTabId) || state.tabs[0];
    const liveRec = state.activeViewerTabId && state.bgViewers ? state.bgViewers[state.activeViewerTabId] : null;
    if (liveRec && state.tabs.some((t) => t.id === liveRec.tabId)) {
      const bgHost = $("#bg-media-host");
      if (bgHost && liveRec.slotEl && liveRec.slotEl.parentNode !== bgHost) {
        bgHost.appendChild(liveRec.slotEl);
      }
      if (tab && tab.id !== liveRec.tabId && state.boot?.settings?.bg_media_playback === false) {
        const mel = liveRec.player && liveRec.player.mediaEl;
        if (mel && !mel.paused && !mel.ended) {
          try { mel.pause(); } catch (_) {}
        }
      }
      state.activePlayer = null;
      state.activeViewerCleanup = null;
      state.activeViewerTabId = null;
    } else {
      cleanupActiveViewer();
    }
    ws.innerHTML = "";
    if (!tab) return;
    if (tab.kind !== "p2p" && api() && api().p2p_lan_stop) {
      api().p2p_lan_stop().catch(() => {});
    }
    ws.classList.toggle("full-bleed", tab.kind === "explorer" || tab.kind === "viewer");
    if (tab.kind === "home") renderHome(ws);
    else if (tab.kind === "explorer") renderExplorer(ws, tab);
    else if (tab.kind === "viewer") renderViewer(ws, tab);
    else if (tab.kind === "settings") renderSettings(ws);
    else if (tab.kind === "vault_mgr") renderVaultManager(ws);
    else if (tab.kind === "p2p") renderP2P(ws);
    else if (tab.kind === "recovery") renderRecovery(ws);
    updateTabPlayingIndicators();
  }

  // ---- Home (Bento Dashboard) ----
  function renderHome(ws) {
    const b = state.boot;
    const mediaReady = b.has_media && b.media_state.status !== "fail";
    const availGb = (b.ram.avail / (1024 ** 3)).toFixed(1);
    const totalGb = (b.ram.total / (1024 ** 3)).toFixed(1);

    const trackRecent = b.settings.track_recent !== false;
    const recentHtml = b.recent.length
      ? b.recent.map((r) => `
          <div class="vault-row" data-path="${esc(r.path)}">
            <div class="vault-row-ico">${ICONS.vault}</div>
            <div class="vault-row-info">
              <div class="vault-row-name">${esc(r.name)}</div>
              <div class="vault-row-path">${esc(r.path)}</div>
            </div>
            <span class="badge ${r.exists ? "badge-ok" : "badge-err"}">${esc(r.exists ? T("ready_badge") : T("dep_missing"))}</span>
          </div>`).join("")
      : `<div class="empty-state">
           <div class="empty-state-ico">${ICONS.vault}</div>
           <div>${esc(T("home_recent_empty"))}</div>
         </div>`;

    ws.innerHTML = `
      <div class="page-wrap view-fade">
        <section class="hero-banner">
          <div class="hero-top">
            <div class="hero-copy">
              <h1>${esc(b.app_ver)}</h1>
              <p>${esc(T("home_tagline"))}</p>
            </div>
            <div class="hero-cta">
              <button class="btn btn-lg btn-primary" id="h-new">${ICONS.plus}<span>${esc(T("new_vault"))}</span></button>
              <button class="btn btn-lg" id="h-open">${ICONS.unlock}<span>${esc(T("open_vault"))}</span></button>
            </div>
          </div>
          <div class="quick-actions-strip">
            <button class="quick-pill" id="h-enc-files"><span class="quick-pill-ico">${ICONS.file}</span><span>${esc(T("enc_files"))}</span></button>
            <button class="quick-pill" id="h-enc-dir"><span class="quick-pill-ico">${ICONS.folder}</span><span>${esc(T("enc_folder"))}</span></button>
            <button class="quick-pill" id="h-dec"><span class="quick-pill-ico">${ICONS.download}</span><span>${esc(T("dec_vault"))}</span></button>
            <button class="quick-pill" id="h-p2p"><span class="quick-pill-ico">${ICONS.share}</span><span>${esc(T("p2p_share"))}</span></button>
          </div>
        </section>

        <div class="bento-grid ${trackRecent ? "" : "bento-single"}">
          ${trackRecent ? `
          <section class="card">
            <div class="card-head">
              <div class="card-title">${ICONS.vault}<span>${esc(T("recent"))}</span></div>
              <button class="btn btn-sm btn-ghost" id="h-go-mgr">${esc(T("vault_mgr"))}</button>
            </div>
            <div class="vault-list">${recentHtml}</div>
          </section>` : ""}

          <div class="bento-side-stack" style="display:flex; flex-direction:column; gap:18px;">
            <section class="card">
              <div class="card-head">
                <div class="card-title">${ICONS.wrench}<span>${esc(T("tools_title"))}</span></div>
              </div>
              <div style="display:grid; grid-template-columns:1fr 1fr; gap:9px;">
                <button class="quick-pill" id="h-hash"><span class="quick-pill-ico">${ICONS.hash}</span><span>${esc(T("hash_tool"))}</span></button>
                <button class="quick-pill" id="h-stego"><span class="quick-pill-ico">${ICONS.eye}</span><span>${esc(T("stego_btn"))}</span></button>
                <button class="quick-pill" id="h-rec"><span class="quick-pill-ico">${ICONS.key}</span><span>${esc(T("rec_btn_short"))}</span></button>
                <button class="quick-pill" id="h-diag-btn"><span class="quick-pill-ico">${ICONS.activity}</span><span>${esc(T("media_diag"))}</span></button>
              </div>
            </section>

            <section class="card">
              <div class="card-head">
                <div class="card-title">${ICONS.activity}<span>${esc(T("sys_engine"))}</span></div>
                <span class="badge">${availGb} / ${totalGb} GB</span>
              </div>
              <div class="sys-status-list">
                <div class="sys-row">
                  <span class="sys-row-left"><span class="dot ${mediaReady ? "dot-ok" : "dot-warn"}"></span>${esc(T("media_engine"))}</span>
                  <span class="badge ${mediaReady ? "badge-ok" : "badge-warn"}">${esc(mediaReady ? T("dep_ok") : T("dep_missing"))}</span>
                </div>
                <div class="sys-row">
                  <span class="sys-row-left"><span class="dot ${b.has_pil ? "dot-ok" : "dot-warn"}"></span>${esc(T("pillow_imaging"))}</span>
                  <span class="badge ${b.has_pil ? "badge-ok" : "badge-warn"}">${esc(T(b.has_pil ? "pil_ok" : "pil_bad"))}</span>
                </div>
                <div class="sys-row">
                  <span class="sys-row-left"><span class="dot ${b.has_pdf ? "dot-ok" : "dot-warn"}"></span>${esc(T("pdfium_renderer"))}</span>
                  <span class="badge ${b.has_pdf ? "badge-ok" : "badge-warn"}">${esc(b.has_pdf ? T("dep_ok") : T("dep_missing"))}</span>
                </div>
              </div>
            </section>
          </div>
        </div>
      </div>
    `;

    $("#h-new", ws).onclick = () => flowNewVault();
    $("#h-open", ws).onclick = () => flowOpenVaultPicker();
    $("#h-enc-files", ws).onclick = () => flowEncryptItems(false);
    $("#h-enc-dir", ws).onclick = () => flowEncryptItems(true);
    $("#h-dec", ws).onclick = () => flowDecryptVault();
    $("#h-p2p", ws).onclick = () => openSingletonTab("p2p", "p2p_share");
    const mgrBtn = $("#h-go-mgr", ws);
    if (mgrBtn) mgrBtn.onclick = () => openSingletonTab("vault_mgr", "vault_mgr");
    $("#h-hash", ws).onclick = () => openHashModal();
    $("#h-stego", ws).onclick = () => openStegoModal();
    $("#h-rec", ws).onclick = () => openSingletonTab("recovery", "rec_btn_short");
    $("#h-diag-btn", ws).onclick = () => openDiagnosticsModal();

    for (const el of ws.querySelectorAll(".vault-row")) {
      el.onclick = () => flowOpenVaultPath(el.getAttribute("data-path"));
    }
  }

  // ---- Core Vault Flows ----
  let _vaultPickerBusy = false;
  async function flowOpenVaultPicker() {
    if (_vaultPickerBusy) return;
    _vaultPickerBusy = true;
    try {
      const pick = await api().pick_files(
        T("open_vault"),
        ["Vault Archives and Carriers (*.avlt;*.zip;*.7z;*.rar;*.png;*.jpg;*.mp4;*.mkv;*.webm;*.mov;*.avi)", "All files (*.*)"],
        false
      );
      if (!pick.ok && pick.error) {
        await showNotice(T("open_vault"), pick.error);
        return;
      }
      if (pick.paths && pick.paths.length) await flowOpenVaultPath(pick.paths[0]);
    } catch (err) {
      await showNotice(T("open_vault"), String(err));
    } finally {
      _vaultPickerBusy = false;
    }
  }

  async function flowOpenVaultPath(path, opts = {}) {
    const normLow = String(path || "").toLowerCase();
    const alreadyTab = state.tabs.find((t) => {
      if (t.kind !== "explorer") return false;
      const es = state.explorerState[t.id];
      return es && es.session && String(es.session.path || "").toLowerCase() === normLow;
    });
    if (alreadyTab) {
      const es = state.explorerState[alreadyTab.id];
      await selectTab(alreadyTab.id, opts);
      return es.session;
    }

    const peek = await api().peek_vault(path);
    if (!peek.ok) {
      await showNotice(T("open_vault"), T("open_bad_file", { name: peek.name || path }));
      return null;
    }
    const promptAndOpen = async (hintText) => {
      while (true) {
        const res = await showPasswordModal({ title: `${T("open_vault")} — ${peek.name}`, hintText });
        if (!res) return null;
        const openRes = await api().open_vault(path, res.password);
        if (openRes.ok) {
          state.boot = await api().get_bootstrap();
          openExplorerTab(openRes.session, "", opts);
          return openRes.session;
        }
        if (openRes.wrong_password) {
          await showNotice(T("open_vault"), T("wrong_pw"));
          continue;
        }
        await showNotice(T("open_vault"), openRes.error || T("corrupt"));
        return null;
      }
    };
    if (peek.encrypted) {
      return await promptAndOpen(peek.hint);
    }
    const openRes = await api().open_vault(path, null);
    if (openRes.ok) {
      state.boot = await api().get_bootstrap();
      openExplorerTab(openRes.session, "", opts);
      return openRes.session;
    }
    if (openRes.need_password) {
      return await promptAndOpen(openRes.hint || peek.hint || "");
    }
    await showNotice(T("open_vault"), openRes.error || T("corrupt"));
    return null;
  }

  async function flowNewVault(initialItems = null, defaultName = "MyVault.avlt") {
    try {
      const save = await api().pick_save_file(defaultName, ["AnemoVault (*.avlt)", "All files (*.*)"]);
      if (!save.ok && save.error) { await showNotice(T("new_vault"), save.error); return; }
      if (!save.path) return;
      const pwRes = await showPasswordModal({ title: T("new_vault"), confirm: true, showHint: true });
      if (!pwRes) return;
      let secureDel = false;
      if (initialItems && initialItems.length) {
        const shredMsg = `${T("del_orig")}\n\n${T("confirm_shred_body").replace("{n}", String(initialItems.length))}`;
        secureDel = await showQuestion(T("confirm_shred_title"), shredMsg, { confirmText: T("yes"), cancelText: T("no"), danger: true });
      }
      const start = secureDel
        ? await api().create_vault(save.path, pwRes.password, pwRes.hint, initialItems, true, true)
        : await api().create_vault(save.path, pwRes.password, pwRes.hint, initialItems, false, false);
      if (!start.ok) { await showNotice(T("new_vault"), start.error); return; }
      const st = await runTaskModal(T("new_vault"), start.task_id);
      if (st.status === "done" && st.result && st.result.session) {
        state.boot = await api().get_bootstrap();
        openExplorerTab(st.result.session);
        toast(T("done"), "ok");
      } else if (st.status === "error") {
        await showNotice(T("new_vault"), st.error);
      }
    } catch (err) {
      await showNotice(T("new_vault"), String(err));
    }
  }

  async function flowEncryptItems(folder) {
    let paths = [];
    if (folder) {
      const res = await api().pick_folder(T("enc_folder"));
      if (res.path) paths = [res.path];
    } else {
      const res = await api().pick_files(T("enc_files"), ["All files (*.*)"], true);
      paths = res.paths || [];
    }
    if (!paths.length) return;
    await flowNewVault(paths, "Encrypted.avlt");
  }

  async function flowDecryptVault() {
    try {
      const pick = await api().pick_files(T("dec_vault"), ["Vault and Archives (*.avlt;*.zip;*.7z;*.rar)", "All files (*.*)"], false);
      if (!pick.ok && pick.error) { await showNotice(T("dec_vault"), pick.error); return; }
      if (!pick.paths || !pick.paths.length) return;
      const vpath = pick.paths[0];
      const peek = await api().peek_vault(vpath);
      if (!peek.ok) { await showNotice(T("dec_vault"), T("not_vault")); return; }
      let pw = null;
      if (peek.encrypted) {
        const pwRes = await showPasswordModal({ title: T("dec_vault"), hintText: peek.hint });
        if (!pwRes) return;
        pw = pwRes.password;
      }
      const dest = await api().pick_folder(T("extract"));
      if (!dest.path) return;
      const start = await api().decrypt_vault_to_dir(vpath, pw, dest.path);
      if (!start.ok) { await showNotice(T("dec_vault"), start.error); return; }
      const st = await runTaskModal(T("dec_vault"), start.task_id);
      if (st.status === "done") await showNotice(T("dec_vault"), `${T("done")}: ${st.result.ok_cnt} → ${st.result.dest}`);
      else if (st.status === "error") await showNotice(T("dec_vault"), st.error);
    } catch (err) {
      await showNotice(T("dec_vault"), String(err));
    }
  }

  // ---- Vault Explorer View (Modern Split-Pane + Floating Dock) ----
  async function loadExplorerData(tabId) {
    const es = state.explorerState[tabId];
    if (!es) return;
    const res = await api().list_entries(es.sid, es.cwd, es.search, es.sortKey, es.sortRev, es.dirsFirst);
    if (!res.ok) { toast(res.error || "Failed to list vault", "err"); return; }
    es.tree = res.tree;
    es.items = res.items;
    es.session = res.session;
    const existing = new Set(es.items.map((x) => x.path));
    es.selected = new Set([...es.selected].filter((p) => existing.has(p)));
  }

  function iconForEntry(it) {
    if (it.is_dir) return { ico: ICONS.folder, cls: "is-dir" };
    if (it.kind === "image") return { ico: ICONS.image, cls: "is-image" };
    if (it.kind === "video") return { ico: ICONS.video, cls: "is-video" };
    if (it.kind === "audio") return { ico: ICONS.audio, cls: "is-audio" };
    if (it.kind === "pdf") return { ico: ICONS.pdf, cls: "is-pdf" };
    if (it.kind === "text") return { ico: ICONS.text, cls: "is-text" };
    if (it.kind === "archive") return { ico: ICONS.archive, cls: "is-archive" };
    return { ico: ICONS.file, cls: "" };
  }

  function paintExplorerCanvas(ws, tab) {
    const es = state.explorerState[tab.id];
    if (!es) return;
    const ro = es.session.read_only;

    // Update Tree
    const treeEl = $("#ex-tree-pane", ws);
    if (treeEl) {
      treeEl.innerHTML = es.tree.map((dp) => {
        const depth = dp ? dp.split("/").length : 0;
        const lbl = dp ? dp.split("/").pop() : T("root_dir");
        return `<div class="tree-node ${es.cwd === dp ? "active" : ""}" data-dir="${esc(dp)}" style="padding-left:${10 + depth * 13}px;">${ICONS.folder}<span>${esc(lbl)}</span></div>`;
      }).join("");
      for (const el of treeEl.querySelectorAll("[data-dir]")) {
        el.onclick = () => {
          es.cwd = el.getAttribute("data-dir") || "";
          es.search = "";
          const sEl = $("#ex-search", ws);
          if (sEl) sEl.value = "";
          es.selected.clear();
          es.lastSelectedIdx = -1;
          pushHistory(snapshotForTab(tab.id));
          renderExplorer(ws, tab);
        };
      }
    }

    // Update Breadcrumbs & Up Button
    const upBtn = $("#ex-up", ws);
    if (upBtn) upBtn.disabled = !es.cwd;
    const crumbBox = $("#ex-crumbs", ws);
    if (crumbBox) {
      const parts = es.cwd ? es.cwd.split("/") : [];
      let crumbsHtml = `<span class="crumb ${!es.cwd ? "active" : ""}" data-dir="">${ICONS.home}<span>${esc(T("root_dir"))}</span></span>`;
      let acc = "";
      for (const part of parts) {
        acc = acc ? `${acc}/${part}` : part;
        crumbsHtml += `<span style="color:var(--dim);">/</span><span class="crumb ${acc === es.cwd ? "active" : ""}" data-dir="${esc(acc)}">${esc(part)}</span>`;
      }
      crumbBox.innerHTML = crumbsHtml;
      for (const el of crumbBox.querySelectorAll("[data-dir]")) {
        el.onclick = () => {
          es.cwd = el.getAttribute("data-dir") || "";
          es.search = "";
          const sEl = $("#ex-search", ws);
          if (sEl) sEl.value = "";
          es.selected.clear();
          es.lastSelectedIdx = -1;
          pushHistory(snapshotForTab(tab.id));
          renderExplorer(ws, tab);
        };
      }
    }

    // Update Main Canvas
    const mainPane = $("#ex-main-pane", ws);
    if (mainPane) {
      if (!es.items.length) {
        mainPane.innerHTML = `
          <div class="empty-state" style="padding:70px 20px;">
            <div class="empty-state-ico">${ICONS.folder}</div>
            <div>${esc(T("empty_hint"))}</div>
          </div>`;
      } else if (es.viewMode === "grid") {
        const mediaBase = state.boot.media_base;
        const cards = es.items.map((it, idx) => {
          const { ico } = iconForEntry(it);
          const isVThumbFallback = !it.has_thumb && it.kind === "video" && !!mediaBase;
          const thumbHtml = it.has_thumb && mediaBase
            ? `<img src="${mediaBase}/thumb/${es.sid}/${it.id}?size=220" loading="lazy" alt="">`
            : ico;
          const thumbAttrs = isVThumbFallback
            ? ` data-vthumb-sid="${esc(es.sid)}" data-vthumb-eid="${it.id}"`
            : "";
          return `
            <div class="grid-card ${es.selected.has(it.path) ? "selected" : ""}" data-idx="${idx}" data-path="${esc(it.path)}">
              <div class="grid-thumb"${thumbAttrs}>${thumbHtml}</div>
              <div class="grid-name" title="${esc(it.name)}">${esc(it.name)}</div>
              <div class="grid-meta">${esc(it.is_dir ? T("dir") : it.size_fmt)}</div>
            </div>`;
        }).join("");
        mainPane.innerHTML = `<div class="file-grid size-${esc(es.gridSize)}">${cards}</div>`;
        hydrateVideoThumbs(mainPane);
      } else {
        const rows = es.items.map((it, idx) => {
          const { ico, cls } = iconForEntry(it);
          return `
            <tr class="file-row ${es.selected.has(it.path) ? "selected" : ""}" data-idx="${idx}" data-path="${esc(it.path)}">
              <td><div class="file-name-cell"><span class="file-kind-ico ${cls}">${ico}</span><span>${esc(it.name)}</span></div></td>
              <td>${esc(it.is_dir ? "—" : it.size_fmt)}</td>
              <td><span class="badge">${esc(it.ext ? it.ext.toUpperCase() : (it.is_dir ? T("dir_badge") : T("file_badge")))}</span></td>
              <td style="color:var(--dim); font-size:0.82rem;">${esc(it.date_fmt)}</td>
            </tr>`;
        }).join("");
        mainPane.innerHTML = `
          <table class="file-table">
            <thead>
              <tr>
                <th data-sort="name">${esc(T("col_name"))}</th>
                <th data-sort="size">${esc(T("col_size"))}</th>
                <th data-sort="type">${esc(T("type_col"))}</th>
                <th data-sort="date">${esc(T("col_date"))}</th>
              </tr>
            </thead>
            <tbody>${rows}</tbody>
          </table>`;
        for (const th of mainPane.querySelectorAll("th[data-sort]")) {
          th.onclick = () => safeCall(async () => {
            const k = th.getAttribute("data-sort");
            if (es.sortKey === k) es.sortRev = !es.sortRev;
            else { es.sortKey = k; es.sortRev = false; }
            es.lastSelectedIdx = -1;
            await api().set_setting("sort_key", es.sortKey);
            await api().set_setting("sort_rev", es.sortRev);
            await loadExplorerData(tab.id);
            paintExplorerCanvas(ws, tab);
          });
        }
      }

      mainPane.onclick = (ev) => {
        if (ev.target.closest(".file-row, .grid-card, th[data-sort], button, a, input")) return;
        if (es.selected.size > 0) {
          es.selected.clear();
          es.lastSelectedIdx = -1;
          syncSelectionUI(ws, tab);
        }
      };

      for (const el of mainPane.querySelectorAll(".file-row, .grid-card")) {
        const path = el.getAttribute("data-path");
        const idx = Number(el.getAttribute("data-idx"));
        el.onclick = (ev) => {
          ev.stopPropagation();
          if (ev.shiftKey) {
            try { window.getSelection()?.removeAllRanges(); } catch (_) {}
            if (es.lastSelectedIdx >= 0 && es.lastSelectedIdx < es.items.length) {
              const lo = Math.min(es.lastSelectedIdx, idx);
              const hi = Math.max(es.lastSelectedIdx, idx);
              if (!(ev.ctrlKey || ev.metaKey)) es.selected.clear();
              for (let i = lo; i <= hi; i++) {
                if (es.items[i]) es.selected.add(es.items[i].path);
              }
            } else {
              es.selected = new Set([path]);
              es.lastSelectedIdx = idx;
            }
          } else if (ev.ctrlKey || ev.metaKey) {
            if (es.selected.has(path)) es.selected.delete(path);
            else es.selected.add(path);
            es.lastSelectedIdx = idx;
          } else {
            es.selected = new Set([path]);
            es.lastSelectedIdx = idx;
          }
          syncSelectionUI(ws, tab);
        };
        el.ondblclick = () => {
          const it = es.items[idx];
          if (!it) return;
          if (it.is_dir) {
            es.cwd = it.path;
            es.search = "";
            const sEl = $("#ex-search", ws);
            if (sEl) sEl.value = "";
            es.selected.clear();
            es.lastSelectedIdx = -1;
            pushHistory(snapshotForTab(tab.id));
            renderExplorer(ws, tab);
          } else {
            openMediaEntry(es.sid, es.items, idx);
          }
        };
        el.oncontextmenu = (ev) => {
          ev.preventDefault();
          if (!es.selected.has(path)) {
            es.selected = new Set([path]);
            es.lastSelectedIdx = idx;
            syncSelectionUI(ws, tab);
          }
          showExplorerContextMenu(ev.clientX, ev.clientY, tab, ws);
        };
      }
    }

    syncSelectionUI(ws, tab);
  }

  function syncSelectionUI(ws, tab) {
    const es = state.explorerState[tab.id];
    if (!es || !ws) return;
    const ro = es.session.read_only;
    const mainPane = $("#ex-main-pane", ws);
    if (mainPane) {
      for (const el of mainPane.querySelectorAll(".file-row, .grid-card")) {
        const p = el.getAttribute("data-path");
        el.classList.toggle("selected", es.selected.has(p));
      }
    }

    // Update Floating Selection Dock
    const dock = $("#ex-sel-dock", ws);
    if (dock) {
      if (es.selected.size > 0) {
        dock.classList.remove("hidden");
        dock.innerHTML = `
          <span class="badge badge-accent">${es.selected.size}</span>
          <button class="btn btn-sm" id="dk-ext">${ICONS.download}<span>${esc(T("extract"))}</span></button>
          ${!ro && es.selected.size === 1 ? `<button class="btn btn-sm" id="dk-ren">${ICONS.edit}<span>${esc(T("rename"))}</span></button>` : ""}
          ${!ro ? `<button class="btn btn-sm" id="dk-move">${ICONS.move}<span>${esc(T("move_lbl"))}</span></button>` : ""}
          ${!ro ? `<button class="btn btn-sm btn-danger" id="dk-del">${ICONS.trash}<span>${esc(T("delete"))}</span></button>` : ""}
          <button class="btn btn-sm btn-ghost" id="dk-clr">${ICONS.close}</button>
        `;
        $("#dk-ext", dock).onclick = () => explorerExtract(tab, false);
        if ($("#dk-ren", dock)) $("#dk-ren", dock).onclick = () => explorerRename(tab, ws);
        if ($("#dk-move", dock)) $("#dk-move", dock).onclick = () => explorerMove(tab, ws);
        if ($("#dk-del", dock)) $("#dk-del", dock).onclick = () => explorerDelete(tab, ws);
        $("#dk-clr", dock).onclick = () => { es.selected.clear(); es.lastSelectedIdx = -1; syncSelectionUI(ws, tab); };
      } else {
        dock.classList.add("hidden");
      }
    }

    // Update Status Bar
    const sb = $("#ex-statusbar-info", ws);
    if (sb) sb.textContent = `${es.session.format_label} • ${T("status_items_sel", { n: es.items.length, s: es.selected.size })}`;
  }

  async function renderExplorer(ws, tab) {
    const es = state.explorerState[tab.id];
    if (!es) return;
    await loadExplorerData(tab.id);
    const ro = es.session.read_only;
    const secDel = !!state.boot.settings.secure_delete_on_move;

    ws.innerHTML = `
      <div class="explorer-shell view-fade">
        <div class="exp-bar">
          <div class="exp-nav-left">
            <button class="btn btn-sm" id="ex-up" ${!es.cwd ? "disabled" : ""} title="${esc(T("up_dir"))}">${ICONS.arrowUp}</button>
            <div class="breadcrumbs" id="ex-crumbs"></div>
          </div>
          <div class="exp-controls-right">
            <div class="input-icon-wrap" style="width:210px;">
              ${ICONS.search}
              <input class="input" id="ex-search" placeholder="${esc(T("search"))}" value="${esc(es.search)}" style="padding-top:6px; padding-bottom:6px;" />
            </div>
            <select class="select" id="ex-sort" style="width:118px; padding:6px 10px;">
              <option value="name" ${es.sortKey === "name" ? "selected" : ""}>${esc(T("col_name"))}</option>
              <option value="size" ${es.sortKey === "size" ? "selected" : ""}>${esc(T("col_size"))}</option>
              <option value="type" ${es.sortKey === "type" ? "selected" : ""}>${esc(T("type_col"))}</option>
              <option value="date" ${es.sortKey === "date" ? "selected" : ""}>${esc(T("col_date"))}</option>
            </select>
            <div class="segmented">
              <button class="seg-item ${es.viewMode === "list" ? "active" : ""}" id="ex-vm-list" type="button">${ICONS.list}</button>
              <button class="seg-item ${es.viewMode === "grid" ? "active" : ""}" id="ex-vm-grid" type="button">${ICONS.grid}</button>
            </div>
            <select class="select ${es.viewMode === "grid" ? "" : "hidden"}" id="ex-grid-sz" style="width:74px; padding:6px 8px;">
              <option value="small" ${es.gridSize === "small" ? "selected" : ""}>S</option>
              <option value="medium" ${es.gridSize === "medium" ? "selected" : ""}>M</option>
              <option value="large" ${es.gridSize === "large" ? "selected" : ""}>L</option>
              <option value="xlarge" ${es.gridSize === "xlarge" ? "selected" : ""}>XL</option>
            </select>
          </div>
        </div>

        <div class="exp-actions-bar">
          <button class="btn btn-sm btn-primary" id="ex-add-f" ${ro ? "disabled" : ""}>${ICONS.plus}<span>${esc(T("add_files"))}</span></button>
          <button class="btn btn-sm" id="ex-add-d" ${ro ? "disabled" : ""}>${ICONS.folderPlus}<span>${esc(T("add_folder"))}</span></button>
          <button class="btn btn-sm" id="ex-mkdir" ${ro ? "disabled" : ""}>${ICONS.folder}<span>${esc(T("new_folder"))}</span></button>
          <button class="btn btn-sm" id="ex-ext-all">${ICONS.download}<span>${esc(T("extract_all"))}</span></button>
          <button class="btn btn-sm" id="ex-pw" ${ro ? "disabled" : ""}>${ICONS.key}<span>${esc(T("change_pw"))}</span></button>
          <button class="btn btn-sm" id="ex-opt" ${ro || es.session.is_archive ? "disabled" : ""}>${ICONS.zap}<span>${esc(T("optimize_vault"))}</span></button>
          ${es.session.is_archive ? `<button class="btn btn-sm ${ro ? "btn-primary" : ""}" id="ex-convert-vault">${ICONS.vault}<span>${esc(T("convert_to_vault"))}</span></button>` : ""}
          <label class="switch-row" style="margin-left:auto;">
            <span class="switch">
              <input type="checkbox" id="ex-secdel" ${secDel ? "checked" : ""} ${ro ? "disabled" : ""} />
              <span class="switch-track"></span>
            </span>
            <span style="font-size:0.82rem; color:var(--dim);">${esc(T("move_secure_del"))}</span>
          </label>
        </div>

        <div class="exp-split">
          <aside class="exp-tree" id="ex-tree-pane"></aside>
          <section class="exp-canvas" id="ex-main-pane"></section>
        </div>

        <div id="ex-sel-dock" class="selection-dock hidden"></div>

        <div class="exp-statusbar">
          <span id="ex-statusbar-info"></span>
          <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${esc(es.session.path)}</span>
        </div>
      </div>
    `;

    paintExplorerCanvas(ws, tab);

    $("#ex-up", ws).onclick = () => {
      if (!es.cwd && !es.search) return;
      if (es.cwd) {
        es.cwd = es.cwd.includes("/") ? es.cwd.slice(0, es.cwd.lastIndexOf("/")) : "";
      }
      es.search = "";
      es.selected.clear();
      es.lastSelectedIdx = -1;
      pushHistory(snapshotForTab(tab.id));
      renderExplorer(ws, tab);
    };

    const searchEl = $("#ex-search", ws);
    searchEl.oninput = () => {
      clearTimeout(state.searchDebounce);
      const q = searchEl.value;
      const mySeq = ++state.searchSeq;
      state.searchDebounce = setTimeout(async () => {
        es.search = q;
        es.lastSelectedIdx = -1;
        await loadExplorerData(tab.id);
        if (mySeq !== state.searchSeq) return;
        paintExplorerCanvas(ws, tab);
      }, 120);
    };
    $("#ex-sort", ws).onchange = async (e) => {
      es.sortKey = e.target.value;
      es.lastSelectedIdx = -1;
      await api().set_setting("sort_key", es.sortKey);
      await loadExplorerData(tab.id);
      paintExplorerCanvas(ws, tab);
    };
    $("#ex-vm-list", ws).onclick = async () => {
      es.viewMode = "list";
      await api().set_setting("view_mode", "list");
      $("#ex-vm-list", ws).classList.add("active");
      $("#ex-vm-grid", ws).classList.remove("active");
      $("#ex-grid-sz", ws).classList.add("hidden");
      paintExplorerCanvas(ws, tab);
    };
    $("#ex-vm-grid", ws).onclick = async () => {
      es.viewMode = "grid";
      await api().set_setting("view_mode", "grid");
      $("#ex-vm-grid", ws).classList.add("active");
      $("#ex-vm-list", ws).classList.remove("active");
      $("#ex-grid-sz", ws).classList.remove("hidden");
      paintExplorerCanvas(ws, tab);
    };
    $("#ex-grid-sz", ws).onchange = async (e) => {
      es.gridSize = e.target.value;
      await api().set_setting("grid_size", es.gridSize);
      paintExplorerCanvas(ws, tab);
    };
    $("#ex-secdel", ws).onchange = async (e) => {
      state.boot.settings.secure_delete_on_move = e.target.checked;
      await api().set_setting("secure_delete_on_move", e.target.checked);
    };
    $("#ex-add-f", ws).onclick = async () => {
      const p = await api().pick_files(T("add_files"), ["All files (*.*)"], true);
      if (p.paths && p.paths.length) await explorerAddPaths(tab, ws, p.paths);
    };
    $("#ex-add-d", ws).onclick = async () => {
      const p = await api().pick_folder(T("add_folder"));
      if (p.path) await explorerAddPaths(tab, ws, [p.path]);
    };
    $("#ex-mkdir", ws).onclick = () => explorerMkdir(tab, ws);
    $("#ex-ext-all", ws).onclick = () => explorerExtract(tab, true);
    $("#ex-pw", ws).onclick = () => explorerChangePw(tab);
    $("#ex-opt", ws).onclick = () => explorerOptimize(tab, ws);
    const convBtn = $("#ex-convert-vault", ws);
    if (convBtn) convBtn.onclick = () => explorerConvertToVault(tab, ws);
  }

  function showExplorerContextMenu(x, y, tab, ws) {
    const es = state.explorerState[tab.id];
    const ro = es.session.read_only;
    const menu = $("#ctx-menu");
    const sel = [...es.selected];
    const first = es.items.find((i) => i.path === sel[0]);
    menu.innerHTML = `
      ${first && !first.is_dir ? `<button class="ctx-item" id="cm-open">${ICONS.eye}<span>${esc(T("open"))}</span></button>` : ""}
      <button class="ctx-item" id="cm-ext">${ICONS.download}<span>${esc(T("extract"))}</span></button>
      <button class="ctx-item" id="cm-verify">${ICONS.hash}<span>${esc(T("verify"))}</span></button>
      ${!ro ? `
        <div class="ctx-sep"></div>
        ${sel.length === 1 ? `<button class="ctx-item" id="cm-ren">${ICONS.edit}<span>${esc(T("rename"))}</span></button>` : ""}
        <button class="ctx-item" id="cm-move">${ICONS.move}<span>${esc(T("move_lbl"))}</span></button>
        <button class="ctx-item danger" id="cm-del">${ICONS.trash}<span>${esc(T("delete"))}</span></button>
      ` : ""}
    `;
    menu.style.left = `${Math.min(x, window.innerWidth - 210)}px`;
    menu.style.top = `${Math.min(y, window.innerHeight - 210)}px`;
    menu.classList.remove("hidden");

    const hide = () => menu.classList.add("hidden");
    const openBtn = $("#cm-open", menu);
    if (openBtn) openBtn.onclick = () => {
      hide();
      const idx = es.items.findIndex((i) => i.path === sel[0]);
      if (idx >= 0) openMediaEntry(es.sid, es.items, idx);
    };
    $("#cm-ext", menu).onclick = () => { hide(); explorerExtract(tab, false); };
    $("#cm-verify", menu).onclick = () => { hide(); explorerVerify(tab, sel); };
    const renBtn = $("#cm-ren", menu);
    if (renBtn) renBtn.onclick = () => { hide(); explorerRename(tab, ws); };
    const moveBtn = $("#cm-move", menu);
    if (moveBtn) moveBtn.onclick = () => { hide(); explorerMove(tab, ws); };
    const delBtn = $("#cm-del", menu);
    if (delBtn) delBtn.onclick = () => { hide(); explorerDelete(tab, ws); };
  }

  async function explorerAddPaths(tab, ws, paths) {
    const es = state.explorerState[tab.id];
    const secDelEl = ws ? $("#ex-secdel", ws) : null;
    const secDel = secDelEl ? !!secDelEl.checked : !!state.boot.settings.secure_delete_on_move;
    if (secDel) {
      const ok = await showQuestion(
        T("confirm_shred_title"),
        T("confirm_shred_body").replace("{n}", String(paths.length)),
        { confirmText: T("yes"), cancelText: T("no"), danger: true }
      );
      if (!ok) return;
    }
    const start = secDel
      ? await api().add_items_to_vault(es.sid, es.cwd, paths, true, true)
      : await api().add_items_to_vault(es.sid, es.cwd, paths, false, false);
    if (!start.ok) { await showNotice(T("add_files"), start.error); return; }
    const st = await runTaskModal(T("add_files"), start.task_id);
    if (st.status === "done") {
      toast(`${T("done")} (+${st.result.added})`, "ok");
      renderExplorer(ws, tab);
    } else if (st.status === "error") {
      await showNotice(T("add_files"), st.error);
    }
  }

  async function explorerMkdir(tab, ws) {
    const es = state.explorerState[tab.id];
    const name = await showInputModal(T("new_folder"), T("folder_name"));
    if (!name) return;
    const start = await api().create_folder(es.sid, es.cwd, name);
    if (!start.ok) { await showNotice(T("new_folder"), start.error); return; }
    const st = await runTaskModal(T("new_folder"), start.task_id);
    if (st.status === "done") renderExplorer(ws, tab);
    else if (st.status === "error") await showNotice(T("new_folder"), st.error);
  }

  async function explorerRename(tab, ws) {
    const es = state.explorerState[tab.id];
    const sel = [...es.selected];
    if (sel.length !== 1) return;
    const item = es.items.find((x) => x.path === sel[0]);
    if (!item) return;
    const newName = await showInputModal(T("rename"), T("new_name"), item.name);
    if (!newName || newName === item.name) return;
    const start = await api().rename_entry(es.sid, item.path, newName);
    if (!start.ok) { await showNotice(T("rename"), start.error); return; }
    if (start.noop) return;
    const st = await runTaskModal(T("rename"), start.task_id);
    if (st.status === "done") { es.selected.clear(); renderExplorer(ws, tab); }
    else if (st.status === "error") await showNotice(T("rename"), st.error);
  }

  async function explorerMove(tab, ws) {
    const es = state.explorerState[tab.id];
    const sel = [...es.selected];
    if (!sel.length) return;
    const dest = await showInputModal(T("move_lbl"), T("move_target_prompt"), es.cwd);
    if (dest === null) return;
    const start = await api().move_entries(es.sid, sel, dest.trim().replace(/^\/+|\/+$/g, ""));
    if (!start.ok) { await showNotice(T("move_lbl"), start.error); return; }
    const st = await runTaskModal(T("move_lbl"), start.task_id);
    if (st.status === "done") { es.selected.clear(); renderExplorer(ws, tab); }
    else if (st.status === "error") await showNotice(T("move_lbl"), st.error);
  }

  async function explorerDelete(tab, ws) {
    const es = state.explorerState[tab.id];
    const sel = [...es.selected];
    if (!sel.length) return;
    const ok = await showQuestion(T("delete"), T("confirm_delete", { n: sel.length }), { danger: true });
    if (!ok) return;
    const start = await api().delete_entries(es.sid, sel);
    if (!start.ok) { await showNotice(T("delete"), start.error); return; }
    const st = await runTaskModal(T("delete"), start.task_id);
    if (st.status === "done") { es.selected.clear(); toast(T("done"), "ok"); renderExplorer(ws, tab); }
    else if (st.status === "error") await showNotice(T("delete"), st.error);
  }

  async function explorerExtract(tab, extractAll) {
    const es = state.explorerState[tab.id];
    const sel = [...es.selected];
    if (!extractAll && !sel.length) {
      await showNotice(T("extract"), T("select_first"));
      return;
    }
    const dest = await api().pick_folder(T("extract"));
    if (!dest.path) return;
    const start = await api().extract_entries(es.sid, sel, dest.path, extractAll);
    if (!start.ok) { await showNotice(T("extract"), start.error); return; }
    const st = await runTaskModal(T("extract"), start.task_id);
    if (st.status === "done") await showNotice(T("extract"), `${T("done")}: ${st.result.ok_cnt} → ${st.result.dest}`);
    else if (st.status === "error") await showNotice(T("extract"), st.error);
  }

  async function explorerVerify(tab, paths = null) {
    const es = state.explorerState[tab.id];
    const targetPaths = Array.isArray(paths)
      ? (paths.length ? paths : null)
      : (es.selected && es.selected.size > 0 ? [...es.selected] : null);
    const start = await api().verify_vault(es.sid, targetPaths);
    if (!start.ok) { await showNotice(T("verify"), start.error); return; }
    const st = await runTaskModal(T("verify"), start.task_id);
    if (st.status !== "done") return;
    const rows = st.result.results || [];
    const bad = rows.filter((r) => r.status !== "ok");
    const allText = rows.map((r) => {
      const sha = r.got || r.exp || "-";
      return `[${r.status.toUpperCase()}] ${r.path}\nSHA-256: ${sha}`;
    }).join("\n\n") || T("empty_vault");
    const rowsHtml = rows.length
      ? rows.map((r, idx) => {
          const sha = r.got || r.exp || "-";
          const bCls = r.status === "ok" ? "badge-ok" : "badge-err";
          const expMismatch = (r.status === "modified" && r.exp && r.got && r.exp !== r.got)
            ? `<div style="font-size:0.74rem; color:var(--red); font-family:var(--font-mono); word-break:break-all; margin-top:2px;">EXP: ${esc(r.exp)}</div>`
            : "";
          return `
            <div class="sys-row" style="align-items:flex-start; gap:10px; flex-wrap:nowrap;">
              <div style="min-width:0; flex:1;">
                <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                  <span class="badge ${bCls}">${esc(r.status.toUpperCase())}</span>
                  <span style="font-weight:600; word-break:break-all;">${esc(r.path)}</span>
                </div>
                <div style="font-family:var(--font-mono); font-size:0.78rem; color:var(--dim); user-select:text; word-break:break-all; margin-top:4px;">SHA-256: ${esc(sha)}</div>
                ${expMismatch}
              </div>
              <button class="btn btn-sm" type="button" data-copy-sha-idx="${idx}" title="${esc(T("copy"))}" style="flex-shrink:0;">${ICONS.copy}<span>${esc(T("copy"))}</span></button>
            </div>`;
        }).join("")
      : `<div style="color:var(--dim); padding:12px 0;">${esc(T("empty_vault"))}</div>`;
    openModal({
      title: `${T("verify")} (${rows.length - bad.length}/${rows.length} OK)`,
      wide: true,
      bodyHtml: `<div class="sys-status-list" style="max-height:380px; overflow:auto; padding-right:2px;">${rowsHtml}</div>`,
      footHtml: `
        ${rows.length ? `<button class="btn" id="m-copy-all" type="button">${ICONS.copy}<span>${esc(T("copy"))}</span></button>` : ""}
        <button class="btn btn-primary" id="m-ok" type="button">${esc(T("ok"))}</button>
      `,
      onMount: (box, close) => {
        for (const btn of box.querySelectorAll("[data-copy-sha-idx]")) {
          btn.onclick = async () => {
            const item = rows[Number(btn.getAttribute("data-copy-sha-idx"))];
            const sha = item ? (item.got || item.exp || "") : "";
            if (!sha) return;
            const r = await api().copy_to_clipboard(sha, false);
            if (r && r.ok) toast(T("copied"), "ok");
            else toast(T("clip_unavail"), "err");
          };
        }
        const cpAll = $("#m-copy-all", box);
        if (cpAll) cpAll.onclick = async () => {
          const r = await api().copy_to_clipboard(allText, false);
          if (r && r.ok) toast(T("copied"), "ok");
          else toast(T("clip_unavail"), "err");
        };
        $("#m-ok", box).onclick = () => close(true);
      },
    });
  }

  async function explorerChangePw(tab) {
    const es = state.explorerState[tab.id];
    const res = await showPasswordModal({ title: T("change_pw"), confirm: true, showHint: true, requireOld: true });
    if (!res) return;
    const start = await api().change_password(es.sid, res.oldPassword, res.password, res.hint);
    if (!start.ok) { await showNotice(T("change_pw"), start.error); return; }
    const st = await runTaskModal(T("change_pw"), start.task_id);
    if (st.status === "done") toast(T("pw_changed"), "ok");
    else if (st.status === "error") await showNotice(T("change_pw"), st.error);
  }

  function fmtBytes(n) {
    const num = Math.max(0, Number(n) || 0);
    if (num < 1024) return `${Math.round(num)} B`;
    const units = ["KB", "MB", "GB", "TB"];
    let val = num / 1024;
    let idx = 0;
    while (val >= 1024 && idx < units.length - 1) {
      val /= 1024;
      idx += 1;
    }
    return `${val >= 100 ? val.toFixed(0) : val.toFixed(1)} ${units[idx]}`;
  }

  async function explorerOptimize(tab, ws) {
    const es = state.explorerState[tab.id];
    const start = await api().optimize_vault(es.sid);
    if (!start.ok) { await showNotice(T("optimize_vault"), start.error); return; }
    const st = await runTaskModal(T("optimize_vault"), start.task_id);
    if (st.status === "done") {
      const r = st.result || {};
      toast(T("optimize_done", { n: r.compressed_files || 0, saved: fmtBytes(r.saved_bytes || 0) }), "ok");
      renderExplorer(ws, tab);
    } else if (st.status === "error") {
      await showNotice(T("optimize_vault"), st.error);
    }
  }

  async function explorerConvertToVault(tab, ws) {
    const es = state.explorerState[tab.id];
    if (!es || !es.session || !es.session.is_archive) return;
    const isNested = !!es.session.is_nested;
    const rawName = String(es.session.name || "Archive");
    const stem = rawName.replace(/\.[^.]+$/, "") || "Archive";
    let defaultDest = "";
    if (!isNested && es.session.path) {
      const p = String(es.session.path);
      const sepIdx = Math.max(p.lastIndexOf("\\"), p.lastIndexOf("/"));
      const dir = sepIdx >= 0 ? p.slice(0, sepIdx + 1) : "";
      defaultDest = `${dir}${stem}.avlt`;
    }

    const form = await new Promise((resolve) => {
      let settled = false;
      let strengthTimer = null;
      let reqSeq = 0;
      const bodyHtml = `
        <div style="margin-bottom:12px;">
          <label class="form-label" style="display:block; margin-bottom:5px;">${esc(T("convert_vault_dest"))}</label>
          <div style="display:flex; gap:8px;">
            <input type="text" class="input" id="cv-dest" value="${esc(defaultDest)}" placeholder="${esc(stem)}.avlt" style="flex:1;" />
            <button class="btn" id="cv-browse" type="button">${ICONS.folder}</button>
          </div>
        </div>
        <div style="margin-bottom:11px;">
          <label class="form-label" style="display:block; margin-bottom:5px;">${esc(T("new_pw"))}</label>
          <input type="password" class="input" id="cv-pw1" />
          <div class="pw-strength-track"><div class="pw-strength-fill" id="cv-pw-bar"></div></div>
          <div style="font-size:0.78rem; color:var(--dim); margin-top:5px;" id="cv-pw-lvl">${esc(T("strength"))}: -</div>
          ${renderPwGenRow("cv")}
        </div>
        <div style="margin-bottom:11px;">
          <label class="form-label" style="display:block; margin-bottom:5px;">${esc(T("password2"))}</label>
          <input type="password" class="input" id="cv-pw2" />
        </div>
        <div style="margin-bottom:11px;">
          <label class="form-label" style="display:block; margin-bottom:5px;">${esc(T("pw_hint_opt"))}</label>
          <input type="text" class="input" id="cv-hint" />
        </div>
        <label class="check-label" style="margin-top:4px;">
          <input type="checkbox" id="cv-show-pw" /> <span>${esc(T("show_pw"))}</span>
        </label>
        ${!isNested ? `
          <label class="check-label" style="margin-top:8px; color:var(--yellow);">
            <input type="checkbox" id="cv-del-src" /> <span>${esc(T("convert_del_src"))}</span>
          </label>` : ""}
        <div id="cv-err" style="margin-top:8px; color:var(--red); font-size:0.84rem;"></div>
      `;
      openModal({
        title: T("convert_vault_title"),
        bodyHtml,
        footHtml: `
          <button class="btn" id="cv-cancel" type="button">${esc(T("cancel"))}</button>
          <button class="btn btn-primary" id="cv-ok" type="button">${ICONS.vault}<span>${esc(T("convert_to_vault"))}</span></button>
        `,
        onMount: (box, close) => {
          const destEl = $("#cv-dest", box);
          const pw1 = $("#cv-pw1", box);
          const pw2 = $("#cv-pw2", box);
          const hintEl = $("#cv-hint", box);
          const delEl = $("#cv-del-src", box);
          const errEl = $("#cv-err", box);
          const bar = $("#cv-pw-bar", box);
          const lvlEl = $("#cv-pw-lvl", box);
          const cols = ["#f87171", "#ff8040", "#fbbf24", "#8cd964", "#34d399"];
          bindPwGenControls(box, "cv", { pw1, pw2, showChk: $("#cv-show-pw", box), bar, lvlEl, errEl });
          $("#cv-browse", box).onclick = async () => {
            const pick = await api().pick_save_file(`${stem}.avlt`, ["AnemoVault (*.avlt)", "All files (*.*)"]);
            if (pick && pick.path) destEl.value = pick.path;
          };
          $("#cv-show-pw", box).onchange = (e) => {
            const t = e.target.checked ? "text" : "password";
            pw1.type = t;
            pw2.type = t;
          };
          pw1.addEventListener("input", () => {
            if (strengthTimer) clearTimeout(strengthTimer);
            const val = pw1.value;
            const seq = ++reqSeq;
            strengthTimer = setTimeout(async () => {
              try {
                const res = await api().check_password_strength(val);
                if (seq !== reqSeq || !box.isConnected || !res) return;
                bar.style.width = `${Math.min(100, (res.level + 1) * 20)}%`;
                bar.style.backgroundColor = cols[res.level] || cols[0];
                lvlEl.textContent = `${T("strength")}: ${res.label} (${res.bits} bits)`;
              } catch (_) {}
            }, 150);
          });
          const submit = () => {
            const dest = destEl.value.trim();
            if (!dest) { errEl.textContent = T("convert_vault_dest"); return; }
            if (!pw1.value) { errEl.textContent = T("pw_empty"); return; }
            if (pw1.value !== pw2.value) { errEl.textContent = T("pw_mismatch"); return; }
            settled = true;
            close();
            resolve({
              dest,
              password: pw1.value,
              hint: hintEl.value.trim(),
              secureDel: !!(delEl && delEl.checked),
            });
          };
          $("#cv-ok", box).onclick = submit;
          $("#cv-cancel", box).onclick = () => { settled = true; close(); resolve(null); };
          pw2.addEventListener("keydown", (e) => { if (e.key === "Enter") submit(); });
          pw1.addEventListener("keydown", (e) => { if (e.key === "Enter") submit(); });
          setTimeout(() => (defaultDest ? pw1 : destEl).focus(), 40);
        },
        onClose: () => {
          if (strengthTimer) clearTimeout(strengthTimer);
          if (!settled) resolve(null);
        },
      });
    });

    if (!form) return;
    if (form.secureDel) {
      const okDel = await showQuestion(
        T("confirm_shred_title"),
        T("confirm_shred_body").replace("{n}", "1"),
        { confirmText: T("yes"), cancelText: T("no"), danger: true }
      );
      if (!okDel) return;
    }
    const start = await api().convert_archive_to_vault(
      es.sid,
      form.dest,
      form.password,
      form.hint,
      form.secureDel,
      form.secureDel
    );
    if (!start.ok) { await showNotice(T("convert_to_vault"), start.error); return; }
    const st = await runTaskModal(T("convert_to_vault"), start.task_id);
    if (st.status === "done") {
      const r = st.result || {};
      if (r.deleted_source) {
        await closeTab(tab.id);
      }
      const openNow = await showQuestion(T("convert_to_vault"), T("convert_done_open"));
      if (openNow && r.path) {
        const openRes = await api().open_vault(r.path, form.password);
        if (openRes && openRes.ok) {
          state.boot = await api().get_bootstrap();
          openExplorerTab(openRes.session, "");
        } else if (openRes && openRes.error) {
          await showNotice(T("open_vault"), openRes.error);
        }
      } else {
        toast(T("done"), "ok");
      }
    } else if (st.status === "error") {
      await showNotice(T("convert_to_vault"), st.error);
    }
  }

  // ---- Built-in Immersive Viewer & Custom Media Player ----
  function fmtMediaTime(sec) {
    if (!Number.isFinite(sec) || sec < 0) return "0:00";
    const s = Math.floor(sec);
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const r = s % 60;
    const pad = (n) => String(n).padStart(2, "0");
    return h > 0 ? `${h}:${pad(m)}:${pad(r)}` : `${m}:${pad(r)}`;
  }

  function openHotkeysModal() {
    openModal({
      title: T("hotkeys_title"),
      wide: true,
      bodyHtml: `
        <div class="hk-grid">
          <div class="hk-group">
            <div class="hk-group-title">${esc(T("hk_grp_nav"))}</div>
            <div class="hk-row"><span>${esc(T("nav_back"))}</span><span class="hk-kbd">Alt + ← / Mouse4</span></div>
            <div class="hk-row"><span>${esc(T("nav_forward"))}</span><span class="hk-kbd">Alt + → / Mouse5</span></div>
            <div class="hk-row"><span>${esc(T("lock_all"))}</span><span class="hk-kbd">Ctrl + Shift + L</span></div>
            <div class="hk-row"><span>${esc(T("panic_btn"))}</span><span class="hk-kbd">Ctrl + Shift + X</span></div>
            <div class="hk-row"><span>${esc(T("hotkeys_title"))}</span><span class="hk-kbd">?</span></div>
          </div>
          <div class="hk-group">
            <div class="hk-group-title">${esc(T("hk_grp_exp"))}</div>
            <div class="hk-row"><span>${esc(T("search"))}</span><span class="hk-kbd">Ctrl + F</span></div>
            <div class="hk-row"><span>${esc(T("hk_select_all"))}</span><span class="hk-kbd">Ctrl + A</span></div>
            <div class="hk-row"><span>${esc(T("open"))}</span><span class="hk-kbd">Enter</span></div>
            <div class="hk-row"><span>${esc(T("hk_up_back"))}</span><span class="hk-kbd">Backspace</span></div>
            <div class="hk-row"><span>${esc(T("rename"))}</span><span class="hk-kbd">F2</span></div>
            <div class="hk-row"><span>${esc(T("delete"))}</span><span class="hk-kbd">Delete</span></div>
          </div>
          <div class="hk-group">
            <div class="hk-group-title">${esc(T("hk_grp_media"))}</div>
            <div class="hk-row"><span>${esc(T("hk_prev_next"))}</span><span class="hk-kbd">← / →</span></div>
            <div class="hk-row"><span>${esc(T("hk_play_pause"))}</span><span class="hk-kbd">Space / K</span></div>
            <div class="hk-row"><span>${esc(T("hk_seek"))}</span><span class="hk-kbd">Shift+←/→ / J, L</span></div>
            <div class="hk-row"><span>${esc(T("hk_frame_step"))}</span><span class="hk-kbd">, / .</span></div>
            <div class="hk-row"><span>${esc(T("hk_jump_pct"))}</span><span class="hk-kbd">0 – 9</span></div>
            <div class="hk-row"><span>${esc(T("hk_vol_ud"))}</span><span class="hk-kbd">↑ / ↓</span></div>
            <div class="hk-row"><span>${esc(T("hk_mute_fs"))}</span><span class="hk-kbd">M / F</span></div>
            <div class="hk-row"><span>${esc(T("hk_speed"))}</span><span class="hk-kbd">[ / ] / \\</span></div>
            <div class="hk-row"><span>${esc(T("hk_loop_auto"))}</span><span class="hk-kbd">R</span></div>
            <div class="hk-row"><span>${esc(T("hk_pip"))}</span><span class="hk-kbd">P</span></div>
            <div class="hk-row"><span>${esc(T("hk_img_zoom_rot"))}</span><span class="hk-kbd">+ / - / Wheel / R</span></div>
            <div class="hk-row"><span>${esc(T("hk_close_back"))}</span><span class="hk-kbd">Esc</span></div>
          </div>
        </div>
      `,
      footHtml: `<button class="btn btn-primary" id="m-ok" type="button">${esc(T("ok"))}</button>`,
      onMount: (box, close) => { $("#m-ok", box).onclick = () => close(true); },
    });
  }

  function mountMediaController({ ws, tab, vs, ent, stageEl, mediaSrc, kind, onSwitch, onToggleFullscreen }) {
    const optsFullscreen = onToggleFullscreen;
    const settings = (state.boot && state.boot.settings) || {};
    let volPct = Math.max(0, Math.min(100, Number(settings.volume ?? 80)));
    let repeatMode = Math.max(0, Math.min(2, Number(settings.repeat ?? 0))); // 0=off, 1=auto-next, 2=repeat-one
    let speed = Number(vs.lastSpeed || 1.0);
    let muted = !!vs.lastMuted;
    let abA = null;
    let abB = null;
    let osdTimer = null;
    let hudTimer = null;
    let rafId = 0;
    let volSaveTimer = null;
    let audioCtx = null;

    const speeds = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0];
    const repeatLabels = [T("loop_off"), T("auto_next"), T("repeat_one")];

    const seekHtml = `
      <div class="av-seek-row">
        <span class="av-time" id="av-t-cur">0:00</span>
        <div class="av-seek-wrap" id="av-seek">
          <div class="av-seek-track">
            <div class="av-seek-buf" id="av-s-buf"></div>
            <div class="av-seek-ab hidden" id="av-s-ab"></div>
            <div class="av-seek-fill" id="av-s-fill"></div>
            <div class="av-seek-thumb" id="av-s-thumb"></div>
          </div>
          <div class="av-seek-tip" id="av-s-tip">0:00</div>
        </div>
        <span class="av-time right" id="av-t-dur">0:00</span>
      </div>
    `;

    if (kind === "audio") {
      stageEl.classList.remove("is-video-stage");
      const bars = Array.from({ length: 16 }, () => `<span class="av-eq-bar"></span>`).join("");
      stageEl.innerHTML = `
        <div class="av-audio-player">
          <div class="av-osd" id="av-osd"></div>
          <audio id="av-media" preload="auto"></audio>
          <div class="av-audio-top">
            <div class="av-disc" id="av-disc">${ICONS.audio}</div>
            <div class="av-audio-meta">
              <div class="av-track-title" title="${esc(ent.name)}">${esc(ent.name)}</div>
              <div class="av-track-sub">
                <span class="badge badge-accent">${esc((ent.ext || "AUDIO").toUpperCase())}</span>
                <span class="badge">${esc(ent.size_fmt)}</span>
                <span class="badge">${vs.idx + 1} / ${vs.items.length}</span>
              </div>
            </div>
            <div class="av-eq-bars" id="av-eq">${bars}</div>
          </div>

          ${seekHtml}

          <div class="av-transport">
            <button class="av-ctl-btn" id="av-rep" type="button" title="${esc(T("hk_loop_auto"))} (R)">${ICONS.repeat}</button>
            <button class="av-ctl-btn" id="av-prev" type="button" ${vs.idx <= 0 ? "disabled" : ""} title="${esc(T("prev_lbl"))} (←)">${ICONS.skipBack}</button>
            <button class="av-ctl-btn" id="av-rw" type="button" title="-10s (J)">${ICONS.rewind}</button>
            <button class="av-play-btn" id="av-play" type="button" title="${esc(T("hk_play_pause"))} (Space)">${ICONS.play}</button>
            <button class="av-ctl-btn" id="av-ff" type="button" title="+10s (L)">${ICONS.fastFwd}</button>
            <button class="av-ctl-btn" id="av-next" type="button" ${vs.idx >= vs.items.length - 1 ? "disabled" : ""} title="${esc(T("next_lbl"))} (→)">${ICONS.skipFwd}</button>
            <button class="av-ctl-btn" id="av-ab" type="button" title="${esc(T("ab_loop"))}">A-B</button>
          </div>

          <div class="av-secondary-row">
            <div class="av-vol-box">
              <button class="av-ctl-btn" id="av-mute" type="button" title="${esc(T("mute_lbl"))} (M)">${ICONS.volume}</button>
              <input class="av-vol-slider" id="av-vol" type="range" min="0" max="100" value="${volPct}" />
              <span id="av-vol-lbl" style="font-size:0.74rem; color:var(--dim); min-width:34px;">${volPct}%</span>
            </div>
            <div style="display:flex; align-items:center; gap:6px;">
              <button class="av-pill-btn" id="av-rep-lbl" type="button">${esc(repeatLabels[repeatMode])}</button>
              <button class="av-pill-btn" id="av-spd" type="button" title="${esc(T("speed_lbl"))} ([ / ])">${speed}x</button>
              <button class="av-ctl-btn" id="av-hk" type="button" title="${esc(T("hotkeys_title"))} (?)">${ICONS.keyboard}</button>
            </div>
          </div>
        </div>
      `;
    } else {
      stageEl.classList.add("is-video-stage");
      stageEl.innerHTML = `
        <div class="av-video-player" id="av-vwrap">
          <video id="av-media" preload="auto" playsinline></video>
          <div class="av-osd" id="av-osd"></div>
          <div class="av-video-hud" id="av-hud">
            ${seekHtml}
            <div class="av-video-hud-row">
              <div class="av-video-hud-left">
                <button class="av-ctl-btn" id="av-prev" type="button" ${vs.idx <= 0 ? "disabled" : ""} title="${esc(T("prev_lbl"))} (←)">${ICONS.skipBack}</button>
                <button class="av-ctl-btn" id="av-rw" type="button" title="-10s (J)">${ICONS.rewind}</button>
                <button class="av-play-btn" id="av-play" type="button" style="width:38px; height:38px;" title="${esc(T("hk_play_pause"))} (Space)">${ICONS.play}</button>
                <button class="av-ctl-btn" id="av-ff" type="button" title="+10s (L)">${ICONS.fastFwd}</button>
                <button class="av-ctl-btn" id="av-next" type="button" ${vs.idx >= vs.items.length - 1 ? "disabled" : ""} title="${esc(T("next_lbl"))} (→)">${ICONS.skipFwd}</button>
                <div class="av-vol-box" style="margin-left:6px;">
                  <button class="av-ctl-btn" id="av-mute" type="button" title="${esc(T("mute_lbl"))} (M)">${ICONS.volume}</button>
                  <input class="av-vol-slider" id="av-vol" type="range" min="0" max="100" value="${volPct}" style="width:76px;" />
                </div>
              </div>
              <div class="av-video-hud-right">
                <button class="av-pill-btn" id="av-ab" type="button" title="${esc(T("ab_loop"))}">A-B</button>
                <button class="av-pill-btn" id="av-rep-lbl" type="button" title="${esc(T("hk_loop_auto"))} (R)">${esc(repeatLabels[repeatMode])}</button>
                <button class="av-pill-btn" id="av-spd" type="button" title="${esc(T("speed_lbl"))} ([ / ])">${speed}x</button>
                ${document.pictureInPictureEnabled ? `<button class="av-ctl-btn" id="av-pip" type="button" title="${esc(T("hk_pip"))} (P)">${ICONS.pip}</button>` : ""}
                <button class="av-ctl-btn" id="av-hk" type="button" title="${esc(T("hotkeys_title"))} (?)">${ICONS.keyboard}</button>
                <button class="av-ctl-btn" id="av-fs" type="button" title="${esc(T("fullscreen"))} (F)">${ICONS.maximize}</button>
              </div>
            </div>
          </div>
        </div>
      `;
    }

    const mediaEl = $("#av-media", stageEl);
    const osdEl = $("#av-osd", stageEl);
    const playBtn = $("#av-play", stageEl);
    const muteBtn = $("#av-mute", stageEl);
    const volSlider = $("#av-vol", stageEl);
    const volLbl = $("#av-vol-lbl", stageEl);
    const spdBtn = $("#av-spd", stageEl);
    const repBtn = $("#av-rep", stageEl);
    const repLblBtn = $("#av-rep-lbl", stageEl);
    const abBtn = $("#av-ab", stageEl);
    const seekWrap = $("#av-seek", stageEl);
    const fillEl = $("#av-s-fill", stageEl);
    const bufEl = $("#av-s-buf", stageEl);
    const abEl = $("#av-s-ab", stageEl);
    const thumbEl = $("#av-s-thumb", stageEl);
    const tipEl = $("#av-s-tip", stageEl);
    const curEl = $("#av-t-cur", stageEl);
    const durEl = $("#av-t-dur", stageEl);
    const vwrap = $("#av-vwrap", stageEl);
    const fsBtn = $("#av-fs", stageEl);
    const pipBtn = $("#av-pip", stageEl);
    const discEl = $("#av-disc", stageEl);
    const eqBars = [...stageEl.querySelectorAll(".av-eq-bar")];

    let disposed = false;

    const showOsd = (msg) => {
      if (!osdEl || disposed) return;
      osdEl.textContent = msg;
      osdEl.classList.add("show");
      clearTimeout(osdTimer);
      osdTimer = setTimeout(() => { if (osdEl) osdEl.classList.remove("show"); }, 950);
    };

    const bumpHud = () => {
      if (!vwrap) return;
      vwrap.classList.remove("hud-hidden");
      clearTimeout(hudTimer);
      if (!mediaEl.paused && !mediaEl.ended) {
        hudTimer = setTimeout(() => { if (vwrap && !mediaEl.paused) vwrap.classList.add("hud-hidden"); }, 2500);
      }
    };

    const syncButtons = () => {
      if (disposed) return;
      const isPlaying = !mediaEl.paused && !mediaEl.ended;
      if (playBtn) playBtn.innerHTML = isPlaying ? ICONS.pause : ICONS.play;
      if (discEl) discEl.classList.toggle("playing", isPlaying);
      if (muteBtn) muteBtn.innerHTML = (muted || volPct === 0) ? ICONS.volumeMute : ICONS.volume;
      if (volSlider) volSlider.value = muted ? 0 : volPct;
      if (volLbl) volLbl.textContent = `${muted ? 0 : volPct}%`;
      if (spdBtn) spdBtn.textContent = `${speed}x`;
      if (repBtn) repBtn.classList.toggle("active", repeatMode !== 0);
      if (repLblBtn) {
        repLblBtn.textContent = repeatLabels[repeatMode];
        repLblBtn.classList.toggle("active", repeatMode !== 0);
      }
      if (abBtn) {
        abBtn.classList.toggle("active", abA !== null);
        abBtn.textContent = abA !== null && abB === null ? "A…" : abA !== null && abB !== null ? "A↔B" : "A-B";
      }
      if (fsBtn) fsBtn.innerHTML = (state.isTrueFullscreen || document.fullscreenElement) ? ICONS.minimize : ICONS.maximize;
      bumpHud();
      updateTabPlayingIndicators();
    };

    const updateTimeline = () => {
      if (disposed) return;
      const dur = Number.isFinite(mediaEl.duration) && mediaEl.duration > 0 ? mediaEl.duration : 0;
      const cur = mediaEl.currentTime || 0;
      const pct = dur > 0 ? Math.max(0, Math.min(100, (cur / dur) * 100)) : 0;
      if (fillEl) fillEl.style.width = `${pct}%`;
      if (thumbEl) thumbEl.style.left = `${pct}%`;
      if (curEl) curEl.textContent = fmtMediaTime(cur);
      if (durEl) durEl.textContent = fmtMediaTime(dur);
      if (bufEl && dur > 0 && mediaEl.buffered && mediaEl.buffered.length) {
        const end = mediaEl.buffered.end(mediaEl.buffered.length - 1);
        bufEl.style.width = `${Math.min(100, (end / dur) * 100)}%`;
      }
      if (abEl) {
        if (abA !== null && abB !== null && dur > 0) {
          abEl.classList.remove("hidden");
          abEl.style.left = `${(abA / dur) * 100}%`;
          abEl.style.width = `${Math.max(0.5, ((abB - abA) / dur) * 100)}%`;
        } else {
          abEl.classList.add("hidden");
        }
      }
    };

    const persistVolume = (v) => {
      if (state.boot && state.boot.settings) state.boot.settings.volume = v;
      clearTimeout(volSaveTimer);
      volSaveTimer = setTimeout(() => { api().set_setting("volume", v).catch(() => {}); }, 250);
    };

    const setVolume = (nextPct, announce = true) => {
      volPct = Math.max(0, Math.min(100, Math.round(nextPct)));
      muted = false;
      vs.lastMuted = false;
      mediaEl.muted = false;
      mediaEl.volume = volPct / 100;
      persistVolume(volPct);
      syncButtons();
      if (announce) showOsd(`Vol ${volPct}%`);
    };

    const toggleMute = () => {
      muted = !muted;
      vs.lastMuted = muted;
      mediaEl.muted = muted;
      syncButtons();
      showOsd(muted ? "Muted" : `Vol ${volPct}%`);
    };

    const togglePlay = () => {
      if (mediaEl.paused) mediaEl.play().catch(() => {});
      else mediaEl.pause();
    };

    const seekBy = (deltaSec) => {
      const dur = Number.isFinite(mediaEl.duration) ? mediaEl.duration : 0;
      const target = Math.max(0, dur > 0 ? Math.min(dur, mediaEl.currentTime + deltaSec) : Math.max(0, mediaEl.currentTime + deltaSec));
      mediaEl.currentTime = target;
      updateTimeline();
      showOsd(`${deltaSec >= 0 ? "+" : ""}${deltaSec}s (${fmtMediaTime(target)})`);
    };

    const seekPct = (frac) => {
      const dur = Number.isFinite(mediaEl.duration) ? mediaEl.duration : 0;
      if (dur <= 0) return;
      mediaEl.currentTime = Math.max(0, Math.min(dur, dur * frac));
      updateTimeline();
      showOsd(`${Math.round(frac * 100)}% (${fmtMediaTime(mediaEl.currentTime)})`);
    };

    const setSpeed = (sp) => {
      speed = Math.max(0.25, Math.min(4.0, sp));
      vs.lastSpeed = speed;
      mediaEl.playbackRate = speed;
      syncButtons();
      showOsd(`Speed ${speed}x`);
    };

    const stepSpeed = (dir) => {
      let idx = speeds.findIndex((x) => x >= speed - 0.01);
      if (idx < 0) idx = 2;
      idx = Math.max(0, Math.min(speeds.length - 1, idx + dir));
      setSpeed(speeds[idx]);
    };

    const cycleRepeat = () => {
      repeatMode = (repeatMode + 1) % 3;
      if (state.boot && state.boot.settings) state.boot.settings.repeat = repeatMode;
      api().set_setting("repeat", repeatMode).catch(() => {});
      syncButtons();
      showOsd(repeatLabels[repeatMode]);
    };

    const toggleAbLoop = () => {
      if (abA === null) {
        abA = mediaEl.currentTime || 0;
        abB = null;
        showOsd(`Loop A: ${fmtMediaTime(abA)}`);
      } else if (abB === null) {
        const cur = mediaEl.currentTime || 0;
        if (cur > abA + 0.2) {
          abB = cur;
          showOsd(`Loop A-B: ${fmtMediaTime(abA)} → ${fmtMediaTime(abB)}`);
        } else {
          abA = null; abB = null;
          showOsd("A-B Cleared");
        }
      } else {
        abA = null; abB = null;
        showOsd("A-B Cleared");
      }
      syncButtons();
      updateTimeline();
    };

    const toggleFullscreen = async () => {
      if (typeof optsFullscreen === "function") {
        await optsFullscreen();
        setTimeout(syncButtons, 30);
        return;
      }
      const target = vwrap || stageEl;
      if (!target) return;
      try {
        if (document.fullscreenElement) await document.exitFullscreen();
        else if (target.requestFullscreen) await target.requestFullscreen();
      } catch (_) {}
      setTimeout(syncButtons, 50);
    };

    const togglePip = async () => {
      if (kind !== "video" || !document.pictureInPictureEnabled) return;
      try {
        if (document.pictureInPictureElement) await document.exitPictureInPicture();
        else if (mediaEl.requestPictureInPicture) await mediaEl.requestPictureInPicture();
      } catch (_) {}
    };

    // Equalizer bar animation while playing
    let analyser = null;
    let freqData = null;
    const initEqAudio = () => {
      if (kind !== "audio" || analyser) return;
      try {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return;
        audioCtx = new AC();
        const srcNode = audioCtx.createMediaElementSource(mediaEl);
        analyser = audioCtx.createAnalyser();
        analyser.fftSize = 64;
        srcNode.connect(analyser);
        analyser.connect(audioCtx.destination);
        freqData = new Uint8Array(analyser.frequencyBinCount);
      } catch (_) {
        analyser = null;
      }
    };

    const eqTick = () => {
      if (disposed) return;
      if (eqBars.length) {
        if (!mediaEl.paused && !mediaEl.ended) {
          if (analyser && freqData) {
            analyser.getByteFrequencyData(freqData);
            eqBars.forEach((b, i) => {
              const v = freqData[i % freqData.length] || 0;
              b.style.height = `${Math.max(16, Math.min(100, (v / 255) * 100))}%`;
            });
          } else {
            const t = performance.now() * 0.008;
            eqBars.forEach((b, i) => {
              const v = 25 + Math.abs(Math.sin(t + i * 0.7)) * 70;
              b.style.height = `${v}%`;
            });
          }
        } else {
          eqBars.forEach((b) => { b.style.height = "18%"; });
        }
      }
      rafId = requestAnimationFrame(eqTick);
    };
    if (eqBars.length) rafId = requestAnimationFrame(eqTick);

    // Seekbar drag / scrub
    if (seekWrap) {
      let dragging = false;
      const calcFrac = (clientX) => {
        const rect = seekWrap.getBoundingClientRect();
        return rect.width > 0 ? Math.max(0, Math.min(1, (clientX - rect.left) / rect.width)) : 0;
      };
      const applyScrub = (clientX) => {
        const dur = Number.isFinite(mediaEl.duration) ? mediaEl.duration : 0;
        const f = calcFrac(clientX);
        if (dur > 0) {
          mediaEl.currentTime = dur * f;
          updateTimeline();
        }
      };
      seekWrap.addEventListener("mousemove", (ev) => {
        const dur = Number.isFinite(mediaEl.duration) ? mediaEl.duration : 0;
        const f = calcFrac(ev.clientX);
        if (tipEl) {
          tipEl.style.left = `${f * 100}%`;
          tipEl.textContent = fmtMediaTime(dur * f);
        }
        if (dragging) applyScrub(ev.clientX);
      });
      seekWrap.addEventListener("mousedown", (ev) => {
        ev.preventDefault();
        dragging = true;
        seekWrap.classList.add("dragging");
        applyScrub(ev.clientX);
        const onMove = (me) => { if (dragging) applyScrub(me.clientX); };
        const onUp = () => {
          dragging = false;
          seekWrap.classList.remove("dragging");
          window.removeEventListener("mousemove", onMove);
          window.removeEventListener("mouseup", onUp);
        };
        window.addEventListener("mousemove", onMove);
        window.addEventListener("mouseup", onUp);
      });
    }

    // Wire buttons & media events
    mediaEl.volume = volPct / 100;
    mediaEl.muted = muted;
    mediaEl.playbackRate = speed;
    mediaEl.src = mediaSrc;

    mediaEl.addEventListener("loadedmetadata", updateTimeline);
    mediaEl.addEventListener("progress", updateTimeline);
    mediaEl.addEventListener("timeupdate", () => {
      if (abA !== null && abB !== null && mediaEl.currentTime >= abB) {
        mediaEl.currentTime = abA;
      }
      updateTimeline();
    });
    mediaEl.addEventListener("play", () => {
      if (audioCtx && audioCtx.state === "suspended") audioCtx.resume().catch(() => {});
      if (kind === "audio" && !analyser) initEqAudio();
      syncButtons();
    });
    mediaEl.addEventListener("pause", syncButtons);
    mediaEl.addEventListener("ended", () => {
      syncButtons();
      if (repeatMode === 2) {
        mediaEl.currentTime = 0;
        mediaEl.play().catch(() => {});
      } else if (repeatMode === 1 && vs.idx < vs.items.length - 1) {
        onSwitch(1);
      }
    });

    if (playBtn) playBtn.onclick = togglePlay;
    if (muteBtn) muteBtn.onclick = toggleMute;
    if (volSlider) {
      volSlider.oninput = (e) => setVolume(Number(e.target.value), false);
      volSlider.onchange = () => volSlider.blur();
    }
    if (spdBtn) spdBtn.onclick = () => {
      const nextIdx = (speeds.findIndex((x) => Math.abs(x - speed) < 0.02) + 1) % speeds.length;
      setSpeed(speeds[nextIdx]);
    };
    if (repBtn) repBtn.onclick = cycleRepeat;
    if (repLblBtn) repLblBtn.onclick = cycleRepeat;
    if (abBtn) abBtn.onclick = toggleAbLoop;
    if ($("#av-prev", stageEl)) $("#av-prev", stageEl).onclick = () => onSwitch(-1);
    if ($("#av-next", stageEl)) $("#av-next", stageEl).onclick = () => onSwitch(1);
    if ($("#av-rw", stageEl)) $("#av-rw", stageEl).onclick = () => seekBy(-10);
    if ($("#av-ff", stageEl)) $("#av-ff", stageEl).onclick = () => seekBy(10);
    if ($("#av-hk", stageEl)) $("#av-hk", stageEl).onclick = openHotkeysModal;
    if (fsBtn) fsBtn.onclick = toggleFullscreen;
    if (pipBtn) pipBtn.onclick = togglePip;

    if (vwrap) {
      mediaEl.onclick = (ev) => {
        if (ev.button !== 0) return;
        const rect = vwrap.getBoundingClientRect();
        const rx = rect.width > 0 ? (ev.clientX - rect.left) / rect.width : 0.5;
        const ry = rect.height > 0 ? (ev.clientY - rect.top) / rect.height : 0.5;
        const inCenter = rx >= 0.25 && rx <= 0.75 && ry >= 0.20 && ry <= 0.80;
        if (inCenter) {
          togglePlay();
        } else {
          clearTimeout(hudTimer);
          vwrap.classList.add("hud-hidden");
        }
      };
      mediaEl.ondblclick = toggleFullscreen;
      vwrap.addEventListener("mousemove", bumpHud);
      vwrap.addEventListener("mouseleave", () => {
        if (!mediaEl.paused) vwrap.classList.add("hud-hidden");
      });
    }

    syncButtons();
    mediaEl.play().catch(() => { syncButtons(); });

    const player = {
      kind,
      mediaEl,
      togglePlay,
      seekBy,
      seekPct,
      setVolume,
      getVolume: () => volPct,
      toggleMute,
      stepSpeed,
      resetSpeed: () => setSpeed(1.0),
      cycleRepeat,
      toggleAbLoop,
      toggleFullscreen,
      togglePip,
      showOsd,
      syncUi: syncButtons,
      updateTimeline,
    };

    const cleanup = () => {
      disposed = true;
      clearTimeout(osdTimer);
      clearTimeout(hudTimer);
      clearTimeout(volSaveTimer);
      if (rafId) cancelAnimationFrame(rafId);
      try {
        mediaEl.pause();
        mediaEl.removeAttribute("src");
        mediaEl.load();
      } catch (_) {}
      if (audioCtx) {
        try { audioCtx.close(); } catch (_) {}
        audioCtx = null;
      }
      updateTabPlayingIndicators();
    };

    return { player, cleanup };
  }

  async function renderViewer(ws, tab, opts = {}) {
    const vs = opts.isInline ? state.inlineViewer : state.viewerState[tab.id];
    if (!vs) return;
    const ent = vs.items[vs.idx];
    if (!ent) return;

    const isPersistentTab = !opts.isInline && !state.viewerWinId;
    const isBgSwitch = isPersistentTab && tab.id !== state.activeTabId;
    const existingRec = isPersistentTab ? state.bgViewers[tab.id] : null;

    // Fast re-attach when returning to a tab with live AV playback (no reload, no rewind)
    if (isPersistentTab && !opts.isSwitch && existingRec && existingRec.entryId === ent.id) {
      tab.title = ent.name;
      ws.innerHTML = "";
      ws.appendChild(existingRec.slotEl);
      state.activePlayer = existingRec.player;
      state.activeViewerCleanup = existingRec.cleanup;
      state.activeViewerTabId = tab.id;
      if (typeof existingRec.player.syncUi === "function") existingRec.player.syncUi();
      if (typeof existingRec.player.updateTimeline === "function") existingRec.player.updateTimeline();
      renderChrome();
      updateTabPlayingIndicators();
      return;
    }

    const isAvEntry = ent.kind === "video" || ent.kind === "audio";
    if (isBgSwitch && !isAvEntry) {
      destroyBgViewer(tab.id);
      tab.title = ent.name;
      renderTabStrip();
      updateTabPlayingIndicators();
      return;
    }

    let renderTarget = ws;
    let slotEl = null;
    if (isPersistentTab && isAvEntry) {
      if (opts.isSwitch && existingRec && existingRec.slotEl) {
        slotEl = existingRec.slotEl;
        destroyBgViewer(tab.id, { keepSlot: true });
      } else {
        destroyBgViewer(tab.id);
        cleanupActiveViewer();
        slotEl = document.createElement("div");
        slotEl.className = "bg-viewer-slot";
      }
      const host = isBgSwitch ? ($("#bg-media-host") || ws) : ws;
      if (!isBgSwitch && host === ws && slotEl.parentNode !== ws) {
        ws.innerHTML = "";
      }
      if (slotEl.parentNode !== host) {
        host.appendChild(slotEl);
      }
      renderTarget = slotEl;
    } else {
      if (isPersistentTab) destroyBgViewer(tab.id);
      cleanupActiveViewer();
    }

    tab.title = ent.name;

    const cached = mediaCache.get(`${vs.sid}:${ent.id}`);
    const mediaUrl = `${state.boot.media_base}/media/${vs.sid}/${ent.id}`;
    const mediaSrc = (cached && cached.blobUrl) ? cached.blobUrl : mediaUrl;

    const isInstantSwitch = !!opts.isSwitch && !!$(".viewer-shell", renderTarget);
    if (!isInstantSwitch) {
      const inlineCloseHtml = (opts.isInline || state.viewerWinId)
        ? `<button class="btn btn-sm btn-danger" id="vw-close-self" type="button" title="${esc(T("close_media"))} (Esc)">${ICONS.close}<span>${esc(T("close_media"))}</span></button>`
        : "";
      renderTarget.innerHTML = `
        <div class="viewer-shell ${opts.isSwitch ? "" : "view-fade"}">
          <div class="viewer-bar">
            <div style="display:flex; align-items:center; gap:8px; min-width:0;">
              <button class="btn btn-sm" id="vw-prev" title="${esc(T("prev_lbl"))} (←)">${ICONS.chevLeft}</button>
              <button class="btn btn-sm" id="vw-next" title="${esc(T("next_lbl"))} (→)">${ICONS.chevRight}</button>
              <strong id="vw-name" style="font-size:0.9rem; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;"></strong>
              <span id="vw-size" class="badge"></span>
              ${(opts.isInline || state.viewerWinId) ? `<span id="vw-idx-badge" class="badge"></span>` : ""}
            </div>
            <div style="display:flex; align-items:center; gap:6px;">
              <div id="vw-extra" style="display:flex; align-items:center; gap:6px;"></div>
              <button class="btn btn-sm" id="vw-hk-btn" type="button" title="${esc(T("hotkeys_title"))} (?)">${ICONS.keyboard}</button>
              <button class="btn btn-sm" id="vw-ext-sys2" title="${esc(T("open_sys"))}">${ICONS.extLink}</button>
              ${inlineCloseHtml}
            </div>
          </div>
          <div class="viewer-stage" id="vw-stage"></div>
        </div>
      `;
    }

    if (isBgSwitch) {
      renderTabStrip();
    } else if (!opts.isInline && !state.viewerWinId) {
      renderChrome();
    }

    const stageEl = $("#vw-stage", renderTarget);
    const prevBtn = $("#vw-prev", renderTarget);
    const nextBtn = $("#vw-next", renderTarget);
    const nameEl = $("#vw-name", renderTarget);
    const sizeEl = $("#vw-size", renderTarget);
    const idxBadge = $("#vw-idx-badge", renderTarget);
    const extraEl = $("#vw-extra", renderTarget);

    if (stageEl) {
      stageEl.classList.remove("is-zoomed", "can-pan", "is-panning", "is-pdf");
      if (opts.isSwitch) {
        stageEl.classList.add("instant-swap");
      }
    }
    const loadSeq = ++state.viewerLoadSeq;
    if (prevBtn) prevBtn.disabled = vs.idx <= 0;
    if (nextBtn) nextBtn.disabled = vs.idx >= vs.items.length - 1;
    if (nameEl) nameEl.textContent = ent.name;
    if (sizeEl) sizeEl.textContent = ent.size_fmt || "";
    if (idxBadge) idxBadge.textContent = `${vs.idx + 1} / ${vs.items.length}`;
    if (extraEl) extraEl.innerHTML = "";

    const closeMediaSelf = async () => {
      if (state.isTrueFullscreen) await setTrueFullscreen(false);
      if (state.viewerWinId) {
        await api().close_media_window(state.viewerWinId);
      } else if (opts.isInline) {
        await closeInlineViewer();
      } else {
        await closeTab(tab.id);
      }
    };

    const fsMeta = {
      title: ent.name,
      countText: `${vs.idx + 1} / ${vs.items.length}`,
      onCloseMedia: closeMediaSelf,
    };
    const toggleStageFullscreen = () => setTrueFullscreen(!state.isTrueFullscreen, stageEl, fsMeta);

    const switchViewer = (delta) => {
      const next = vs.idx + delta;
      if (next < 0 || next >= vs.items.length) return;
      vs.idx = next;
      vs.zoom = 1.0;
      vs.rot = 0;
      vs.panX = 0;
      vs.panY = 0;
      vs.pdfPage = 0;
      vs.pdfPages = 0;
      vs.pdfPw = "";
      if (!opts.isInline && !state.viewerWinId && tab.id === state.activeTabId) {
        pushHistory(snapshotForTab(tab.id));
      }
      renderViewer(ws, tab, { isSwitch: true, isInline: !!opts.isInline });
    };

    const openExternalSafely = async () => {
      const ok = await showQuestion(T("open_sys"), T("stash_warn"));
      if (!ok) return;
      const res = await api().open_external_entry(vs.sid, ent.id);
      if (res && !res.ok && res.error) toast(res.error, "err");
    };

    if (prevBtn) prevBtn.onclick = () => switchViewer(-1);
    if (nextBtn) nextBtn.onclick = () => switchViewer(1);
    if ($("#vw-hk-btn", renderTarget)) $("#vw-hk-btn", renderTarget).onclick = openHotkeysModal;
    if ($("#vw-ext-sys2", renderTarget)) $("#vw-ext-sys2", renderTarget).onclick = openExternalSafely;
    if ($("#vw-close-self", renderTarget)) $("#vw-close-self", renderTarget).onclick = closeMediaSelf;

    // Immediately warm neighbor media in background (respecting RAM settings)
    scheduleMediaPreload(vs);

    if (ent.kind === "image") {
      stageEl.classList.remove("is-video-stage");
      vs.zoom = Math.max(1.0, Math.min(5.0, Number(vs.zoom) || 1.0));
      vs.panX = Number(vs.panX) || 0;
      vs.panY = Number(vs.panY) || 0;
      extraEl.innerHTML = `
        <button class="btn btn-sm" id="vw-zout" title="-">${ICONS.minus}</button>
        <button class="btn btn-sm" id="vw-zin" title="+">${ICONS.plus}</button>
        <button class="btn btn-sm" id="vw-rot" title="${esc(T("rotate_90"))} (R)">${ICONS.rotateCw}<span>90°</span></button>
        <button class="btn btn-sm" id="vw-fit" title="${esc(T("fit_screen"))} (0)">${esc(T("fit_lbl"))}</button>
        <button class="btn btn-sm" id="vw-fs-img" title="${esc(T("fullscreen"))} (F)">${ICONS.maximize}</button>
      `;
      stageEl.innerHTML = `<img id="vw-img" draggable="false" src="${mediaSrc}" decoding="sync" style="transform:translate(${vs.panX}px, ${vs.panY}px) scale(${vs.zoom}) rotate(${vs.rot}deg);" alt="${esc(ent.name)}" />`;
      const img = $("#vw-img", stageEl);
      const clampPan = () => {
        if (vs.zoom <= 1.01) {
          vs.panX = 0;
          vs.panY = 0;
          return;
        }
        const rotSwapped = (vs.rot % 180) !== 0;
        const baseW = (rotSwapped ? img.clientHeight : img.clientWidth) || stageEl.clientWidth;
        const baseH = (rotSwapped ? img.clientWidth : img.clientHeight) || stageEl.clientHeight;
        const maxX = Math.max(0, (baseW * vs.zoom - stageEl.clientWidth) / 2 + 40);
        const maxY = Math.max(0, (baseH * vs.zoom - stageEl.clientHeight) / 2 + 40);
        vs.panX = Math.max(-maxX, Math.min(maxX, vs.panX));
        vs.panY = Math.max(-maxY, Math.min(maxY, vs.panY));
      };
      const upd = (animate = true) => {
        stageEl.classList.remove("instant-swap");
        clampPan();
        stageEl.classList.toggle("can-pan", vs.zoom > 1.01);
        img.classList.toggle("is-zooming", !!animate);
        img.style.transform = `translate(${vs.panX}px, ${vs.panY}px) scale(${vs.zoom}) rotate(${vs.rot}deg)`;
      };
      const zoomBy = (d) => { vs.zoom = Math.max(1.0, Math.min(5.0, +(vs.zoom + d).toFixed(2))); upd(true); };
      const rotateImg = () => { vs.rot = (vs.rot + 90) % 360; upd(true); };
      const resetImg = () => { vs.zoom = 1.0; vs.rot = 0; vs.panX = 0; vs.panY = 0; upd(true); };
      $("#vw-zin", extraEl).onclick = () => zoomBy(0.25);
      $("#vw-zout", extraEl).onclick = () => zoomBy(-0.25);
      $("#vw-rot", extraEl).onclick = rotateImg;
      $("#vw-fit", extraEl).onclick = resetImg;
      $("#vw-fs-img", extraEl).onclick = toggleStageFullscreen;

      let dragCleanup = null;
      const onMouseDown = (ev) => {
        if (ev.button !== 0 || ev.target.closest(".av-fs-topbar") || vs.zoom <= 1.01) return;
        ev.preventDefault();
        const startX = ev.clientX;
        const startY = ev.clientY;
        const origPanX = vs.panX;
        const origPanY = vs.panY;
        stageEl.classList.add("is-panning");
        const onMove = (me) => {
          vs.panX = origPanX + (me.clientX - startX);
          vs.panY = origPanY + (me.clientY - startY);
          upd(false);
        };
        const onUp = () => {
          stageEl.classList.remove("is-panning");
          window.removeEventListener("mousemove", onMove);
          window.removeEventListener("mouseup", onUp);
          dragCleanup = null;
        };
        dragCleanup = onUp;
        window.addEventListener("mousemove", onMove);
        window.addEventListener("mouseup", onUp);
      };
      const onDblClick = (ev) => {
        if (ev.target.closest(".av-fs-topbar")) return;
        if (vs.zoom > 1.05) resetImg();
        else { vs.zoom = 2.0; upd(true); }
      };
      stageEl.addEventListener("mousedown", onMouseDown);
      img.addEventListener("dblclick", onDblClick);
      upd(false);

      state.activeViewerCleanup = () => {
        if (dragCleanup) dragCleanup();
        stageEl.removeEventListener("mousedown", onMouseDown);
        img.removeEventListener("dblclick", onDblClick);
      };

      state.activePlayer = {
        kind: "image",
        zoomBy,
        rotate: rotateImg,
        resetZoom: resetImg,
        toggleFullscreen: toggleStageFullscreen,
      };
    } else if (ent.kind === "video" || ent.kind === "audio") {
      const ctrl = mountMediaController({
        ws: renderTarget,
        tab,
        vs,
        ent,
        stageEl,
        mediaSrc,
        kind: ent.kind,
        onSwitch: switchViewer,
        onToggleFullscreen: toggleStageFullscreen,
      });
      if (isPersistentTab && slotEl) {
        state.bgViewers[tab.id] = {
          tabId: tab.id,
          sid: vs.sid,
          entryId: ent.id,
          kind: ent.kind,
          slotEl,
          player: ctrl.player,
          cleanup: ctrl.cleanup,
        };
        if (!isBgSwitch) {
          state.activePlayer = ctrl.player;
          state.activeViewerCleanup = ctrl.cleanup;
          state.activeViewerTabId = tab.id;
        }
        updateTabPlayingIndicators();
      } else {
        state.activePlayer = ctrl.player;
        state.activeViewerCleanup = ctrl.cleanup;
        state.activeViewerTabId = null;
      }
    } else if (ent.kind === "pdf") {
      stageEl.classList.remove("is-video-stage");
      stageEl.classList.add("is-pdf");
      extraEl.innerHTML = `
        <button class="btn btn-sm" id="vw-pdf-prev">${ICONS.chevLeft}</button>
        <span id="vw-pdf-lbl" class="badge">...</span>
        <button class="btn btn-sm" id="vw-pdf-next">${ICONS.chevRight}</button>
        <button class="btn btn-sm" id="vw-pdf-zout">${ICONS.minus}</button>
        <button class="btn btn-sm" id="vw-pdf-zin">${ICONS.plus}</button>
      `;
      stageEl.innerHTML = `<img id="vw-pdf-img" draggable="false" alt="PDF Page" />`;
      const loadPdf = async () => {
        const pw = vs.pdfPw || "";
        const pdfHeaders = pw ? { "X-Anemo-Pdf-Password": pw } : {};
        let info;
        try {
          const resp = await fetch(`${state.boot.media_base}/pdfinfo/${vs.sid}/${ent.id}`, { headers: pdfHeaders });
          if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
          info = await resp.json();
        } catch (err) {
          if (loadSeq !== state.viewerLoadSeq) return;
          const lblEl = $("#vw-pdf-lbl", ws);
          const msg = (err && err.message) ? err.message : T("need_pdf");
          if (lblEl) lblEl.textContent = msg;
          toast(`${T("error")}: ${msg}`, "err");
          return;
        }
        if (loadSeq !== state.viewerLoadSeq) return;
        if (!info.ok && info.need_pw) {
          const pwRes = await showPasswordModal({ title: T("pdf_pw_prompt") });
          if (loadSeq !== state.viewerLoadSeq) return;
          if (pwRes) { vs.pdfPw = pwRes.password; return loadPdf(); }
          return;
        }
        const lblEl = $("#vw-pdf-lbl", ws);
        if (!info.ok) { if (lblEl) lblEl.textContent = info.error || T("need_pdf"); return; }
        vs.pdfPages = info.pages;
        vs.pdfPage = Math.max(0, Math.min(vs.pdfPage, vs.pdfPages - 1));
        let pdfObjUrl = null;
        let pdfRenderSeq = 0;
        const revokePdfObjUrl = () => {
          if (pdfObjUrl) {
            try { URL.revokeObjectURL(pdfObjUrl); } catch (_) {}
            pdfObjUrl = null;
          }
        };
        const renderPage = async () => {
          if (loadSeq !== state.viewerLoadSeq) return;
          const mySeq = ++pdfRenderSeq;
          const zoomed = vs.pdfScale > 1.51;
          stageEl.classList.toggle("is-zoomed", zoomed);
          stageEl.classList.toggle("can-pan", zoomed);
          const lbl = $("#vw-pdf-lbl", ws);
          if (lbl) lbl.textContent = T("pdf_page", { cur: vs.pdfPage + 1, total: vs.pdfPages });
          const pageUrl = `${state.boot.media_base}/pdf/${vs.sid}/${ent.id}/${vs.pdfPage}?scale=${vs.pdfScale}`;
          try {
            const pageResp = await fetch(pageUrl, { headers: pdfHeaders });
            if (!pageResp.ok) throw new Error(`HTTP ${pageResp.status}`);
            const blob = await pageResp.blob();
            if (loadSeq !== state.viewerLoadSeq || mySeq !== pdfRenderSeq) return;
            const nextUrl = URL.createObjectURL(blob);
            const prevUrl = pdfObjUrl;
            pdfObjUrl = nextUrl;
            const pdfImg = $("#vw-pdf-img", ws);
            if (pdfImg) pdfImg.src = nextUrl;
            if (prevUrl) { try { URL.revokeObjectURL(prevUrl); } catch (_) {} }
          } catch (err) {
            if (loadSeq !== state.viewerLoadSeq || mySeq !== pdfRenderSeq) return;
            const msg = (err && err.message) ? err.message : T("need_pdf");
            if (lbl) lbl.textContent = msg;
            toast(`${T("error")}: ${msg}`, "err");
          }
        };
        renderPage();
        const prevP = () => { if (vs.pdfPage > 0) { vs.pdfPage--; renderPage(); } };
        const nextP = () => { if (vs.pdfPage < vs.pdfPages - 1) { vs.pdfPage++; renderPage(); } };
        const zinP = () => { vs.pdfScale = Math.min(3.5, +(vs.pdfScale + 0.3).toFixed(2)); renderPage(); };
        const zoutP = () => { vs.pdfScale = Math.max(1.0, +(vs.pdfScale - 0.3).toFixed(2)); renderPage(); };
        if ($("#vw-pdf-prev", ws)) $("#vw-pdf-prev", ws).onclick = prevP;
        if ($("#vw-pdf-next", ws)) $("#vw-pdf-next", ws).onclick = nextP;
        if ($("#vw-pdf-zin", ws)) $("#vw-pdf-zin", ws).onclick = zinP;
        if ($("#vw-pdf-zout", ws)) $("#vw-pdf-zout", ws).onclick = zoutP;

        let pdfDragCleanup = null;
        const onPdfDown = (ev) => {
          if (ev.button !== 0 || ev.target.closest(".av-fs-topbar") || !stageEl.classList.contains("is-zoomed")) return;
          ev.preventDefault();
          const sx = ev.clientX;
          const sy = ev.clientY;
          const sl = stageEl.scrollLeft;
          const st = stageEl.scrollTop;
          stageEl.classList.add("is-panning");
          const onMove = (me) => {
            stageEl.scrollLeft = sl - (me.clientX - sx);
            stageEl.scrollTop = st - (me.clientY - sy);
          };
          const onUp = () => {
            stageEl.classList.remove("is-panning");
            window.removeEventListener("mousemove", onMove);
            window.removeEventListener("mouseup", onUp);
            pdfDragCleanup = null;
          };
          pdfDragCleanup = onUp;
          window.addEventListener("mousemove", onMove);
          window.addEventListener("mouseup", onUp);
        };
        stageEl.addEventListener("mousedown", onPdfDown);
        state.activeViewerCleanup = () => {
          revokePdfObjUrl();
          if (pdfDragCleanup) pdfDragCleanup();
          stageEl.removeEventListener("mousedown", onPdfDown);
        };

        state.activePlayer = {
          kind: "pdf",
          zoomBy: (d) => (d > 0 ? zinP() : zoutP()),
          pageStep: (d) => (d > 0 ? nextP() : prevP()),
        };
      };
      loadPdf();
    } else if (ent.kind === "text") {
      stageEl.classList.remove("is-video-stage");
      const oldEid = ent.id;
      const tr = await api().read_text_entry(vs.sid, oldEid);
      if (loadSeq !== state.viewerLoadSeq) return;
      if (tr.ok) {
        vs.textVal = tr.text;
        vs.textReadOnly = tr.read_only;
        if (!tr.read_only) extraEl.innerHTML = `<button class="btn btn-sm btn-primary" id="vw-save">${ICONS.save}<span>${esc(T("save"))}</span></button>`;
        stageEl.innerHTML = `<div class="text-editor-wrap"><textarea class="text-editor" id="vw-txt" ${tr.read_only ? "readonly" : ""}>${esc(tr.text)}</textarea></div>`;
        const saveBtn = $("#vw-save", extraEl);
        if (saveBtn) {
          saveBtn.onclick = async () => {
            const txt = $("#vw-txt", stageEl).value;
            const r = await api().save_text_entry(vs.sid, ent.id, txt);
            if (r.ok) {
              const prevId = ent.id;
              ent.id = r.id;
              ent.size = r.size;
              ent.size_fmt = r.size_fmt;
              if (sizeEl) sizeEl.textContent = ent.size_fmt;
              for (const es of Object.values(state.explorerState)) {
                if (es && es.sid === vs.sid && Array.isArray(es.items)) {
                  const hit = es.items.find((x) => x.id === prevId || x.path === ent.path);
                  if (hit) {
                    hit.id = r.id;
                    hit.size = r.size;
                    hit.size_fmt = r.size_fmt;
                  }
                }
              }
              toast(T("done"), "ok");
            }
            else await showNotice(T("save"), r.error);
          };
        }
      } else {
        stageEl.innerHTML = `<div class="card">${esc(tr.error)}</div>`;
      }
    } else {
      stageEl.classList.remove("is-video-stage");
      stageEl.innerHTML = `
        <div class="audio-card">
          <div class="vault-row-ico" style="width:56px; height:56px; border-radius:16px;">${ICONS.file}</div>
          <div style="font-weight:700;">${esc(ent.name)}</div>
          <div style="color:var(--dim); font-size:0.86rem;">${esc(ent.size_fmt)}</div>
          <button class="btn btn-primary" id="vw-ext-sys">${ICONS.extLink}<span>${esc(T("open_sys"))}</span></button>
        </div>`;
      const sysBtn = $("#vw-ext-sys", stageEl);
      if (sysBtn) sysBtn.onclick = openExternalSafely;
    }

    if (state.isTrueFullscreen && stageEl) {
      state.fsMeta = fsMeta;
      stageEl.classList.add("av-true-fs");
      attachFsTopbar(stageEl);
    }

    if (opts.isSwitch && stageEl) {
      requestAnimationFrame(() => stageEl.classList.remove("instant-swap"));
    }
  }

  // ---- Vault Manager View ----
  async function renderVaultManager(ws) {
    const res = await api().managed_vaults_list();
    const items = res.items || [];
    const listHtml = items.length
      ? items.map((v) => `
          <div class="vault-row" style="cursor:default;">
            <div class="vault-row-ico">${ICONS.vault}</div>
            <div class="vault-row-info">
              <div class="vault-row-name">${esc(v.name)} <span class="badge badge-accent">${esc(v.kind)}</span></div>
              <div class="vault-row-path">${esc(v.path)} • ${esc(v.size_fmt)}</div>
            </div>
            <div style="display:flex; gap:6px;">
              <button class="btn btn-sm btn-primary vm-open" data-path="${esc(v.path)}" ${!v.exists ? "disabled" : ""}>${esc(T("open"))}</button>
              <button class="btn btn-sm btn-danger vm-del" data-path="${esc(v.path)}">${ICONS.trash}</button>
            </div>
          </div>`).join("")
      : `<div class="empty-state">
           <div class="empty-state-ico">${ICONS.layers}</div>
           <div>${esc(T("home_recent_empty"))}</div>
         </div>`;

    ws.innerHTML = `
      <div class="page-wrap view-fade">
        <section class="card" style="display:flex; align-items:center; justify-content:space-between; gap:16px; flex-wrap:wrap;">
          <div>
            <div class="card-title">${ICONS.zap}<span>${esc(T("auto_filter"))}</span></div>
            <p style="font-size:0.86rem; color:var(--dim); margin-top:4px;">${esc(T("af_desc"))}</p>
          </div>
          <button class="btn btn-primary" id="vm-af">${ICONS.zap}<span>${esc(T("auto_filter"))}</span></button>
        </section>

        <section class="card">
          <div class="card-head">
            <div class="card-title">${ICONS.layers}<span>${esc(T("vault_mgr"))}</span></div>
            <button class="btn btn-sm btn-primary" id="vm-add">${ICONS.plus}<span>${esc(T("add_manual"))}</span></button>
          </div>
          <div class="vault-list">${listHtml}</div>
        </section>
      </div>
    `;
    $("#vm-add", ws).onclick = async () => {
      const p = await api().pick_files(T("open_vault"), ["AnemoVault (*.avlt)", "All files (*.*)"], false);
      if (p.paths && p.paths.length) { await api().managed_vaults_add(p.paths[0]); renderVaultManager(ws); }
    };
    $("#vm-af", ws).onclick = () => openAutoFilterModal(() => renderVaultManager(ws));
    for (const b of ws.querySelectorAll(".vm-open")) b.onclick = () => flowOpenVaultPath(b.getAttribute("data-path"));
    for (const b of ws.querySelectorAll(".vm-del")) {
      b.onclick = async () => { await api().managed_vaults_remove(b.getAttribute("data-path")); renderVaultManager(ws); };
    }
  }

  function openAutoFilterModal(onDone) {
    openModal({
      title: T("auto_filter"),
      wide: true,
      bodyHtml: `
        <div class="form-row">
          <span class="form-label">${esc(T("filter_src"))}</span>
          <input class="input grow" id="af-src" />
          <button class="btn btn-sm" id="af-pick-src">...</button>
        </div>
        <div class="form-row">
          <span class="form-label">${esc(T("filter_vault"))}</span>
          <input class="input grow" id="af-vp" />
          <button class="btn btn-sm" id="af-pick-vp">...</button>
          <button class="btn btn-sm" id="af-new-vp">${esc(T("new_vault"))}</button>
        </div>
        <div class="form-row">
          <span class="form-label">${esc(T("filter_exts"))}</span>
          <input class="input grow" id="af-exts" value="jpg, png, mp4, pdf, docx" />
        </div>
        <div class="form-row">
          <label class="check-label"><input type="checkbox" id="af-rec" checked /> <span>${esc(T("af_subfolders"))}</span></label>
          <button class="btn btn-sm" id="af-prev" style="margin-left:auto;">${esc(T("filter_preview"))}</button>
        </div>
        <div id="af-info" class="log-box" style="min-height:70px;"></div>
      `,
      footHtml: `
        <button class="btn" id="af-cancel">${esc(T("cancel"))}</button>
        <button class="btn btn-primary" id="af-run">${esc(T("filter_run"))}</button>
      `,
      onMount: (box, close) => {
        let createNew = false;
        $("#af-pick-src", box).onclick = async () => {
          const r = await api().pick_folder("Source");
          if (r.path) $("#af-src", box).value = r.path;
        };
        $("#af-pick-vp", box).onclick = async () => {
          const r = await api().pick_files("Vault", ["AnemoVault (*.avlt)", "All files (*.*)"], false);
          if (r.paths && r.paths.length) { $("#af-vp", box).value = r.paths[0]; createNew = false; }
        };
        $("#af-new-vp", box).onclick = async () => {
          const r = await api().pick_save_file("Filtered.avlt", ["AnemoVault (*.avlt)", "All files (*.*)"]);
          if (r.path) { $("#af-vp", box).value = r.path; createNew = true; }
        };
        $("#af-prev", box).onclick = async () => {
          const src = $("#af-src", box).value;
          if (!src) return;
          const r = await api().autofilter_preview(src, $("#af-exts", box).value, $("#af-rec", box).checked, $("#af-vp", box).value);
          if (!r || !r.ok) { $("#af-info", box).textContent = (r && r.error) || "Error"; return; }
          $("#af-info", box).textContent = T("af_matched_fmt", { m: r.match_count, sz: r.total_size_fmt, u: r.untouched_count }) + "\n" + (r.matches || []).slice(0, 20).join("\n");
        };
        $("#af-cancel", box).onclick = () => close(false);
        $("#af-run", box).onclick = async () => {
          const src = $("#af-src", box).value.trim(), vp = $("#af-vp", box).value.trim();
          const exts = $("#af-exts", box).value, rec = $("#af-rec", box).checked;
          if (!src || !vp) return;
          const prev = await api().autofilter_preview(src, exts, rec, vp);
          if (!prev || !prev.ok) {
            $("#af-info", box).textContent = (prev && prev.error) || T("error");
            return;
          }
          const matchCount = Number(prev.match_count ?? prev.count ?? 0);
          close(true);
          if (matchCount > 0) {
            const ok = await showQuestion(
              T("confirm_shred_title"),
              T("confirm_shred_body").replace("{n}", String(matchCount)),
              { confirmText: T("yes"), cancelText: T("no"), danger: true }
            );
            if (!ok) return;
          }
          const pwRes = await showPasswordModal({ title: T("auto_filter"), confirm: createNew, showHint: createNew });
          if (!pwRes) return;
          const start = await api().autofilter_run(src, vp, pwRes.password, exts, rec, createNew, pwRes.hint, true);
          if (!start.ok) { await showNotice(T("auto_filter"), start.error); return; }
          const st = await runTaskModal(T("auto_filter"), start.task_id);
          if (st.status === "done") {
            await showNotice(T("auto_filter"), T("filter_result", { deleted: st.result.deleted, untouched: st.result.untouched }));
            if (onDone) onDone();
          } else if (st.status === "error") await showNotice(T("auto_filter"), st.error);
        };
      },
    });
  }

  // ---- P2P Encrypted Transfer View ----
  function renderP2PLanPeers(ws) {
    const box = $("#p2p-lan-list", ws);
    if (!box) return;
    const peers = state.p2pLanPeers || [];
    if (!peers.length) {
      box.innerHTML = `<div style="color:var(--dim); font-size:0.84rem;">${esc(T("p2p_lan_empty"))}</div>`;
      return;
    }
    box.innerHTML = peers.map((p, idx) => `
      <div class="lan-peer-row">
        <div style="min-width:0;">
          <div style="font-weight:600; font-size:0.88rem; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${esc(p.host || p.ip)} (${esc(p.ip)}:${esc(p.port)})</div>
          <div style="font-size:0.78rem; color:var(--dim);">${esc(String(p.n || 0))} files • ${esc(String(p.sz || 0))} B</div>
        </div>
        <button class="btn btn-sm btn-primary p2p-fill-peer" data-idx="${idx}" type="button">${esc(T("p2p_use_peer"))}</button>
      </div>
    `).join("");
    for (const btn of box.querySelectorAll(".p2p-fill-peer")) {
      btn.onclick = () => {
        const peer = peers[Number(btn.getAttribute("data-idx"))];
        if (!peer || !peer.ticket) return;
        state.p2pForm.rTicket = peer.ticket;
        state.p2pTab = "recv";
        renderP2P(ws);
      };
    }
  }

  function renderP2P(ws) {
    const pf = state.p2pForm;
    if (!pf.relay && state.boot?.settings?.p2p_relay) pf.relay = state.boot.settings.p2p_relay;
    if (!pf.pub && state.boot?.settings?.p2p_public_ep) pf.pub = state.boot.settings.p2p_public_ep;

    ws.innerHTML = `
      <div class="page-wrap view-fade">
        <div style="display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap;">
          <div class="segmented">
            <button class="seg-item ${state.p2pTab === "send" ? "active" : ""}" id="p2p-tab-s">${ICONS.upload}<span>${esc(T("p2p_send"))}</span></button>
            <button class="seg-item ${state.p2pTab === "recv" ? "active" : ""}" id="p2p-tab-r">${ICONS.download}<span>${esc(T("p2p_recv"))}</span></button>
          </div>
          <button class="btn btn-sm" id="p2p-stun">${ICONS.globe}<span>${esc(T("p2p_net_check"))}</span></button>
        </div>

        <div id="p2p-send-pane" class="${state.p2pTab === "send" ? "two-col" : "hidden"}">
          <section class="card">
            <div class="card-head">
              <div class="card-title">${ICONS.upload}<span>${esc(T("p2p_send"))}</span></div>
              <div style="display:flex; gap:6px;">
                <button class="btn btn-sm" id="p2p-add-f">${ICONS.plus}<span>${esc(T("add_files"))}</span></button>
                <button class="btn btn-sm" id="p2p-add-d">${ICONS.folderPlus}<span>${esc(T("add_folder"))}</span></button>
                <button class="btn btn-sm btn-ghost" id="p2p-clr-f">${ICONS.close}</button>
              </div>
            </div>
            <div class="log-box" id="p2p-items-box" style="margin-bottom:14px;">${state.p2pSendItems.length ? esc(state.p2pSendItems.join("\n")) : "(No files selected)"}</div>
            <div class="form-row">
              <span class="form-label">PIN:</span>
              <input class="input" id="p2p-pin" value="${esc(pf.pin)}" placeholder="${esc(T("p2p_pin_auto"))}" style="width:160px;" />
              <label class="switch-row" style="margin-left:auto;">
                <span class="switch"><input type="checkbox" id="p2p-upnp" ${pf.upnp ? "checked" : ""} /><span class="switch-track"></span></span>
                <span>UPnP</span>
              </label>
            </div>
            <div class="form-row">
              <span class="form-label">${esc(T("p2p_relay_opt"))}</span>
              <input class="input grow" id="p2p-relay" value="${esc(pf.relay)}" placeholder="host:47891" />
            </div>
            <div class="form-row">
              <span class="form-label">${esc(T("p2p_pub_ep"))}</span>
              <input class="input grow" id="p2p-pub" value="${esc(pf.pub)}" placeholder="host:port" />
            </div>
            <details id="p2p-s-adv" ${pf.advOpen ? "open" : ""} style="margin-top:8px;">
              <summary style="cursor:pointer; font-size:0.82rem; color:var(--dim); user-select:none;">${esc(T("p2p_tls_auth"))}</summary>
              <div style="margin-top:10px;">
                <div class="form-row"><span class="form-label">${esc(T("p2p_relay_auth"))}</span><input type="password" class="input grow" id="p2p-s-auth" value="${esc(pf.relayAuth)}" /></div>
                <div class="form-row"><span class="form-label">${esc(T("p2p_tls_ca"))}</span><input class="input grow" id="p2p-s-ca" value="${esc(pf.tlsCa)}" /><button class="btn btn-sm" id="p2p-s-pick-ca">...</button></div>
              </div>
            </details>
            <div style="display:flex; gap:8px; margin-top:14px;">
              <button class="btn btn-primary" id="p2p-start-s">${ICONS.play}<span>${esc(T("p2p_start_send"))}</span></button>
              <button class="btn btn-danger" id="p2p-stop-s">${ICONS.stop}<span>${esc(T("rec_stop"))}</span></button>
            </div>
          </section>

          <section class="card">
            <div class="card-head">
              <div class="card-title">${ICONS.key}<span>${esc(T("p2p_ticket_log"))}</span></div>
              <button class="btn btn-sm" id="p2p-cp-t">${ICONS.copy}<span>${esc(T("copy"))}</span></button>
            </div>
            <div class="form-row">
              <input class="input grow" id="p2p-ticket" readonly placeholder="${esc(T("p2p_ticket_ph"))}" />
            </div>
            <div id="p2p-s-err" class="hidden" style="color:var(--red); font-size:0.84rem; margin-bottom:8px;"></div>
            <div class="log-box" id="p2p-s-log" style="min-height:220px;"></div>
          </section>
        </div>

        <div id="p2p-recv-pane" class="${state.p2pTab === "recv" ? "two-col" : "hidden"}">
          <section class="card">
            <div class="card-head">
              <div class="card-title">${ICONS.download}<span>${esc(T("p2p_recv"))}</span></div>
            </div>
            <div class="form-row">
              <span class="form-label">${esc(T("p2p_ticket_lbl"))}</span>
              <input class="input grow" id="p2p-r-ticket" value="${esc(pf.rTicket)}" placeholder="${esc(T("p2p_ticket_paste"))}" />
            </div>
            <div class="form-row">
              <span class="form-label">PIN:</span>
              <input class="input" id="p2p-r-pin" value="${esc(pf.rPin)}" style="width:160px;" />
            </div>
            <div class="form-row">
              <span class="form-label">${esc(T("pick_dest"))}:</span>
              <input class="input grow" id="p2p-r-dest" value="${esc(pf.rDest)}" />
              <button class="btn btn-sm" id="p2p-r-pick">...</button>
            </div>
            <details id="p2p-r-adv" ${pf.rAdvOpen ? "open" : ""} style="margin-top:8px;">
              <summary style="cursor:pointer; font-size:0.82rem; color:var(--dim); user-select:none;">${esc(T("p2p_tls_auth"))}</summary>
              <div style="margin-top:10px;">
                <div class="form-row"><span class="form-label">${esc(T("p2p_relay_auth"))}</span><input type="password" class="input grow" id="p2p-r-auth" value="${esc(pf.rAuth)}" /></div>
                <div class="form-row"><span class="form-label">${esc(T("p2p_tls_ca"))}</span><input class="input grow" id="p2p-r-ca" value="${esc(pf.rTlsCa)}" /><button class="btn btn-sm" id="p2p-r-pick-ca">...</button></div>
              </div>
            </details>
            <div style="display:flex; gap:8px; margin-top:14px;">
              <button class="btn btn-primary" id="p2p-start-r">${ICONS.download}<span>${esc(T("p2p_connect"))}</span></button>
              <button class="btn btn-danger" id="p2p-stop-r">${esc(T("cancel"))}</button>
            </div>
            <div style="margin-top:16px; border-top:1px solid var(--border-subtle); padding-top:12px;">
              <div style="font-size:0.84rem; font-weight:600; color:var(--dim); margin-bottom:8px;">${esc(T("p2p_nearby"))}</div>
              <div id="p2p-lan-list"></div>
            </div>
          </section>

          <section class="card">
            <div class="card-head">
              <div class="card-title">${ICONS.activity}<span>${esc(T("p2p_transfer_prog"))}</span></div>
            </div>
            <div id="p2p-r-lbl" style="font-size:0.82rem; color:var(--dim); margin-bottom:6px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;"></div>
            <div class="progress-track" style="margin-bottom:12px;"><div class="progress-fill" id="p2p-r-bar"></div></div>
            <div id="p2p-r-err" class="hidden" style="color:var(--red); font-size:0.84rem; margin-bottom:8px;"></div>
            <div class="log-box" id="p2p-r-log" style="min-height:220px;"></div>
          </section>
        </div>
      </div>
    `;

    const bindInput = (sel, key, isCheck = false) => {
      const el = $(sel, ws);
      if (!el) return;
      el.addEventListener(isCheck ? "change" : "input", () => {
        pf[key] = isCheck ? !!el.checked : el.value;
      });
    };
    bindInput("#p2p-pin", "pin");
    bindInput("#p2p-upnp", "upnp", true);
    bindInput("#p2p-relay", "relay");
    bindInput("#p2p-pub", "pub");
    bindInput("#p2p-s-auth", "relayAuth");
    bindInput("#p2p-s-ca", "tlsCa");
    bindInput("#p2p-r-ticket", "rTicket");
    bindInput("#p2p-r-pin", "rPin");
    bindInput("#p2p-r-dest", "rDest");
    bindInput("#p2p-r-auth", "rAuth");
    bindInput("#p2p-r-ca", "rTlsCa");
    if ($("#p2p-s-adv", ws)) $("#p2p-s-adv", ws).ontoggle = (e) => { pf.advOpen = !!e.target.open; };
    if ($("#p2p-r-adv", ws)) $("#p2p-r-adv", ws).ontoggle = (e) => { pf.rAdvOpen = !!e.target.open; };

    $("#p2p-tab-s", ws).onclick = () => { state.p2pTab = "send"; renderP2P(ws); };
    $("#p2p-tab-r", ws).onclick = () => { state.p2pTab = "recv"; renderP2P(ws); };
    $("#p2p-stun", ws).onclick = async () => {
      const r = await api().p2p_stun_check();
      await showNotice("STUN", r.ok ? `Public Endpoint: ${r.ip}:${r.port}${r.server ? ` (${r.server})` : ""}` : r.error);
    };
    $("#p2p-add-f", ws).onclick = async () => {
      const r = await api().pick_files(T("add_files"), ["All files (*.*)"], true);
      if (r.paths && r.paths.length) { state.p2pSendItems.push(...r.paths); renderP2P(ws); }
    };
    $("#p2p-add-d", ws).onclick = async () => {
      const r = await api().pick_folder(T("add_folder"));
      if (r.path) { state.p2pSendItems.push(r.path); renderP2P(ws); }
    };
    $("#p2p-clr-f", ws).onclick = () => { state.p2pSendItems = []; renderP2P(ws); };
    if ($("#p2p-s-pick-ca", ws)) $("#p2p-s-pick-ca", ws).onclick = async () => {
      const r = await api().pick_files("TLS CA", ["PEM (*.pem;*.crt)", "All files (*.*)"], false);
      if (r.paths && r.paths.length) { pf.tlsCa = r.paths[0]; $("#p2p-s-ca", ws).value = pf.tlsCa; }
    };
    if ($("#p2p-r-pick-ca", ws)) $("#p2p-r-pick-ca", ws).onclick = async () => {
      const r = await api().pick_files("TLS CA", ["PEM (*.pem;*.crt)", "All files (*.*)"], false);
      if (r.paths && r.paths.length) { pf.rTlsCa = r.paths[0]; $("#p2p-r-ca", ws).value = pf.rTlsCa; }
    };
    $("#p2p-start-s", ws).onclick = async () => {
      const r = await api().p2p_start_send(
        state.p2pSendItems, pf.pin.trim(),
        pf.relay.trim(), pf.pub.trim(), pf.upnp,
        pf.relayAuth.trim(), pf.tlsCa.trim()
      );
      if (!r.ok) { await showNotice("P2P", r.error); return; }
      pf.pin = r.pin;
      $("#p2p-pin", ws).value = r.pin;
      if (state.boot && state.boot.settings) {
        state.boot.settings.p2p_relay = pf.relay.trim();
        state.boot.settings.p2p_public_ep = pf.pub.trim();
      }
      pollP2PSend(ws);
    };
    $("#p2p-stop-s", ws).onclick = async () => {
      clearTimeout(state.p2pSendTimer); state.p2pSendTimer = null;
      await api().p2p_stop_send();
      $("#p2p-ticket", ws).value = "";
      pollP2PSend(ws);
      toast(T("stopped"), "info");
    };
    $("#p2p-cp-t", ws).onclick = async () => {
      const t = $("#p2p-ticket", ws).value;
      if (t) {
        const r = await api().copy_to_clipboard(t, false);
        if (r && r.ok) toast(T("p2p_ticket_copied"), "ok");
        else toast(T("clip_unavail"), "err");
      }
    };
    $("#p2p-r-pick", ws).onclick = async () => {
      const r = await api().pick_folder(T("pick_dest"));
      if (r.path) { pf.rDest = r.path; $("#p2p-r-dest", ws).value = r.path; }
    };
    $("#p2p-start-r", ws).onclick = async () => {
      const t = pf.rTicket.trim(), pin = pf.rPin.trim(), dest = pf.rDest.trim();
      if (!t || !pin || !dest) {
        await showNotice("P2P", T("p2p_req_fields"));
        return;
      }
      await api().p2p_start_recv(t, pin, dest, pf.rAuth.trim(), pf.rTlsCa.trim());
      pollP2PRecv(ws, true);
    };
    $("#p2p-stop-r", ws).onclick = () => api().p2p_cancel_recv();

    renderP2PLanPeers(ws);
    pollP2PSend(ws);
    pollP2PRecv(ws, false);
    if (api().p2p_lan_start) {
      api().p2p_lan_start().then((r) => {
        if (r && Array.isArray(r.peers)) {
          state.p2pLanPeers = r.peers;
          renderP2PLanPeers(ws);
        }
      }).catch(() => {});
      pollP2PLan(ws);
    }
  }

  async function pollP2PLan(ws) {
    if (state.p2pLanTimer) clearTimeout(state.p2pLanTimer);
    if (!$("#p2p-lan-list", ws)) return;
    try {
      const r = await api().p2p_lan_peers();
      if (r && Array.isArray(r.peers)) {
        state.p2pLanPeers = r.peers;
        renderP2PLanPeers(ws);
      }
    } catch (_) {}
    if ($("#p2p-lan-list", ws)) {
      state.p2pLanTimer = setTimeout(() => pollP2PLan(ws), 2000);
    }
  }

  async function pollP2PSend(ws) {
    if (state.p2pSendTimer) clearTimeout(state.p2pSendTimer);
    if (!$("#p2p-s-log", ws)) return;
    const st = await api().p2p_poll_send();
    const tkEl = $("#p2p-ticket", ws), logEl = $("#p2p-s-log", ws), errEl = $("#p2p-s-err", ws), pinEl = $("#p2p-pin", ws);
    if (tkEl) tkEl.value = st.ticket || "";
    if (pinEl && st.active && st.pin && !pinEl.value) {
      pinEl.value = st.pin;
      state.p2pForm.pin = st.pin;
    }
    if (errEl) {
      if (st.error) { errEl.textContent = st.error; errEl.classList.remove("hidden"); }
      else { errEl.textContent = ""; errEl.classList.add("hidden"); }
    }
    if (logEl) logEl.textContent = (st.logs || []).join("\n");
    if (st.active) state.p2pSendTimer = setTimeout(() => pollP2PSend(ws), 400);
  }

  async function pollP2PRecv(ws, notifyFinish = true) {
    if (state.p2pRecvTimer) clearTimeout(state.p2pRecvTimer);
    if (!$("#p2p-r-log", ws)) return;
    const st = await api().p2p_poll_recv();
    const bar = $("#p2p-r-bar", ws), logEl = $("#p2p-r-log", ws), lblEl = $("#p2p-r-lbl", ws), errEl = $("#p2p-r-err", ws);
    if (bar) bar.style.width = `${st.pct || 0}%`;
    if (lblEl) lblEl.textContent = st.label || "";
    if (errEl) {
      if (st.error) { errEl.textContent = st.error; errEl.classList.remove("hidden"); }
      else { errEl.textContent = ""; errEl.classList.add("hidden"); }
    }
    if (logEl) logEl.textContent = (st.logs || []).join("\n");
    if (st.status === "running") {
      state.p2pRecvTimer = setTimeout(() => pollP2PRecv(ws, true), 250);
    } else if (notifyFinish) {
      if (st.status === "done") toast(T("p2p_received", { n: (st.saved || []).length, sas: st.sas || "-" }), "ok");
      else if (st.status === "error") toast(st.error || "P2P error", "err");
      else if (st.status === "cancelled") toast(T("cancelled"), "info");
    }
  }

  // ---- Password Recovery View ----
  function updateRecoveryEstimate(ws, syncInputs) {
    clearTimeout(state.recEstTimer);
    const estEl = $("#rc-est", ws);
    if (!estEl) return;
    if (state.recMode !== "mask" && state.recMode !== "brute") {
      estEl.classList.add("hidden");
      return;
    }
    state.recEstTimer = setTimeout(async () => {
      syncInputs();
      const c = state.recCfg;
      let charset = "";
      if (c.cs_digits) charset += "0123456789";
      if (c.cs_lower) charset += "abcdefghijklmnopqrstuvwxyz";
      if (c.cs_upper) charset += "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
      if (c.cs_sym) charset += "!@#$%^&*()-_=+[]{}:,.?";
      charset += c.custom_chars || "";
      const r = await api().recovery_estimate({
        mode: state.recMode,
        mask: c.mask,
        clues: c.clues,
        hint: state.recInfo ? state.recInfo.hint : "",
        mask_wordlist: c.mask_wordlist,
        charset,
        min_len: c.min_len,
        max_len: c.max_len,
      });
      const el = $("#rc-est", ws);
      if (el && r) {
        state.recEstTotal = Number(r.total || 0);
        el.textContent = T("rec_est_cands", { n: state.recEstTotal.toLocaleString() });
        el.classList.remove("hidden");
      }
    }, 150);
  }

  function renderRecovery(ws) {
    const c = state.recCfg;
    const info = state.recInfo;
    let optsHtml = "";
    if (state.recMode === "smart") {
      optsHtml = `
        <div class="form-row"><span class="form-label">${esc(T("rec_clues"))}</span><input class="input grow" id="rc-clues" value="${esc(c.clues)}" /></div>
        <div class="form-row">
          <label class="check-label"><input type="checkbox" id="rc-leet" ${c.use_leet ? "checked" : ""} /> <span>${esc(T("rec_use_leet"))}</span></label>
          <label class="check-label"><input type="checkbox" id="rc-common" ${c.include_common ? "checked" : ""} /> <span>${esc(T("rec_use_common"))}</span></label>
        </div>`;
    } else if (state.recMode === "dict") {
      optsHtml = `
        <div class="form-row">
          <span class="form-label">${esc(T("rec_wordlist"))}</span>
          <input class="input grow" id="rc-wl" value="${esc(c.wordlist)}" />
          <button class="btn btn-sm" id="rc-pick-wl">...</button>
        </div>
        <label class="check-label"><input type="checkbox" id="rc-mut" ${c.mutate_dict ? "checked" : ""} /> <span>${esc(T("rec_mutate_dict"))}</span></label>`;
    } else if (state.recMode === "mask") {
      optsHtml = `
        <div class="form-row"><span class="form-label">${esc(T("rec_mask_lbl"))}</span><input class="input grow" id="rc-mask" value="${esc(c.mask)}" placeholder="?u?l?l?l?d?d" /></div>
        <div class="form-row"><span class="form-label">${esc(T("rec_clues"))}</span><input class="input grow" id="rc-clues" value="${esc(c.clues)}" /></div>
        <div class="form-row">
          <span class="form-label">${esc(T("rec_wordlist"))}</span>
          <input class="input grow" id="rc-mask-wl" value="${esc(c.mask_wordlist)}" placeholder="${esc(T("rec_opt_mask"))}" />
          <button class="btn btn-sm" id="rc-pick-mwl">...</button>
        </div>`;
    } else {
      optsHtml = `
        <div class="form-row">
          <span class="form-label">${esc(T("rec_charset"))}</span>
          <label class="check-label"><input type="checkbox" id="rc-d" ${c.cs_digits ? "checked" : ""} /> <span>${esc(T("rec_cs_digits"))}</span></label>
          <label class="check-label"><input type="checkbox" id="rc-l" ${c.cs_lower ? "checked" : ""} /> <span>${esc(T("rec_cs_lower"))}</span></label>
          <label class="check-label"><input type="checkbox" id="rc-u" ${c.cs_upper ? "checked" : ""} /> <span>A-Z</span></label>
          <label class="check-label"><input type="checkbox" id="rc-s" ${c.cs_sym ? "checked" : ""} /> <span>!@#</span></label>
        </div>
        <div class="form-row">
          <span class="form-label">${esc(T("rec_min_len"))} / ${esc(T("rec_max_len"))}</span>
          <input type="number" min="1" max="12" class="input" id="rc-min" value="${c.min_len}" style="width:78px;" />
          <input type="number" min="1" max="12" class="input" id="rc-max" value="${c.max_len}" style="width:78px;" />
          <input class="input grow" id="rc-custom" value="${esc(c.custom_chars)}" placeholder="${esc(T("rec_custom_chars"))}" />
        </div>`;
    }

    let badgeHtml = `<span class="badge">${esc(T("rec_info_empty"))}</span>`;
    if (info) {
      if (!info.ok && info.error) {
        badgeHtml = `<span class="badge badge-err">${esc(info.error)}</span>`;
      } else if (info.ok && !info.encrypted) {
        badgeHtml = `<span class="badge badge-warn">${esc(T("rec_not_encrypted"))}</span>`;
      } else {
        const parts = [`Format: ${info.kind || "?"}`];
        if (info.carrier_mode) parts.push(info.carrier_mode);
        if (info.kdf_info) parts.push(info.kdf_info);
        if (info.hint) parts.push(`Hint: ${info.hint}`);
        badgeHtml = `<span class="badge badge-accent">${esc(parts.join(" | "))}</span>`;
      }
    }

    ws.innerHTML = `
      <div class="page-wrap view-fade">
        <section class="card">
          <div class="card-head">
            <div class="card-title">${ICONS.wrench}<span>${esc(T("rec_target"))}</span></div>
            ${badgeHtml}
          </div>
          <div class="form-row">
            <input class="input grow" id="rc-path" value="${esc(c.path || "")}" placeholder="${esc(T("rec_target_ph"))}" />
            <button class="btn btn-sm" id="rc-pick-t">...</button>
            <button class="btn btn-sm btn-primary" id="rc-analyze">${esc(T("rec_analyze"))}</button>
          </div>
        </section>

        <div class="two-col">
          <section class="card">
            <div class="card-head">
              <div class="card-title">${ICONS.settings}<span>${esc(T("rec_opts"))}</span></div>
              <span class="badge hidden" id="rc-est"></span>
            </div>
            <div class="segmented" style="margin-bottom:14px; flex-wrap:wrap;">
              <button class="seg-item ${state.recMode === "smart" ? "active" : ""}" data-rm="smart">${esc(T("rec_mode_smart"))}</button>
              <button class="seg-item ${state.recMode === "dict" ? "active" : ""}" data-rm="dict">${esc(T("rec_mode_dict"))}</button>
              <button class="seg-item ${state.recMode === "mask" ? "active" : ""}" data-rm="mask">${esc(T("rec_mode_mask"))}</button>
              <button class="seg-item ${state.recMode === "brute" ? "active" : ""}" data-rm="brute">${esc(T("rec_mode_brute"))}</button>
            </div>
            ${optsHtml}
            <div class="form-row" style="margin-top:12px;">
              <span class="form-label">${esc(T("rec_threads"))}</span>
              <input type="number" min="1" max="32" class="input" id="rc-workers" value="${c.workers}" style="width:84px;" />
              <label class="switch-row" style="margin-left:auto;">
                <span class="switch"><input type="checkbox" id="rc-prio" ${c.bg_prio ? "checked" : ""} /><span class="switch-track"></span></span>
                <span>${esc(T("rec_low_cpu"))}</span>
              </label>
            </div>
            <div style="display:flex; gap:8px; margin-top:16px; flex-wrap:wrap;">
              <button class="btn btn-primary" id="rc-start">${ICONS.play}<span>${esc(T("rec_start"))}</span></button>
              <button class="btn" id="rc-pause" disabled>${ICONS.pause}<span>${esc(T("rec_pause"))}</span></button>
              <button class="btn btn-danger" id="rc-stop" disabled>${ICONS.stop}<span>${esc(T("rec_stop"))}</span></button>
              <button class="btn" id="rc-repair" style="margin-left:auto;">${ICONS.refresh}<span>${esc(T("rec_repair_btn"))}</span></button>
              <button class="btn" id="rc-salvage">${ICONS.wrench}<span>${esc(T("rec_salvage_btn"))}</span></button>
            </div>
          </section>

          <section class="card">
            <div class="card-head"><div class="card-title">${ICONS.activity}<span>${esc(T("rec_telemetry"))}</span></div></div>
            <div class="progress-track" style="margin-bottom:12px;"><div class="progress-fill" id="rc-bar"></div></div>
            <div id="rc-stats" style="font-size:0.88rem; font-weight:500;"></div>
            <div id="rc-cur" style="font-size:0.8rem; color:var(--dim); margin-top:6px; font-family:var(--font-mono);"></div>
            <div id="rc-err-box" class="hidden" style="margin-top:12px; padding:10px 12px; border:1px solid var(--red); border-radius:10px; background:var(--red-soft); color:var(--red); font-size:0.84rem;"></div>
            <div id="rc-found-box" class="hidden" style="margin-top:14px; padding:14px; border:1px solid var(--green); border-radius:12px; background:var(--green-soft);">
              <strong style="color:var(--green);">${esc(T("rec_found"))}</strong>
              <div class="form-row" style="margin-top:8px; margin-bottom:0;">
                <input class="input grow" id="rc-found-pw" readonly />
                <button class="btn btn-sm" id="rc-cp-pw">${ICONS.copy}<span>${esc(T("copy"))}</span></button>
                <button class="btn btn-sm btn-primary" id="rc-open-found">${esc(T("rec_open_now"))}</button>
              </div>
            </div>
          </section>
        </div>
      </div>
    `;

    const syncInputs = () => {
      c.path = $("#rc-path", ws).value.trim();
      c.workers = Number($("#rc-workers", ws).value) || 2;
      c.bg_prio = $("#rc-prio", ws).checked;
      if ($("#rc-clues", ws)) c.clues = $("#rc-clues", ws).value;
      if ($("#rc-leet", ws)) c.use_leet = $("#rc-leet", ws).checked;
      if ($("#rc-common", ws)) c.include_common = $("#rc-common", ws).checked;
      if ($("#rc-wl", ws)) c.wordlist = $("#rc-wl", ws).value;
      if ($("#rc-mut", ws)) c.mutate_dict = $("#rc-mut", ws).checked;
      if ($("#rc-mask", ws)) c.mask = $("#rc-mask", ws).value;
      if ($("#rc-mask-wl", ws)) c.mask_wordlist = $("#rc-mask-wl", ws).value;
      if ($("#rc-d", ws)) {
        c.cs_digits = $("#rc-d", ws).checked;
        c.cs_lower = $("#rc-l", ws).checked;
        c.cs_upper = $("#rc-u", ws).checked;
        c.cs_sym = $("#rc-s", ws).checked;
        c.min_len = Number($("#rc-min", ws).value) || 1;
        c.max_len = Number($("#rc-max", ws).value) || 4;
        c.custom_chars = $("#rc-custom", ws).value;
      }
    };

    for (const sel of ["#rc-mask", "#rc-clues", "#rc-mask-wl", "#rc-min", "#rc-max", "#rc-custom", "#rc-d", "#rc-l", "#rc-u", "#rc-s"]) {
      const el = $(sel, ws);
      if (el) el.addEventListener(el.type === "checkbox" ? "change" : "input", () => updateRecoveryEstimate(ws, syncInputs));
    }

    for (const b of ws.querySelectorAll("[data-rm]")) {
      b.onclick = () => { syncInputs(); state.recMode = b.getAttribute("data-rm"); renderRecovery(ws); };
    }
    $("#rc-pick-t", ws).onclick = async () => {
      const r = await api().pick_files(T("rec_target"), ["Vault Archives and Carriers (*.avlt;*.zip;*.7z;*.rar;*.png;*.jpg;*.mp4;*.mkv;*.webm;*.mov;*.avi)", "All files (*.*)"], false);
      if (!r.ok && r.error) { toast(r.error, "err"); return; }
      if (r.paths && r.paths.length) {
        c.path = r.paths[0];
        $("#rc-path", ws).value = c.path;
        state.recInfo = await api().recovery_analyze(c.path);
        if (state.recInfo.recommended_workers) c.workers = state.recInfo.recommended_workers;
        renderRecovery(ws);
      }
    };
    $("#rc-analyze", ws).onclick = async () => {
      syncInputs();
      if (!c.path) { await showNotice(T("recovery_mode"), T("rec_pick_target")); return; }
      state.recInfo = await api().recovery_analyze(c.path);
      if (state.recInfo.recommended_workers) c.workers = state.recInfo.recommended_workers;
      renderRecovery(ws);
    };
    const pickWl = $("#rc-pick-wl", ws);
    if (pickWl) pickWl.onclick = async () => {
      const r = await api().pick_files(T("rec_wordlist"), ["Text (*.txt)", "All files (*.*)"], false);
      if (r.paths && r.paths.length) { c.wordlist = r.paths[0]; $("#rc-wl", ws).value = c.wordlist; }
    };
    const pickMwl = $("#rc-pick-mwl", ws);
    if (pickMwl) pickMwl.onclick = async () => {
      const r = await api().pick_files(T("rec_wordlist"), ["Text (*.txt)", "All files (*.*)"], false);
      if (r.paths && r.paths.length) {
        c.mask_wordlist = r.paths[0];
        $("#rc-mask-wl", ws).value = c.mask_wordlist;
        updateRecoveryEstimate(ws, syncInputs);
      }
    };
    $("#rc-start", ws).onclick = async () => {
      syncInputs();
      $("#rc-found-box", ws).classList.add("hidden");
      $("#rc-err-box", ws).classList.add("hidden");
      let charset = "";
      if (c.cs_digits) charset += "0123456789";
      if (c.cs_lower) charset += "abcdefghijklmnopqrstuvwxyz";
      if (c.cs_upper) charset += "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
      if (c.cs_sym) charset += "!@#$%^&*()-_=+[]{}:,.?";
      charset += c.custom_chars || "";
      const r = await api().recovery_start({ ...c, mode: state.recMode, charset });
      if (!r.ok) {
        $("#rc-err-box", ws).textContent = r.error || "Error";
        $("#rc-err-box", ws).classList.remove("hidden");
        await showNotice(T("recovery_mode"), r.error);
        return;
      }
      pollRecovery(ws, true);
    };
    $("#rc-pause", ws).onclick = async () => {
      const r = await api().recovery_pause();
      $("#rc-pause", ws).innerHTML = r.paused ? `${ICONS.play}<span>${esc(T("rec_resume"))}</span>` : `${ICONS.pause}<span>${esc(T("rec_pause"))}</span>`;
    };
    $("#rc-stop", ws).onclick = () => api().recovery_stop();
    $("#rc-repair", ws).onclick = async () => {
      syncInputs();
      if (!c.path) { await showNotice(T("rec_repair_btn"), T("rec_pick_target")); return; }
      const pwRes = await showPasswordModal({ title: T("rec_repair_btn"), hintText: state.recInfo ? state.recInfo.hint : "" });
      if (!pwRes) return;
      const saveRes = await api().pick_save_file("Repaired.avlt", ["AnemoVault (*.avlt)", "All files (*.*)"]);
      const outPath = (saveRes && saveRes.path) ? saveRes.path : "";
      const start = await api().recovery_repair(c.path, pwRes.password, outPath);
      if (!start.ok) { await showNotice(T("rec_repair_btn"), start.error); return; }
      const st = await runTaskModal(T("rec_repair_btn"), start.task_id);
      if (st.status === "done" && st.result) {
        const res = st.result;
        await showNotice(T("rec_repair_btn"), `${T("done")} (${res.from_format} → ${res.to_format}, ${res.entries} entries)\n${res.path}`);
        if (res.path) {
          c.path = res.path;
          state.recInfo = await api().recovery_analyze(c.path);
          renderRecovery(ws);
        }
      } else if (st.status === "error") {
        await showNotice(T("rec_repair_btn"), st.error);
      }
    };
    $("#rc-salvage", ws).onclick = async () => {
      syncInputs();
      if (!c.path) { await showNotice(T("rec_salvage_btn"), T("rec_pick_target")); return; }
      const dest = await api().pick_folder(T("rec_salvage_btn"));
      if (!dest.path) return;
      const start = await api().recovery_salvage(c.path, dest.path);
      if (!start.ok) { await showNotice(T("rec_salvage_btn"), start.error); return; }
      const st = await runTaskModal(T("rec_salvage_btn"), start.task_id);
      if (st.status === "done") {
        await showNotice(T("rec_salvage_btn"), st.result.count > 0 ? T("rec_salvage_ok", { n: st.result.count, path: st.result.dest }) : T("rec_salvage_none"));
      } else if (st.status === "error") {
        await showNotice(T("rec_salvage_btn"), st.error);
      }
    };
    $("#rc-cp-pw", ws).onclick = async () => {
      const pw = $("#rc-found-pw", ws).value;
      if (pw) {
        const r = await api().copy_to_clipboard(pw, true);
        if (r && r.ok) toast(T("copied"), "ok");
        else toast(T("clip_unavail"), "err");
      }
    };
    $("#rc-open-found", ws).onclick = async () => {
      const pw = $("#rc-found-pw", ws).value;
      if (!pw || !c.path) return;
      const res = await api().open_vault(c.path, pw);
      if (res.ok) { state.boot = await api().get_bootstrap(); openExplorerTab(res.session); }
      else await showNotice(T("open_vault"), res.error || T("corrupt"));
    };

    updateRecoveryEstimate(ws, syncInputs);
    pollRecovery(ws, false);
  }

  async function pollRecovery(ws, notifyFinish = true) {
    if (state.recTimer) clearTimeout(state.recTimer);
    if (!$("#rc-bar", ws)) return;
    const st = await api().recovery_poll();
    const bar = $("#rc-bar", ws), stats = $("#rc-stats", ws), cur = $("#rc-cur", ws), errBox = $("#rc-err-box", ws);
    const startBtn = $("#rc-start", ws), pauseBtn = $("#rc-pause", ws), stopBtn = $("#rc-stop", ws);
    if (startBtn) startBtn.disabled = !!st.running;
    if (pauseBtn) {
      pauseBtn.disabled = !st.running;
      pauseBtn.innerHTML = st.paused ? `${ICONS.play}<span>${esc(T("rec_resume"))}</span>` : `${ICONS.pause}<span>${esc(T("rec_pause"))}</span>`;
    }
    if (stopBtn) stopBtn.disabled = !st.running;
    if (bar) {
      const indet = !!st.running && (!st.total || st.total <= 0);
      bar.classList.toggle("indeterminate", indet);
      bar.style.width = indet ? "38%" : (st.total > 0 ? `${Math.min(100, (st.done * 100) / st.total)}%` : "0%");
    }
    if (stats && (st.running || st.finished || st.done > 0)) {
      const doneDisp = st.total > 0 ? `${st.done} / ${st.total}` : `${st.done}`;
      stats.textContent = T("rec_stats", {
        done: doneDisp, rate: st.rate,
        elapsed: `${Math.floor(st.elapsed)}s`, eta: st.eta >= 0 ? `${Math.floor(st.eta)}s` : "-",
      });
    }
    if (cur) cur.textContent = st.current ? T("rec_trying", { pw: st.current }) : "";
    if (errBox) {
      if (st.error) { errBox.textContent = st.error; errBox.classList.remove("hidden"); }
      else { errBox.textContent = ""; errBox.classList.add("hidden"); }
    }
    if (st.found) {
      const box = $("#rc-found-box", ws);
      if (box) { box.classList.remove("hidden"); $("#rc-found-pw", ws).value = st.found; }
    } else if (notifyFinish && st.finished) {
      if (st.error) toast(st.error, "err");
      else if (st.cancelled) toast(T("rec_stopped"), "info");
      else toast(T("rec_not_found"), "info");
    }
    if (st.running) state.recTimer = setTimeout(() => pollRecovery(ws, true), 150);
  }

  // ---- Settings View (Visual Theme Cards + Modern Controls) ----
  function renderSettings(ws) {
    const b = state.boot;
    const s = b.settings;
    const langOpts = b.langs.map((l) => `<option value="${esc(l.code)}" ${l.code === b.lang ? "selected" : ""}>${esc(l.name)}</option>`).join("");
    const scaleOpts = [85, 100, 115, 130, 150].map((v) => `<option value="${v}" ${v === b.ui_scale ? "selected" : ""}>${esc(T(`scale_${v}`))}</option>`).join("");
    const renderThemeCard = (tk) => {
      const p = _effectivePalette(tk) || {};
      return `
        <div class="theme-card ${state.theme === tk ? "active" : ""}" data-theme-pick="${tk}">
          <div class="theme-mini-preview" style="background:${p.bg}; border-color:${p.border};">
            <div class="theme-mini-sb" style="background:${p.panel};">
              <div class="theme-mini-bar" style="background:${p.accent}; width:80%;"></div>
              <div class="theme-mini-bar" style="background:${p.dim}; opacity:0.45;"></div>
              <div class="theme-mini-bar" style="background:${p.dim}; opacity:0.35; width:50%;"></div>
            </div>
            <div class="theme-mini-main">
              <div class="theme-mini-bar" style="background:${p.fg}; opacity:0.75; width:55%;"></div>
              <div class="theme-mini-pill" style="background:${p.accent};"></div>
            </div>
          </div>
          <div class="theme-card-foot">
            <span>${esc(T(`th_${tk}`))}</span>
            ${state.theme === tk ? `<span style="color:var(--accent);">${ICONS.check}</span>` : ""}
          </div>
        </div>`;
    };
    const mainThemeCards = MAIN_THEME_KEYS.map(renderThemeCard).join("");
    const specialThemeCards = SPECIAL_THEME_KEYS.map(renderThemeCard).join("");
    const curAccent = /^#[0-9a-fA-F]{6}$/.test(state.mainAccent || "") ? state.mainAccent.toLowerCase() : "";
    const accentSwatches = ACCENT_PRESETS.map((hex) =>
      `<button type="button" class="accent-swatch ${curAccent === hex ? "active" : ""}" data-accent-pick="${hex}" style="background:${hex};" title="${hex}" aria-label="${hex}"></button>`
    ).join("");

    const depsHtml = b.deps.map((d) => `
      <div class="sys-row">
        <span style="font-weight:500;">${esc(d.name)}</span>
        <span class="badge ${d.ok ? "badge-ok" : "badge-warn"}">${esc(d.status)}</span>
      </div>`).join("");

    const ramGb = (v) => `${(v / (1024 ** 3)).toFixed(1)} GB`;
    const trackRecent = s.track_recent !== false;
    const autolockMin = Number(s.autolock ?? 15);
    const autolockOpts = [0, 5, 15, 30, 60].map((m) =>
      `<option value="${m}" ${m === autolockMin ? "selected" : ""}>${esc(m === 0 ? T("off") : T("minutes", { m }))}</option>`
    ).join("");
    const panicEnabled = s.panic_button_enabled !== false;
    const panicAction = ["lock_minimize", "lock_exit", "lock_only"].includes(s.panic_action) ? s.panic_action : "lock_minimize";
    const panicActionOpts = [
      ["lock_minimize", T("panic_act_minimize")],
      ["lock_exit", T("panic_act_exit")],
      ["lock_only", T("panic_act_lock")],
    ].map(([val, lbl]) =>
      `<option value="${val}" ${val === panicAction ? "selected" : ""}>${esc(lbl)}</option>`
    ).join("");

    const viewerOpenMode = s.viewer_open_mode || "tab";
    const viewerModeOpts = [
      ["tab", T("viewer_mode_tab")],
      ["inline", T("viewer_mode_inline")],
      ["window", T("viewer_mode_window")],
    ].map(([val, lbl]) =>
      `<option value="${val}" ${val === viewerOpenMode ? "selected" : ""}>${esc(lbl)}</option>`
    ).join("");
    const bgMediaPlayback = s.bg_media_playback !== false;
    const preloadEnabled = s.media_preload_enabled !== false;
    const preloadCount = Math.max(1, Math.min(12, Number(s.media_preload_count ?? 3)));
    const vaultThumbCache = !!s.vault_thumb_cache;
    const compMode = ["off", "smart", "aggressive"].includes(s.compression_mode) ? s.compression_mode : "smart";
    const compModeOpts = [
      ["smart", T("comp_smart")],
      ["aggressive", T("comp_aggressive")],
      ["off", T("comp_off")],
    ].map(([val, lbl]) =>
      `<option value="${val}" ${val === compMode ? "selected" : ""}>${esc(lbl)}</option>`
    ).join("");
    const preloadOpts = [1, 2, 3, 5, 8, 12].map((n) =>
      `<option value="${n}" ${n === preloadCount ? "selected" : ""}>${n}</option>`
    ).join("");

    ws.innerHTML = `
      <div class="page-wrap view-fade">
        <section class="card">
          <div class="card-head"><div class="card-title">${ICONS.settings}<span>${esc(T("appearance"))}</span></div></div>
          <div class="form-row">
            <span class="form-label">${esc(T("language"))}:</span>
            <select class="select" id="st-lang" style="width:230px;">${langOpts}</select>
          </div>
          <div class="form-row">
            <span class="form-label">${esc(T("ui_scale"))}:</span>
            <select class="select" id="st-scale" style="width:230px;">${scaleOpts}</select>
          </div>
          <div class="theme-group">
            <div class="theme-group-head">
              <span class="form-label">${esc(T("main_themes"))}</span>
            </div>
            <div class="theme-grid">${mainThemeCards}</div>
            <div class="accent-picker-row">
              <span class="form-label" style="min-width:auto;">${esc(T("accent_color"))}:</span>
              <button type="button" class="btn btn-sm ${!curAccent ? "btn-primary" : ""}" data-accent-pick="">${esc(T("accent_mono"))}</button>
              <div class="accent-swatches">${accentSwatches}</div>
              <input type="color" id="st-accent-custom" class="accent-color-input" value="${curAccent || "#3b82f6"}" title="${esc(T("accent_color"))}" aria-label="${esc(T("accent_color"))}">
            </div>
          </div>
          <div class="theme-group" style="margin-top:18px;">
            <div class="theme-group-head">
              <span class="form-label">${esc(T("special_themes"))}</span>
              <div class="mode-toggle-pills" role="group" aria-label="${esc(T("special_mode_lbl"))}">
                <button type="button" class="btn btn-sm ${state.specialThemeMode !== "light" ? "btn-primary" : ""}" data-special-mode="dark">${esc(T("mode_dark"))}</button>
                <button type="button" class="btn btn-sm ${state.specialThemeMode === "light" ? "btn-primary" : ""}" data-special-mode="light">${esc(T("mode_light"))}</button>
              </div>
            </div>
            <div class="theme-grid">${specialThemeCards}</div>
          </div>
        </section>

        <section class="card">
          <div class="card-head">
            <div class="card-title">${ICONS.lock}<span>${esc(T("privacy_autolock"))}</span></div>
            <button class="btn btn-sm" id="st-hotkeys">${ICONS.keyboard}<span>${esc(T("hotkeys_title"))}</span></button>
          </div>
          <div class="form-row" style="justify-content:space-between;">
            <label class="switch-row">
              <span class="switch"><input type="checkbox" id="st-track-recent" ${trackRecent ? "checked" : ""} /><span class="switch-track"></span></span>
              <span>${esc(T("track_recent"))}</span>
            </label>
            <button class="btn btn-sm" id="st-clear-recent">${ICONS.trash}<span>${esc(T("clear_recent"))}</span></button>
          </div>
          <div class="form-row">
            <span class="form-label">${esc(T("autolock"))}</span>
            <select class="select" id="st-autolock" style="width:180px;">${autolockOpts}</select>
          </div>
          <div class="form-row" style="justify-content:space-between;">
            <label class="switch-row">
              <span class="switch"><input type="checkbox" id="st-panic-en" ${panicEnabled ? "checked" : ""} /><span class="switch-track"></span></span>
              <span>${esc(T("panic_enable"))}</span>
            </label>
          </div>
          <div class="form-row" style="margin-bottom:0;">
            <span class="form-label">${esc(T("panic_action"))}</span>
            <select class="select grow" id="st-panic-action" style="max-width:340px;">${panicActionOpts}</select>
          </div>
        </section>

        <div class="two-col">
          <section class="card">
            <div class="card-head">
              <div class="card-title">${ICONS.video}<span>${esc(T("media_open_mode"))}</span></div>
              <button class="btn btn-sm btn-ghost" id="st-ram-ref">${ICONS.refresh}</button>
            </div>
            <div style="display:flex; flex-direction:column; gap:10px;">
              <label class="check-label"><input type="radio" name="mm" value="ram" ${s.media_mode === "ram" ? "checked" : ""} /> <span>${esc(T("media_ram"))}</span></label>
              <label class="check-label"><input type="radio" name="mm" value="disk" ${s.media_mode === "disk" ? "checked" : ""} /> <span>${esc(T("media_disk"))}</span></label>
            </div>
            <div style="border-top:1px solid var(--border-subtle); margin-top:12px; padding-top:12px; display:flex; flex-direction:column; gap:10px;">
              <div class="form-row" style="margin-bottom:0;">
                <span class="form-label" style="min-width:170px;">${esc(T("viewer_open_mode"))}:</span>
                <select class="select grow" id="st-viewer-mode">${viewerModeOpts}</select>
              </div>
              <label class="switch-row">
                <span class="switch"><input type="checkbox" id="st-bg-media" ${bgMediaPlayback ? "checked" : ""} /><span class="switch-track"></span></span>
                <span>${esc(T("bg_media_playback"))}</span>
              </label>
              <label class="switch-row">
                <span class="switch"><input type="checkbox" id="st-preload-en" ${preloadEnabled ? "checked" : ""} /><span class="switch-track"></span></span>
                <span>${esc(T("media_preload"))}</span>
              </label>
              <div class="form-row" style="margin-bottom:0;">
                <span class="form-label" style="min-width:210px;">${esc(T("media_preload_count"))}:</span>
                <select class="select" id="st-preload-cnt" style="width:92px;" ${!preloadEnabled ? "disabled" : ""}>${preloadOpts}</select>
              </div>
              <div style="border-top:1px solid var(--border-subtle); padding-top:10px; display:flex; flex-direction:column; gap:4px;">
                <label class="switch-row">
                  <span class="switch"><input type="checkbox" id="st-vault-thumb-cache" ${vaultThumbCache ? "checked" : ""} /><span class="switch-track"></span></span>
                  <span>${esc(T("vault_thumb_cache"))}</span>
                </label>
                <div style="color:var(--yellow); font-size:0.78rem; padding-left:46px; line-height:1.35;">${esc(T("vault_thumb_cache_warn"))}</div>
              </div>
              <div style="border-top:1px solid var(--border-subtle); padding-top:10px; display:flex; flex-direction:column; gap:6px;">
                <div class="form-row" style="margin-bottom:0;">
                  <span class="form-label" style="min-width:210px;">${esc(T("comp_mode"))}:</span>
                  <select class="select grow" id="st-comp-mode">${compModeOpts}</select>
                </div>
                <div style="color:var(--dim); font-size:0.78rem; line-height:1.35;">${esc(T("comp_hint"))}</div>
              </div>
            </div>
            <div id="st-ram-lbl" style="color:var(--dim); font-size:0.82rem; margin-top:12px;">${esc(T("ram_free_fmt", { avail: ramGb(b.ram.avail), total: ramGb(b.ram.total), pct: b.ram.pct }))}</div>
          </section>

          <section class="card">
            <div class="card-head"><div class="card-title">${ICONS.copy}<span>${esc(T("clip_clear"))}</span></div></div>
            <div class="form-row">
              ${[30, 60, 120, 180].map((v) => `<button class="btn btn-sm clip-preset" data-sec="${v}">${v}s</button>`).join("")}
            </div>
            <div class="form-row" style="margin-bottom:0;">
              <input type="number" min="0" max="86400" class="input" id="st-clip-in" value="${s.clipboard_clear_sec}" style="width:105px;" />
              <button class="btn btn-sm btn-primary" id="st-clip-ok">${esc(T("clip_apply"))}</button>
            </div>
          </section>
        </div>

        ${b.platform === "win32" ? `
        <section class="card">
          <div class="card-head">
            <div class="card-title">${ICONS.layers}<span>${esc(T("win_ctx_menu"))}</span></div>
            <span id="st-ctx-badge" class="badge ${b.ctx_menu_registered ? "badge-ok" : ""}">${esc(b.ctx_menu_registered ? T("ctx_registered") : T("ctx_not_registered"))}</span>
          </div>
          <div style="display:flex; gap:8px;">
            <button class="btn btn-sm btn-primary" id="st-ctx-add">${esc(T("ctx_add_reg"))}</button>
            <button class="btn btn-sm" id="st-ctx-rem">${esc(T("ctx_rem_reg"))}</button>
          </div>
        </section>` : ""}

        <section class="card">
          <div class="card-head">
            <div class="card-title">${ICONS.activity}<span>${esc(T("deps_status"))}</span></div>
            <button class="btn btn-sm" id="st-diag">${esc(T("media_diag"))}</button>
          </div>
          <div class="sys-status-list">${depsHtml}</div>
        </section>

        <section class="card">
          <div class="card-head">
            <div class="card-title">${ICONS.extLink}<span>${esc(T("about_links"))}</span></div>
            <span class="badge">v${esc(b.app_ver || "")}</span>
          </div>
          <p style="color:var(--dim); font-size:0.84rem; margin:0 0 12px 0;">${esc(T("no_telemetry_note"))}</p>
          <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
            ${b.links?.github_update ? `<button class="btn btn-sm" id="st-link-github" type="button">${ICONS.extLink}<span>${esc(T("check_updates_github"))}</span></button>` : ""}
            <button class="btn btn-sm" id="st-licenses" type="button">${ICONS.file}<span>${esc(T("licenses_btn"))}</span></button>
            ${b.links?.donation
              ? `<button class="btn btn-sm" id="st-link-donate" type="button">${ICONS.extLink}<span>${esc(T("donate_support"))}</span></button>`
              : `<button class="btn btn-sm" id="st-link-donate" type="button" disabled aria-disabled="true" title="${esc(T("coming_soon"))}">${ICONS.extLink}<span>${esc(T("donate_support"))}</span><span class="badge" style="margin-left:4px;">${esc(T("coming_soon"))}</span></button>`}
          </div>
          ${(!b.links?.github_update && !b.links?.donation) ? `<div style="color:var(--dim); font-size:0.82rem; margin-top:8px;">${esc(T("links_unconfigured"))}</div>` : ""}
        </section>
      </div>
    `;

    $("#st-hotkeys", ws).onclick = () => openHotkeysModal();
    $("#st-lang", ws).onchange = (e) => safeCall(async () => {
      const r = await api().set_language(e.target.value);
      if (r.ok) {
        state.i18n = r.i18n;
        state.boot.lang = r.lang;
        applyLanguageMeta(r.lang);
        if (r.deps) state.boot.deps = r.deps;
        renderChrome();
        updateNavButtons();
        renderSettings(ws);
      }
    });
    $("#st-track-recent", ws).onchange = (e) => safeCall(async () => {
      const enabled = !!e.target.checked;
      const r = await api().set_setting("track_recent", enabled);
      if (r.ok) {
        state.boot.settings.track_recent = enabled;
        if (!enabled) state.boot.recent = [];
        toast(T("done"), "ok");
      }
    });
    $("#st-clear-recent", ws).onclick = () => safeCall(async () => {
      const r = await api().clear_recent_vaults();
      if (r.ok) {
        state.boot.recent = [];
        toast(T("done"), "ok");
      }
    });
    $("#st-autolock", ws).onchange = (e) => safeCall(async () => {
      const val = Number(e.target.value) || 0;
      const r = await api().set_setting("autolock", val);
      if (r.ok) {
        state.boot.settings.autolock = r.value;
        state.lastActivity = Date.now();
        toast(T("done"), "ok");
      }
    });
    $("#st-panic-en", ws).onchange = (e) => safeCall(async () => {
      const enabled = !!e.target.checked;
      const r = await api().set_setting("panic_button_enabled", enabled);
      if (r.ok) {
        state.boot.settings.panic_button_enabled = enabled;
        renderChrome();
        toast(T("done"), "ok");
      }
    });
    $("#st-panic-action", ws).onchange = (e) => safeCall(async () => {
      const r = await api().set_setting("panic_action", e.target.value);
      if (r.ok) {
        state.boot.settings.panic_action = r.value;
        toast(T("done"), "ok");
      }
    });
    $("#st-scale", ws).onchange = (e) => safeCall(async () => {
      const r = await api().set_ui_scale(Number(e.target.value));
      if (r.ok) { state.boot.ui_scale = r.ui_scale; applyScale(r.ui_scale); }
    });
    for (const tc of ws.querySelectorAll("[data-theme-pick]")) {
      tc.onclick = async () => {
        const tk = tc.getAttribute("data-theme-pick");
        const r = await api().set_theme(tk);
        if (r.ok) { applyTheme(r.theme); renderSettings(ws); }
      };
    }
    for (const ab of ws.querySelectorAll("[data-accent-pick]")) {
      ab.onclick = async () => {
        const hex = ab.getAttribute("data-accent-pick") || "";
        const r = await api().set_setting("main_accent", hex);
        if (r.ok) {
          state.mainAccent = r.value || "";
          state.boot.settings.main_accent = state.mainAccent;
          applyTheme(state.theme);
          renderSettings(ws);
        }
      };
    }
    const accentIn = $("#st-accent-custom", ws);
    if (accentIn) {
      accentIn.oninput = (e) => {
        state.mainAccent = e.target.value || "";
        applyTheme(state.theme);
      };
      accentIn.onchange = async (e) => {
        const hex = e.target.value || "";
        const r = await api().set_setting("main_accent", hex);
        if (r.ok) {
          state.mainAccent = r.value || "";
          state.boot.settings.main_accent = state.mainAccent;
          applyTheme(state.theme);
          renderSettings(ws);
        }
      };
    }
    for (const mb of ws.querySelectorAll("[data-special-mode]")) {
      mb.onclick = async () => {
        const mode = mb.getAttribute("data-special-mode") === "light" ? "light" : "dark";
        const r = await api().set_setting("special_theme_mode", mode);
        if (r.ok) {
          state.specialThemeMode = r.value;
          state.boot.settings.special_theme_mode = mode;
          applyTheme(state.theme);
          renderSettings(ws);
        }
      };
    }
    for (const r of ws.querySelectorAll('input[name="mm"]')) {
      r.onchange = async (e) => {
        await api().set_setting("media_mode", e.target.value);
        state.boot.settings.media_mode = e.target.value;
      };
    }
    $("#st-viewer-mode", ws).onchange = async (e) => {
      const val = e.target.value;
      const r = await api().set_setting("viewer_open_mode", val);
      if (r.ok) {
        state.boot.settings.viewer_open_mode = r.value;
        toast(T("done"), "ok");
      }
    };
    $("#st-bg-media", ws).onchange = async (e) => {
      const enabled = !!e.target.checked;
      const r = await api().set_setting("bg_media_playback", enabled);
      if (r.ok) {
        state.boot.settings.bg_media_playback = enabled;
        if (!enabled) pauseBackgroundViewers(state.activeTabId);
        toast(T("done"), "ok");
      }
    };
    $("#st-preload-en", ws).onchange = async (e) => {
      const enabled = !!e.target.checked;
      const r = await api().set_setting("media_preload_enabled", enabled);
      if (r.ok) {
        state.boot.settings.media_preload_enabled = enabled;
        $("#st-preload-cnt", ws).disabled = !enabled;
        if (!enabled) clearMediaCache();
        toast(T("done"), "ok");
      }
    };
    $("#st-preload-cnt", ws).onchange = async (e) => {
      const cnt = Math.max(1, Math.min(12, Number(e.target.value) || 3));
      const r = await api().set_setting("media_preload_count", cnt);
      if (r.ok) {
        state.boot.settings.media_preload_count = r.value;
        evictMediaCache(new Set(), r.value);
        toast(`${r.value}`, "ok");
      }
    };
    $("#st-vault-thumb-cache", ws).onchange = async (e) => {
      const enabled = !!e.target.checked;
      const r = await api().set_setting("vault_thumb_cache", enabled);
      if (r.ok) {
        state.boot.settings.vault_thumb_cache = enabled;
        toast(T("done"), "ok");
      }
    };
    $("#st-comp-mode", ws).onchange = async (e) => {
      const mode = e.target.value;
      const r = await api().set_setting("compression_mode", mode);
      if (r.ok) {
        state.boot.settings.compression_mode = r.value;
        toast(T("done"), "ok");
      }
    };
    $("#st-ram-ref", ws).onclick = async () => {
      const r = await api().get_ram_status();
      $("#st-ram-lbl", ws).textContent = T("ram_free_fmt", { avail: ramGb(r.avail), total: ramGb(r.total), pct: r.pct });
    };
    for (const bp of ws.querySelectorAll(".clip-preset")) {
      bp.onclick = async () => {
        const v = Number(bp.getAttribute("data-sec"));
        $("#st-clip-in", ws).value = v;
        await api().set_setting("clipboard_clear_sec", v);
        state.boot.settings.clipboard_clear_sec = v;
        toast(`${v}s`, "ok");
      };
    }
    $("#st-clip-ok", ws).onclick = async () => {
      const raw = $("#st-clip-in", ws).value.trim();
      if (raw === "") return;
      const v = Number(raw);
      if (!Number.isFinite(v)) return;
      const r = await api().set_setting("clipboard_clear_sec", v);
      if (r.ok) { state.boot.settings.clipboard_clear_sec = r.value; toast(`${r.value}s`, "ok"); }
    };
    if ($("#st-ctx-add", ws)) $("#st-ctx-add", ws).onclick = async () => {
      const r = await api().register_context_menu(true);
      if (r.ok) { state.boot.ctx_menu_registered = r.registered; renderSettings(ws); toast(T("done"), "ok"); }
      else await showNotice(T("win_ctx_menu"), r.error);
    };
    if ($("#st-ctx-rem", ws)) $("#st-ctx-rem", ws).onclick = async () => {
      const r = await api().register_context_menu(false);
      if (r.ok) { state.boot.ctx_menu_registered = r.registered; renderSettings(ws); toast(T("done"), "ok"); }
      else await showNotice(T("win_ctx_menu"), r.error);
    };
    $("#st-diag", ws).onclick = () => openDiagnosticsModal();
    if ($("#st-licenses", ws)) $("#st-licenses", ws).onclick = () => safeCall(async () => {
      const r = await api().get_licenses();
      if (!r || !r.ok) { await showNotice(T("licenses_btn"), r?.error || "Unavailable"); return; }
      const combined = `${r.license || ""}\n\n========================================\n\n${r.third_party || ""}`.trim();
      const noticesHtml = r.third_party_notices
        ? `<details style="margin-top:12px;"><summary style="cursor:pointer; font-weight:600; margin-bottom:6px;">${esc(T("full_tp_notices"))}</summary><pre class="log-box" style="max-height:360px; white-space:pre-wrap;">${esc(r.third_party_notices)}</pre></details>`
        : "";
      openModal({
        title: T("licenses_btn"),
        wide: true,
        bodyHtml: `<pre class="log-box" style="max-height:420px; white-space:pre-wrap;">${esc(combined)}</pre>${noticesHtml}`,
        footHtml: `<button class="btn btn-primary" id="lic-ok">${esc(T("ok"))}</button>`,
        onMount: (b2, c2) => { $("#lic-ok", b2).onclick = () => c2(true); },
      });
    });
    if ($("#st-link-github", ws)) $("#st-link-github", ws).onclick = () => safeCall(async () => {
      const r = await api().open_external_url("github_update");
      if (r && !r.ok && r.error) await showNotice(T("about_links"), r.error);
    });
    if ($("#st-link-donate", ws) && b.links?.donation) $("#st-link-donate", ws).onclick = () => safeCall(async () => {
      const r = await api().open_external_url("donation");
      if (r && !r.ok && r.error) await showNotice(T("about_links"), r.error);
    });
  }

  // ---- Utility Tool Modals ----
  async function openHashModal(initialPaths = null) {
    const calc = async (paths) => {
      if (!paths || !paths.length) return;
      const start = await api().hash_files(paths);
      if (!start.ok) { await showNotice(T("hash_tool"), start.error); return; }
      const st = await runTaskModal(T("hash_tool"), start.task_id);
      if (st.status === "done") {
        const lines = st.result.items.map((x) => `${x.name} (${x.size_fmt})\nSHA-256: ${x.sha256}`).join("\n\n");
        openModal({
          title: T("hash_tool"),
          wide: true,
          bodyHtml: `<pre class="log-box" style="max-height:340px;">${esc(lines)}</pre>`,
          footHtml: `
            <button class="btn" id="hs-cp2">${esc(T("copy"))}</button>
            <button class="btn btn-primary" id="hs-ok2">${esc(T("ok"))}</button>
          `,
          onMount: (b2, c2) => {
            $("#hs-cp2", b2).onclick = async () => {
              const r = await api().copy_to_clipboard(lines, false);
              if (r && r.ok) toast(T("copied"), "ok");
              else toast(T("clip_unavail"), "err");
            };
            $("#hs-ok2", b2).onclick = () => c2(true);
          },
        });
      } else if (st.status === "error") {
        await showNotice(T("hash_tool"), st.error);
      }
    };
    if (initialPaths && initialPaths.length) {
      await calc(initialPaths);
      return;
    }
    openModal({
      title: T("hash_tool"),
      bodyHtml: `<p style="color:var(--dim); font-size:0.88rem; margin-bottom:12px;">${esc(T("hash_desc"))}</p>`,
      footHtml: `
        <button class="btn" id="hs-close">${esc(T("cancel"))}</button>
        <button class="btn btn-primary" id="hs-pick">${ICONS.plus}<span>${esc(T("add_files"))}</span></button>
      `,
      onMount: (box, close) => {
        $("#hs-pick", box).onclick = async () => {
          const r = await api().pick_files(T("hash_tool"), ["All files (*.*)"], true);
          if (r.paths && r.paths.length) {
            close(true);
            await calc(r.paths);
          }
        };
        $("#hs-close", box).onclick = () => close(false);
      },
    });
  }

  function openStegoModal() {
    openModal({
      title: T("stego_btn"),
      wide: true,
      bodyHtml: `
        <div class="segmented" style="margin-bottom:14px;">
          <button class="seg-item active" id="sg-t-emb">${esc(T("stego_embed_tab"))}</button>
          <button class="seg-item" id="sg-t-ext">${esc(T("extract"))}</button>
        </div>
        <div id="sg-emb">
          <div class="form-row"><span class="form-label">${esc(T("stego_vault_lbl"))}</span><input class="input grow" id="sg-vp" /><button class="btn btn-sm" id="sg-p-vp">...</button></div>
          <div class="form-row"><span class="form-label">${esc(T("stego_carrier_lbl"))}</span><input class="input grow" id="sg-cp" /><button class="btn btn-sm" id="sg-p-cp">...</button></div>
          <div class="form-row">
            <span class="form-label">${esc(T("stego_method_lbl"))}</span>
            <select class="select" id="sg-method" style="width:220px;">
              <option value="polyglot">${esc(T("stego_method_eof"))}</option>
              <option value="png_lsb">${esc(T("stego_method_lsb"))}</option>
            </select>
          </div>
          <div class="form-row"><span class="form-label">${esc(T("stego_out_file"))}</span><input class="input grow" id="sg-out" /><button class="btn btn-sm" id="sg-p-out">...</button></div>
          <button class="btn btn-primary" id="sg-go-emb">${esc(T("stego_embed_btn"))}</button>
        </div>
        <div id="sg-ext" class="hidden">
          <div class="form-row"><span class="form-label">${esc(T("stego_carrier_lbl"))}</span><input class="input grow" id="sg-x-cp" /><button class="btn btn-sm" id="sg-p-xcp">...</button></div>
          <div id="sg-x-info" style="font-size:0.84rem; color:var(--dim); margin-bottom:10px;"></div>
          <div class="form-row"><span class="form-label">${esc(T("stego_out_vault"))}</span><input class="input grow" id="sg-x-out" /><button class="btn btn-sm" id="sg-p-xout">...</button></div>
          <button class="btn btn-primary" id="sg-go-ext">${esc(T("stego_extract_btn"))}</button>
        </div>
      `,
      footHtml: `<button class="btn" id="sg-close">${esc(T("cancel"))}</button>`,
      onMount: (box, close) => {
        $("#sg-t-emb", box).onclick = () => {
          $("#sg-t-emb", box).classList.add("active"); $("#sg-t-ext", box).classList.remove("active");
          $("#sg-emb", box).classList.remove("hidden"); $("#sg-ext", box).classList.add("hidden");
        };
        $("#sg-t-ext", box).onclick = () => {
          $("#sg-t-ext", box).classList.add("active"); $("#sg-t-emb", box).classList.remove("active");
          $("#sg-ext", box).classList.remove("hidden"); $("#sg-emb", box).classList.add("hidden");
        };
        const suggestStegoOut = (carrierPath, method) => {
          const raw = String(carrierPath || "").trim();
          if (!raw) return method === "png_lsb" ? "carrier_out.png" : "carrier_out.mp4";
          const sepIdx = Math.max(raw.lastIndexOf("\\"), raw.lastIndexOf("/"));
          const dir = sepIdx >= 0 ? raw.slice(0, sepIdx + 1) : "";
          const name = sepIdx >= 0 ? raw.slice(sepIdx + 1) : raw;
          const dotIdx = name.lastIndexOf(".");
          const stem = dotIdx > 0 ? name.slice(0, dotIdx) : name;
          const ext = dotIdx > 0 ? name.slice(dotIdx) : "";
          const outExt = method === "png_lsb" ? ".png" : (ext || ".bin");
          return `${dir}${stem}_stego${outExt}`;
        };
        const carrierFilters = ["Media and Carriers (*.png;*.jpg;*.jpeg;*.mp4;*.mkv;*.webm;*.mov;*.avi;*.mp3;*.pdf)", "All files (*.*)"];
        $("#sg-p-vp", box).onclick = async () => { const r = await api().pick_files("Vault", ["AnemoVault (*.avlt)", "All files (*.*)"], false); if (r.paths[0]) $("#sg-vp", box).value = r.paths[0]; };
        $("#sg-p-cp", box).onclick = async () => {
          const r = await api().pick_files("Carrier", carrierFilters, false);
          if (r.paths[0]) {
            $("#sg-cp", box).value = r.paths[0];
            if (!$("#sg-out", box).value.trim()) {
              $("#sg-out", box).value = suggestStegoOut(r.paths[0], $("#sg-method", box).value);
            }
          }
        };
        $("#sg-method", box).onchange = () => {
          const curOut = $("#sg-out", box).value.trim();
          const cp = $("#sg-cp", box).value.trim();
          const m = $("#sg-method", box).value;
          if (!curOut) return;
          const dotIdx = curOut.lastIndexOf(".");
          const sepIdx = Math.max(curOut.lastIndexOf("\\"), curOut.lastIndexOf("/"));
          const hasExt = dotIdx > sepIdx;
          const base = hasExt ? curOut.slice(0, dotIdx) : curOut;
          if (m === "png_lsb") {
            $("#sg-out", box).value = `${base}.png`;
          } else if (cp) {
            const cDot = cp.lastIndexOf(".");
            const cSep = Math.max(cp.lastIndexOf("\\"), cp.lastIndexOf("/"));
            if (cDot > cSep) $("#sg-out", box).value = `${base}${cp.slice(cDot)}`;
          }
        };
        $("#sg-p-out", box).onclick = async () => {
          const sug = suggestStegoOut($("#sg-cp", box).value, $("#sg-method", box).value);
          const sepIdx = Math.max(sug.lastIndexOf("\\"), sug.lastIndexOf("/"));
          const baseName = sepIdx >= 0 ? sug.slice(sepIdx + 1) : sug;
          const r = await api().pick_save_file(baseName, ["All files (*.*)"]);
          if (r.path) $("#sg-out", box).value = r.path;
        };
        $("#sg-p-xcp", box).onclick = async () => {
          const r = await api().pick_files("Carrier", carrierFilters, false);
          if (r.paths[0]) {
            $("#sg-x-cp", box).value = r.paths[0];
            const inf = await api().stego_inspect(r.paths[0]);
            $("#sg-x-info", box).textContent = inf.detected ? T("carrier_detected", { kind: inf.kind, mode: inf.carrier_mode, hint: inf.hint ? ` (${inf.hint})` : "" }) : T("carrier_none");
          }
        };
        $("#sg-p-xout", box).onclick = async () => { const r = await api().pick_save_file("extracted.avlt", ["AnemoVault (*.avlt)", "All files (*.*)"]); if (r.path) $("#sg-x-out", box).value = r.path; };
        $("#sg-go-emb", box).onclick = async () => {
          const vp = $("#sg-vp", box).value, cp = $("#sg-cp", box).value, out = $("#sg-out", box).value, m = $("#sg-method", box).value;
          if (!vp || !cp || !out) return;
          close(true);
          const start = await api().stego_embed(vp, cp, out, m);
          const st = await runTaskModal(T("stego_btn"), start.task_id);
          if (st.status === "done") await showNotice(T("stego_btn"), `${T("done")}: ${st.result.output}`);
          else if (st.status === "error") await showNotice(T("stego_btn"), st.error);
        };
        $("#sg-go-ext", box).onclick = async () => {
          const cp = $("#sg-x-cp", box).value, out = $("#sg-x-out", box).value;
          if (!cp || !out) return;
          close(true);
          const start = await api().stego_extract(cp, out, "");
          const st = await runTaskModal(T("stego_btn"), start.task_id);
          if (st.status === "done") {
            const openNow = await showQuestion(T("stego_btn"), `${T("extract_carrier_done", { mode: st.result.mode, path: st.result.output })}\n\n${T("open_extracted_q")}`);
            if (openNow) flowOpenVaultPath(st.result.output);
          } else if (st.status === "error") {
            await showNotice(T("stego_btn"), st.error);
          }
        };
        $("#sg-close", box).onclick = () => close(false);
      },
    });
  }

  async function openDiagnosticsModal() {
    const d = await api().get_diagnostics();
    openModal({
      title: T("media_diag"),
      wide: true,
      bodyHtml: `<pre class="log-box" style="max-height:360px;">${esc(d.text)}</pre>`,
      footHtml: `
        <button class="btn" id="dg-cp">${esc(T("copy"))}</button>
        <button class="btn btn-primary" id="dg-ok">${esc(T("ok"))}</button>
      `,
      onMount: (box, close) => {
        $("#dg-cp", box).onclick = async () => {
          const r = await api().copy_to_clipboard(d.text, false);
          if (r && r.ok) toast(T("copied"), "ok");
          else toast(T("clip_unavail"), "err");
        };
        $("#dg-ok", box).onclick = () => close(true);
      },
    });
  }

  // ---- Drag & Drop + IPC ----
  window.__avOnDrop = async function (paths) {
    $("#drop-overlay").classList.add("hidden");
    state.dragDepth = 0;
    if (state.viewerWinId || !paths || !paths.length) return;
    const activeTab = state.tabs.find((t) => t.id === state.activeTabId);
    if (activeTab && activeTab.kind === "explorer" && !state.inlineViewer) {
      await explorerAddPaths(activeTab, $("#workspace"), paths);
      return;
    }
    if (paths.length === 1) {
      if (/\.(vault|zip|7z|rar)$/i.test(paths[0])) {
        await flowOpenVaultPath(paths[0]);
        return;
      }
      const peek = await api().peek_vault(paths[0]).catch(() => null);
      if (peek && peek.ok && peek.carrier_mode) {
        await flowOpenVaultPath(paths[0]);
        return;
      }
    }
    await flowNewVault(paths, "Dropped.avlt");
  };

  async function handleIpcEvent(ev) {
    if (!ev || !ev.paths || !ev.paths.length) return;
    if (ev.action === "ctx_open" || ev.action === "open_vault") {
      for (const p of ev.paths) await flowOpenVaultPath(p);
    } else if (ev.action === "ctx_new") {
      await flowNewVault(ev.paths, "NewVault.avlt");
    } else if (ev.action === "ctx_hash") {
      await openHashModal(ev.paths);
    } else if (ev.action === "ctx_add") {
      const openExp = state.tabs.find((t) => t.kind === "explorer");
      if (openExp) {
        await selectTab(openExp.id);
        await explorerAddPaths(openExp, $("#workspace"), ev.paths);
      } else {
        await flowNewVault(ev.paths, "NewVault.avlt");
      }
    }
  }

  async function lockAllVaults(isAuto = false) {
    const hasOpen = state.tabs.some((t) => t.kind === "explorer" || t.kind === "viewer") || !!state.inlineViewer;
    if (!hasOpen) return;
    if (state.isTrueFullscreen) await setTrueFullscreen(false);
    await closeInlineViewer(null);
    destroyAllBgViewers();
    cleanupActiveViewer();
    clearMediaCache();
    state.p2pForm.pin = "";
    state.p2pForm.relayAuth = "";
    state.p2pForm.rPin = "";
    state.p2pForm.rAuth = "";
    const foundPwEl = $("#rc-found-pw");
    if (foundPwEl) foundPwEl.value = "";
    await api().close_all_sessions();
    state.explorerState = {};
    state.viewerState = {};
    state.tabs = state.tabs.filter((t) => t.kind !== "explorer" && t.kind !== "viewer");
    if (!state.tabs.some((t) => t.id === state.activeTabId)) {
      state.activeTabId = "home";
    }
    renderChrome();
    renderWorkspace();
    updateNavButtons();
    toast(T("lock_all"), "info");
    if (isAuto) {
      showNotice(T("lock_all"), "Vaults were automatically locked due to inactivity.");
    }
  }

  async function triggerPanic() {
    if (state.activeModalCleanup) {
      try { state.activeModalCleanup(); } catch (_) {}
    }
    if (state.isTrueFullscreen) await setTrueFullscreen(false);
    await closeInlineViewer(null);
    destroyAllBgViewers();
    cleanupActiveViewer();
    clearMediaCache();
    state.p2pForm.pin = "";
    state.p2pForm.relayAuth = "";
    state.p2pForm.rPin = "";
    state.p2pForm.rAuth = "";
    const foundPwEl = $("#rc-found-pw");
    if (foundPwEl) foundPwEl.value = "";
    const res = await api().panic_lock();
    state.explorerState = {};
    state.viewerState = {};
    state.tabs = state.tabs.filter((t) => t.kind !== "explorer" && t.kind !== "viewer");
    if (!state.tabs.some((t) => t.id === state.activeTabId)) {
      state.activeTabId = "home";
    }
    renderChrome();
    renderWorkspace();
    updateNavButtons();
    if (!res || res.action !== "lock_exit") {
      toast(T("panic_done"), "info");
    }
  }

  // ---- Global Listeners & Boot ----
  function bindGlobalEvents() {
    $("#hdr-nav-back").onclick = () => navigateHistory(-1);
    $("#hdr-nav-fwd").onclick = () => navigateHistory(1);
    $("#brand-home").onclick = () => selectTab("home");
    $("#nav-home").onclick = () => selectTab("home");
    $("#nav-recovery").onclick = () => openSingletonTab("recovery", "rec_btn_short");
    $("#nav-mgr").onclick = () => openSingletonTab("vault_mgr", "vault_mgr");
    $("#nav-p2p").onclick = () => openSingletonTab("p2p", "p2p_share");
    $("#nav-settings").onclick = () => openSingletonTab("settings", "settings");

    $("#sidebar-toggle").onclick = () => {
      state.sidebarCollapsed = !state.sidebarCollapsed;
      document.body.classList.toggle("sidebar-collapsed", state.sidebarCollapsed);
    };
    $("#sb-lock-all").onclick = () => lockAllVaults(false);
    const hdrPanic = $("#hdr-panic");
    if (hdrPanic) hdrPanic.onclick = () => triggerPanic();
    $("#sb-quick-open").onclick = () => flowOpenVaultPicker();
    $("#sb-tool-hash").onclick = () => openHashModal();
    $("#sb-tool-stego").onclick = () => openStegoModal();
    $("#sb-tool-diag").onclick = () => openDiagnosticsModal();
    window.addEventListener("unhandledrejection", (ev) => {
      if (ev && typeof ev.preventDefault === "function") ev.preventDefault();
      const reason = ev ? ev.reason : null;
      const msg = (reason && reason.message) ? reason.message : String(reason || T("error"));
      toast(`${T("error")}: ${msg}`, "err");
    });

    $("#sb-ram-box").onclick = () => safeCall(async () => {
      const r = await api().get_ram_status();
      if (r && state.boot) {
        state.boot.ram = r;
        renderChrome();
      }
    });

    for (const dot of document.querySelectorAll(".theme-dot")) {
      dot.onclick = () => safeCall(async () => {
        const tk = dot.getAttribute("data-qtheme");
        const r = await api().set_theme(tk);
        if (r.ok) {
          applyTheme(r.theme);
          if (state.activeTabId === "settings") renderWorkspace();
        }
      });
    }

    document.addEventListener("click", (e) => {
      const menu = $("#ctx-menu");
      if (!menu.classList.contains("hidden") && !menu.contains(e.target)) {
        menu.classList.add("hidden");
      }
    });

    // Mouse side buttons (Mouse4 Back / Mouse5 Forward)
    window.addEventListener("mousedown", (e) => {
      if (e.button === 3 || e.button === 4) e.preventDefault();
    });
    window.addEventListener("auxclick", (e) => {
      if (e.button === 3 || e.button === 4) e.preventDefault();
    });
    window.addEventListener("mouseup", (e) => {
      if (state.viewerWinId) return;
      if (e.button === 3) {
        e.preventDefault();
        e.stopPropagation();
        if ($("#modal-root").classList.contains("hidden")) navigateHistory(-1);
      } else if (e.button === 4) {
        e.preventDefault();
        e.stopPropagation();
        if ($("#modal-root").classList.contains("hidden")) navigateHistory(1);
      }
    });

    // Image wheel zoom in Viewer
    $("#workspace").addEventListener("wheel", (e) => {
      const ap = state.activePlayer;
      if (!ap || ap.kind !== "image" || !e.target.closest(".viewer-stage")) return;
      e.preventDefault();
      ap.zoomBy(e.deltaY < 0 ? 0.2 : -0.2);
    }, { passive: false });

    let dropHideTimer = 0;
    const hideDropOverlay = () => {
      clearTimeout(dropHideTimer);
      dropHideTimer = 0;
      state.dragDepth = 0;
      $("#drop-overlay").classList.add("hidden");
    };
    const bumpDropAutoHide = () => {
      clearTimeout(dropHideTimer);
      dropHideTimer = setTimeout(hideDropOverlay, 2500);
    };
    const hasDragFiles = (e) => {
      const types = e.dataTransfer && e.dataTransfer.types;
      if (!types) return false;
      return Array.from(types).includes("Files");
    };

    window.addEventListener("dragenter", (e) => {
      if (state.viewerWinId || !hasDragFiles(e)) return;
      e.preventDefault();
      state.dragDepth++;
      $("#drop-overlay").classList.remove("hidden");
      bumpDropAutoHide();
    });
    window.addEventListener("dragover", (e) => {
      if (state.viewerWinId || !hasDragFiles(e)) return;
      e.preventDefault();
      bumpDropAutoHide();
    });
    window.addEventListener("dragleave", (e) => {
      state.dragDepth = Math.max(0, state.dragDepth - 1);
      const leftViewport = !e.relatedTarget || e.clientX <= 0 || e.clientY <= 0 || e.clientX >= window.innerWidth || e.clientY >= window.innerHeight;
      if (state.dragDepth === 0 || leftViewport) hideDropOverlay();
    });
    window.addEventListener("drop", (e) => {
      e.preventDefault();
      hideDropOverlay();
    });
    window.addEventListener("dragend", hideDropOverlay);
    window.addEventListener("blur", hideDropOverlay);
    $("#drop-overlay").addEventListener("click", hideDropOverlay);

    const bumpActivity = () => { state.lastActivity = Date.now(); };
    for (const evName of ["mousemove", "keydown", "mousedown", "touchstart"]) {
      window.addEventListener(evName, bumpActivity, { passive: true });
    }

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !$("#drop-overlay").classList.contains("hidden")) {
        e.preventDefault();
        hideDropOverlay();
        return;
      }
      if (!state.viewerWinId && (e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === "l") {
        e.preventDefault();
        lockAllVaults(false);
        return;
      }
      if (!state.viewerWinId && (e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === "x") {
        if (state.boot?.settings?.panic_button_enabled !== false) {
          e.preventDefault();
          triggerPanic();
          return;
        }
      }

      const modalOpen = !$("#modal-root").classList.contains("hidden");
      if (modalOpen) return;

      if (!state.viewerWinId && e.altKey && e.key === "ArrowLeft") {
        e.preventDefault();
        navigateHistory(-1);
        return;
      }
      if (!state.viewerWinId && e.altKey && e.key === "ArrowRight") {
        e.preventDefault();
        navigateHistory(1);
        return;
      }

      const act = document.activeElement;
      const tag = (act && act.tagName || "").toLowerCase();
      const isTextInput = tag === "textarea" || tag === "select" || (tag === "input" && act.type !== "range" && act.type !== "checkbox" && act.type !== "radio");
      if (isTextInput) {
        if (e.key === "Escape") act.blur();
        return;
      }

      if (e.key === "?") {
        e.preventDefault();
        openHotkeysModal();
        return;
      }

      const tab = state.tabs.find((t) => t.id === state.activeTabId);
      if (!tab) return;
      const effectiveKind = state.inlineViewer ? "viewer" : tab.kind;

      if (effectiveKind === "explorer") {
        const es = state.explorerState[tab.id];
        if (!es) return;
        const k = e.key.toLowerCase();
        if ((e.ctrlKey || e.metaKey) && k === "f") {
          e.preventDefault();
          const s = $("#ex-search");
          if (s) { s.focus(); s.select(); }
        } else if ((e.ctrlKey || e.metaKey) && k === "a") {
          e.preventDefault();
          es.selected = new Set(es.items.map((x) => x.path));
          syncSelectionUI($("#workspace"), tab);
        } else if (e.key === "Backspace") {
          e.preventDefault();
          if (es.cwd) $("#ex-up")?.click();
          else navigateHistory(-1);
        } else if (e.key === "Enter" && es.selected.size === 1) {
          e.preventDefault();
          const selPath = [...es.selected][0];
          const idx = es.items.findIndex((x) => x.path === selPath);
          if (idx >= 0) {
            const it = es.items[idx];
            if (it.is_dir) {
              es.cwd = it.path;
              es.search = "";
              es.selected.clear();
              es.lastSelectedIdx = -1;
              pushHistory(snapshotForTab(tab.id));
              renderExplorer($("#workspace"), tab);
            } else {
              openMediaEntry(es.sid, es.items, idx);
            }
          }
        } else if (e.key === "F2" && !es.session.read_only && es.selected.size === 1) {
          e.preventDefault();
          explorerRename(tab, $("#workspace"));
        } else if (e.key === "Delete" && !es.session.read_only) {
          e.preventDefault();
          explorerDelete(tab, $("#workspace"));
        } else if (e.key === "Escape" && es.selected.size > 0) {
          es.selected.clear();
          es.lastSelectedIdx = -1;
          syncSelectionUI($("#workspace"), tab);
        }
      } else if (effectiveKind === "viewer") {
        const ap = state.activePlayer;
        const k = e.key.toLowerCase();
        const isAv = ap && (ap.kind === "audio" || ap.kind === "video");

        if (e.key === "Escape") {
          e.preventDefault();
          if (state.isTrueFullscreen) {
            setTrueFullscreen(false);
          } else if (document.fullscreenElement) {
            document.exitFullscreen().catch(() => {});
          } else if (state.viewerWinId) {
            api().close_media_window(state.viewerWinId);
          } else if (state.inlineViewer) {
            closeInlineViewer();
          } else {
            const exp = state.tabs.find((t) => t.kind === "explorer" && t.sid === tab.sid);
            if (exp) selectTab(exp.id);
          }
          return;
        }

        if (e.key === "ArrowLeft") {
          e.preventDefault();
          if (e.shiftKey && isAv) ap.seekBy(-5);
          else { const b = $("#vw-prev"); if (b && !b.disabled) b.click(); }
          return;
        }
        if (e.key === "ArrowRight") {
          e.preventDefault();
          if (e.shiftKey && isAv) ap.seekBy(5);
          else { const b = $("#vw-next"); if (b && !b.disabled) b.click(); }
          return;
        }

        if (isAv) {
          if (e.code === "Space" || k === "k") { e.preventDefault(); ap.togglePlay(); }
          else if (e.key === "ArrowUp") { e.preventDefault(); ap.setVolume(ap.getVolume() + 5); }
          else if (e.key === "ArrowDown") { e.preventDefault(); ap.setVolume(ap.getVolume() - 5); }
          else if (k === "j") { e.preventDefault(); ap.seekBy(-10); }
          else if (k === "l") { e.preventDefault(); ap.seekBy(10); }
          else if (e.key === ",") { e.preventDefault(); ap.seekBy(ap.mediaEl.paused && ap.kind === "video" ? -0.04 : -5); }
          else if (e.key === ".") { e.preventDefault(); ap.seekBy(ap.mediaEl.paused && ap.kind === "video" ? 0.04 : 5); }
          else if (k === "m") { e.preventDefault(); ap.toggleMute(); }
          else if (k === "f") { e.preventDefault(); ap.toggleFullscreen(); }
          else if (k === "p" && ap.kind === "video") { e.preventDefault(); ap.togglePip(); }
          else if (k === "r") { e.preventDefault(); ap.cycleRepeat(); }
          else if (e.key === "[") { e.preventDefault(); ap.stepSpeed(-1); }
          else if (e.key === "]") { e.preventDefault(); ap.stepSpeed(1); }
          else if (e.key === "\\") { e.preventDefault(); ap.resetSpeed(); }
          else if (e.key === "Home") { e.preventDefault(); ap.seekPct(0); }
          else if (e.key === "End") { e.preventDefault(); ap.seekPct(0.99); }
          else if (/^[0-9]$/.test(e.key)) { e.preventDefault(); ap.seekPct(Number(e.key) * 0.1); }
        } else if (ap && ap.kind === "image") {
          if (e.key === "ArrowUp" || e.key === "+" || e.key === "=") { e.preventDefault(); ap.zoomBy(0.25); }
          else if (e.key === "ArrowDown" || e.key === "-") { e.preventDefault(); ap.zoomBy(-0.25); }
          else if (k === "r") { e.preventDefault(); ap.rotate(); }
          else if (e.key === "0") { e.preventDefault(); ap.resetZoom(); }
          else if (k === "f") { e.preventDefault(); ap.toggleFullscreen(); }
        } else if (ap && ap.kind === "pdf") {
          if (e.key === "PageDown" || e.key === "ArrowDown") { e.preventDefault(); ap.pageStep(1); }
          else if (e.key === "PageUp" || e.key === "ArrowUp") { e.preventDefault(); ap.pageStep(-1); }
          else if (e.key === "+" || e.key === "=") { e.preventDefault(); ap.zoomBy(1); }
          else if (e.key === "-") { e.preventDefault(); ap.zoomBy(-1); }
        }
      }
    });
  }

  async function boot() {
    const bootData = await api().get_bootstrap();
    state.boot = bootData;
    state.i18n = bootData.i18n || {};
    state.themes = bootData.themes || {};
    state.themesLight = bootData.themes_light || {};
    state.mainAccent = (bootData.settings && bootData.settings.main_accent) || "";
    state.specialThemeMode = (bootData.settings && bootData.settings.special_theme_mode) === "light" ? "light" : "dark";
    applyLanguageMeta(bootData.lang || "en");
    applyTheme(bootData.theme || "dark");
    applyScale(bootData.ui_scale || 100);
    initTabs();
    bindGlobalEvents();

    if (state.viewerWinId) {
      document.body.classList.add("standalone-viewer");
      const res = await api().get_media_window_payload(state.viewerWinId);
      if (!res || !res.ok || !res.payload || !res.payload.items || !res.payload.items.length) {
        api().close_media_window(state.viewerWinId);
        return;
      }
      const pl = res.payload;
      const vid = `winview_${pl.wid}`;
      state.tabs = [{ id: vid, kind: "viewer", sid: pl.sid, title: pl.items[pl.idx]?.name || "Viewer", closable: true }];
      state.viewerState[vid] = {
        sid: pl.sid,
        vaultPath: "",
        cwd: "",
        items: pl.items,
        idx: Math.max(0, Math.min(pl.items.length - 1, Number(pl.idx) || 0)),
        zoom: 1.0,
        rot: 0,
        panX: 0,
        panY: 0,
        pdfPages: 0,
        pdfPage: 0,
        pdfScale: 1.5,
        pdfPw: "",
        textVal: "",
        textReadOnly: true,
      };
      state.activeTabId = vid;
      renderWorkspace();
      return;
    }

    renderChrome();
    renderWorkspace();

    setInterval(async () => {
      if (state.ipcBusy) return;
      state.ipcBusy = true;
      try {
        const res = await api().poll_ipc_events();
        if (res && res.events && res.events.length) {
          const coalesced = [];
          for (const ev of res.events) {
            const last = coalesced[coalesced.length - 1];
            if (last && last.action === ev.action && (ev.action === "ctx_add" || ev.action === "ctx_new" || ev.action === "ctx_hash")) {
              last.paths.push(...(ev.paths || []));
            } else {
              coalesced.push({ action: ev.action, paths: [...(ev.paths || [])] });
            }
          }
          for (const ev of coalesced) await handleIpcEvent(ev);
        }
      } catch (_) {
      } finally {
        state.ipcBusy = false;
      }
    }, 700);

    setInterval(() => {
      const mins = Number(state.boot && state.boot.settings && state.boot.settings.autolock) || 0;
      const playingAv = hasAnyPlayingMedia();
      if (playingAv || state.taskModalOpenCount > 0) {
        state.lastActivity = Date.now();
        return;
      }
      if (mins > 0 && Date.now() - state.lastActivity >= mins * 60000) {
        state.lastActivity = Date.now();
        lockAllVaults(true);
      }
    }, 15000);
  }

  let _bootDone = false;
  let _bootInFlight = false;
  let _bootRetries = 0;
  let _bootTimer = null;
  let _bootLastErr = "";

  function _clearBootTimer() {
    if (_bootTimer !== null) {
      clearInterval(_bootTimer);
      _bootTimer = null;
    }
  }

  function showBootError(detail) {
    const target = $("#workspace") || document.body;
    if (!target) return;
    target.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:center;min-height:100vh;padding:24px;background:#0b0d12;color:#e5e7eb;font-family:system-ui,-apple-system,Segoe UI,sans-serif;">
        <div style="max-width:520px;width:100%;border:1px solid #2b303c;border-radius:10px;background:#131720;padding:24px;">
          <h2 style="margin:0 0 10px 0;font-size:1.15rem;color:#f8fafc;">AnemoVault — Startup Error</h2>
          <p style="margin:0 0 12px 0;font-size:0.9rem;line-height:1.45;color:#cbd5e1;">
            The desktop UI could not finish initializing. Try reloading, repairing Microsoft Edge WebView2 Runtime, or launching with <code>--software-render</code>.
          </p>
          ${detail ? `<pre style="margin:0 0 16px 0;padding:10px;border-radius:6px;background:#090b10;color:#fca5a5;font-size:0.78rem;white-space:pre-wrap;word-break:break-word;">${esc(String(detail))}</pre>` : ""}
          <button id="av-boot-reload" type="button" style="padding:8px 16px;border:1px solid #3f4656;border-radius:6px;background:#f4f4f5;color:#09090b;font-weight:600;cursor:pointer;">Reload</button>
        </div>
      </div>
    `;
    const btn = $("#av-boot-reload");
    if (btn) btn.onclick = () => location.reload();
  }

  window.addEventListener("error", (ev) => {
    if (_bootDone) return;
    const msg = (ev && (ev.message || (ev.error && ev.error.message))) || "Unknown startup script error";
    _bootLastErr = msg;
    if (_bootRetries >= 3) showBootError(msg);
  });

  function startBoot() {
    if (_bootDone || _bootInFlight) return;
    if (!(window.pywebview && window.pywebview.api)) return;
    _bootInFlight = true;
    Promise.resolve()
      .then(() => boot())
      .then(() => {
        _bootDone = true;
        _bootInFlight = false;
        _clearBootTimer();
      })
      .catch((err) => {
        _bootInFlight = false;
        _bootLastErr = (err && (err.stack || err.message)) || String(err || "Boot failed");
        _bootRetries += 1;
        if (_bootRetries < 5) {
          setTimeout(startBoot, 300);
        } else {
          _clearBootTimer();
          showBootError(_bootLastErr);
        }
      });
  }

  // HTTP JSON-RPC fallback shim (activated only when WebView2 is absent/broken and server injects meta tag)
  (function installHttpBridgeIfNeeded() {
    const meta = document.querySelector('meta[name="anemo-bridge"][content="http"]');
    if (!meta || (window.pywebview && window.pywebview.api)) return;
    const m = window.location.pathname.match(/^(\/s\/[^/]+)/);
    if (!m) return;
    const apiBase = m[1];
    const callRpc = async (method, args) => {
      const resp = await fetch(`${apiBase}/api/${encodeURIComponent(method)}`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Anemo-RPC": "1" },
        body: JSON.stringify({ args }),
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status} calling ${method}`);
      const data = await resp.json();
      if (!data || !data.ok) throw new Error((data && data.error) || `RPC failed: ${method}`);
      return data.result;
    };
    window.pywebview = {
      api: new Proxy({}, {
        get(_t, prop) {
          if (typeof prop !== "string" || prop === "then") return undefined;
          return (...args) => callRpc(prop, args);
        },
      }),
    };
    if (!state.viewerWinId) {
      let es = null;
      let esClosedByUnload = false;
      const sendBeat = () => {
        fetch(`${apiBase}/api/_heartbeat`, {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Anemo-RPC": "1" },
          body: "{}",
          keepalive: true,
        }).catch(() => {});
      };
      const connectEvents = () => {
        if (esClosedByUnload || typeof EventSource !== "function") return;
        try {
          if (es && es.readyState !== EventSource.CLOSED) return;
          es = new EventSource(`${apiBase}/api/_events`);
          es.onerror = () => {
            if (!esClosedByUnload) sendBeat();
          };
        } catch (_) {}
      };
      sendBeat();
      connectEvents();
      setInterval(sendBeat, 5000);
      document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "visible") {
          sendBeat();
          if (es && es.readyState === EventSource.CLOSED) connectEvents();
        }
      });
      const notifyClose = () => {
        esClosedByUnload = true;
        try { if (es) es.close(); } catch (_) {}
        try {
          if (navigator.sendBeacon) navigator.sendBeacon(`${apiBase}/api/_closing`, "{}");
        } catch (_) {}
      };
      window.addEventListener("pagehide", notifyClose);
      window.addEventListener("beforeunload", notifyClose);
    }
  })();

  if (window.pywebview && window.pywebview.api) {
    startBoot();
  } else {
    window.addEventListener("pywebviewready", startBoot, { once: true });
    let _bootPolls = 0;
    _bootTimer = setInterval(() => {
      _bootPolls += 1;
      if (_bootDone) {
        _clearBootTimer();
        return;
      }
      if (window.pywebview && window.pywebview.api) {
        startBoot();
      } else if (_bootPolls >= 200) {
        _clearBootTimer();
        showBootError(_bootLastErr || "window.pywebview.api bridge was not injected within 10 seconds.");
      }
    }, 50);
  }
})();
