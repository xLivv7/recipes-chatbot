const navigation = [...document.querySelectorAll(".sidebar nav a")];
const sections = new Map(navigation.map(link => [link.hash, document.querySelector(link.hash)]));
const preview = document.querySelector(".preview");
const recipeList = document.querySelector("#recipe-list");
const recipesStatus = document.querySelector("#recipes-status");
const categoryNames = new Map([
  ["śniadanie", "Śniadanie"], ["sniadanie", "Śniadanie"], ["lunch", "Lunch"], ["obiad", "Obiad"],
  ["kolacja", "Kolacja"], ["deser", "Deser"], ["przekąska", "Przekąska"], ["przekaska", "Przekąska"],
]);
const number = new Intl.NumberFormat("pl-PL");

function showSection() {
  const active = sections.has(location.hash) ? location.hash : "#przepisy";
  for (const link of navigation) {
    const selected = link.hash === active;
    sections.get(link.hash).hidden = !selected;
    if (selected) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  if (active === "#podglad" && !preview.hasAttribute("src")) preview.src = preview.dataset.src;
}

function recipeRow(recipe) {
  const row = document.createElement("tr");
  const title = document.createElement("th");
  title.scope = "row";
  title.textContent = recipe.title_pl;
  const id = document.createElement("small");
  id.textContent = recipe.recipe_id;
  title.append(id);
  row.append(title);
  const values = [
    categoryNames.get(recipe.category) ?? recipe.category ?? "—",
    Number.isFinite(recipe.time_min) ? `${number.format(recipe.time_min)} min` : "—",
    Number.isFinite(recipe.servings) ? number.format(recipe.servings) : "—",
  ];
  for (const value of values) {
    const cell = document.createElement("td");
    cell.textContent = value;
    row.append(cell);
  }
  return row;
}

async function loadRecipes() {
  try {
    const response = await fetch("/api/admin/recipes");
    if (!response.ok) throw new Error("Cannot load recipe catalog");
    const {recipes} = await response.json();
    recipesStatus.textContent = recipes.length ? `Liczba przepisów: ${number.format(recipes.length)}` : "Katalog jest pusty.";
    if (!recipes.length) return;
    recipeList.replaceChildren(...recipes.map(recipeRow));
    recipeList.closest(".table-scroll").hidden = false;
  } catch {
    recipesStatus.textContent = "Nie udało się wczytać przepisów. Odśwież stronę, aby spróbować ponownie.";
  }
}

window.addEventListener("hashchange", showSection);
showSection();
loadRecipes();
