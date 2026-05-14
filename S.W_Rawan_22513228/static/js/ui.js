(() => {
  const STORAGE_KEY = "uiFontScale";
  const MIN = 0.85;
  const MAX = 1.5;
  // Slightly larger default for readability.
  const DEFAULT = 1.1;

  function clamp(n, min, max) {
    return Math.min(max, Math.max(min, n));
  }

  function getScale() {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    const val = raw == null ? DEFAULT : Number(raw);
    return Number.isFinite(val) ? clamp(val, MIN, MAX) : DEFAULT;
  }

  function apply(scale) {
    const s = clamp(scale, MIN, MAX);
    document.documentElement.style.fontSize = `${s * 16}px`;
    window.localStorage.setItem(STORAGE_KEY, String(s));
  }

  function bump(delta) {
    const next = Math.round((getScale() + delta) * 100) / 100;
    apply(next);
  }

  function reset() {
    apply(DEFAULT);
  }

  // Expose a tiny API used by the templates.
  window.UIFont = { bump, reset };

  // Apply saved size on load.
  apply(getScale());

  // ---------------- Voice input (Web Speech API) ----------------
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const cssEscape =
    (window.CSS && typeof window.CSS.escape === "function" && window.CSS.escape.bind(window.CSS)) ||
    ((s) => String(s).replace(/["\\#.;,[\]():=<>+*~^$|!?{}]/g, "\\$&"));

  function isVoiceSupported() {
    return typeof SR === "function";
  }

  function normalizeSpokenNumber(text) {
    // Keep digits, dot, comma and minus; also convert comma decimal to dot.
    const cleaned = String(text)
      .trim()
      .replace(/[^\d,.\-]+/g, " ")
      .replace(/\s+/g, " ")
      .trim();
    // If the user said "1,23" treat as 1.23 (common in Arabic locales)
    return cleaned.replace(/(\d),(\d)/g, "$1.$2").replace(/ /g, "");
  }

  function startVoiceFill(targetInput, micBtn) {
    if (!isVoiceSupported() || !targetInput) return;
    const rec = new SR();
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    rec.continuous = false;

    // Use document language (already set in templates) for better accuracy.
    const docLang = (document.documentElement.getAttribute("lang") || "en").toLowerCase();
    rec.lang = docLang.startsWith("ar") ? "ar" : "en-US";

    if (micBtn) micBtn.classList.add("listening");

    rec.onresult = (e) => {
      const transcript = e.results && e.results[0] && e.results[0][0] ? e.results[0][0].transcript : "";
      const type = (targetInput.getAttribute("type") || "").toLowerCase();
      const nextVal = type === "number" ? normalizeSpokenNumber(transcript) : String(transcript).trim();
      if (nextVal) {
        targetInput.value = nextVal;
        targetInput.dispatchEvent(new Event("input", { bubbles: true }));
        targetInput.dispatchEvent(new Event("change", { bubbles: true }));
      }
      targetInput.focus();
    };
    rec.onerror = (e) => {
      const code = e && e.error ? String(e.error) : "unknown";
      const msg = `Voice input error: ${code}`;
      // Surface something actionable without breaking the page.
      if (micBtn) micBtn.setAttribute("title", msg);
      // eslint-disable-next-line no-console
      console.warn(msg, e);
    };
    rec.onend = () => {
      if (micBtn) micBtn.classList.remove("listening");
    };

    try {
      rec.start();
    } catch {
      if (micBtn) micBtn.classList.remove("listening");
    }
  }

  function isVoiceEligibleInput(input) {
    if (!input) return false;
    const tag = String(input.tagName || "").toLowerCase();
    if (tag !== "input") return false;
    if (input.hasAttribute("disabled") || input.getAttribute("aria-disabled") === "true") return false;
    const type = String(input.getAttribute("type") || "text").toLowerCase();
    return !["hidden", "submit", "button", "image", "file", "checkbox", "radio", "range", "color"].includes(type);
  }

  function getInputKey(input) {
    return (input && (input.name || input.id)) ? String(input.name || input.id) : "";
  }

  function pickDefaultVoiceTarget() {
    const eligible = Array.from(document.querySelectorAll("input[data-voice='1']"));
    return eligible.find((i) => isVoiceEligibleInput(i)) || null;
  }

  // ---------------- Autocomplete (recent values per field) ----------------
  const AC_PREFIX = "acRecent:";
  const AC_MAX = 8;

  function getRecentKey(input) {
    const name = input && (input.name || input.id);
    return name ? `${AC_PREFIX}${name}` : null;
  }

  function loadRecent(input) {
    const key = getRecentKey(input);
    if (!key) return [];
    try {
      const raw = window.localStorage.getItem(key);
      const arr = raw ? JSON.parse(raw) : [];
      return Array.isArray(arr) ? arr.filter((v) => typeof v === "string") : [];
    } catch {
      return [];
    }
  }

  function saveRecent(input, value) {
    const key = getRecentKey(input);
    if (!key) return;
    const v = String(value || "").trim();
    if (!v) return;
    const prev = loadRecent(input);
    const next = [v, ...prev.filter((x) => x !== v)].slice(0, AC_MAX);
    try {
      window.localStorage.setItem(key, JSON.stringify(next));
    } catch {
      /* ignore */
    }
  }

  function syncDatalist(input) {
    const listId = input.getAttribute("list");
    if (!listId) return;
    const dl = document.getElementById(listId);
    if (!dl) return;
    const items = loadRecent(input);
    dl.innerHTML = "";
    for (const v of items) {
      const opt = document.createElement("option");
      opt.value = v;
      dl.appendChild(opt);
    }
  }

  function initInputs() {
    let lastVoiceTarget = null;
    const allInputs = Array.from(document.querySelectorAll("input"));
    // Make voice available for all eligible inputs by default,
    // unless the template explicitly opted out with data-voice="0".
    for (const input of allInputs) {
      if (!isVoiceEligibleInput(input)) continue;
      if (input.getAttribute("data-voice") === "0") continue;
      input.setAttribute("data-voice", "1");
      input.addEventListener("focus", () => {
        lastVoiceTarget = input;
      });
      input.addEventListener("pointerdown", () => {
        lastVoiceTarget = input;
      });
    }

    const inputs = Array.from(document.querySelectorAll("input[data-voice='1'], input[list]"));

    // One global voice button
    const globalBtn = document.querySelector("button[data-voice-global='1']");
    if (globalBtn) {
      if (!isVoiceSupported()) {
        globalBtn.setAttribute("disabled", "disabled");
        globalBtn.setAttribute("title", "Voice input not supported in this browser");
      } else {
        globalBtn.addEventListener("click", () => {
          const active = document.activeElement && isVoiceEligibleInput(document.activeElement) ? document.activeElement : null;
          const target = active || (lastVoiceTarget && isVoiceEligibleInput(lastVoiceTarget) ? lastVoiceTarget : null) || pickDefaultVoiceTarget();
          if (!target) {
            const docLang = (document.documentElement.getAttribute("lang") || "en").toLowerCase();
            const hint = docLang.startsWith("ar")
              ? "اختر (اضغط على) حقل الإدخال أولاً ثم اضغط زر الميكروفون."
              : "Click an input field first, then press the microphone button.";
            globalBtn.setAttribute("title", hint);
            return;
          }
          startVoiceFill(target, globalBtn);
        });
      }
    }

    // Autocomplete recent values
    for (const input of inputs) {
      if (input.getAttribute("list")) {
        syncDatalist(input);
        input.addEventListener("change", () => {
          saveRecent(input, input.value);
          syncDatalist(input);
        });
      }
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initInputs);
  } else {
    initInputs();
  }
})();
