if (panelRole === "manager" || panelRole === "operator") {
  const section = document.querySelector("#podglad");
  const form = document.querySelector("#website-form");
  const fields = form.querySelector("fieldset");
  const empty = document.querySelector("#website-empty");
  const input = document.querySelector("#website-url");
  const address = document.querySelector("#website-address");
  const open = document.querySelector("#open-website");
  const loadError = document.querySelector("#website-load-error");
  const status = document.querySelector("#website-status");
  const endpoint = adminApi + "/website";
  let loading = false;

  function display(url) {
    input.value = url ?? "";
    open.hidden = !url;
    address.hidden = !url || panelRole === "manager";
    address.textContent = url ?? "";
    if (url) open.href = url;
    else open.removeAttribute("href");
    empty.hidden = Boolean(url);
    empty.textContent = panelRole === "manager"
      ? "Zapisz adres strony, na której chcesz sprawdzić widget."
      : "Administrator marki może zapisać adres witryny w swoim panelu.";
  }

  async function loadWebsite() {
    if (section.hidden || !fields.disabled || loading) return;
    loading = true;
    loadError.textContent = "";
    try {
      const {url} = await panelRequest(endpoint);
      display(url);
      fields.disabled = false;
    } catch (failure) {
      loadError.textContent = failure.message;
    } finally {
      loading = false;
    }
  }

  if (panelRole === "manager") {
    bindPanelForm(form, async ({url}) => {
      const result = await panelRequest(endpoint, "PUT", {url: url.trim() || null});
      display(result.url);
      status.textContent = result.url ? "Adres zapisany." : "Adres usunięty.";
    });
    input.addEventListener("input", () => { status.textContent = ""; });
  }
  window.addEventListener("hashchange", loadWebsite);
  loadWebsite();
}
