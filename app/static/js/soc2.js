"use strict";

const API = "/api/soc2";
const ACTIVE = "soc2-v1-active";
const LIBRARY = "soc2-v1-library";
const STATS = ["STR", "DEX", "END", "INT", "EDU", "SOC"];
const byId = id => document.getElementById(id);
let character = null;
let busy = false;
let retry = null;
const notice = byId("notice");
const controls = byId("controls");
const catalog = JSON.parse(byId("soc2-catalog").textContent);
const drafts = new Map();
let assigned = [];
let pickedStat = null;
let swapFeedback = "";
const sign = number => number >= 0 ? `+${number}` : `−${Math.abs(number)}`;
const alphabetical = values => [...values].sort((a, b) => a.localeCompare(b));

const phases = {
  generate: ["Generate characteristics", "Roll six pairs of dice. You choose where each total goes."],
  assign: ["Assign characteristics", "Assign the scores to Strength, Dexterity, Endurance, Intelligence, Education and Social Standing. Select two characteristic cards to swap their scores."],
  background: ["Choose a background", "Select a place or upbringing and one associated skill at level 1."],
  career: ["Choose a career", "Select a career to preview its training, benefits, and entry requirements. Confirm to start your first term."],
  service: ["Choose a Service skill", "Your Service skills start at least at level 0. Choose one below level 1 to improve."],
  train: ["Train for this term", "Each pick raises one skill by a level. You can spend one pick per term to raise a characteristic instead. Advanced Education requires EDU 8 or higher."],
  event: ["Roll a career event", "One event happens each term. Resolve its choices before the term ends and four years pass."],
  resolve: ["Resolve a choice", "Your roll is saved. Choose how to resolve the outcome."],
  continue: ["Continue or retire", "Another term brings training, another event and a benefit. Starting in term four, every completed term also brings an aging check."],
  benefits: ["Spend retirement benefits", "Spend one benefit on each gold or material roll, skill increase, or the one-time equipment package."],
  traits: ["Finalize your character", "Total skill levels may not exceed INT plus EDU. If needed, choose which skills to reduce. Then select eligible traits."],
  done: ["Character complete", "Review your final sheet and export a portable JSON save."],
  dead: ["The lifepath has ended", "Your character died in an aging crisis. You can keep or export their history."],
};
const labels = {
  roll_stats: "Roll characteristics", assign: "Confirm characteristics", background: "Confirm background",
  enter: "Enter career", service: "Train Service skill", train: "Improve skill",
  raise_stat: "Improve characteristic", event: "Roll career event", resolve: "Confirm choice",
  continue: "Start another term", retire: "Retire", gold: "Roll gold",
  material: "Roll material benefit", exchange: "Exchange benefit for a skill",
  package: "Buy equipment package", reduce: "Reduce skill by one",
  trait: "Select trait", finalize: "Finish character", back_to_stats: "Return to characteristic assignment", spell: "Learn selected spell",
};

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function library() {
  try { return JSON.parse(localStorage.getItem(LIBRARY)) || {}; }
  catch { return {}; }
}

function renderLibrary() {
  const select = byId("saved-character");
  select.replaceChildren(new Option("Choose a saved character", ""));
  for (const [id, name] of Object.entries(library())) select.add(new Option(name, id));
  select.value = character?.id || "";
}

function useCharacter(data) {
  if (character?.id !== data.id) {
    drafts.clear();
    assigned = [];
    pickedStat = null;
    swapFeedback = "";
  } else {
    if (character.state.pending?.id !== data.state.pending?.id) drafts.delete("resolve");
    if (character.state.terms.length !== data.state.terms.length) {
      drafts.delete("train");
      drafts.delete("raise_stat");
    }
  }
  character = data;
  retry = null;
  const saves = library();
  saves[data.id] = data.state.name + (data.state.phase === "dead" ? " (deceased)" : "");
  localStorage.setItem(LIBRARY, JSON.stringify(saves));
  localStorage.setItem(ACTIVE, data.id);
  renderLibrary();
  render();
  notice.textContent = "Progress saved.";
}

async function api(path, payload) {
  const response = await fetch(API + path, payload === undefined ? {} : {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const error = new Error(typeof body.detail === "string" ? body.detail : "The request was rejected.");
    error.status = response.status;
    throw error;
  }
  return response.json();
}

async function perform(operation) {
  if (busy) return;
  busy = true;
  const buttons = [...document.querySelectorAll("button:not(:disabled), #saved-character, #import-character")];
  buttons.forEach(button => button.disabled = true);
  try { await operation(); }
  catch (error) { notice.textContent = error.message; }
  finally {
    busy = false;
    buttons.forEach(button => button.disabled = false);
  }
}

function actionId() {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  const hex = Array.from(bytes, byte => byte.toString(16).padStart(2, "0")).join("");
  return [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16),
    hex.slice(16, 20), hex.slice(20)].join("-");
}

