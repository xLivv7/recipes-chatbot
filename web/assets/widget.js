const MAX_MESSAGE_LENGTH = 500;
const RESPONSE_TIMEOUT_MS = 19_900;
const TIMEOUT_MESSAGE = "Upłynął czas oczekiwania. Spróbuj ponownie.";
const CONNECTION_MESSAGE = "Nie można połączyć się z serwerem czatu. Sprawdź, czy serwer demonstratora działa, i spróbuj ponownie.";
const RESPONSE_MESSAGE = "Czat nie może wyświetlić odpowiedzi serwera. Spróbuj ponownie.";

const form = document.querySelector("#question-form");
const question = document.querySelector("#question");
const count = document.querySelector("#question-count");
const submit = document.querySelector("#submit-question");
const feedback = document.querySelector("#composer-feedback");
const conversation = document.querySelector("#conversation");
const scroll = document.querySelector("#chat-scroll");
const close = document.querySelector("#chat-close");
const number = new Intl.NumberFormat("pl-PL", {maximumFractionDigits: 20});
let activeRequest = null;

function trimmedQuestion() {
  return question.value.replace(/^\p{White_Space}+|\p{White_Space}+$/gu, "");
}

function updateCount() {
  count.textContent = `${[...trimmedQuestion()].length} / ${MAX_MESSAGE_LENGTH}`;
  question.removeAttribute("aria-invalid");
  feedback.textContent = "";
}

function showStatus(reply, state, message, id) {
  reply.dataset.state = state;
  reply.replaceChildren(textElement("p", message, "message assistant-message"));
  if (id) reply.append(textElement("p", `Numer żądania: ${id}`, "request-id"));
  if (state !== "waiting") scroll.scrollTop = scroll.scrollHeight;
}

function setBusy(busy) {
  submit.setAttribute("aria-disabled", String(busy));
}

function finish(current) {
  if (activeRequest === current) {
    clearTimeout(current.timer);
    activeRequest = null;
    setBusy(false);
  }
}

function textElement(tag, value, className) {
  if (typeof value !== "string" || !value.trim()) {
    throw new TypeError("Expected response text");
  }
  const element = document.createElement(tag);
  element.textContent = value;
  if (className) element.className = className;
  return element;
}

function amount(value, unit = "") {
  if (!Number.isFinite(value) || value < 0) {
    throw new TypeError("Expected a finite amount");
  }
  return unit ? `${number.format(value)} ${unit}` : number.format(value);
}

function ingredientRow(ingredient, products) {
  const row = document.createElement("li");
  const label = document.createElement("span");
  label.append(textElement("span", ingredient.name_pl));
  if ("client_sku_id" in ingredient) {
    const productName = products.get(ingredient.client_sku_id);
    if (typeof productName !== "string") throw new TypeError("Missing product");
    label.append(textElement("small", `${document.documentElement.dataset.brandName} · ${productName}`, "product-name"));
  }
  const volume = "ml_total" in ingredient;
  if (volume === ("grams_total" in ingredient)) throw new TypeError("Unexpected ingredient unit");
  const quantity = volume ? amount(ingredient.ml_total, "ml") : amount(ingredient.grams_total, "g");
  row.append(label, textElement("span", quantity, "quantity"));
  return row;
}

function recipeCard(recipe, index) {
  const card = document.createElement("article");
  card.className = "recipe";
  card.append(
    textElement("h2", recipe.title_pl),
    textElement("p", `${amount(recipe.time_min, "min")} · Porcje: ${amount(recipe.servings)}`, "recipe-meta"),
  );

  const nutrients = document.createElement("dl");
  nutrients.className = "nutrients";
  const {kcal, protein, fat, carbs} = recipe.nutrition_per_serving;
  for (const [label, value] of [["Energia", amount(kcal, "kcal")], ["Białko", amount(protein, "g")],
                               ["Tłuszcz", amount(fat, "g")], ["Węglowodany", amount(carbs, "g")]]) {
    const metric = document.createElement("div");
    metric.append(textElement("dt", label), textElement("dd", value));
    nutrients.append(metric);
  }
  card.append(textElement("p", "Na porcję", "nutrition-label"), nutrients);

  const details = document.createElement("details");
  details.open = index === 0;
  const products = new Map(recipe.used_skus.map(item => [item.client_sku_id, item.name_pl]));
  const ingredients = document.createElement("ul");
  ingredients.className = "ingredients";
  ingredients.append(...recipe.ingredients.map(item => ingredientRow(item, products)));
  const steps = document.createElement("ol");
  steps.className = "steps";
  steps.append(...recipe.steps_pl.map(step => textElement("li", step)));
  details.append(textElement("summary", "Składniki i przygotowanie"),
                 textElement("h3", "Składniki (ilości łączne)"), ingredients,
                 textElement("h3", "Przygotowanie"), steps);
  card.append(details);
  return card;
}

