"use strict";

const characterManager = byId("character-manager");
const deletionDialog = byId("confirm-deletion");
const managerStatus = byId("character-manager-status");
const managerList = byId("character-list");
const managerSearch = byId("character-search");
const managerSort = byId("character-sort");
const selectedCharacters = new Set();
const saveStatuses = {completed: "Completed", in_progress: "In progress", deceased: "Deceased"};
let pendingDeletion = [];

function savedRows() {
  const rows = [...saveIndex.values()];
  const counts = new Map();
  for (const {name} of rows) {
    const key = name.toLocaleLowerCase();
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  return rows.map(row => ({
    ...row, reference: counts.get(row.name.toLocaleLowerCase()) > 1 ? `Save ${row.id.slice(0, 8)}` : "",
  }));
}

function savedDetails(row) {
  return [row.species, row.career || "No career yet", `Age ${row.age}`, saveStatuses[row.status]].filter(Boolean).join(" · ");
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
  byId("character-selection").textContent = `${selected.length} selected`;
  byId("delete-selected").disabled = byId("clear-selected").disabled = !selected.length;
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
    actions.append(
      decisionButton("Resume", () => manage(async () => {
        if (await loadCharacter(row.id)) characterManager.close();
      }), "btn"),
      decisionButton("Export JSON", () => manage(() => downloadCharacter(row.id)), "btn"),
      decisionButton("Delete permanently", () => confirmDeletion([row]), "btn delete-save"),
    );
    item.append(actions);

    const rename = element("details");
    const draft = `manage:rename:${row.id}`;
    rename.open = drafts.has(draft);
    rename.append(element("summary", "Rename"), detailForm(draft, row.name, name => manage(async () => {
      const updated = await applyBrowserCommand(row.id, {
        action_id: actionId(), revision: row.revision, action: {kind: "rename", value: name},
      });
      drafts.delete(draft);
      if (character?.id === row.id) useCharacter(updated);
      renderCharacterList();
      managerStatus.textContent = `Renamed to ${updated.state.name}.`;
    })));
    item.append(rename);
    managerList.append(item);
  }
  if (!matches.length) {
    managerList.append(element("li", rows.length ? "No characters match your search." : "No characters saved in this browser."));
  }
  updateSelection();
}

function confirmDeletion(rows) {
  if (!rows.length || busy) return;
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
    const result = [];
    let removed = 0;
    for (const row of rows) {
      try {
        const save = await readBrowserSave(row.id);
        if (!save || save.revision !== row.revision) throw staleBrowserSave();
        await changeBrowserSave(row.id, {previous: save});
        clearSaveDrafts(row.id);
        if (activeBrowserSave() === row.id) setActiveBrowserSave(null);
        if (character?.id === row.id) clearCharacter();
        selectedCharacters.delete(row.id);
        removed++;
      } catch (error) {
        result.push(`${row.name} · ${error.message}`);
      }
    }
    renderCharacterList();
    managerStatus.textContent = [`Permanently deleted ${counted(removed, "character")} from this browser.`, ...result].join(" ");
    managerSearch.focus();
  });
});

byId("manage-characters").addEventListener("click", () => {
  if (busy) return;
  selectedCharacters.clear();
  managerStatus.textContent = "";
  managerSearch.value = "";
  renderCharacterList();
  characterManager.showModal();
  if (!byId("migrate-characters") && legacyLibrary().length) {
    manage(async () => {
      const migrated = new Set(await readBrowserStore("migrated", "getAllKeys"));
      byId("legacy-save-notice").hidden = !legacyLibrary().some(([id]) => !migrated.has(id) && !saveIndex.has(id));
    });
  }
});

byId("migrate-characters")?.addEventListener("click", () => manage(async () => {
  const result = await migrateLegacySaves();
  managerStatus.textContent = [
    `Copied ${counted(result.copied, "character")} to this browser. ${counted(result.skipped, "character")} already migrated.`,
    ...result.failures,
  ].join(" ");
}));
byId("select-matching").addEventListener("click", () => {
  for (const row of matchingRows(savedRows())) selectedCharacters.add(row.id);
  renderCharacterList();
});
byId("delete-selected").addEventListener("click", () => confirmDeletion(selectedRows()));
byId("clear-selected").addEventListener("click", () => {
  selectedCharacters.clear();
  renderCharacterList();
});
managerSearch.addEventListener("input", renderCharacterList);
managerSort.addEventListener("change", renderCharacterList);
document.addEventListener("soc2-library-change", () => {
  if (characterManager.open) renderCharacterList();
});
