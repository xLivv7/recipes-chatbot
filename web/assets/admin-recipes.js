const recipeForm = document.querySelector("#recipe-form");
const recipeList = document.querySelector("#recipe-list");
const recipesStatus = document.querySelector("#recipes-status");
const recipeFormStatus = document.querySelector("#recipe-form-status");
const recipeSaveStatus = document.querySelector("#recipe-save-status");
const openRecipe = document.querySelector("#open-recipe-form");
const saveRecipe = document.querySelector("#save-recipe");
const previewNewRecipe = document.querySelector("#preview-new-recipe");
const ingredientList = document.querySelector("#recipe-ingredients");
const stepList = document.querySelector("#recipe-steps");
const recipeCard = document.querySelector("#recipe-card");
const recipeCardTitle = document.querySelector("#recipe-card-title");
const recipeUrl = `${adminApi}/recipes`;
let itemId = 0;
let cardOpener;
let editRecipeRequest;
let recipeEditSession;
let formRevision = 0;

function recipeRow(recipe, writable) {
  const row = document.createElement("tr");
  const title = document.createElement("th");
  title.scope = "row";
  title.textContent = recipe.title_pl;
  const id = document.createElement("small");
  id.textContent = recipe.recipe_id;
  title.append(id);
  row.append(title);
  for (const value of [
    categoryNames.get(recipe.category) ?? recipe.category ?? "—",
    Number.isFinite(recipe.time_min) ? `${number.format(recipe.time_min)} min` : "—",
    Number.isFinite(recipe.servings) ? number.format(recipe.servings) : "—",
  ]) row.insertCell().textContent = value;
  const remove = button => {
    if (saveRecipe.disabled) return;
    removeCatalogEntry(`${recipeUrl}/${encodeURIComponent(recipe.recipe_id)}`, recipe.title_pl,
                       button, recipeSaveStatus, async () => {
      editRecipeRequest?.abort();
      if (recipeEditSession?.id === recipe.recipe_id) showRecipeForm(false);
      await loadRecipes();
      if (location.hash === "" || location.hash === "#przepisy") openRecipe.focus();
    });
  };
  row.insertCell().append(catalogRowActions(`${recipe.title_pl} (${recipe.recipe_id})`, writable,
    button => editSavedRecipe(recipe.recipe_id, button), remove));
  return row;
}

async function loadRecipes() {
  try {
    const response = await adminFetch(recipeUrl);
    if (!response.ok) throw new Error("Cannot load recipe catalog");
    const {recipes, writes_enabled: writable} = await response.json();
    recipesStatus.textContent = recipes.length ? `Liczba przepisów: ${number.format(recipes.length)}` : "Katalog jest pusty.";
    recipeList.replaceChildren(...recipes.map(recipe => recipeRow(recipe, writable)));
    recipeList.closest(".table-scroll").hidden = !recipes.length;
    openRecipe.disabled = !writable;
    document.querySelector("#recipe-setup").hidden = writable;
  } catch {
    recipesStatus.textContent = "Nie udało się wczytać przepisów. Odśwież stronę, aby spróbować ponownie.";
  }
}

function recipeInput(row, name) {
  return row.querySelector(`[data-name="${name}"]`);
}

function hideRecipeCard() {
  recipeCard.hidden = true;
}

function recipeFormChanged() {
  formRevision += 1;
  if (cardOpener === previewNewRecipe) hideRecipeCard();
}

function renumberItems(container, label) {
  [...container.children].forEach((row, index) => {
    row.querySelector(".recipe-item-label").textContent = `${label} ${index + 1}`;
  });
}

function linkError(control, error, id) {
  error.id = id;
  const described = control.getAttribute("aria-describedby");
  control.setAttribute("aria-describedby", described ? `${described} ${id}` : id);
}

