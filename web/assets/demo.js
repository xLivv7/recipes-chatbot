const panel = document.querySelector("#chat-window");
const frame = document.querySelector("#recipe-widget");
const launcher = document.querySelector("#chat-launcher");
const launcherLabel = document.querySelector("#chat-launcher-label");
let theme;
let themeRequest = 0;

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
  focusComposer();
}

function closeChat() {
  if (panel.hidden) return;
  panel.hidden = true;
  launcher.setAttribute("aria-expanded", "false");
  launcherLabel.textContent = "Otwórz czat";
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

const recipeSection = document.querySelector("#przepisy");
const searchForm = document.querySelector("#recipe-search");
const searchInput = document.querySelector("#szukaj");
const searchStatus = document.querySelector("#search-status");
const clearSearch = document.querySelector("#clear-search");
const recipes = [...recipeSection.querySelectorAll("[data-recipe]")];
const categories = [...document.querySelectorAll(".demo-nav [data-category]")];

function searchKey(value) {
  return value.toLocaleLowerCase("pl").normalize("NFD").replace(/\p{M}/gu, "").replaceAll("ł", "l");
}

function filterRecipes(query = "", category = "all") {
  const words = searchKey(query).trim().split(/\s+/).filter(Boolean);
  const label = categories.find(link => link.dataset.category === category)?.textContent;
  let matches = 0;
  for (const recipe of recipes) {
    const keywords = searchKey(`${recipe.dataset.tags} ${recipe.querySelector("h3").textContent}`);
    const categoryMatches = category === "all" || recipe.dataset.tags.split(" ").includes(category);
    recipe.hidden = !categoryMatches || !words.every(word => keywords.includes(word));
    if (!recipe.hidden) matches += 1;
  }
  for (const link of categories) {
    if (category !== "all" && link.dataset.category === category) link.setAttribute("aria-current", "true");
    else link.removeAttribute("aria-current");
  }
  const filtered = Boolean(words.length || category !== "all");
  clearSearch.hidden = !filtered;
  if (!filtered) searchStatus.textContent = "";
  else if (!matches) searchStatus.textContent = "Brak pasujących inspiracji. Spróbuj np. „zupa” lub „makaron”.";
  else searchStatus.textContent = words.length
    ? `Wyniki dla „${query.trim()}” (${matches})`
    : `${label} (${matches})`;
}

searchForm.addEventListener("submit", event => {
  event.preventDefault();
  filterRecipes(searchInput.value);
  recipeSection.scrollIntoView();
});
for (const link of categories) {
  link.addEventListener("click", () => {
    searchInput.value = "";
    filterRecipes("", link.dataset.category);
  });
}
clearSearch.addEventListener("click", () => {
  searchInput.value = "";
  filterRecipes();
  searchInput.focus();
});
