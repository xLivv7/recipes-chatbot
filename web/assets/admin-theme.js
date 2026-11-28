(() => {
  const endpoint = `${adminApi}/widget-theme`;
  const form = document.querySelector("#widget-theme-form");
  const fields = document.querySelector("#theme-fields");
  const status = document.querySelector("#theme-status");
  const error = document.querySelector("#theme-error");
  const surface = document.querySelector("#theme-preview-surface");
  const frame = document.querySelector("#theme-preview-frame");
  const colors = ["accent_color", "background_color"];
  const dimensions = ["font_size", "desktop_width"];
  let defaults;
  let draft;
  let loading = false;

  function applyPreview() {
    widgetTheme.apply(draft, surface);
    if (frame.contentDocument) widgetTheme.apply(draft, frame.contentDocument.documentElement);
  }

  function fillForm(theme) {
    for (const [name, value] of Object.entries(theme)) form.elements[name].value = value;
    updatePreview();
  }

  function readForm() {
    const values = Object.fromEntries(colors.map(name => [name, form.elements[name].value]));
    for (const name of dimensions) values[name] = form.elements[name].valueAsNumber;
    return {...values, font_family: form.elements.font_family.value};
  }

  function updatePreview() {
    for (const name of colors) {
      const input = form.elements[name];
      input.nextElementSibling.value = input.value.toUpperCase();
    }
    if (dimensions.some(name => !form.elements[name].validity.valid)) return;
    draft = readForm();
    applyPreview();
  }

  function configureForm({theme, defaults: initial, options}) {
    defaults = initial;
    const select = form.elements.font_family;
    select.replaceChildren(...Object.entries(options.fonts).map(([value, label]) => new Option(label, value)));
    for (const name of dimensions) {
      const {min, max} = options[name];
      const input = form.elements[name];
      input.min = min;
      input.max = max;
      document.querySelector(`#${input.id}-hint`).textContent = `${min}–${max} px`;
    }
    fields.disabled = false;
    fillForm(theme);
  }

  async function loadTheme() {
    if (location.hash !== "#wyglad" || defaults || loading) return;
    loading = true;
    frame.src = frame.dataset.src;
    status.textContent = "Wczytywanie motywu…";
    error.textContent = "";
    try {
      const response = await adminFetch(endpoint);
      const data = await response.json();
      if (!response.ok) {
        error.textContent = data.message;
        return;
      }
      configureForm(data);
    } catch {
      error.textContent = "Nie udało się wczytać motywu. Odśwież stronę i spróbuj ponownie.";
    } finally {
      loading = false;
      status.textContent = "";
    }
  }

  function clearErrors() {
    error.textContent = "";
    for (const input of fields.querySelectorAll("[aria-invalid]")) {
      input.removeAttribute("aria-invalid");
      document.querySelector(`#${input.id}-error`).textContent = "";
    }
  }

  function showErrors(data) {
    error.textContent = data.message;
    for (const [name, message] of Object.entries(data.fields ?? {})) {
      const input = form.elements.namedItem(name);
      if (!input) continue;
      input.setAttribute("aria-invalid", "true");
      document.querySelector(`#${input.id}-error`).textContent = message;
    }
  }

  async function saveTheme(event) {
    event.preventDefault();
    if (fields.disabled) return;
    const theme = readForm();
    clearErrors();
    fields.disabled = true;
    status.textContent = "Zapisywanie motywu…";
    try {
      const response = await adminFetch(endpoint, {
        method: "PUT",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(theme),
      });
      const data = await response.json();
      if (response.ok) {
        fillForm(data.theme);
        status.textContent = "Motyw zapisany.";
        const demo = document.querySelector(".preview[src]");
        if (demo) demo.contentWindow.dispatchEvent(new Event("widget-theme-saved"));
      } else {
        status.textContent = "";
        showErrors(data);
      }
    } catch {
      status.textContent = "";
      error.textContent = "Nie udało się potwierdzić zapisu. Odśwież stronę, aby sprawdzić zapisany motyw.";
    } finally {
      fields.disabled = false;
      form.querySelector("[aria-invalid]")?.focus();
    }
  }

  frame.addEventListener("load", applyPreview);
  form.addEventListener("input", () => {
    clearErrors();
    status.textContent = "Zmiany w podglądzie";
    updatePreview();
  });
  document.querySelector("#theme-defaults").addEventListener("click", () => {
    clearErrors();
    status.textContent = "Domyślny motyw w podglądzie";
    fillForm(defaults);
  });
  form.addEventListener("submit", saveTheme);
  window.addEventListener("hashchange", loadTheme);
  loadTheme();
})();