function addRecipeItem(kind, focus = true, value) {
  const ingredient = kind === "ingredient";
  const container = ingredient ? ingredientList : stepList;
  const label = ingredient ? "Składnik" : "Krok";
  const template = document.querySelector(`#recipe-${kind}-template`);
  const row = template.content.firstElementChild.cloneNode(true);
  const firstField = recipeInput(row, ingredient ? "concept-search" : "step");
  const prefix = `recipe-${kind}-${++itemId}`;
  for (const control of row.querySelectorAll("[data-name]")) {
    control.id = `${prefix}-${control.dataset.name}`;
    const controlLabel = row.querySelector(`[data-for="${control.dataset.name}"]`);
    if (controlLabel) controlLabel.htmlFor = control.id;
    const error = control.closest(".form-field").querySelector(".form-error");
    linkError(control, error, `${prefix}-${control.closest(".form-field").querySelector("[data-name]").dataset.name}-error`);
  }
  let clearOptions;
  if (ingredient) {
    const options = recipeInput(row, "concept_id");
    clearOptions = createConceptPicker(firstField, options, row.querySelector(".concept-status"));
    if (value) {
      firstField.value = value.name_pl;
      options.add(new Option(`${value.name_pl} · ${value.concept_id}`, value.concept_id, true, true));
      options.hidden = false;
      for (const field of ["grams", "sku_ml", "sku_form"]) {
        recipeInput(row, field).value = value[field] ?? "";
      }
      if ("sku_ml" in value && !value.sku_form) {
        recipeInput(row, "sku_form").options[0].textContent = "Dotychczasowa postać";
      }
    }
  } else {
    row.querySelector("label").htmlFor = firstField.id;
    firstField.value = value ?? "";
  }
  row.querySelector(".remove-recipe-item").addEventListener("click", () => {
    clearOptions?.();
    row.remove();
    renumberItems(container, label);
    recipeFormChanged();
    document.querySelector(`#add-recipe-${kind}`).focus();
  });
  container.append(row);
  renumberItems(container, label);
  recipeFormChanged();
  if (focus) firstField.focus();
}

function resetRecipeForm(recipe) {
  recipeForm.reset();
  ingredientList.replaceChildren();
  stepList.replaceChildren();
  if (recipe) {
    for (const field of ["title_pl", "category", "dish_type", "time_min", "servings"]) {
      recipeForm.elements[field].value = recipe[field] ?? "";
    }
  }
  for (const ingredient of recipe?.ingredients_data ?? [undefined]) addRecipeItem("ingredient", false, ingredient);
  for (const step of recipe?.steps_pl ?? [undefined]) addRecipeItem("step", false, step);
  clearRecipeErrors();
}

function recipeNumber(value) {
  const text = value.trim().replace(",", ".");
  return /^-?(?:\d+(?:\.\d+)?|\.\d+)(?:e[+-]?\d+)?$/i.test(text) ? Number(text) : null;
}

function recipePayload() {
  const values = new FormData(recipeForm);
  return {
    title_pl: values.get("title_pl"),
    category: values.get("category"),
    dish_type: values.get("dish_type"),
    time_min: recipeNumber(values.get("time_min")),
    servings: recipeNumber(values.get("servings")),
    ingredients_data: [...ingredientList.children].map(row => {
      const item = {concept_id: recipeInput(row, "concept_id").value};
      for (const field of ["grams", "sku_ml"]) {
        const value = recipeInput(row, field).value.trim();
        if (value) item[field] = recipeNumber(value);
      }
      const form = recipeInput(row, "sku_form").value;
      if ("sku_ml" in item && form) item.sku_form = form;
      return item;
    }),
    steps_pl: [...stepList.children].map(row => recipeInput(row, "step").value),
  };
}

function clearRecipeErrors() {
  recipeFormStatus.textContent = "";
  for (const error of recipeForm.querySelectorAll(".form-error")) error.textContent = "";
  for (const control of recipeForm.querySelectorAll("[aria-invalid]")) control.removeAttribute("aria-invalid");
}

