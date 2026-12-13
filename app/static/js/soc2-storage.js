"use strict";

const saveIndex = new Map();
const saveChanges = typeof BroadcastChannel === "function" ? new BroadcastChannel("soc2-browser-saves") : null;
const LEGACY_LIBRARY = "soc2-v1-library";
let browserDatabase;

function browserStorageError(error) {
  return new Error(error?.name === "QuotaExceededError"
    ? "Browser storage is full. Progress was not saved. Export a backup and free some space."
    : "Browser storage is unavailable. Progress was not saved. Check your site storage or private browsing settings.");
}

function openBrowserDatabase() {
  if (!browserDatabase) {
    browserDatabase = new Promise((resolve, reject) => {
      const request = indexedDB.open("soc2-character-saves", 1);
      request.onupgradeneeded = () => {
        request.result.createObjectStore("characters", {keyPath: "id"});
        request.result.createObjectStore("migrated");
      };
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
      request.onblocked = () => reject(new Error("Browser storage is blocked by another tab."));
    }).catch(error => {
      browserDatabase = null;
      throw browserStorageError(error);
    });
  }
  return browserDatabase;
}

async function readBrowserStore(store, method, ...args) {
  const db = await openBrowserDatabase();
  return new Promise((resolve, reject) => {
    const request = db.transaction(store).objectStore(store)[method](...args);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(browserStorageError(request.error));
  });
}

async function readBrowserSave(id) {
  return (await readBrowserStore("characters", "get", id))?.save;
}

async function initializeBrowserSaves() {
  const rows = await readBrowserStore("characters", "getAll");
  saveIndex.clear();
  for (const row of rows) saveIndex.set(row.id, row.summary);
}

function staleBrowserSave() {
  const error = new Error("This character changed in another tab. Review the current save before trying again.");
  error.status = 409;
  return error;
}

function sameBrowserRevision(first, second) {
  return first?.revision === second.revision &&
    first.journal.at(-1)?.command.action_id === second.journal.at(-1)?.command.action_id;
}

async function changeBrowserSave(id, {previous, row, migration = false}) {
  const db = await openBrowserDatabase();
  await new Promise((resolve, reject) => {
    const tx = db.transaction(migration ? ["characters", "migrated"] : "characters", "readwrite");
    const store = tx.objectStore("characters");
    let failure;
    tx.oncomplete = resolve;
    tx.onabort = () => reject(failure || browserStorageError(tx.error));
    const request = store.get(id);
    request.onsuccess = () => {
      const current = request.result?.save;
      if (previous ? !sameBrowserRevision(current, previous) : current) {
        failure = staleBrowserSave();
        tx.abort();
        return;
      }
      try {
        if (row) store.put(row);
        else store.delete(id);
        if (migration) tx.objectStore("migrated").put(true, id);
      } catch (error) {
        failure = browserStorageError(error);
        tx.abort();
      }
    };
  });
  if (row) saveIndex.set(id, row.summary);
  else saveIndex.delete(id);
  saveChanges?.postMessage(id);
  document.dispatchEvent(new Event("soc2-library-change"));
}

function validBrowserPacket(packet) {
  const save = packet?.save;
  const view = packet?.presentation;
  const state = save?.state;
  if (save?.ruleset !== "sword-of-cepheus-2e" || save.schema_version !== 2 ||
      !CHARACTER_ID.test(save.id) || !Number.isInteger(save.revision) || save.revision < 0 || save.revision > 512 ||
      !Array.isArray(save.journal) || save.journal.length !== save.revision ||
      !save.data_version || state?.data_version !== save.data_version ||
      typeof state.name !== "string" || !Number.isInteger(state.age) || typeof state.phase !== "string" ||
      !Array.isArray(state.log) || !Array.isArray(state.terms) || !Array.isArray(state.assets) ||
      !state.skills || !state.characteristics || !state.options ||
      !view?.derived || !view.actions || !view.narrative || !view.trait_choices ||
      !view.asset_categories || !view.annotation_slots || !view.reward_references) {
    throw new Error("The rules engine returned an incomplete character. The browser save was kept.");
  }
  return {...view, ...save};
}

async function keepBrowserPacket(packet, {previous, command, migration = false} = {}) {
  const data = validBrowserPacket(packet);
  const save = packet.save;
  if (previous && (save.id !== previous.id || save.revision !== previous.revision + 1 ||
      save.journal.at(-1)?.command.action_id !== command.action_id ||
      JSON.stringify(save.journal.slice(0, -1)) !== JSON.stringify(previous.journal))) {
    throw new Error("The rules engine returned an unexpected action receipt. The browser save was kept.");
  }
  const state = save.state;
  const summary = {
    id: save.id, name: state.name, age: state.age, revision: save.revision,
    career: data.derived.career_name,
    species: state.species === "human" ? null : catalog.species[state.species]?.name,
    status: {done: "completed", dead: "deceased"}[state.phase] || "in_progress",
  };
  await changeBrowserSave(save.id, {previous, migration, row: {id: save.id, save, summary}});
  return data;
}

async function applyBrowserCommand(id, command) {
  const save = await readBrowserSave(id);
  if (!save || save.revision !== command.revision) throw staleBrowserSave();
  return keepBrowserPacket(await api("/local/actions", {save, command}), {previous: save, command});
}

function legacyLibrary() {
  try {
    const saved = JSON.parse(localStorage.getItem(LEGACY_LIBRARY)) || {};
    return Object.entries(saved).filter(([id, name]) => CHARACTER_ID.test(id) && typeof name === "string");
  } catch { return []; }
}

async function migrateLegacySaves() {
  const result = {copied: 0, skipped: 0, failures: []};
  for (const [id, name] of legacyLibrary()) {
    try {
      if (await readBrowserStore("migrated", "get", id) || await readBrowserSave(id)) {
        result.skipped++;
        continue;
      }
      const document = await api(`/characters/${id}/export`);
      const packet = await api("/local/resume", document);
      if (packet.save?.id !== id) throw new Error("The save identity changed.");
      await keepBrowserPacket(packet, {migration: true});
      result.copied++;
    } catch (error) {
      result.failures.push(`${name} · ${error.status === 404 ? "legacy save missing" : `legacy save not copied. ${error.message}`}`);
    }
  }
  return result;
}