function submit(action) {
  if (busy) return;
  const {id, revision} = character;
  const signature = JSON.stringify([id, revision, action]);
  if (retry?.signature !== signature) {
    retry = {signature, command: {action_id: actionId(), revision, action}};
  }
  return perform(async () => {
    try {
      const updated = await api(`/characters/${id}/actions`, retry.command);
      drafts.delete(action.kind);
      if (["gold", "material", "package", "exchange"].includes(action.kind)) drafts.delete("benefit-menu");
      if (action.kind === "rename") drafts.delete("edit:name");
      if (action.kind === "annotate") {
        const key = `edit:asset:${action.asset_id}:${action.slot}`;
        drafts.delete(key);
        drafts.delete(key + ":notes");
      }
      useCharacter(updated);
      byId("phase-title").focus({preventScroll: true});
    }
    catch (error) {
      if (error.status === 409) {
        useCharacter(await api(`/characters/${id}`));
        notice.textContent = "This character changed in another request. Current progress loaded.";
      } else {
        throw error;
      }
    }
  });
}

function addList(container, title, lines) {
  if (!lines.length) return;
  const list = element("ul");
  for (const line of lines) list.append(element("li", line));
  container.append(element("h3", title), list);
}

function detailForm(key, initial, submitAction, {description = "", extended = false} = {}) {
  const form = element("form", undefined, "detail-form");
  const name = element("input");
  name.maxLength = 100;
  name.required = !extended;
  name.value = drafts.get(key) ?? initial;
  name.addEventListener("input", () => drafts.set(key, name.value));
  field(form, extended ? "Name" : "Character name", name);
  const notes = element("textarea");
  if (extended) {
    notes.maxLength = 500;
    notes.value = drafts.get(key + ":notes") ?? description;
    notes.addEventListener("input", () => drafts.set(key + ":notes", notes.value));
    field(form, "Description", notes);
  }
  form.append(element("button", extended ? "Save details" : "Rename character", "btn"));
  form.addEventListener("submit", async event => {
    event.preventDefault();
    await submitAction(name.value, notes.value);
  });
  return form;
}

function renderAssets(panel, state) {
  const groups = new Map();
  for (const asset of state.assets) {
    const category = character.asset_categories[asset.id];
    if (!groups.has(category)) groups.set(category, []);
    groups.get(category).push(asset);
  }
  for (const [category, assets] of groups) {
    panel.append(element("h3", category));
    const list = element("ul");
    for (const asset of assets) {
      if (["Relationships", "Languages", "Referee notes"].includes(category)) {
        for (let slot = 1; slot <= asset.count; slot++) {
          const item = element("li");
          const note = asset.notes[slot];
          const key = `edit:asset:${asset.id}:${slot}`;
          const edit = element("details");
          edit.open = drafts.has(key) || drafts.has(key + ":notes");
          edit.append(element("summary", note?.name ? `${note.name} · ${asset.label}` :
            asset.count > 1 ? `${asset.label} ${slot}` : asset.label));
          if (note?.description) edit.append(element("p", note.description));
          edit.append(detailForm(key, note?.name || "", (value, description) =>
            submit({kind: "annotate", asset_id: asset.id, slot, value, description}),
          {description: note?.description, extended: true}));
          item.append(edit);
          list.append(item);
        }
      } else {
        const budget = asset.label.endsWith(" budget (GP)");
        const text = budget ? `${asset.label.replace(" (GP)", "")}: ${asset.count} GP`
          : asset.count === 1 ? asset.label : `${asset.label} × ${asset.count}`;
        list.append(element("li", text));
      }
    }
    panel.append(list);
  }
}

function renderSummary() {
  const panel = byId("summary");
  panel.replaceChildren();
  if (!character) return;
  const {state, derived} = character;
  panel.append(element("h3", state.name), element("p", [
    `Age ${state.age}`, state.background, derived.career_name,
  ].filter(Boolean).join(" · ")));
  const rename = element("details");
  rename.open = drafts.has("edit:name");
  rename.append(element("summary", "Edit character name"),
    detailForm("edit:name", state.name, value => submit({kind: "rename", value})));
  panel.append(rename);
  const stats = element("div", undefined, "sheet-stats");
  for (const stat of STATS) {
    if (stat in state.characteristics) {
      stats.append(element("span", `${stat} ${state.characteristics[stat]} (${sign(derived.modifiers[stat])})`));
    }
  }
  panel.append(stats);
  if (Object.keys(state.characteristics).length) {
    panel.append(element("p", `Stamina ${derived.stamina} · Lifeblood ${derived.lifeblood}`));
  }
  panel.append(element("p", `${state.gold} GP · ${derived.benefits} ${state.phase === "dead" ? "unclaimed benefits" : "benefits available"}`));
  addList(panel, "Career history", state.terms.map(term => `Term ${term.number} · ages ${term.start_age}–${term.end_age}`));
  addList(panel, "Skills", alphabetical(Object.keys(state.skills)).map(skill => `${skill} ${state.skills[skill]}`));
  addList(panel, "Traits", state.traits);
  addList(panel, "Known spells", state.known_spells || []);
  renderAssets(panel, state);
  if (state.phase === "done" || state.phase === "dead") {
    panel.append(element("p", `Human Lifepath · Save v${character.schema_version}`));
  }
}

