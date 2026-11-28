function createConceptPicker(search, options, status) {
  let controller;

  function clear() {
    controller?.abort();
    options.replaceChildren();
    options.hidden = true;
    status.textContent = "";
  }

  async function find() {
    clear();
    const query = search.value.trim();
    if (!query) return;

    const current = controller = new AbortController();
    try {
      const response = await adminFetch(`${adminApi}/concepts?q=${encodeURIComponent(query)}`, {signal: current.signal});
      if (!response.ok) throw new Error("Cannot load concepts");
      const {concepts} = await response.json();
      if (current.signal.aborted) return;
      options.replaceChildren(...concepts.map(item => new Option(`${item.name_pl} · ${item.id}`, item.id)));
      options.selectedIndex = -1;
      options.hidden = !concepts.length;
      status.textContent = concepts.length ? "Wybierz koncept z listy." : "Brak pasujących konceptów.";
    } catch {
      if (!current.signal.aborted) status.textContent = "Nie udało się pobrać podpowiedzi.";
    }
  }

  search.addEventListener("input", find);
  search.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.isComposing) {
      event.preventDefault();
      if (!options.hidden) options.focus();
    }
  });

  return clear;
}
