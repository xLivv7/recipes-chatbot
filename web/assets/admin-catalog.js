(() => {
  const base = `${adminApi}/catalog`;
  const historyStatus = document.querySelector("#catalog-history-status");
  const historyList = document.querySelector("#catalog-history-list");
  const operationStatus = document.querySelector("#catalog-operation-status");
  const operationError = document.querySelector("#catalog-operation-error");
  const errors = document.querySelector("#catalog-errors");
  const actions = {
    publish: document.querySelector("#publish-catalog"),
    "undo-save": document.querySelector("#undo-catalog-save"),
    "rollback-publication": document.querySelector("#rollback-catalog"),
  };
  const dates = new Intl.DateTimeFormat("pl-PL", {dateStyle: "short", timeStyle: "short"});
  const operationNames = {
    publish: "Publikacja",
    before_save: "Kopia sprzed zapisu",
    before_restore: "Kopia sprzed przywrócenia",
    rollback_publication: "Cofnięcie publikacji",
  };
  let busy = false;

  function addCell(row, tag, value) {
    const cell = document.createElement(tag);
    cell.textContent = value;
    row.append(cell);
    return cell;
  }

  function showHistory({active_version_id: active, versions}) {
    historyList.replaceChildren();
    historyStatus.textContent = `Aktywna wersja czatu #${active}`;
    actions.publish.disabled = false;
    actions["undo-save"].disabled = !versions.some(version => version.operation === "before_save");
    actions["rollback-publication"].disabled = !versions.some(
      version => version.operation === "publish" && version.id < active
    );
    for (const version of versions) {
      const row = document.createElement("tr");
      const versionCell = addCell(row, "th", `#${version.id}`);
      versionCell.scope = "row";
      if (version.id === active) {
        const label = document.createElement("small");
        label.textContent = "Aktywna w czacie";
        versionCell.append(label);
      }
      let name = operationNames[version.operation] ?? version.operation;
      if (version.target_version_id) name += ` do #${version.target_version_id}`;
      addCell(row, "td", name);
      addCell(row, "td", dates.format(new Date(version.created_at)));
      const control = addCell(row, "td", "");
      const working = version.operation === "before_save" || version.operation === "before_restore";
      const published = version.operation === "publish" && version.id < active;
      if (working || published) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "edit-product";
        button.textContent = working ? "Przywróć dane robocze" : "Cofnij do tej publikacji";
        button.setAttribute("aria-label", `${button.textContent} #${version.id}`);
        button.addEventListener("click", () => apply(working ? "undo-save" : "rollback-publication", version.id));
        control.append(button);
      }
      historyList.append(row);
    }
  }

  function disableActions() {
    for (const button of [...Object.values(actions), ...historyList.querySelectorAll("button")]) {
      button.disabled = true;
    }
  }

  async function loadHistory() {
    disableActions();
    try {
      const response = await adminFetch(`${base}/history`);
      const data = await response.json();
      if (response.ok) {
        showHistory(data);
      } else {
        historyStatus.textContent = data.message;
        historyList.replaceChildren();
      }
    } catch {
      historyStatus.textContent = "Nie udało się odczytać historii katalogu.";
      historyList.replaceChildren();
    }
  }

  async function apply(operation, versionId) {
    if (busy) return;
    const confirmMessage = {
      "undo-save": "Przywrócić wcześniejsze dane robocze? Obecny stan zostanie zapisany w historii.",
      "rollback-publication": "Przełączyć czat na wcześniejszą publikację?",
    };
    if (operation in confirmMessage && !window.confirm(confirmMessage[operation])) return;
    busy = true;
    disableActions();
    operationError.textContent = "";
    errors.replaceChildren();
    errors.hidden = true;
    operationStatus.textContent = "Zapisywanie…";
    try {
      const response = await adminFetch(`${base}/${operation}`, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(versionId === undefined ? {} : {version_id: versionId}),
      });
      const data = await response.json();
      if (response.ok) {
        const messages = {
          publish: "Opublikowano katalog",
          "undo-save": "Przywrócono dane robocze z kopii",
          "rollback-publication": "Przełączono czat na publikację",
        };
        operationStatus.textContent = `${messages[operation]} #${data.version_id}.`;
      } else {
        operationStatus.textContent = "";
        operationError.textContent = data.message ?? "Operacja na katalogu nie powiodła się.";
        for (const [field, message] of Object.entries(data.fields ?? {})) {
          const item = document.createElement("li");
          item.textContent = `${field} — ${message}`;
          errors.append(item);
        }
        errors.hidden = !errors.children.length;
      }
    } catch {
      operationStatus.textContent = "";
      operationError.textContent = "Nie udało się odebrać odpowiedzi. Sprawdź historię przed ponowieniem.";
    } finally {
      await loadHistory();
      busy = false;
    }
  }

  for (const [operation, button] of Object.entries(actions)) {
    button.addEventListener("click", () => apply(operation));
  }
  function activateHistory() {
    if (!document.querySelector("#historia").hidden && !busy) loadHistory();
  }
  window.addEventListener("hashchange", activateHistory);
  activateHistory();
})();
