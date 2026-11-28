if (document.body.dataset.panelRole === "manager") {
  const section = document.querySelector("#zespol");
  const membersList = document.querySelector("#team-members");
  const invitationsList = document.querySelector("#team-invitations");
  const teamError = document.querySelector("#team-error");
  const form = document.querySelector("#team-invite-form");
  const inviteLink = form.querySelector(".invitation-link");
  const date = new Intl.DateTimeFormat("pl-PL", {dateStyle: "short", timeStyle: "short"});
  const teamApi = adminApi + "/team";
  let loadCount = 0;

  function row(label, action, handler) {
    const item = document.createElement("li");
    item.textContent = label;
    if (action) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "edit-product";
      button.textContent = action;
      button.addEventListener("click", async () => {
        if (!window.confirm(`${action} dla ${label}?`)) return;
        button.disabled = true;
        teamError.textContent = "";
        try {
          await handler();
          inviteLink.hidden = true;
          await loadTeam();
        } catch (error) {
          teamError.textContent = error.message;
        } finally {
          button.disabled = false;
        }
      });
      item.append(button);
    }
    return item;
  }

  async function loadTeam() {
    const current = ++loadCount;
    const {members, invitations} = await panelRequest(teamApi);
    if (current !== loadCount) return;
    membersList.replaceChildren(...members.map(member => member.is_self
      ? row(`${member.email} (Ty)`)
      : row(member.email, "Odbierz dostęp", () => panelRequest(`${teamApi}/${member.id}`, "DELETE"))));
    invitationsList.replaceChildren(...(invitations.length ? invitations.map(invitation => row(
      `${invitation.email} · do ${date.format(new Date(invitation.expires_at))}`, "Anuluj zaproszenie",
      () => panelRequest(teamApi + "/invitations", "DELETE", {email: invitation.email}),
    )) : [row("Brak oczekujących zaproszeń.")]));
  }

  bindPanelForm(form, async fields => {
    const {path} = await panelRequest(teamApi, "POST", fields);
    showInviteLink(inviteLink, path);
    form.reset();
    await loadTeam();
  });

  function loadVisibleTeam() {
    if (!section.hidden) {
      teamError.textContent = "";
      loadTeam().catch(error => { teamError.textContent = error.message; });
    }
  }
  window.addEventListener("hashchange", loadVisibleTeam);
  loadVisibleTeam();
}