function rollText(entry) {
  const modifier = entry.target || entry.modifier ? ` · DM ${sign(entry.modifier)}` : "";
  const target = entry.target ? ` vs ${entry.target} · Effect ${sign(entry.total - entry.target)}` : "";
  if (entry.text === "Injury check") {
    const effect = entry.total - entry.target;
    const severity = effect <= -6 ? "severe lasting injury"
      : effect <= -2 ? "characteristic loss" : effect === -1 ? "selected characteristic loss"
      : effect === 0 ? "lasting minor injury" : effect <= 5 ? "scarring" : "no permanent effects";
    return `${entry.dice.join(" + ")}${modifier} → ${entry.total}${target} · ${severity}`;
  }
  const outcome = entry.success === null ? "" : entry.success ? " · Success" : " · Failure";
  return `${entry.dice.join(" + ")}${entry.modifier ? ` ${entry.modifier > 0 ? "+" : "−"} ${Math.abs(entry.modifier)}` : ""} = ${entry.total}${modifier}${target}${outcome}`;
}

function renderLog() {
  const history = byId("history");
  history.replaceChildren();
  if (!character) return;
  let phase = "Background";
  let previous = "";
  let rowTitle = "";
  let list;
  for (const entry of character.state.log) {
    if (!entry.dice.length && (entry.text.endsWith("?") || /^Choose |^Roll .*to /.test(entry.text))) continue;
    if (rowTitle === entry.text) {
      rowTitle = "";
      continue;
    }
    rowTitle = "";
    if (entry.text === "Retired from the career.") phase = "Retirement";
    else if (entry.text.startsWith("Selected ") || entry.text.startsWith("Reduced ")
      || entry.text === "Completed character creation." || entry.text.includes("relationship allowance")
      || entry.text.includes("Additional language") || entry.text.includes("remaining trait")) phase = "Finalization";
    const group = phase === "Background" && entry.term ? `Career term ${entry.term}` : phase;
    if (group !== previous) {
      list = element("ol");
      history.append(element("h3", group), list);
      previous = group;
    }
    const item = element("li", `${entry.text}${entry.dice.length ? ` · ${rollText(entry)}` : ""}`);
    const details = character.narrative[entry.id];
    if (details) {
      rowTitle = details.title;
      item.append(element("strong", ` · ${details.title}`));
    }
    list.append(item);
  }
  const panel = history.parentElement;
  panel.scrollTop = panel.scrollHeight;
}

function changesText(change) {
  return `${change.key} ${change.before} (${sign(change.before_dm)}) → ${change.after} (${sign(change.after_dm)})`;
}

function renderScene() {
  const rollPanel = byId("last-roll");
  const context = byId("event-context");
  rollPanel.replaceChildren();
  context.replaceChildren();
  if (!character) return;
  const {scene, state} = character;
  if (!scene && state.phase !== "assign") return;
  const entries = scene ? state.log.slice(scene.first_entry - 1) :
    state.log.filter(entry => entry.text.startsWith("Characteristic roll "));
  for (const event of scene?.events || []) {
    const panel = element("article", undefined, "decision-card event-card");
    panel.append(element("h3", event.title), element("p", event.description));
    addList(panel, "Mechanical consequences", event.effects);
    context.append(panel);
  }
  if (!scene && entries.length) {
    const dice = element("div", undefined, "assignment-rolls");
    entries.forEach((entry, index) => dice.append(element("span", `Roll ${index + 1}: ${entry.dice.join(" + ")} = ${entry.total}`)));
    rollPanel.append(dice);
  }
  for (const entry of scene ? entries : []) {
    if (entry.dice.length) {
      const type = entry.text === "Injury check" ? " injury-result"
        : entry.success === true ? " check-pass" : entry.success === false ? " check-fail" : "";
      rollPanel.append(element("p", `${entry.text} · ${rollText(entry)}`, "roll-readout" + type));
    } else if (scene && !scene.events.some(event => event.title === entry.text)) {
      rollPanel.append(element("p", entry.text, "outcome-line"));
    }
  }
  if (scene?.changes.length) {
    addList(rollPanel, "Characteristic and DM changes", scene.changes.map(changesText));
    const endurance = scene.changes.find(change => change.key === "END");
    if (endurance) rollPanel.append(element("p", healthChange(endurance.after - endurance.before, true)));
  }
  if (scene?.step) rollPanel.append(element("p", scene.step[1], "next-step"));
}

