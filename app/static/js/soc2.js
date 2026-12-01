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

const phases = {
  generate: ["Generate characteristics", "Roll six pairs of dice. You choose where each total goes."],
  assign: ["Assign characteristics", "Assign the scores to Strength, Dexterity, Endurance, Intelligence, Education and Social Standing. Changing a score swaps it with another characteristic."],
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
      useCharacter(await api(`/characters/${id}/actions`, retry.command));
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

function renderSummary() {
  const panel = byId("summary");
  panel.replaceChildren();
  if (!character) return;
  const {state, derived} = character;
  panel.append(element("h3", state.name), element("p", [
    `Age ${state.age}`, state.background, derived.career_name,
  ].filter(Boolean).join(" · ")));
  const stats = element("div", undefined, "sheet-stats");
  for (const stat of STATS) {
    if (stat in state.characteristics) {
      const dm = derived.modifiers[stat];
      stats.append(element("span", `${stat} ${state.characteristics[stat]} (${dm >= 0 ? "+" : ""}${dm})`));
    }
  }
  panel.append(stats);
  if (Object.keys(state.characteristics).length) {
    panel.append(element("p", `Stamina ${derived.stamina} · Lifeblood ${derived.lifeblood}`));
  }
  panel.append(element("p", `${state.gold} GP · ${derived.benefits} benefits available`));
  addList(panel, "Career history", state.terms.map(term => `Term ${term.number} · ages ${term.start_age}–${term.end_age}`));
  addList(panel, "Skills", Object.entries(state.skills).sort(([a], [b]) => a.localeCompare(b))
    .map(([skill, level]) => `${skill} ${level}`));
  addList(panel, "Traits", state.traits);
  addList(panel, "Equipment, relationships, languages and injuries", state.assets.map(reward =>
    reward.count === 1 ? reward.label : `${reward.label} × ${reward.count}`));
  if (state.phase === "done" || state.phase === "dead") {
    panel.append(element("p", `${character.ruleset} · Save v${character.schema_version} · ${character.data_version}`));
  }
}

function rollText(entry) {
  const dm = entry.modifier ? ` ${entry.modifier > 0 ? "+" : "−"} ${Math.abs(entry.modifier)}` : "";
  const result = entry.success === null ? "" : entry.success ? " · passed" : " · failed";
  return `${entry.dice.join(" + ")}${dm} = ${entry.total}${entry.target ? ` vs ${entry.target}` : ""}${result}`;
}

function renderLog() {
  const history = byId("history");
  const lastRoll = byId("last-roll");
  history.replaceChildren();
  lastRoll.replaceChildren();
  if (!character) return;
  const log = character.state.log;
  for (const entry of log) {
    history.append(element("li", `${entry.term ? `Term ${entry.term} · ` : ""}${entry.text}${entry.dice.length ? ` · ${rollText(entry)}` : ""}`));
  }
  history.parentElement.scrollTop = history.parentElement.scrollHeight;
  const last = log.findLast(entry => entry.dice.length);
  if (last) lastRoll.append(element("p", `${last.text} · ${rollText(last)}`, "roll-readout"));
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

function actionForm(kind, values) {
  const form = element("form");
  const button = element("button", labels[kind], "btn primary");
  button.type = "submit";
  let payload = () => ({kind});
  if (kind === "assign") {
    const sorted = [...character.state.scores].sort((a, b) => a - b);
    const selects = STATS.map((stat, index) => {
      const select = selection([...new Set(sorted)]);
      select.value = sorted[index];
      select.dataset.previous = select.value;
      field(form, stat, select);
      return select;
    });
    for (const select of selects) {
      select.addEventListener("change", () => {
        const other = selects.find(candidate => candidate !== select && candidate.value === select.value);
        if (other && select.value !== select.dataset.previous) {
          other.value = other.dataset.previous = select.dataset.previous;
        }
        select.dataset.previous = select.value;
      });
    }
    payload = () => ({kind, scores: selects.map(select => Number(select.value))});
  } else if (values.length) {
    const select = selection(values);
    field(form, kind === "resolve" ? "Outcome" : labels[kind], select);
    payload = () => ({kind, value: select.value,
      ...(kind === "resolve" ? {choice_id: character.state.pending.id} : {})});
  }
  form.append(button);
  form.addEventListener("submit", event => {
    event.preventDefault();
    submit(payload());
  });
  controls.append(form);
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
  field(form, "Optional: level 3 skill cap", cap);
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
  if (!character) {
    byId("phase-title").textContent = "Create a character";
    byId("explanation").textContent = "Start at age 14, then guide a human Barbarian through training, events and retirement.";
    creationForm();
    return;
  }
  const {state, actions, derived} = character;
  const [title, description] = phases[state.phase];
  byId("phase-title").textContent = title;
  const details = {
    assign: ` Available scores: ${state.scores.join(", ")}.`,
    train: ` Picks remaining: ${state.picks}.`,
    resolve: ` ${state.pending?.prompt || ""}`,
    continue: actions.continue ? "" : " You have reached the term limit.",
    traits: ` Skill levels: ${derived.skill_total}/${derived.skill_budget}. Traits: ${state.traits.length}/${derived.trait_allowance}.`,
  };
  byId("explanation").textContent = description + (details[state.phase] || "");
  for (const [kind, values] of Object.entries(actions)) actionForm(kind, values);
}

byId("new-character").addEventListener("click", () => {
  if (busy) return;
  character = retry = null;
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
  link.download = "soc2-character.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}));

renderLibrary();
render();
resume(localStorage.getItem(ACTIVE));
