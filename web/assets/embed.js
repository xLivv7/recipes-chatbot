(() => {
  const script = document.currentScript;
  const brand = script.dataset.brand;
  if (!brand || brand.length > 63 || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(brand)
      || !["https:", "http:"].includes(location.protocol)) return;

  const service = new URL(script.src).origin;
  const url = new URL(`/embed/${brand}`, service);
  url.searchParams.set("parent_origin", location.origin);
  const frame = document.createElement("iframe");
  frame.src = url.href;
  frame.title = "Asystent kulinarny";
  frame.referrerPolicy = "no-referrer";
  frame.dataset.recipeChat = brand;
  Object.assign(frame.style, {
    position: "fixed", right: "0", bottom: "0", border: "0", zIndex: "10000",
    width: "min(100%, 16rem)", height: "min(100%, 5rem)",
    maxWidth: "100%", maxHeight: "100%", margin: "0", display: "block",
    background: "transparent",
  });

  window.addEventListener("message", event => {
    if (event.origin !== service || event.source !== frame.contentWindow) return;
    const layout = event.data;
    if (layout?.type !== "recipe-chat:layout" || typeof layout.open !== "boolean"
        || !Number.isInteger(layout.width) || layout.width < 320 || layout.width > 560) return;
    frame.style.width = layout.open ? `min(100%, ${layout.width + 24}px)` : "min(100%, 16rem)";
    frame.style.height = layout.open ? "min(100%, 43rem)" : "min(100%, 5rem)";
  });

  if (document.body) document.body.append(frame);
  else document.addEventListener("DOMContentLoaded", () => document.body.append(frame), {once: true});
})();