function field(form, title, input) {
  const label = element("label", title);
  input.setAttribute("aria-label", title);
  label.append(input);
  form.append(label);
}

function selection(values) {
  const select = element("select");
  for (const value of values) select.add(new Option(value, value));
  return select;
}

function decisionButton(title, callback, className = "btn primary") {
  const button = element("button", title, className);
  button.type = "button";
  button.addEventListener("click", callback);
  return button;
}

function assignment() {
  const {state} = character;
  if (!assigned.length) assigned = Object.keys(state.characteristics).length
    ? STATS.map(stat => state.characteristics[stat]) : [...state.scores];
  if (pickedStat !== null) byId("explanation").textContent = `Select a second characteristic to swap with ${catalog.stats[STATS[pickedStat]]}.`;
  else byId("explanation").textContent = "Select a characteristic, then select a second one to swap their scores.";
  const grid = element("div", undefined, "decision-grid");
  STATS.forEach((stat, index) => {
    const button = decisionButton(stat, () => {
      if (pickedStat !== null && pickedStat !== index) {
        swapFeedback = `Swapped ${catalog.stats[STATS[pickedStat]]} and ${catalog.stats[stat]}.`;
        [assigned[index], assigned[pickedStat]] = [assigned[pickedStat], assigned[index]];
        pickedStat = null;
      } else {
        pickedStat = pickedStat === index ? null : index;
        swapFeedback = "";
      }
      renderControls();
      controls.querySelector(`[data-stat="${stat}"]`).focus({preventScroll: true});
    }, "decision-card stat-card");
    button.dataset.stat = stat;
    button.setAttribute("aria-pressed", String(index === pickedStat));
    button.append(element("span", catalog.stats[stat]),
      element("strong", `${assigned[index]} · DM ${sign(Math.floor(assigned[index] / 3) - 2)}`),
      element("span", index === pickedStat ? "↔ Selected for swap" : "↔ Select to swap"));
    grid.append(button);
  });
  const feedback = element("p", swapFeedback);
  feedback.setAttribute("role", "status");
  controls.append(grid, feedback, element("p",
    `Stamina ${assigned[2]} · Lifeblood ${2 * assigned[2]} · Total skill capacity ${assigned[3] + assigned[4]}`),
    decisionButton("Reset assignment", () => {
      assigned = [...state.scores];
      pickedStat = null;
      swapFeedback = "Restored the original scores.";
      renderControls();
    }, "btn"), decisionButton(labels.assign, () => submit({kind: "assign", scores: assigned})));
}

function skillDetail(skill) {
  const level = character.state.skills[skill];
  return `${level === undefined ? "Untrained" : level} → ${(level || 0) + 1}. ${catalog.skills[skill] || ""}`;
}

function choiceCards(kind, values, groups) {
  const form = element("form", undefined, "choice-form");
  const button = element("button", labels[kind], "btn primary");
  const enabled = new Set(values);
  let selected = enabled.has(drafts.get(kind)) ? drafts.get(kind) : null;
  const radios = [];
  for (const [groupIndex, group] of groups.entries()) {
    const fieldset = element("fieldset");
    if (group.title) fieldset.append(element("legend", group.title));
    if (group.detail) fieldset.append(element("p", group.detail, "group-detail"));
    const grid = element("div", undefined, "decision-grid");
    for (const card of group.cards) {
      const available = enabled.has(card.value) && !card.disabled;
      const label = element("label", undefined, "decision-card option-card");
      const radio = element("input");
      radio.type = "radio";
      radio.name = `${kind}-${groupIndex}`;
      radio.value = card.value;
      radio.checked = available && card.value === selected;
      radios.push(radio);
      radio.disabled = !available;
      radio.setAttribute("aria-label", card.label || card.value);
      label.dataset.available = String(available);
      label.append(radio, element("strong", card.label || card.value));
      if (card.detail) label.append(element("span", card.detail));
      radio.addEventListener("change", () => {
        drafts.set(kind, card.value);
        selected = card.value;
        for (const option of radios) option.checked = !option.disabled && option.value === selected;
        button.disabled = false;
      });
      grid.append(label);
    }
    fieldset.append(grid);
    form.append(fieldset);
  }
  button.disabled = !selected;
  form.append(button);
  form.addEventListener("submit", event => {
    event.preventDefault();
    if (selected) submit({kind, value: selected,
      ...(kind === "resolve" ? {choice_id: character.state.pending.id} : {})});
  });
  controls.append(form);
}

