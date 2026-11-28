if (document.body.dataset.panelRole === "manager") {
  const section = document.querySelector("#osadzenie");
  const field = section.querySelector("#embed-code");
  const copy = section.querySelector("#copy-embed-code");
  const status = section.querySelector("#embed-status");
  copy.disabled = false;

  copy.addEventListener("click", async () => {
    status.textContent = await copyField(field)
      ? "Przykład skopiowany do schowka."
      : "Kod zaznaczony. Skopiuj go skrótem Ctrl+C lub ⌘+C.";
  });
}
