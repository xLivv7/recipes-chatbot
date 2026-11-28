const adminApi = document.documentElement.dataset.adminApi;
const navigation = [...document.querySelectorAll(".sidebar nav a:not([hidden])")];
const sections = new Map(navigation.map(link => [link.hash, document.querySelector(link.hash)]));
const preview = document.querySelector(".preview");
const categoryNames = new Map([
  ["śniadanie", "Śniadanie"], ["sniadanie", "Śniadanie"], ["lunch", "Lunch"], ["obiad", "Obiad"],
  ["kolacja", "Kolacja"], ["deser", "Deser"], ["przekąska", "Przekąska"], ["przekaska", "Przekąska"],
]);
const number = new Intl.NumberFormat("pl-PL");

async function adminFetch(url, options) {
  const response = await fetch(url, options);
  if (response.status === 401 && document.body.dataset.panelRole !== "local") location.assign("/panel-admina");
  return response;
}

function catalogRowActions(label, writable, edit, remove) {
  const actions = document.createElement("div");
  actions.className = "catalog-row-actions";
  for (const [text, handler] of [["Edytuj", edit], ["Usuń", remove]]) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = text === "Usuń" ? "edit-product remove-entry" : "edit-product";
    button.textContent = text;
    button.setAttribute("aria-label", `${text} ${label}`);
    button.disabled = !writable;
    button.addEventListener("click", () => handler(button));
    actions.append(button);
  }
  return actions;
}

async function removeCatalogEntry(url, label, button, feedback, onDeleted) {
  if (!window.confirm(`Usunąć „${label}” z katalogu roboczego? Zmianę można cofnąć w historii katalogu.`)) return;
  button.disabled = true;
  feedback.hidden = true;
  try {
    const response = await adminFetch(url, {method: "DELETE"});
    const body = await response.json();
    if (!response.ok) {
      feedback.textContent = body.message;
      feedback.classList.add("form-error");
      return;
    }
    feedback.classList.remove("form-error");
    feedback.textContent = `Usunięto „${label}” z katalogu roboczego.`;
    await onDeleted();
  } catch {
    feedback.classList.add("form-error");
    feedback.textContent = "Nie udało się potwierdzić usunięcia. Sprawdź listę przed ponowieniem.";
  } finally {
    feedback.hidden = false;
    button.disabled = false;
  }
}

function showSection() {
  const active = sections.has(location.hash) ? location.hash : navigation[0].hash;
  for (const link of navigation) {
    const selected = link.hash === active;
    sections.get(link.hash).hidden = !selected;
    if (selected) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  if (active === "#podglad" && !preview.hasAttribute("src")) preview.src = preview.dataset.src;
}

window.addEventListener("hashchange", showSection);
showSection();