function invalidRecipeControl(field) {
  const ingredient = /^ingredients_data\[(\d+)\](?:\.(\w+))?$/.exec(field);
  if (ingredient) {
    const row = ingredientList.children[Number(ingredient[1])];
    const control = row && recipeInput(row, ingredient[2] ?? "concept-search");
    return control?.hidden ? recipeInput(row, "concept-search") : control;
  }
  const step = /^steps_pl\[(\d+)\]$/.exec(field);
  if (step) {
    const row = stepList.children[Number(step[1])];
    return row && recipeInput(row, "step");
  }
  return recipeForm.elements.namedItem(field);
}

function showRecipeErrors(fields = {}) {
  let firstError;
  for (const [field, message] of Object.entries(fields)) {
    const control = invalidRecipeControl(field);
    const error = control?.closest(".form-field")?.querySelector(".form-error");
    if (error) {
      error.textContent = message;
      control.setAttribute("aria-invalid", "true");
      firstError ??= control;
    } else if (field === "ingredients_data" || field === "steps_pl") {
      const group = field === "ingredients_data" ? "ingredients" : "steps";
      document.querySelector(`#recipe-${group}-error`).textContent = message;
    } else {
      recipeFormStatus.textContent = message;
    }
  }
  firstError?.focus();
}

function formatIngredient(item) {
  const amounts = [];
  if (Number.isFinite(item.grams)) amounts.push(`${number.format(item.grams)} g`);
  if (Number.isFinite(item.sku_ml)) {
    const form = item.sku_form === "prepared" ? " po przygotowaniu" : "";
    amounts.push(`${number.format(item.sku_ml)} ml${form}`);
  }
  return `${item.name_pl} — ${amounts.join(" lub ")}`;
}

function writeCardList(selector, labels) {
  document.querySelector(selector).replaceChildren(...labels.map(label => {
    const item = document.createElement("li");
    item.textContent = label;
    return item;
  }));
}

function showRecipeCard(recipe, opener) {
  recipeCardTitle.textContent = recipe.title_pl;
  document.querySelector("#recipe-card-label").textContent = "Podgląd przed zapisem";
  const category = categoryNames.get(recipe.category) ?? recipe.category;
  document.querySelector("#recipe-card-meta").textContent =
    `${category} · ${recipe.dish_type} · ${number.format(recipe.time_min)} min · Porcje: ${number.format(recipe.servings)}`;
  writeCardList("#recipe-card-ingredients", recipe.ingredients_data.map(formatIngredient));
  writeCardList("#recipe-card-steps", recipe.steps_pl);
  cardOpener = opener;
  recipeCard.hidden = false;
  recipeCardTitle.focus();
}

function showRecipeForm(visible, recipe, opener) {
  hideRecipeCard();
  recipeForm.hidden = !visible;
  openRecipe.setAttribute("aria-expanded", String(visible));
  openRecipe.textContent = visible ? "Zamknij formularz" : "Dodaj przepis";
  recipeEditSession = undefined;
  if (!visible) return;
  resetRecipeForm(recipe);
  document.querySelector("#new-recipe-title").textContent = recipe ? "Edytuj przepis" : "Nowy przepis";
  document.querySelector("#recipe-form-note").textContent = recipe
    ? `Kod ${recipe.recipe_id} zostanie zachowany. Zapis zmienia katalog roboczy.`
    : "Przepis zapisze się w katalogu roboczym.";
  saveRecipe.textContent = recipe ? "Zapisz zmiany" : "Zapisz przepis";
  if (recipe) recipeEditSession = {id: recipe.recipe_id, initial: recipePayload(), opener};
  recipeForm.elements.title_pl.focus();
}

async function editSavedRecipe(id, opener) {
  if (saveRecipe.disabled) return;
  editRecipeRequest?.abort();
  const controller = editRecipeRequest = new AbortController();
  recipeSaveStatus.hidden = true;
  try {
    const response = await adminFetch(`${recipeUrl}/${encodeURIComponent(id)}`, {signal: controller.signal});
    if (!response.ok) throw new Error("Cannot load recipe");
    const {recipe} = await response.json();
    if (!controller.signal.aborted && !saveRecipe.disabled) showRecipeForm(true, recipe, opener);
  } catch {
    if (!controller.signal.aborted) {
      recipeSaveStatus.textContent = "Nie udało się otworzyć przepisu do edycji. Odśwież listę i spróbuj ponownie.";
      recipeSaveStatus.classList.add("form-error");
      recipeSaveStatus.hidden = false;
    }
  }
}

