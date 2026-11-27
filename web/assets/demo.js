const panel = document.querySelector("#chat-window");
const frame = document.querySelector("#recipe-widget");
const launcher = document.querySelector("#chat-launcher");
const launcherLabel = document.querySelector("#chat-launcher-label");
let opener = launcher;
let pendingQuestion;

if (window.parent === window) document.querySelector("#back-to-admin").hidden = false;

function focusComposer() {
  const input = frame.contentDocument?.querySelector("#question");
  if (!input || panel.hidden) return;
  if (pendingQuestion) {
    input.value = pendingQuestion;
    input.dispatchEvent(new Event("input", {bubbles: true}));
    pendingQuestion = undefined;
  }
  const heading = frame.contentDocument.querySelector("#chat-title");
  const target = matchMedia("(pointer: coarse)").matches ? heading : input;
  target.focus({preventScroll: true});
}

function openChat(source) {
  opener = source;
  pendingQuestion = source.dataset.message;
  panel.hidden = false;
  launcher.setAttribute("aria-expanded", "true");
  launcherLabel.textContent = "Zamknij czat";
  focusComposer();
}

function closeChat() {
  if (panel.hidden) return;
  panel.hidden = true;
  launcher.setAttribute("aria-expanded", "false");
  launcherLabel.textContent = "Otwórz czat";
  opener.focus({preventScroll: true});
}

frame.addEventListener("load", focusComposer);
launcher.addEventListener("click", () => panel.hidden ? openChat(launcher) : closeChat());
for (const button of document.querySelectorAll("[data-open-chat]")) {
  button.addEventListener("click", () => openChat(button));
}
window.addEventListener("message", event => {
  if (event.origin === location.origin && event.source === frame.contentWindow && event.data === "recipe-chat:close") {
    closeChat();
  }
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape") closeChat();
});
