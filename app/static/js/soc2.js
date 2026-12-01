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
const sign = number => number >= 0 ? `+${number}` : `−${Math.abs(number)}`;
const alphabetical = values => [...values].sort((a, b) => a.localeCompare(b));

const phases = {
  generate: ["Generate characteristics", "Roll six pairs of dice. You choose where each total goes."],
  assign: ["Assign characteristics", "Assign the scores to Strength, Dexterity, Endurance, Intelligence, Education and Social Standing. Select two characteristic cards to swap their scores."],
  background: ["Choose a background", "Select a place or upbringing and one associated skill at level 1."],
  career: ["Choose a career", "Barbarian is the human career available in this slice. Entry requires no qualification roll."],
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
  roll_stats: "Roll characteristics", assign: "Assign scores", background: "Confirm background",
  enter: "Enter career", service: "Train Service skill", train: "Improve skill",
  raise_stat: "Improve characteristic", event: "Roll career event", resolve: "Confirm choice",
  continue: "Start another term", retire: "Retire", gold: "Roll gold",
  material: "Roll material benefit", exchange: "Exchange benefit for a skill",
  package: "Buy Barbarian equipment package", reduce: "Reduce skill by one",
  trait: "Select trait", finalize: "Finish character",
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
  saves[data.id] = data.state.name;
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
      if (category === "Relationships" || category === "Languages") {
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
  panel.append(element("p", `${state.gold} GP · ${derived.benefits} benefits available`));
  addList(panel, "Career history", state.terms.map(term => `Term ${term.number} · ages ${term.start_age}–${term.end_age}`));
  addList(panel, "Skills", alphabetical(Object.keys(state.skills)).map(skill => `${skill} ${state.skills[skill]}`));
  addList(panel, "Traits", state.traits);
  renderAssets(panel, state);
  if (state.phase === "done" || state.phase === "dead") {
    panel.append(element("p", `Sword of Cepheus 2e · Save v${character.schema_version}`));
  }
}

function rollText(entry) {
  const dm = entry.modifier ? ` ${entry.modifier > 0 ? "+" : "−"} ${Math.abs(entry.modifier)}` : "";
  const result = entry.success === null ? "" : entry.success ? " · passed" : " · failed";
  return `${entry.dice.join(" + ")}${dm} = ${entry.total}${entry.target ? ` vs ${entry.target}` : ""}${result}`;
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
      item.append(element("p", `${details.title} · ${details.description}`));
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
  for (const entry of entries) {
    if (entry.dice.length) {
      rollPanel.append(element("p", `${entry.text} · ${rollText(entry)}`, "roll-readout"));
    } else if (scene && !scene.events.some(event => event.title === entry.text)) {
      rollPanel.append(element("p", entry.text, "outcome-line"));
    }
  }
  if (scene?.kind === "aging") {
    addList(rollPanel, "Characteristic and DM changes", scene.changes.map(changesText));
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
  if (!assigned.length) assigned = [...character.state.scores].sort((a, b) => a - b);
  const grid = element("div", undefined, "decision-grid");
  STATS.forEach((stat, index) => {
    const button = decisionButton(stat, () => {
      if (pickedStat !== null && pickedStat !== index) {
        [assigned[index], assigned[pickedStat]] = [assigned[pickedStat], assigned[index]];
        pickedStat = null;
      } else {
        pickedStat = pickedStat === index ? null : index;
      }
      renderControls();
      controls.querySelector(`[data-stat="${stat}"]`).focus({preventScroll: true});
    }, "decision-card stat-card");
    button.dataset.stat = stat;
    button.setAttribute("aria-pressed", String(index === pickedStat));
    button.append(element("span", catalog.stats[stat]),
      element("strong", `${assigned[index]} · DM ${sign(Math.floor(assigned[index] / 3) - 2)}`));
    grid.append(button);
  });
  controls.append(grid, decisionButton(labels.assign, () => submit({kind: "assign", scores: assigned})));
}

function skillDetail(skill) {
  const level = character.state.skills[skill];
  return `${level === undefined ? "Untrained" : level} → ${(level || 0) + 1}. ${catalog.skills[skill] || ""}`;
}

function choiceCards(kind, values, groups) {
  const form = element("form", undefined, "choice-form");
  const button = element("button", labels[kind], "btn primary");
  const enabled = new Set(values);
  const fallback = groups.flatMap(group => group.cards).find(card => enabled.has(card.value) && !card.disabled)?.value;
  let selected = enabled.has(drafts.get(kind)) ? drafts.get(kind) : fallback;
  let initiallyChecked = false;

  for (const group of groups) {
    const fieldset = element("fieldset");
    if (group.title) fieldset.append(element("legend", group.title));
    if (group.detail) fieldset.append(element("p", group.detail, "group-detail"));
    const grid = element("div", undefined, "decision-grid");
    for (const card of group.cards) {
      const available = enabled.has(card.value) && !card.disabled;
      const label = element("label", undefined, "decision-card option-card");
      const radio = element("input");
      radio.type = "radio";
      radio.name = kind;
      radio.checked = available && card.value === selected && !initiallyChecked;
      initiallyChecked ||= radio.checked;
      radio.disabled = !available;
      radio.setAttribute("aria-label", card.label || card.value);
      label.dataset.available = String(available);
      label.append(radio, element("strong", card.label || card.value));
      if (card.detail) label.append(element("span", card.detail));
      radio.addEventListener("change", () => {
        drafts.set(kind, card.value);
        selected = card.value;
      });
      grid.append(label);
    }
    fieldset.append(grid);
    form.append(fieldset);
  }
  button.disabled = !fallback;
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
  preview.append(element("p", prereqs.length ? `Entry requirement: ${prereqs.join(", ")}.` :
    "Open to all applicants. This martial career trains wilderness skills and weapons. Its injury checks take a −1 career modifier."));
  addList(preview, "Training tables", [
    `Service · ${career.service.join(", ")}`,
    `Specialist · ${career.specialist.join(", ")}`,
    `Advanced Education (EDU 8+) · ${career.advanced.join(", ")}`,
  ]);
  preview.append(benefitPreview(career));
  return preview;
}

function benefitPreview(career) {
  const wrap = element("div", undefined, "benefit-preview");
  const table = element("table");
  const caption = element("caption", "Retirement benefit tables");
  const headers = element("tr");
  for (const name of ["Roll", "Gold", "Material reward"]) headers.append(element("th", name));
  const head = element("thead");
  head.append(headers);
  const body = element("tbody");
  career.gold.forEach((gold, index) => {
    const row = element("tr");
    for (const cell of [index + 1, `${gold} GP`, catalog.materials[career.materials[index]]]) {
      row.append(element("td", cell));
    }
    body.append(row);
  });
  table.append(caption, head, body);
  wrap.append(table, element("h3", "Equipment package · 1 benefit"),
    element("p", [...career.package_items, `${career.package_gold} GP`].join(" · ")));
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
      cards: alphabetical(skills).map(skill => {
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
    value, detail: kind === "raise_stat" ? `${catalog.stats[value]} ${state.characteristics[value]} → ${state.characteristics[value] + 1}`
      : kind === "exchange" ? skillDetail(value)
      : kind === "reduce" ? `Level ${state.skills[value]} → ${state.skills[value] - 1}`
      : kind === "resolve" ? (scene?.choices[value] || []).map(changesText).join(" · ") : "",
  }))}];
}