async function submitRecipe(previewing) {
  if (saveRecipe.disabled) return;
  clearRecipeErrors();
  hideRecipeCard();
  recipeSaveStatus.hidden = true;
  const editing = recipeEditSession;
  const values = recipePayload();
  const payload = editing && !previewing
    ? Object.fromEntries(Object.entries(values).filter(([field, value]) =>
      JSON.stringify(value) !== JSON.stringify(editing.initial[field])))
    : values;
  if (!Object.keys(payload).length) {
    recipeFormStatus.textContent = "Wprowadź zmianę przed zapisaniem.";
    return;
  }
  const url = editing ? `${recipeUrl}/${encodeURIComponent(editing.id)}` : recipeUrl;
  const revision = formRevision;
  saveRecipe.disabled = previewNewRecipe.disabled = openRecipe.disabled = true;
  try {
    const response = await adminFetch(previewing ? `${url}/preview` : url, {
      method: editing && !previewing ? "PATCH" : "POST",
      headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload),
    });
    if (!response.headers.get("content-type")?.includes("application/json")) {
      recipeFormStatus.textContent = "Serwer zwrócił nieczytelną odpowiedź. Sprawdź listę przepisów przed ponowieniem zapisu.";
      return;
    }
    const body = await response.json();
    if (!response.ok) {
      if (!previewing || revision === formRevision) {
        recipeFormStatus.textContent = body.message;
        showRecipeErrors(body.fields);
      }
      return;
    }
    if (previewing) {
      if (revision === formRevision) showRecipeCard(body.recipe, previewNewRecipe);
    } else {
      showRecipeForm(false);
      recipeSaveStatus.classList.remove("form-error");
      recipeSaveStatus.textContent = `${body.id} zapisano w katalogu roboczym.`;
      recipeSaveStatus.hidden = false;
      await loadRecipes();
    }
  } catch {
    recipeFormStatus.textContent = previewing
      ? "Nie udało się otworzyć podglądu."
      : "Nie udało się odebrać odpowiedzi. Sprawdź listę przepisów przed ponowieniem.";
  } finally {
    saveRecipe.disabled = previewNewRecipe.disabled = openRecipe.disabled = false;
    if (recipeForm.hidden) openRecipe.focus();
  }
}

openRecipe.addEventListener("click", () => {
  editRecipeRequest?.abort();
  const opener = recipeEditSession?.opener;
  showRecipeForm(recipeForm.hidden);
  if (recipeForm.hidden) opener?.focus();
});
document.querySelector("#add-recipe-ingredient").addEventListener("click", () => addRecipeItem("ingredient"));
document.querySelector("#add-recipe-step").addEventListener("click", () => addRecipeItem("step"));
document.querySelector("#close-recipe-card").addEventListener("click", () => {
  hideRecipeCard();
  cardOpener?.focus();
});
for (const control of recipeForm.querySelectorAll("[name]")) {
  linkError(control, control.closest(".form-field").querySelector(".form-error"), `${control.id}-error`);
}
recipeForm.addEventListener("input", event => {
  const control = event.target;
  control.removeAttribute("aria-invalid");
  const error = control.closest(".form-field")?.querySelector(".form-error");
  if (error) error.textContent = "";
  recipeFormChanged();
});
previewNewRecipe.addEventListener("click", () => submitRecipe(true));
recipeForm.addEventListener("submit", event => {
  event.preventDefault();
  submitRecipe(false);
});
function activateRecipes() {
  if (!document.querySelector("#przepisy").hidden) loadRecipes();
  else editRecipeRequest?.abort();
}
window.addEventListener("hashchange", activateRecipes);
activateRecipes();
