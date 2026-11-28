const productForm = document.querySelector("#product-form");
const formTitle = document.querySelector("#product-form-title");
const formNote = document.querySelector("#product-form-note");
const openProduct = document.querySelector("#open-product-form");
const saveProduct = document.querySelector("#save-product");
const productList = document.querySelector("#product-list");
const productsStatus = document.querySelector("#products-status");
const productSaveStatus = document.querySelector("#product-save-status");
const productFormStatus = document.querySelector("#product-form-status");
const search = document.querySelector("#concept-search");
const conceptOptions = document.querySelector("#product-concept");
const conceptStatus = document.querySelector("#concept-status");
const nutritionLegend = document.querySelector("#nutrition-legend");
const basisLabels = {per_100_g: "Na 100 g", per_100_ml: "Na 100 ml"};
const formLabels = {as_sold: "Z opakowania", prepared: "Po przygotowaniu"};
const nutrientNames = ["kcal", "protein", "fat", "carbs"];
const errorSpots = new Map([...productForm.querySelectorAll("[data-error]")].map(node => [node.dataset.error, node]));
const productNumber = new Intl.NumberFormat("pl-PL", {maximumFractionDigits: 20});
const clearProductConcepts = createConceptPicker(search, conceptOptions, conceptStatus);
let productRequest;
let editSession;

function productRow(product, writable) {
  const row = document.createElement("tr");
  const name = document.createElement("th");
  name.scope = "row";
  name.textContent = product.name_pl;
  name.append(productDetail(product.id));
  const concept = row.insertCell();
  concept.textContent = product.concept_name ?? "—";
  const basis = row.insertCell();
  basis.textContent = basisLabels[product.nutrition_basis] ?? "Do potwierdzenia";
  if (product.nutrition_form) basis.append(productDetail(formLabels[product.nutrition_form]));
  const nutrition = row.insertCell();
  const {kcal, protein, fat, carbs} = product.nutrition_per_100;
  const format = value => Number.isFinite(value) ? productNumber.format(value) : "—";
  nutrition.textContent = `${format(kcal)} kcal`;
  nutrition.append(productDetail(`B ${format(protein)} g · T ${format(fat)} g · W ${format(carbs)} g`));
  const edit = button => {
    if (!saveProduct.disabled) openProductForm(product, button);
  };
  const remove = button => {
    if (saveProduct.disabled) return;
    removeCatalogEntry(`${adminApi}/products/${encodeURIComponent(product.id)}`, product.name_pl,
                       button, productSaveStatus, async () => {
      if (editSession?.id === product.id) showProductForm(false);
      await loadProducts();
      if (location.hash === "#produkty") openProduct.focus();
    });
  };
  row.insertCell().append(catalogRowActions(`${product.name_pl} (${product.id})`, writable, edit, remove));
  row.prepend(name);
  return row;
}

function productDetail(text) {
  const detail = document.createElement("small");
  detail.textContent = text;
  return detail;
}

async function loadProducts() {
  productRequest?.abort();
  const controller = productRequest = new AbortController();
  try {
    const response = await adminFetch(`${adminApi}/products`, {signal: controller.signal});
    if (!response.ok) throw new Error("Cannot load products");
    const {products, writes_enabled: writable} = await response.json();
    if (controller.signal.aborted) return;
    productList.replaceChildren(...products.map(product => productRow(product, writable)));
    productList.closest(".table-scroll").hidden = !products.length;
    productsStatus.textContent = products.length ? `Liczba produktów: ${products.length}` : "Katalog produktów jest pusty.";
    openProduct.disabled = !writable;
    document.querySelector("#product-setup").hidden = writable;
  } catch {
    if (controller.signal.aborted) return;
    productsStatus.textContent = "Nie udało się wczytać produktów. Odśwież stronę, aby spróbować ponownie.";
  }
}

function showProductForm(visible) {
  productForm.hidden = !visible;
  openProduct.setAttribute("aria-expanded", String(visible));
  openProduct.textContent = visible ? "Zamknij formularz" : "Dodaj produkt";
  if (visible) productForm.elements.name_pl.focus();
}

function openProductForm(product, trigger = openProduct) {
  productForm.reset();
  showErrors();
  productFormStatus.textContent = "";
  productSaveStatus.hidden = true;
  search.value = "";
  clearProductConcepts();
  editSession = undefined;

  formTitle.textContent = product ? "Edytuj produkt" : "Nowy produkt";
  formNote.textContent = product
    ? `Kod ${product.id} zostanie zachowany. Zapis zmienia katalog roboczy.`
    : "Kod SKU zostanie nadany przy zapisie. Zapis zmienia katalog roboczy.";
  saveProduct.textContent = product ? "Zapisz zmiany" : "Zapisz produkt";
  if (product) {
    for (const field of ["name_pl", "nutrition_basis", "nutrition_form", "is_gluten_free"]) {
      productForm.elements.namedItem(field).value = product[field] ?? "";
    }
    productForm.elements.is_lactose_free.value = product.is_lactose_free ?? "null";
    for (const name of nutrientNames) {
      productForm.elements.namedItem(`nutrition_per_100.${name}`).value = product.nutrition_per_100[name] ?? "";
    }
    if (product.concept_id) {
      search.value = product.concept_name ?? "";
      conceptOptions.add(new Option(`${product.concept_name ?? product.concept_id} · ${product.concept_id}`,
                                    product.concept_id, true, true));
      conceptOptions.hidden = false;
    }
    editSession = {id: product.id, initial: productPayload(), trigger};
  }
  updateNutritionLegend();
  showProductForm(true);
}

