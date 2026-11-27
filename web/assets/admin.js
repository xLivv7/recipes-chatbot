const navigation = [...document.querySelectorAll(".sidebar nav a")];
const sections = new Map(navigation.map(link => [link.hash, document.querySelector(link.hash)]));
const preview = document.querySelector(".preview");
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

window.addEventListener("hashchange", showSection);
showSection();
