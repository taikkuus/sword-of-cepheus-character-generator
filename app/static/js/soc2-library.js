"use strict";

const characterManager = byId("character-manager");
const deletionDialog = byId("confirm-deletion");
const managerStatus = byId("character-manager-status");
const managerList = byId("character-list");
const managerSearch = byId("character-search");
const managerSort = byId("character-sort");
const saveMetadata = new Map();
const selectedCharacters = new Set();
const saveStatuses = {
  completed: "Completed",
  in_progress: "In progress",
  deceased: "Deceased",
  missing: "Server save missing",
  unavailable: "Server save unavailable",
};
let pendingDeletion = [];

function savedRows() {
  const rows = Object.entries(library()).map(([id, name]) => ({
    id, name, ...saveMetadata.get(id),
  }));
  const counts = new Map();
  for (const {name} of rows) {
    const key = name.toLocaleLowerCase();
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  return rows.map(row => ({
    ...row,
    reference: counts.get(row.name.toLocaleLowerCase()) > 1 ? `Save ${row.id.slice(0, 8)}` : "",
  }));
}

function savedDetails(row) {
  return row.revision === undefined ? saveStatuses[row.status] || "Details unavailable"
    : [row.species, row.career || "No career yet", `Age ${row.age}`, saveStatuses[row.status]].filter(Boolean).join(" · ");
}

function selectedRows() {
  return savedRows().filter(row => selectedCharacters.has(row.id));
}

function matchingRows(rows) {
  const query = managerSearch.value.toLocaleLowerCase().trim();
  return rows.filter(row => `${row.name} ${savedDetails(row)}`.toLocaleLowerCase().includes(query));
}

function updateSelection() {
  const selected = selectedRows();
  byId("select-matching").disabled = !matchingRows(savedRows()).some(row => !selectedCharacters.has(row.id));
  const unavailable = selected.some(row => row.revision === undefined);
  byId("character-selection").textContent = `${selected.length} selected` +
    (unavailable ? " · Unavailable saves can only be removed from this browser." : "");
  byId("remove-selected").disabled = byId("clear-selected").disabled = !selected.length;
  byId("delete-selected").disabled = !selected.length || unavailable;
}

async function manage(operation) {
  await perform(operation, managerStatus);
  updateSelection();
}

function renderCharacterList() {
  const rows = savedRows();
  const direction = managerSort.value === "asc" ? 1 : -1;
  const matches = matchingRows(rows);
  byId("character-count").textContent = `${matches.length} matching · ${rows.length} saved in this browser`;
  matches.sort((a, b) => direction * a.name.localeCompare(b.name) || a.id.localeCompare(b.id));
  managerList.replaceChildren();
  for (const row of matches) {
    const item = element("li", undefined, "decision-card");
    const choice = element("input");
    choice.type = "checkbox";
    choice.checked = selectedCharacters.has(row.id);
    choice.addEventListener("change", () => {
      if (choice.checked) selectedCharacters.add(row.id);
      else selectedCharacters.delete(row.id);
      updateSelection();
    });
    const label = element("label");
    choice.setAttribute("aria-label", `Select ${row.name}${row.reference ? ` (${row.reference})` : ""}`);
    label.append(choice, element("strong", row.name));
    if (row.reference) label.append(element("small", row.reference));
    item.append(label, element("p", savedDetails(row)));

    const actions = element("div", undefined, "manager-toolbar");
    if (row.revision !== undefined) {
      actions.append(
        decisionButton("Resume", () => manage(async () => {
          try {
            if (await loadCharacter(row.id)) characterManager.close();
          } finally {
            if (!Object.hasOwn(library(), row.id)) renderCharacterList();
          }
        }), "btn"),
        decisionButton("Export JSON", () => manage(async () => {
          try {
            const saved = await downloadCharacter(row.id);
            saveMetadata.set(row.id, {...row, revision: saved.revision});
          } finally {
            renderCharacterList();
          }
        }), "btn"),
      );
    }
    actions.append(decisionButton("Remove from browser", () => removeLocal([row.id]), "btn"));
    const remove = decisionButton("Delete permanently", () => confirmDeletion([row]), "btn delete-save");
    remove.disabled = row.revision === undefined;
    actions.append(remove);
    item.append(actions);

    if (row.revision !== undefined) {
      const rename = element("details");
      const draft = `manage:rename:${row.id}`;
      rename.open = drafts.has(draft);
      rename.append(element("summary", "Rename"), detailForm(draft, row.name, name => manage(async () => {
        try {
          const updated = await api(`/characters/${row.id}/actions`, {
            action_id: actionId(), revision: row.revision, action: {kind: "rename", value: name},
          });
          drafts.delete(draft);
          if (!Object.hasOwn(library(), row.id)) return;
          if (character?.id === row.id) useCharacter(updated);
          else rememberCharacter(updated);
          saveMetadata.set(row.id, {...row, name: updated.state.name, revision: updated.revision});
          renderCharacterList();
          managerStatus.textContent = `Renamed to ${updated.state.name}.`;
        } catch (error) {
          if (error.status === 404) forgetCharacters([row.id], {deleted: true});
          if (error.status === 404 || error.status === 409) await refreshCharacterList();
          throw error;
        }
      })));
      item.append(rename);
    }
    managerList.append(item);
  }
  if (!matches.length) {
    managerList.append(element("li", rows.length ? "No characters match your search." : "No characters saved in this browser."));
  }
  updateSelection();
}

async function refreshCharacterList() {
  const ids = Object.keys(library());
  saveMetadata.clear();
  try {
    for (let start = 0; start < ids.length; start += 100) {
      const rows = await api("/characters/lookup", {ids: ids.slice(start, start + 100)});
      for (const row of rows) saveMetadata.set(row.id, row);
    }
  } finally {
    renderCharacterList();
  }
}

function removeLocal(ids) {
  if (!ids.length || busy) return;
  forgetCharacters(ids);
  for (const id of ids) selectedCharacters.delete(id);
  renderCharacterList();
  managerStatus.textContent = `Removed ${counted(ids.length, "character")} from this browser. Server saves were kept.`;
  managerSearch.focus();
}

function confirmDeletion(rows) {
  if (!rows.length || busy || rows.some(row => row.revision === undefined)) return;
  pendingDeletion = rows;
  byId("confirm-deletion-list").replaceChildren(...rows.map(row =>
    element("li", [row.name, savedDetails(row), row.reference].filter(Boolean).join(" · "))));
  deletionDialog.showModal();
}

deletionDialog.querySelector("form").addEventListener("submit", async event => {
  if (event.submitter?.value !== "delete") return;
  event.preventDefault();
  const rows = pendingDeletion;
  pendingDeletion = [];
  deletionDialog.close();
  await manage(async () => {
    const removed = [];
    const missing = [];
    const failures = [];
    for (const row of rows) {
      try {
        await api(`/characters/${row.id}`, {confirm: true, revision: row.revision}, "DELETE");
        removed.push(row.id);
      } catch (error) {
        if (error.status === 404) missing.push(row.id);
        else failures.push(`${row.name} · ${error.message}`);
      }
    }
    const gone = [...removed, ...missing];
    if (gone.length) forgetCharacters(gone, {deleted: true});
    for (const id of gone) selectedCharacters.delete(id);
    const result = [`Permanently deleted ${counted(removed.length, "character")}.`];
    if (missing.length) result.push(`${counted(missing.length, "save")} already missing from the server.`);
    result.push(...failures);
    try {
      await refreshCharacterList();
    } catch (error) {
      result.push(error.message);
    }
    managerStatus.textContent = result.join(" ");
    managerSearch.focus();
  });
});

byId("manage-characters").addEventListener("click", () => {
  if (busy) return;
  selectedCharacters.clear();
  managerStatus.textContent = "";
  managerSearch.value = "";
  saveMetadata.clear();
  renderCharacterList();
  characterManager.showModal();
  manage(refreshCharacterList);
});

byId("select-matching").addEventListener("click", () => {
  for (const row of matchingRows(savedRows())) selectedCharacters.add(row.id);
  renderCharacterList();
});
byId("remove-selected").addEventListener("click", () => removeLocal(selectedRows().map(row => row.id)));
byId("delete-selected").addEventListener("click", () => confirmDeletion(selectedRows()));
byId("clear-selected").addEventListener("click", () => {
  selectedCharacters.clear();
  renderCharacterList();
});
managerSearch.addEventListener("input", renderCharacterList);
managerSort.addEventListener("change", renderCharacterList);
window.addEventListener("storage", event => {
  if (characterManager.open && (event.key === LIBRARY || event.key === null)) renderCharacterList();
});