function careerPreview(career) {
  const preview = element("div", undefined, "career-preview");
  const prereqs = Object.entries(career.prerequisites).map(([key, score]) => `${key} ${score}+`);
  preview.append(element("p", prereqs.length ? `Entry requirement: ${prereqs.join(", ")}.` : "Open to all applicants."));
  preview.append(element("p", career.martial ? "Martial career: −1 on injury checks." : "No career modifier on injury checks."));
  if (career.special) preview.append(element("p", career.special));
  const table = element("table");
  table.append(element("caption", "Training tables"));
  const header = element("tr");
  for (const name of ["Row", "Service", "Specialist", "Advanced Education (EDU 8+)"]) {
    header.append(element("th", name));
  }
  table.append(header);
  career.service.forEach((skill, index) => {
    const row = element("tr");
    for (const value of [index + 1, skill, career.specialist[index], career.advanced[index]]) row.append(element("td", value));
    table.append(row);
  });
  preview.append(table, benefitPreview(career));
  return preview;
}

function careerPicker() {
  const {actions, derived} = character;
  const selected = catalog.careers.find(career => career.id === drafts.get("career"));
  const grid = element("div", undefined, "decision-grid career-grid");
  for (const career of catalog.careers) {
    const eligible = actions.enter?.includes(career.name);
    const reasons = derived.eligible_careers[career.name];
    const status = eligible ? "Eligible" : reasons ? `Requires ${reasons.join(", ")}` : "Unavailable under this save’s rules version";
    const card = decisionButton(career.name, () => {
      drafts.set("career", career.id);
      renderControls();
      controls.querySelector(`[data-career="${career.id}"]`).focus({preventScroll: true});
    }, "decision-card career-card");
    card.dataset.career = career.id;
    card.setAttribute("aria-pressed", String(career === selected));
    card.append(element("span", career.description || "Live and travel in the wilderness."), element("strong", status));
    grid.append(card);
  }
  controls.append(grid);
  if (selected) {
    const details = element("section", undefined, "decision-card selected-career");
    details.append(element("h3", selected.name), careerPreview(selected));
    const enter = decisionButton("Confirm career", () => submit({kind: "enter", value: selected.name}));
    enter.disabled = !actions.enter?.includes(selected.name);
    details.append(enter);
    controls.append(details);
  }
  if (actions.back_to_stats) controls.append(decisionButton(labels.back_to_stats, () => submit({kind: "back_to_stats"}), "btn"));
}

function healthChange(enduranceDelta, applied = false) {
  const {stamina, lifeblood} = character.derived;
  const beforeStamina = applied ? stamina - enduranceDelta : stamina;
  const beforeLifeblood = applied ? lifeblood - 2 * enduranceDelta : lifeblood;
  return `Stamina ${beforeStamina} → ${beforeStamina + enduranceDelta}; Lifeblood ${beforeLifeblood} → ${beforeLifeblood + 2 * enduranceDelta}.`;
}

function statDetail(value) {
  const before = character.state.characteristics[value];
  const change = {key: value, before, after: before + 1,
    before_dm: Math.floor(before / 3) - 2, after_dm: Math.floor((before + 1) / 3) - 2};
  const capacity = ["EDU", "INT"].includes(value) ? ` Skill capacity ${character.derived.skill_budget} → ${character.derived.skill_budget + 1}.` : "";
  return changesText(change) + (value === "END" ? ` ${healthChange(1)}` : capacity);
}

function outcomeDetail(value) {
  const scene = character.scene;
  const changes = scene?.choices[value] || [];
  const effect = character.state.pending?.options[value]?.[0];
  if (effect?.op === "skill") {
    const current = character.state.skills[effect.key] || 0;
    const ceiling = effect.key === "Jack o’ Trades" ? Math.min(3, character.derived.skill_limit ?? 3)
      : character.derived.skill_limit;
    if (ceiling !== null && current >= ceiling) return `${effect.key} is at its cap of ${ceiling}. Choose an alternative when prompted.`;
    return skillDetail(effect.key);
  }
  if (!changes.length) return (scene?.choice_text[value] || []).join(" ");
  const end = changes.find(change => change.key === "END");
  return changes.map(changesText).join(" · ") + (end ? ` ${healthChange(end.after - end.before)}` : "");
}

function benefitPreview(career) {
  const wrap = element("div", undefined, "benefit-preview");
  const materials = character.derived.career_materials[career.id] || career.materials;
  const table = element("table");
  const caption = element("caption", "Retirement benefit tables");
  const headers = element("tr");
  for (const name of ["Roll", "Gold", "Material reward"]) headers.append(element("th", name));
  const head = element("thead");
  head.append(headers);
  const body = element("tbody");
  career.gold.forEach((gold, index) => {
    const row = element("tr");
    const material = materials[index];
    const description = character.data_version === "human-2" && material === "Endurance"
      ? "Record an Endurance entitlement (preserved legacy rule)." : catalog.materials[material] || material;
    for (const cell of [index + 1, `${gold} GP`, description]) {
      row.append(element("td", cell));
    }
    body.append(row);
  });
  table.append(caption, head, body);
  wrap.append(table, element("h3", "Equipment package · 1 benefit"),
    element("p", [...career.package_items, `${career.package_gold} GP`, ...(career.package_silver ? [`${career.package_silver} SP`] : []),
      ...(career.package_copper ? [`${career.package_copper} CP`] : [])].join(" · ")));
  return wrap;
}

