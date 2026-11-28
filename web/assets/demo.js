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
