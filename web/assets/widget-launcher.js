const panel = document.querySelector("#chat-window");
const frame = document.querySelector("#recipe-widget");
const launcher = document.querySelector("#chat-launcher");
const launcherLabel = document.querySelector("#chat-launcher-label");
const parentOrigin = readParentOrigin();
let theme;
let themeRequest = 0;

function readParentOrigin() {
  if (!document.body.classList.contains("embed-page") || window.parent === window) return null;
  try {
    const raw = new URLSearchParams(location.search).get("parent_origin");
    const parsed = new URL(raw);
    return ["https:", "http:"].includes(parsed.protocol) && parsed.origin === raw ? parsed.origin : null;
  } catch {
    return null;
  }
}

function sendLayout() {
  if (parentOrigin) {
    window.parent.postMessage({
      type: "recipe-chat:layout", open: !panel.hidden, width: theme?.desktop_width ?? 432,
    }, parentOrigin);
  }
}

function applyChatTheme() {
  if (frame.contentDocument) widgetTheme.apply(theme, frame.contentDocument.documentElement);
}

async function refreshTheme() {
  const request = ++themeRequest;
  try {
    const loaded = await widgetTheme.load();
    if (request !== themeRequest || !loaded) return;
    theme = loaded;
    widgetTheme.apply(theme);
    applyChatTheme();
    sendLayout();
  } catch {
    // The built-in palette remains available while the theme endpoint is offline.
  }
}

function focusComposer() {
  const input = frame.contentDocument?.querySelector("#question");
  if (!input || panel.hidden) return;
  const heading = frame.contentDocument.querySelector("#chat-title");
  const target = matchMedia("(pointer: coarse)").matches ? heading : input;
  target.focus({preventScroll: true});
}

function openChat() {
  panel.hidden = false;
  launcher.setAttribute("aria-expanded", "true");
  launcherLabel.textContent = "Zamknij czat";
  sendLayout();
  focusComposer();
}

function closeChat() {
  if (panel.hidden) return;
  panel.hidden = true;
  launcher.setAttribute("aria-expanded", "false");
  launcherLabel.textContent = "Otwórz czat";
  sendLayout();
  launcher.focus({preventScroll: true});
}

frame.addEventListener("load", focusComposer);
frame.addEventListener("load", applyChatTheme);
window.addEventListener("widget-theme-saved", refreshTheme);
refreshTheme();
launcher.addEventListener("click", () => panel.hidden ? openChat() : closeChat());
window.addEventListener("message", event => {
  if (event.origin === location.origin && event.source === frame.contentWindow && event.data === "recipe-chat:close") {
    closeChat();
  }
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape") closeChat();
});