function groupsFor(kind, values) {
  const {state, scene} = character;
  const career = catalog.careers.find(row => row.id === state.career);
  if (kind === "background") {
    return Object.entries(catalog.backgrounds).map(([name, skills]) => ({
      title: name, detail: catalog.background_text[name], cards: alphabetical(skills).map(skill => ({
        value: `${name}: ${skill}`, label: skill, detail: skillDetail(skill),
      })),
    }));
  }
  if (kind === "train" || kind === "service") {
    const tables = [["Service", career.service]];
    if (kind === "train") tables.push(["Specialist", career.specialist], ["Advanced Education", career.advanced]);
    return tables.map(([title, skills]) => ({
      title,
      detail: title === "Advanced Education" && state.characteristics.EDU < 8 ? "Requires Education 8." : "",
      cards: alphabetical(new Set(skills)).map(skill => {
        const unavailable = title === "Advanced Education" && state.characteristics.EDU < 8;
        return {value: skill, disabled: unavailable, detail: unavailable
          ? `Requires EDU 8. ${catalog.skills[skill]}`
          : !values.includes(skill) ? `${kind === "service" ? "Already trained." : "At the current skill cap."} ${catalog.skills[skill]}`
          : skillDetail(skill)};
      }),
    }));
  }
  if (kind === "trait") {
    return [{title: "Available traits", cards: alphabetical(Object.keys(catalog.traits)).map(trait => {
      const [key, minimum] = catalog.traits[trait];
      const status = state.traits.includes(trait) ? "Already selected."
        : values.includes(trait) ? `Requires ${key} ${minimum}+.` : `Unavailable · requires ${key} ${minimum}+.`;
      return {value: trait, detail: `${status} ${catalog.trait_text[trait]}`};
    })}];
  }
  return [{cards: (["exchange", "reduce"].includes(kind) ? alphabetical(values) : values).map(value => ({
    value, label: value === "language" ? "Language" : value, detail: kind === "raise_stat" ? statDetail(value)
      : kind === "exchange" ? skillDetail(value)
      : kind === "reduce" ? `Level ${state.skills[value]} → ${state.skills[value] - 1}`
      : kind === "resolve" ? outcomeDetail(value) : "",
  }))}];
}

function retirementControls() {
  const {state, actions} = character;
  const selected = drafts.get("benefit-menu");
  const options = [["gold", "Roll for gold"], ["material", "Roll for a material benefit"],
    ["exchange", "Exchange a benefit for a skill"], ["package", "Purchase the equipment package"]];
  const grid = element("div", undefined, "decision-grid");
  for (const [kind, title] of options) {
    const button = decisionButton(title, () => {
      drafts.set("benefit-menu", kind);
      renderControls();
    }, "decision-card career-card");
    button.setAttribute("aria-pressed", String(selected === kind));
    if (!(kind in actions)) button.append(element("span", kind === "exchange"
      ? state.retirement_rolling ? "Skill exchanges close when random rolling begins." : "No eligible improvements remain."
      : "Package already purchased."));
    grid.append(button);
  }
  controls.append(grid);
  if (!selected) return;
  const career = catalog.careers.find(career => career.id === state.career);
  if (selected === "exchange" && actions.exchange) {
    controls.append(element("p", "Each skill can be improved at most once this way. Purchased skills need not be on your career tables."));
    if (state.exchanged.length) controls.append(element("p", `Already improved: ${alphabetical(state.exchanged).join(", ")}.`));
    choiceCards("exchange", actions.exchange, groupsFor("exchange", actions.exchange));
  } else if (selected in actions) {
    controls.append(benefitPreview(career));
    const bonus = element("input");
    bonus.type = "checkbox";
    if (state.benefit_bonuses && selected !== "package") {
      field(controls, `Use +1 bonus (${state.benefit_bonuses} available)`, bonus);
    }
    if (selected !== "package" && character.data_version !== "barbarian-1" && !state.retirement_rolling) {
      controls.append(element("p", "Confirming your first random roll closes skill exchanges."));
    }
    controls.append(decisionButton(`Confirm: ${labels[selected]}`, () =>
      submit({kind: selected, ...(bonus.checked ? {use_bonus: true} : {})})));
  }
  controls.append(decisionButton("Cancel benefit choice", () => {
    drafts.delete("benefit-menu");
    renderControls();
  }, "btn"));
}