function showResponse(reply, http, body) {
  if (typeof body?.request_id !== "string" || !body.request_id) {
    throw new TypeError("Missing request identifier");
  }
  if (http === 200 && body.status === "recommendations" && body.recommendations?.length) {
    const cards = body.recommendations.map(recipeCard);
    const results = document.createElement("div");
    results.className = "recommendations";
    results.append(...cards);
    reply.dataset.state = "recommendations";
    reply.replaceChildren(textElement("p", cards.length === 1 ? "Mam propozycję na ten posiłek." : `Liczba propozycji: ${cards.length}`, "message assistant-message"), results);
    scroll.scrollTop += reply.parentElement.getBoundingClientRect().top - scroll.getBoundingClientRect().top - 12;
    return;
  }
  const message = typeof body.message === "string" && body.message.trim();
  if (message && http === 200 && ["no_results", "no_search"].includes(body.status)) {
    showStatus(reply, body.status, body.message);
    return;
  }
  if (message && http >= 400 && http <= 599 && body.status === "error" && typeof body.code === "string") {
    showStatus(reply, "error", body.message, body.request_id);
    return;
  }
  throw new TypeError("Unexpected API response");
}

async function sendQuestion(event) {
  event.preventDefault();
  if (activeRequest) return;

  const message = trimmedQuestion();
  if (!message || [...message].length > MAX_MESSAGE_LENGTH) {
    question.setAttribute("aria-invalid", "true");
    feedback.textContent = message ? "Skróć pytanie do 500 znaków." : "Wpisz pytanie.";
    question.focus();
    return;
  }

  const reply = document.createElement("div");
  reply.className = "assistant-reply";
  const turn = document.createElement("div");
  turn.className = "chat-turn";
  turn.append(textElement("p", message, "message user-message"), reply);
  conversation.append(turn);
  question.value = "";
  updateCount();

  const current = {controller: new AbortController()};
  activeRequest = current;
  setBusy(true);
  showStatus(reply, "waiting", "Szukam przepisów…");
  scroll.scrollTop = scroll.scrollHeight;
  current.timer = setTimeout(() => {
    if (activeRequest !== current) return;
    current.controller.abort();
    showStatus(reply, "error", TIMEOUT_MESSAGE);
    finish(current);
  }, RESPONSE_TIMEOUT_MS);

  let response;
  let body;
  try {
    response = await fetch(document.documentElement.dataset.recommendationsEndpoint, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({message}),
      signal: current.controller.signal,
    });
    body = await response.json();
    if (activeRequest === current) showResponse(reply, response.status, body);
  } catch {
    if (activeRequest === current) {
      const requestId = typeof body?.request_id === "string" ? body.request_id : undefined;
      showStatus(reply, "error", response ? RESPONSE_MESSAGE : CONNECTION_MESSAGE, requestId);
    }
  } finally {
    finish(current);
  }
}

function enableConversation() {
  form.addEventListener("submit", sendQuestion);
  question.addEventListener("input", updateCount);
  question.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      form.requestSubmit();
    }
  });
  if (window.parent === window) {
    close.hidden = true;
  } else {
    const closeChat = () => window.parent.postMessage("recipe-chat:close", location.origin);
    close.addEventListener("click", closeChat);
    document.addEventListener("keydown", event => {
      if (event.key === "Escape") closeChat();
    });
  }
  for (const example of scroll.querySelectorAll("[data-message]")) {
    example.addEventListener("click", () => {
      question.value = example.dataset.message;
      updateCount();
      question.focus();
    });
  }
  updateCount();
}

const themeMode = new URLSearchParams(location.search);
if (themeMode.has("preview")) {
  document.querySelector(".chat-panel").inert = true;
  form.addEventListener("submit", event => event.preventDefault());
} else {
  enableConversation();
  if (window.parent === window || themeMode.get("host") !== "demo") {
    widgetTheme.load().then(theme => widgetTheme.apply(theme)).catch(() => {});
  }
}
