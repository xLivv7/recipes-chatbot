const panelPath = "/panel-admina";
const panelApi = "/api/panel-admina";
const workspacesEndpoint = panelApi + "/workspaces";

async function panelRequest(endpoint, method = "GET", payload) {
  const options = {method};
  if (payload !== undefined) {
    options.headers = {"Content-Type": "application/json"};
    options.body = JSON.stringify(payload);
  }
  const response = await fetch(endpoint, options);
  const result = await response.json();
  if (!response.ok) {
    if (response.status === 401 && ![panelApi + "/login", panelApi + "/accept"].includes(endpoint)) {
      location.assign(panelPath);
    }
    throw new Error(result.message);
  }
  return result;
}

function bindPanelForm(form, submit) {
  const error = form.querySelector(".form-error");
  const button = form.querySelector("button[type=submit]");
  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (button.disabled) return;
    button.disabled = true;
    error.textContent = "";
    try {
      await submit(Object.fromEntries(new FormData(form)));
    } catch (failure) {
      error.textContent = failure instanceof TypeError ? "Nie udało się połączyć z panelem." : failure.message;
    } finally {
      button.disabled = false;
    }
  });
}

async function copyField(field) {
  try {
    await navigator.clipboard.writeText(field.value);
    return true;
  } catch {
    field.focus();
    field.select();
    return false;
  }
}

function showInviteLink(container, path) {
  const label = document.createElement("label");
  label.className = "form-field";
  label.textContent = "Skopiuj link i przekaż go zaproszonej osobie.";
  const link = document.createElement("input");
  link.type = "url";
  link.readOnly = true;
  link.value = new URL(path, location.origin).href;
  const copy = document.createElement("button");
  copy.type = "button";
  copy.className = "edit-product";
  copy.textContent = "Kopiuj link";
  copy.addEventListener("click", async () => {
    if (await copyField(link)) copy.textContent = "Skopiowano";
  });
  label.append(link);
  container.replaceChildren(label, copy);
  container.hidden = false;
}

const logoutButton = document.querySelector("#panel-logout");
logoutButton?.addEventListener("click", async () => {
  logoutButton.disabled = true;
  try {
    const {path} = await panelRequest(panelApi + "/logout", "POST");
    location.assign(path);
  } catch {
    logoutButton.textContent = "Ponów wylogowanie";
    logoutButton.disabled = false;
  }
});

const workspacesLink = document.querySelector("#panel-workspaces-link");
const panelRole = document.body.dataset.panelRole;
if (panelRole === "operator") {
  workspacesLink.textContent = "Lista marek";
  workspacesLink.hidden = false;
} else if (panelRole === "manager") {
  panelRequest(workspacesEndpoint).then(user => {
    workspacesLink.hidden = user.brands.length < 2;
  }).catch(() => {});
}

if (document.body.classList.contains("access-page")) {
  const mode = document.body.dataset.mode;
  document.querySelector(`#panel-${mode}`).hidden = false;
  if (mode === "login") {
    bindPanelForm(document.querySelector("#sign-in-form"), async fields => {
      const {path} = await panelRequest(panelApi + "/login", "POST", fields);
      location.assign(path);
    });
  }
  if (mode === "invitation") {
    const token = location.hash.slice(1);
    const form = document.querySelector("#accept-invitation-form");
    if (token) {
      history.replaceState(null, "", location.pathname);
      bindPanelForm(form, async fields => {
        const {path} = await panelRequest(panelApi + "/accept", "POST", {...fields, token});
        location.assign(path);
      });
    } else {
      form.querySelector("button").disabled = true;
      form.querySelector(".form-error").textContent = "Otwórz pełny link z zaproszenia.";
    }
  }
  if (mode === "workspaces") {
    logoutButton.hidden = false;
    const invitationTemplate = document.querySelector("#workspace-template");
    const workspaceList = document.querySelector("#workspace-list");
    const status = document.querySelector("#workspaces-status");
    const create = document.querySelector("#workspace-create");

    function workspaceCard(brand, operator) {
      const card = invitationTemplate.content.firstElementChild.cloneNode(true);
      card.querySelector("h2").textContent = brand.name;
      const open = card.querySelector(".workspace-open");
      open.href = `${panelPath}/${brand.slug}${operator ? "#podglad" : ""}`;
      open.textContent = operator ? "Otwórz podgląd marki" : "Otwórz panel marki";
      if (brand.can_invite_first) {
        const form = card.querySelector("form");
        form.hidden = false;
        bindPanelForm(form, async fields => {
          const {path} = await panelRequest(`${panelApi}/${brand.slug}/first-invitation`, "POST", fields);
          showInviteLink(form.querySelector(".invitation-link"), path);
        });
      }
      return card;
    }

    async function loadWorkspaces() {
      const user = await panelRequest(workspacesEndpoint);
      if (!user.is_operator && user.brands.length === 1) {
        location.replace(`${panelPath}/${user.brands[0].slug}`);
        return;
      }
      document.querySelector("#signed-in-as").textContent =
        `${user.is_operator ? "Operator SaaS" : "Administrator marki"} · ${user.email}`;
      workspaceList.replaceChildren(...user.brands.map(brand => workspaceCard(brand, user.is_operator)));
      create.hidden = !user.is_operator;
      status.textContent = user.brands.length ? "" : "Nie masz obecnie dostępu do żadnej marki.";
    }

    bindPanelForm(create, async fields => {
      const brand = await panelRequest(workspacesEndpoint, "POST", fields);
      workspaceList.append(workspaceCard({...brand, can_invite_first: true}, true));
      status.textContent = "";
      create.reset();
    });
    loadWorkspaces().catch(() => { status.textContent = "Nie udało się odczytać listy marek."; });
  }
}