function finalSummary() {
  const {state, derived} = character;
  if (state.phase === "dead") {
    controls.append(element("p", `Deceased · Age ${state.age} · Cause: aging crisis · ${derived.benefits} unclaimed benefits`, "check-fail"));
  }
  controls.append(element("h3", state.name), element("p", Object.entries(state.characteristics).map(([key, score]) =>
    `${key} ${score} (${sign(derived.modifiers[key])})`).join(" · ")),
  element("p", `Stamina ${derived.stamina} · Lifeblood ${derived.lifeblood} · ${state.gold} GP`));
  addList(controls, derived.career_name || "Career", state.terms.map(term =>
    `Term ${term.number} · Ages ${term.start_age}–${term.end_age}`));
  addList(controls, "Skills", alphabetical(Object.keys(state.skills)).map(skill => `${skill} ${state.skills[skill]}`));
  addList(controls, "Traits", state.traits);
  addList(controls, "Known spells", state.known_spells || []);
  addList(controls, "Equipment, relationships, languages, and injuries", state.assets.map(asset => {
    const notes = Object.values(asset.notes).map(note => note.name).filter(Boolean);
    const budget = asset.label.endsWith(" budget (GP)");
    return notes.length ? `${asset.label}: ${notes.join(", ")}`
      : budget ? `${asset.label.replace(" (GP)", "")}: ${asset.count} GP`
      : asset.count > 1 ? `${asset.label} × ${asset.count}` : asset.label;
  }));
  if (state.phase === "dead") {
    addList(controls, "Life events", Object.values(character.narrative).map(event => event.title));
  }
  controls.append(decisionButton(state.phase === "dead" ? "Export lifepath history" : "Export character sheet JSON",
    () => byId("export-character").click()), decisionButton("Start a new character", () => byId("new-character").click(), "btn"));
}

function renderControls() {
  controls.replaceChildren();
  const {state, actions, scene, derived} = character;
  if (state.phase === "career") return careerPicker();
  if (state.phase === "benefits") return retirementControls();
  if (!scene && ["done", "dead"].includes(state.phase)) return finalSummary();
  if (actions.spell) {
    const remaining = derived.spell_allowance - state.known_spells.length;
    controls.append(element("p", `Choose ${remaining} more known spell(s). Sorcery grants two per level, with extra spells from events and benefits.`));
    if (state.known_spells.length < state.thematic_spells) {
      controls.append(element("p", "Choose a spell related to your spirit animal, with your referee’s approval."));
    }
  }
  if (state.phase === "train" && state.stat_bought) {
    controls.append(element("p", "You have already used this term’s characteristic increase."));
  }
  if (state.phase === "traits" && !actions.trait && state.traits.length < derived.trait_allowance && !actions.reduce) {
    controls.append(element("p", "Remaining trait choices are recorded for referee review."));
    choiceCards("trait", [], groupsFor("trait", []));
  }
  for (const [kind, values] of Object.entries(actions)) {
    if (kind === "assign") assignment();
    else if (values.length) choiceCards(kind, values, groupsFor(kind, values));
    else {
      const title = kind === "roll_step" ? scene.step[0]
        : kind === "acknowledge" ? {event: "Acknowledge event", aging: "Acknowledge aging",
          benefit: "Acknowledge reward"}[scene.kind] : labels[kind];
      controls.append(decisionButton(title, () => submit({kind})));
    }
  }
}

function creationForm() {
  const form = element("form");
  const name = element("input");
  name.required = true;
  name.maxLength = 100;
  const generate = selection(["Fixed array", "Optional: rolled scores"]);
  const cap = element("input");
  cap.type = "checkbox";
  field(form, "Name", name);
  field(form, "Characteristics", generate);
  form.append(element("p", "The fixed array gives you 5, 6, 7, 8, 9, and 10 to assign. The optional rolled method gives you six 2d6 results to assign."));
  field(form, "Optional: level 3 skill cap", cap);
  form.append(element("p", "This optional cap limits all starting skills to level 3 after the first term. The first-term level 2 limit applies either way."));
  form.append(element("button", "Begin lifepath", "btn primary"));
  form.addEventListener("submit", event => {
    event.preventDefault();
    perform(async () => useCharacter(await api("/characters", {
      name: name.value, options: {generation: generate.selectedIndex ? "rolled" : "fixed", cap_three: cap.checked},
    })));
  });
  controls.append(form);
}