function updateNutritionLegend() {
  const label = basisLabels[productForm.elements.nutrition_basis.value];
  nutritionLegend.textContent = label ? `Wartości ${label.toLowerCase()}` : "Wartości z etykiety";
}

function productPayload() {
  const values = new FormData(productForm);
  const numberOrNull = value => {
    const text = value.trim().replace(",", ".");
    if (!text) return null;
    return /^-?(?:\d+(?:\.\d+)?|\.\d+)(?:e[+-]?\d+)?$/i.test(text) ? Number(text) : Number.NaN;
  };
  const nutrition = Object.fromEntries(nutrientNames.map(name => [name, numberOrNull(values.get(`nutrition_per_100.${name}`))]));
  return {
    name_pl: values.get("name_pl"),
    concept_id: values.get("concept_id") ?? "",
    nutrition_basis: values.get("nutrition_basis"),
    nutrition_form: values.get("nutrition_form"),
    nutrition_per_100: nutrition,
    is_gluten_free: numberOrNull(values.get("is_gluten_free")),
    is_lactose_free: values.get("is_lactose_free") === "null" ? null : numberOrNull(values.get("is_lactose_free")),
  };
}

function changedFields(current, initial) {
  const {nutrition_per_100: nutrition, ...fields} = current;
  const changed = Object.fromEntries(Object.entries(fields).filter(([key, value]) => !Object.is(value, initial[key])));
  const nutrients = Object.fromEntries(Object.entries(nutrition).filter(
    ([key, value]) => !Object.is(value, initial.nutrition_per_100[key])
  ));
  if (Object.keys(nutrients).length) changed.nutrition_per_100 = nutrients;
  return changed;
}

function showErrors(fields = {}) {
  let firstError;
  search.removeAttribute("aria-invalid");
  conceptOptions.removeAttribute("aria-invalid");
  for (const [field, spot] of errorSpots) {
    spot.textContent = fields[field] ?? "";
    const input = field === "concept_id" && conceptOptions.hidden ? search : productForm.elements.namedItem(field);
    input.removeAttribute("aria-invalid");
    if (fields[field]) {
      input.setAttribute("aria-invalid", "true");
      firstError ??= input;
    }
  }
  firstError?.focus();
}

async function submitProduct(event) {
  event.preventDefault();
  if (saveProduct.disabled) return;
  showErrors();
  productFormStatus.textContent = "";
  productSaveStatus.hidden = true;
  const editing = editSession;
  const values = productPayload();
  const payload = editing ? changedFields(values, editing.initial) : values;
  if (!Object.keys(payload).length) {
    productFormStatus.textContent = "Wprowadź zmianę przed zapisaniem.";
    return;
  }
  saveProduct.disabled = true;
  openProduct.disabled = true;
  try {
    const endpoint = editing ? `${adminApi}/products/${encodeURIComponent(editing.id)}` : `${adminApi}/products`;
    const response = await adminFetch(endpoint, {
      method: editing ? "PATCH" : "POST",
      headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload),
    });
    if (!response.headers.get("content-type")?.includes("application/json")) {
      productFormStatus.textContent = editing && [404, 405].includes(response.status)
        ? "Serwer nie obsługuje jeszcze edycji. Zrestartuj Uvicorn, zostaw kartę otwartą i ponów zapis."
        : `Serwer zwrócił nieczytelną odpowiedź (HTTP ${response.status}). Sprawdź listę produktów przed ponowieniem.`;
      return;
    }
    const body = await response.json();
    if (!response.ok) {
      productFormStatus.textContent = body.message;
      showErrors(body.fields);
      return;
    }
    showProductForm(false);
    productSaveStatus.classList.remove("form-error");
    productSaveStatus.textContent = `${body.id} zapisano w katalogu roboczym.`;
    productSaveStatus.hidden = false;
    openProduct.disabled = false;
    if (location.hash === "#produkty") openProduct.focus();
    await loadProducts();
  } catch {
    productFormStatus.textContent = "Nie udało się odebrać odpowiedzi. Sprawdź listę produktów przed ponowieniem.";
  } finally {
    saveProduct.disabled = false;
    openProduct.disabled = false;
  }
}

function activateProducts() {
  if (location.hash === "#produkty") loadProducts();
}

openProduct.addEventListener("click", () => {
  if (productForm.hidden) {
    openProductForm();
  } else {
    showProductForm(false);
    editSession?.trigger.focus();
  }
});
productForm.elements.nutrition_basis.addEventListener("change", updateNutritionLegend);
productForm.addEventListener("input", event => {
  const input = event.target;
  const field = input === search ? "concept_id" : input.name;
  const error = errorSpots.get(field);
  if (error) {
    error.textContent = "";
    input.removeAttribute("aria-invalid");
    productFormStatus.textContent = "";
  }
});
productForm.addEventListener("submit", submitProduct);
window.addEventListener("hashchange", activateProducts);
activateProducts();