function renderControls() {
  controls.replaceChildren();
  const {state, actions, scene, derived} = character;
  if (state.phase === "career") {
    for (const career of catalog.careers) {
      const card = element("article", undefined, "decision-card");
      card.append(element("h3", career.name), careerPreview(career));
      if (actions.enter?.includes(career.name)) card.append(decisionButton("Enter career", () =>
        submit({kind: "enter", value: career.name})));
      controls.append(card);
    }
    return;
  }
  if (state.phase === "benefits") {
    controls.append(benefitPreview(catalog.careers.find(career => career.id === state.career)));
    if (state.exchanged.length) controls.append(element("p", `Already improved with a benefit: ${alphabetical(state.exchanged).join(", ")}.`));
    if (state.package) controls.append(element("p", "The equipment package has already been purchased."));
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
    byId("explanation").textContent = "Start at age 14, then guide a human Barbarian through training, events and retirement.";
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
    title = "Aging";
    description = state.pending?.prompt || (scene.step ? "Starting in term four, aging follows the career event."
      : "Review the result before continuing.");
  } else if (scene?.kind === "benefit") {
    title = "Benefit reward";
    description = state.pending?.prompt || "Review your reward before spending another benefit or choosing traits.";
  } else if (state.phase === "continue") {
    title = "Term complete";
    const earned = state.ledger.filter(row => row.term === state.terms.length)
      .reduce((total, row) => total + row.delta, 0);
    description = `Age ${state.age} · ${sign(earned)} benefit balance change this term · ${derived.benefits} available. ` +
      (state.forced ? "Your character must retire." : actions.continue ? phases.continue[1] : "You have reached the term limit.");
    const highlights = [];
    for (const entry of state.log.filter(entry => entry.term === state.terms.length)) {
      const event = character.narrative[entry.id];
      if (event) highlights.push(`${event.title} · ${event.description}`);
      else if (/increased to|raised .* to|^Gained |^Lost |^Aging has no effect|^Aging reduced|^Survived/.test(entry.text)) {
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