function render() {
  controls.replaceChildren();
  byId("export-character").disabled = !character;
  renderSummary();
  renderLog();
  renderScene();
  byId("term-context").textContent = "";
  if (!character) {
    byId("phase-title").textContent = "Create a character";
    byId("explanation").textContent = "Start at age 14, then guide your human character through career training, events, and retirement.";
    creationForm();
    return;
  }
  const {state, actions, derived, scene} = character;
  let [title, description] = phases[state.phase];
  if (state.career && ["service", "train", "event", "continue", "resolve"].includes(state.phase)
      && scene?.kind !== "benefit") {
    const last = state.terms.at(-1);
    const active = ["service", "train", "event"].includes(state.phase) || scene?.kind === "event";
    const term = active ? {number: state.terms.length + 1, start_age: state.age, end_age: state.age + 4} : last;
    if (term) byId("term-context").textContent =
      `${derived.career_name} · Term ${term.number} · Ages ${term.start_age}–${term.end_age}`;
  }
  if (scene?.kind === "event") {
    title = "Career event";
    description = state.pending?.prompt || (scene.step ? "Resolve the next step when ready."
      : "Review the outcome and acknowledge it to complete the term.");
  } else if (scene?.kind === "aging") {
    const crisis = scene.step?.[0] === "Roll aging crisis"
      || state.log.slice(scene.first_entry - 1).some(entry => entry.text === "Aging crisis survival");
    title = crisis ? "Aging Crisis" : "Aging";
    description = state.pending?.prompt || (scene.step ? "Starting in term four, aging follows the career event."
      : "Review the result before continuing.");
  } else if (scene?.kind === "benefit") {
    title = "Benefit reward";
    description = state.pending?.prompt || "Review your reward before spending another benefit or choosing traits.";
  } else if (state.phase === "continue") {
    title = "Term complete";
    const earned = state.ledger.filter(row => row.term === state.terms.length)
      .reduce((total, row) => total + row.delta, 0);
    const change = earned === 0 ? "No net change to benefits this term."
      : earned > 0 ? `Gained ${earned} benefit(s) this term.` : `Lost ${-earned} benefit(s) this term.`;
    description = `Age ${state.age}. ${change} ${derived.benefits} benefits available. ` +
      (state.forced ? "Your character must retire." : actions.continue ? phases.continue[1] : "You have reached the term limit.");
    const highlights = [];
    for (const entry of state.log.filter(entry => entry.term === state.terms.length)) {
      const event = character.narrative[entry.id];
      if (event) highlights.push(`Event: ${event.title}`);
      else if (/^Event adjustment:/.test(entry.text)) {
        const delta = Number(entry.text.match(/[+-]\d+/)?.[0] || 0);
        highlights.push(delta > 0 ? `Event reward: gained ${delta} benefit(s).`
          : delta < 0 ? `Event cost: lost ${-delta} benefit(s).` : "The event had no remaining benefit to take.");
      } else if (/increased to|raised .* to|^Gained |^Lost |^Aging has no effect|^Aging reduced|^Injury reduced|^Survived|^All accrued|^Earned |^Gambling |^Chose /.test(entry.text)) {
        highlights.push(entry.text);
      }
    }
    addList(byId("event-context"), "This term", highlights);
  } else if (state.phase === "benefits") {
    description += ` ${derived.benefits} remaining. Exchange at most once per skill, within the skill cap. Gold rolls have no separate limit.`;
  } else if (state.phase === "traits") {
    description += ` Skill levels ${derived.skill_total}/${derived.skill_budget}. ${derived.trait_allowance - state.traits.length} trait selections remaining.`;
  } else if (state.phase === "train") {
    description += ` ${state.picks} training picks remaining.`;
  }
  byId("phase-title").textContent = title;
  byId("explanation").textContent = description;
  renderControls();
}

function exportName(name) {
  let prefix = name.normalize("NFC").replace(/[<>:"/\\|?*\p{Cc}\p{Cf}]/gu, " ")
    .replace(/[\s.-]+/gu, "-").replace(/^-+|-+$/g, "");
  prefix = [...prefix].slice(0, 48).join("").replace(/-+$/g, "");
  return prefix ? `${prefix}-soc2-character.json` : "soc2-character.json";
}

byId("new-character").addEventListener("click", () => {
  if (busy) return;
  character = retry = null;
  drafts.clear();
  assigned = [];
  pickedStat = null;
  localStorage.removeItem(ACTIVE);
  notice.textContent = "Existing characters remain available under Resume.";
  renderLibrary();
  render();
  byId("phase-title").focus();
});

function resume(id) {
  if (id) return perform(async () => useCharacter(await api(`/characters/${id}`)));
}

byId("saved-character").addEventListener("change", event => resume(event.target.value));
byId("import-character").addEventListener("change", event => {
  const input = event.target;
  const file = input.files[0];
  if (file) perform(async () => {
    try { useCharacter(await api("/import", JSON.parse(await file.text()))); }
    finally { input.value = ""; }
  });
});

byId("export-character").addEventListener("click", () => perform(async () => {
  const data = await api(`/characters/${character.id}/export`);
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type: "application/json"}));
  const link = element("a");
  link.href = url;
  link.download = exportName(data.state.name);
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}));

renderLibrary();
render();
resume(localStorage.getItem(ACTIVE));
