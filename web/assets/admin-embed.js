if (document.body.dataset.panelRole === "manager") {
  const section = document.querySelector("#osadzenie");
  const field = section.querySelector("#embed-code");
  const copy = section.querySelector("#copy-embed-code");
  const status = section.querySelector("#embed-status");
  const scriptUrl = new URL("/assets/embed.js", location.origin);

  field.value = `<script src="${scriptUrl.href}" data-brand="${section.dataset.brand}" defer></script>`;
  copy.disabled = false;

  const host = location.hostname;
  const localAddress = host === "localhost" || host.endsWith(".localhost")
    || host === "[::1]" || /^127(?:\.\d{1,3}){3}$/.test(host);
  section.querySelector("#embed-address-note").hidden = location.protocol === "https:" && !localAddress;

  copy.addEventListener("click", async () => {
    status.textContent = await copyField(field)
      ? "Kod skopiowany do schowka."
      : "Kod zaznaczony. Skopiuj go skrótem Ctrl+C lub ⌘+C.";
  });
}
