"use strict";

const API = "/api/soc2";
const ACTIVE = "soc2-browser-active";
const CREATION_DRAFT = "soc2-creation-draft";
const CHARACTER_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const STATS = ["STR", "DEX", "END", "INT", "EDU", "SOC"];
const byId = id => document.getElementById(id);
let character = null;
let busy = false;
let retry = null;
const notice = byId("notice");
const controls = byId("controls");
const catalog = JSON.parse(byId("soc2-catalog").textContent);
let creationDraft = readCreationDraft();
const drafts = new Map();
let assigned = [];
let pickedStat = null;
let swapFeedback = "";
const sign = number => number >= 0 ? `+${number}` : `−${Math.abs(number)}`;
const counted = (count, singular, plural = singular + "s") => `${count} ${count === 1 ? singular : plural}`;
const alphabetical = values => [...values].sort((a, b) => a.localeCompare(b));
const careerTitle = id => catalog.careers.find(career => career.id === id)?.name;
const fullTraits = () => ["human-4", "human-5", "human-6", "species-1"].includes(character.data_version);

const phases = {
  species_bonus: ["Roll species adjustments", "Roll one separate d6 each for Centaur Strength and Endurance. The results apply after you assign the base characteristics."],
  generate: ["Generate characteristics", "Roll six pairs of dice. You choose where each total goes."],
  assign: ["Assign characteristics", "Assign the scores to Strength, Dexterity, Endurance, Intelligence, Education and Social Standing. Select two characteristic cards to swap their scores."],
  background: ["Choose a background", "Select a place or upbringing and one associated skill at level 1."],
  career: ["Choose a career", "Select a career to preview its training, benefits, and entry requirements. Confirm to start your first term."],
  service: ["Choose a Service skill", "Your Service skills start at least at level 0. Choose one below level 1 to improve."],
  train: ["Train for this term", "Each pick raises one skill by a level. You can spend one pick per term to raise a characteristic instead. Advanced Education requires EDU 8 or higher."],
  event: ["Roll a career event", "One event happens each term. Resolve its choices before completing the term."],
  switch_service: ["New career Service skill", "Gain one Service skill at level 0. Your existing skills and total terms carry forward."],
  campaign: ["Campaign skill package", "Choose one package skill at level 1 or skip the package."],
  resolve: ["Resolve a choice", "Your roll is saved. Choose how to resolve the outcome."],
  continue: ["Continue or retire", "Another term brings training, another event and a benefit. Starting in term four, every completed term also brings an aging check."],
  benefits: ["Spend retirement benefits", "Each roll, skill exchange, or equipment package costs one benefit."],
  traits: ["Finalize your character", "Total skill levels may not exceed INT plus EDU. If needed, choose which skills to reduce. Then select eligible traits."],
  done: ["Character complete", "Review your final sheet and export a portable JSON save."],
  dead: ["The lifepath has ended", "Your character died in an aging crisis. You can keep or export their history."],
};
const labels = {
  roll_species: "Roll Centaur adjustments", roll_stats: "Roll characteristics", assign: "Confirm characteristics", background: "Confirm background",
  enter: "Enter career", service: "Train Service skill", train: "Improve skill",
  raise_stat: "Improve characteristic", event: "Roll career event", resolve: "Confirm choice",
  continue: "Start another term", retire: "Retire", gold: "Roll gold",
  material: "Roll material benefit", exchange: "Exchange benefit for a skill",
  package: "Buy equipment package", reduce: "Reduce skill by one",
  roll_service: "Roll initial Service skill", roll_training: "Roll training",
  switch: "Switch career", switch_service: "Gain Service skill", roll_switch_service: "Roll new career Service skill",
  campaign_package: "Choose package", campaign_skill: "Gain package skill",
  skip_campaign: "Skip campaign package",
  finalize: "Finish character", back_to_stats: "Return to characteristic assignment", spell: "Learn selected spell",
};

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function library() {
  return Object.fromEntries([...saveIndex.values()].map(row => [
    row.id, row.name + (row.status === "deceased" ? " (deceased)" : ""),
  ]));
}

function activeBrowserSave() {
  try { return localStorage.getItem(ACTIVE); }
  catch { return null; }
}

function setActiveBrowserSave(id) {
  try {
    if (id) localStorage.setItem(ACTIVE, id);
    else localStorage.removeItem(ACTIVE);
  } catch {
    return false;
  }
  return true;
}

function renderLibrary() {
  const select = byId("saved-character");
  select.replaceChildren(new Option("Choose a saved character", ""));
  const saves = Object.entries(library()).sort((a, b) => a[1].localeCompare(b[1]));
  for (const [id, name] of saves) select.add(new Option(name, id));
  select.value = character?.id || "";
}

function clearCharacter() {
  character = retry = null;
  drafts.clear();
  assigned = [];
  pickedStat = null;
  swapFeedback = "";
  renderLibrary();
  render();
}

function clearSaveDrafts(id) {
  volatileSpellDrafts.delete(id);
  forgetTraitDraft(id);
  try {
    localStorage.removeItem(draftStorageKey(id));
    sessionStorage.removeItem(assignmentDraftKey(id));
  } catch { /* Optional drafts may be unavailable. */ }
}

function stageKey(game) {
  if (!game) return "";
  const {state, scene} = game;
  const finalStep = state.phase === "traits"
    ? Object.keys(game.actions).join(",") : "";
  return [game.id, state.phase, state.species, scene?.kind, scene?.first_entry, finalStep].join("/");
}

function resetStagePosition() {
  const heading = byId("phase-title");
  heading.closest(".stage").scrollTop = 0;
  if (matchMedia("(max-width: 840px)").matches) heading.scrollIntoView({block: "start"});
}

function useCharacter(data) {
  const previousStage = stageKey(character);
  const changedCharacter = character?.id !== data.id;
  if (changedCharacter) {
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
  const activeStored = setActiveBrowserSave(data.id);
  renderLibrary();
  render(changedCharacter);
  if (previousStage !== stageKey(character)) resetStagePosition();
  notice.textContent = activeStored ? "Progress saved in this browser."
    : "Character saved in this browser. Select it under Resume after reloading.";
}

async function api(path, payload, method = "POST") {
  if (globalThis.fantasyRules) {
    if (method !== "POST" || !path.startsWith("/local/")) throw new Error("Unsupported browser operation.");
    return globalThis.fantasyRules.request(path.slice("/local/".length), payload);
  }
  const response = await fetch(API + path, payload === undefined ? {} : {
    method, headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload),
  }).catch(() => {
    throw new Error("The server could not be reached. Your saved progress is still in this browser. Try again.");
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const error = new Error(typeof body.detail === "string" ? body.detail : "The request was rejected.");
    error.status = response.status;
    throw error;
  }
  if (response.status !== 204) return response.json().catch(() => {
    throw new Error("The server did not return valid JSON. Your browser save was kept.");
  });
}

async function perform(operation, status = notice) {
  if (busy) return;
  busy = true;
  const buttons = [...document.querySelectorAll("button:not(:disabled), .spell-card input:not(:disabled), .trait-grid input:not(:disabled), #saved-character, #import-character")];
  buttons.forEach(button => button.disabled = true);
  try { await operation(); }
  catch (error) { status.textContent = error.message; }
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
  if (busy || !character) return;
  const {id, revision} = character;
  const signature = JSON.stringify([id, revision, action]);
  if (retry?.signature !== signature) {
    retry = {signature, command: {action_id: actionId(), revision, action}};
  }
  return perform(async () => {
    try {
      const updated = await applyBrowserCommand(id, retry.command);
      if (!Object.hasOwn(library(), id) || character?.id !== id) return;
      drafts.delete(action.kind);
      if (action.kind === "change_species") {
        drafts.delete("species-picker-open");
        drafts.delete("career");
        pickedStat = null;
        swapFeedback = "";
      }
      if (action.kind === "assign") sessionStorage.removeItem(assignmentDraftKey(id));
      if (["gold", "material", "package", "exchange"].includes(action.kind)) {
        drafts.delete("benefit-menu");
        drafts.delete(`bonus-${action.kind}`);
      }
      if (["continue", "switch", "retire"].includes(action.kind)) {
        drafts.delete("switch-preview");
        drafts.delete("switch-career");
      }
      if (action.kind === "change_campaign") {
        drafts.delete("campaign_skill");
        drafts.delete("campaign_package");
      }
      if (["traits_batch", "defer_traits"].includes(action.kind)) forgetTraitDraft(id);
      if (action.kind === "benefit_career") {
        drafts.delete("exchange");
        drafts.delete("benefit-menu");
        drafts.delete("bonus-gold");
        drafts.delete("bonus-material");
      }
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
        if (await loadCharacter(id)) {
          notice.textContent = "This character changed in another request. Current progress loaded.";
        }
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

const inventorySections = [
  "Equipment", "Magical items and potions", "Material allowances", "Familiars and retainers",
  "Relationships", "Languages", "Injuries", "Referee notes",
];

function assetEditor(asset, slot, container) {
  const note = asset.notes[slot];
  const key = `edit:asset:${asset.id}:${slot}`;
  if (note?.description) container.append(element("p", note.description));
  container.append(detailForm(key, note?.name || "", (value, text) =>
    submit({kind: "annotate", asset_id: asset.id, slot, value, description: text}),
  {description: note?.description, extended: true}));
}

function renderAssets(panel, state, popover = false) {
  for (const category of inventorySections) {
    const assets = state.assets.filter(asset => character.asset_categories[asset.id] === category);
    if (!assets.length) continue;
    const items = [];
    const deferred = [];
    for (const asset of assets) {
      const slots = character.annotation_slots[asset.id];
      const reward = character.reward_references[asset.id];
      const label = asset.label.replace(/^Potion: /, "");
      const allowance = startingAllowanceTitle(asset);
      const language = {Language: "Event-granted language", "Additional language": "EDU-based additional language"}[label];
      const displayLabel = language || label;
      if (label.startsWith("Referee review: remaining trait selection")) {
        deferred.push(asset);
        continue;
      }
      const budget = label.endsWith(" budget (GP)");
      for (let slot = 1; slot <= (slots || 1); slot++) {
        const note = asset.notes[slot];
        const title = allowance || (budget ? `${label.replace(" (GP)", "")}: ${asset.count} GP`
          : slots && slots > 1 ? `${displayLabel} ${slot}`
          : asset.count > 1 ? `${displayLabel} × ${asset.count}` : displayLabel);
        const text = note?.name ? `${note.name} · ${title}` : title;
        if (slots || reward || note?.description) {
          const key = `edit:asset:${asset.id}:${slot}`;
          const details = referenceDetails(text, reward?.description, reward?.pages, [], {
            popover, extraContent: slots ? container => assetEditor(asset, slot, container) : null,
          });
          if (!popover) details.open = drafts.has(key) || drafts.has(key + ":notes");
          items.push(details);
        } else {
          items.push(element("p", text, "inventory-item"));
        }
      }
    }
    if (deferred.length) {
      const total = deferred.reduce((sum, asset) => sum + asset.count, 0);
      const title = `${counted(total, "remaining trait selection")} — referee review required`;
      items.push(referenceDetails(title, "", "", [], {
        popover, extraContent: container => {
          let index = 0;
          for (const asset of deferred) {
            for (let slot = 1; slot <= asset.count; slot++) {
              const note = asset.notes[slot];
              const details = element("details");
              details.append(element("summary", note?.name || `Selection ${++index}`));
              if (note?.name) index++;
              const reason = asset.label.match(/\((.*)\)$/)?.[1];
              assetEditor(asset, slot, details);
              if (reason) details.append(element("p", reason));
              container.append(details);
            }
          }
        },
      }));
    }
    renderReferences(panel, category, items);
  }
}

function startingAllowanceTitle(asset) {
  const match = asset.label.match(/^(.+) equipment package budget \(GP\)$/);
  return match ? `${match[1]} starting equipment allowance · ${asset.count} GP` : null;
}

function renderReferences(panel, title, entries) {
  if (!entries.length) return;
  const section = element("section", undefined, "sheet-section");
  section.append(element("h3", title), ...entries);
  panel.append(section);
}

function careerHistory() {
  const {state, scene, career_balances: balances} = character;
  const active = ["service", "switch_service", "train", "event", "continue"].includes(state.phase)
    || ["event", "aging"].includes(scene?.kind);
  const history = new Map();
  function get(id) {
    if (!history.has(id)) history.set(id, {
      name: careerTitle(id), terms: 0, years: 0, balance: balances[id] ?? character.derived.benefits,
      active: active && id === state.career,
    });
    return history.get(id);
  }
  for (const term of state.terms) {
    const item = get(term.career || state.career);
    item.terms++;
    item.years += term.end_age - term.start_age;
  }
  if (state.career) get(state.career);
  return history;
}

function timeline() {
  const {state, scene} = character;
  const rows = state.terms.map(term =>
    `${careerTitle(term.career || state.career)} · Term ${term.number} · Ages ${term.start_age}–${term.end_age}`);
  if (state.career && (["service", "switch_service", "train", "event"].includes(state.phase) || scene?.kind === "event")) {
    const start = state.age - state.term_age_advance;
    const ages = state.options.term_length === "fixed" ? `Ages ${start}–${state.age + 4}` : `Started at age ${start}`;
    rows.push(`${careerTitle(state.career)} · Term ${state.terms.length + 1} in progress · ${ages}`);
  }
  return rows;
}

function rankReference(id, rank) {
  const info = character.rank_details[id];
  const title = `${careerTitle(id)} · ${rank.title}`;
  const fields = [
    ["Base rank", rank.base],
    ["Rank modifier roll", `${info.dice.join(" + ")} = ${info.total}`],
    ["Modifier applied", sign(rank.modifier)],
    ["Skill exchange promotions", String(rank.promotions)],
    ["Final rank", rank.title],
    ["Printed rank limits", info.bounded ? "Result constrained to the table bounds" : "Result within table bounds"],
  ];
  const button = detailPopover(title, panel => panel.append(detailMetadata(fields), sourceExcerpt("33–35")),
    `${rank.title} · Rank details`);
  button.setAttribute("aria-label", `${rank.title} · Rank details`);
  return button;
}

function overview(panel, state, derived) {
  panel.append(element("h3", state.name), element("p", [
    state.species === "revenant" && !state.species_transformed ? "Revenant (pre-transformation)" : catalog.species[state.species].name,
    `Age ${state.age}`, state.species === "human" ? state.background : "", [...careerHistory().values()].map(item => item.name).join(" / "),
  ].filter(Boolean).join(" · ")));
  const stats = element("div", undefined, "sheet-stats");
  for (const stat of STATS) {
    if (stat in state.characteristics) {
      stats.append(element("span", `${stat} ${state.characteristics[stat]} (${sign(derived.modifiers[stat])})`));
    }
  }
  if (stats.children.length) {
    panel.append(stats, element("p", `Stamina ${derived.stamina} · Lifeblood ${derived.lifeblood}`));
  }
  panel.append(element("p", `${state.gold} GP`));
}

function dwarvenSpellNotice(state) {
  if (state.species !== "dwarf" || (!state.spell_rewards && !state.known_spells.length)) return null;
  const note = element("p");
  note.append(element("strong", "Dwarven spellcasting. "),
    "This character can know spells and cannot acquire Sorcery. Ask the referee how these spells may be used in play.");
  return note;
}

function renderAbilities(panel, state, derived, popover = false) {
  const species = catalog.species[state.species];
  if (species.abilities.length) {
    const entries = species.after_retirement && !state.species_transformed
      ? [element("p", "Revenant abilities take effect after retirement spending.")]
      : species.abilities.map(ability => referenceDetails(ability.name, ability.description, species.page, [], {popover}));
    if (Object.keys(derived.species_adjustments).length && character.initial_assignment) {
      entries.unshift(element("p", "Starting scores · " + STATS.filter(key => derived.species_adjustments[key]).map(key =>
        `${key} ${character.initial_assignment[STATS.indexOf(key)]} ${sign(derived.species_adjustments[key])} → ${effectiveScore(key, character.initial_assignment[STATS.indexOf(key)])}`).join(" · ")));
    }
    if (state.species_transformed) {
      const changes = revenantChanges().map(transition).filter(Boolean);
      if (changes.length) entries.unshift(element("p", `Transformation after mustering out · ${changes.join(" · ")}`));
    }
    if (state.corruption) entries.push(element("p", `Corruption ${state.corruption}`));
    renderReferences(panel, "Species abilities", entries);
  }
  renderReferences(panel, "Skills", alphabetical(Object.keys(state.skills)).map(skill =>
    skillReference(skill, `${skill} ${state.skills[skill]}`, popover)));
  const traitCount = new Map();
  renderReferences(panel, "Traits", alphabetical(state.traits).map(trait => {
    const ref = catalog.trait_reference[trait];
    const index = traitCount.get(trait) || 0;
    traitCount.set(trait, index + 1);
    const detail = state.trait_details[trait]?.[index];
    return referenceDetails(detail ? `${trait} · ${detail}` : trait, ref.description, ref.page, [], {popover});
  }));
  const spells = alphabetical(state.known_spells);
  if (derived.spell_allowance || state.spell_rewards) {
    const spellStatus = element("p", `Known ${spells.length}/${derived.spell_allowance} · ${counted(state.spell_rewards, "additional spell")}`);
    const entries = [spellStatus, ...spells.map(name => spellDetails(name, {popover}))];
    const notice = dwarvenSpellNotice(state);
    if (notice) entries.unshift(notice);
    renderReferences(panel, "Known spells", entries);
  }
}

function renderSummary() {
  const panel = byId("summary");
  panel.replaceChildren();
  if (!character) return;
  const {state, derived} = character;
  overview(panel, state, derived);
  const rename = element("details");
  rename.open = drafts.has("edit:name");
  rename.append(element("summary", "Edit character name"),
    detailForm("edit:name", state.name, value => submit({kind: "rename", value})));
  panel.append(rename, element("p", state.phase === "dead"
    ? `Deceased · ${counted(derived.benefits, "unclaimed benefit")}`
    : `${counted(derived.benefits, "benefit")} available`));
  const history = careerHistory();
  if (history.size > 1) {
    addList(panel, "Careers", [...history.values()].map(item =>
      `${item.name}${item.active ? " (active career)" : ""} · ${counted(item.terms, "completed term")} · ${counted(item.balance, "benefit")}`));
  }
  addList(panel, "Career history", timeline());
  const settings = element("details");
  settings.append(element("summary", "Generation settings used"), settingsReview(state.options, {
    legacy: !["human-5", "human-6", "species-1"].includes(character.data_version),
    speciesProfile: character.data_version === "species-1",
    unrestrictedPoints: character.data_version === "human-5",
  }));
  panel.append(settings);
  renderAbilities(panel, state, derived);
  renderAssets(panel, state);
}

function rollText(entry) {
  const faces = entry.advantage ? [...entry.dice].sort((a, b) => b - a).slice(0, 2) : entry.dice;
  const source = entry.advantage ? `Advantage (${entry.dice.join(", ")}) · ` : "";
  const formula = source + faces.join(" + ") +
    (entry.modifier ? ` ${entry.modifier > 0 ? "+" : "−"} ${Math.abs(entry.modifier)}` : "");
  const dice = entry.dice.length === 1 && !entry.modifier ? formula : `${formula} = ${entry.total}`;
  if (entry.target === null) return dice;
  const effect = entry.total - entry.target;
  const result = `${dice} vs. ${entry.target}`;
  if (entry.text === "Injury check") {
    const severity = effect <= -6 ? "Severe lasting injury"
      : effect <= -2 ? "Characteristic loss" : effect === -1 ? "Selected characteristic loss"
      : effect === 0 ? "Lasting minor injury" : effect <= 5 ? "Scarring" : "No permanent effects";
    return `${result} · Effect ${sign(effect)} · ${severity}`;
  }
  return `${result} · ${entry.success ? "Success" : "Failure"} (Effect ${sign(effect)})`;
}

function skillOutcome(line) {
  const match = line?.match(/^(.+) increased to (\d+)\.$/);
  if (!match || !(match[1] in catalog.skills)) return null;
  const level = Number(match[2]);
  return {key: match[1], text: `${match[1]} ${level === 1 ? "1" : `${level - 1} → ${level}`}`};
}

function pluralizeBenefits(text) {
  return text.replace(/(\d+) (benefit roll|benefit)\(s\)/g, (_, count, label) => counted(Number(count), label));
}

const injuryOutcomes = new Map([
  ["Gained Hand lost.", "Lost a hand."],
  ["Gained Eye lost.", "Lost an eye."],
  ["Gained Foot lost.", "Lost a foot."],
  ["Gained Finger lost.", "Lost a finger."],
  ["Gained Teeth lost.", "Lost teeth."],
  ["Gained Severe scars.", "Was left with severe scars."],
  ["Gained Visible scars.", "Was left with visible scars."],
  ["Gained Physical injury.", "Suffered a physical injury."],
]);

function displayOutcome(line) {
  if (injuryOutcomes.has(line)) return injuryOutcomes.get(line);
  return pluralizeBenefits(line).replace("Gained Potion: ", "Gained ")
    .replace(/^Chose language\./, "Chose Language.")
    .replace(/^Gained one additional known spell.*$/, "Gained 1 additional known spell.")
    .replace(/^Received a (\w+) allowance of (\d+) GP\.$/, (_, kind, amount) =>
      `Gained ${amount} GP ${kind[0].toUpperCase()}${kind.slice(1)} allowance.`);
}

function transition(entry) {
  const change = character.history_details?.[entry.id];
  return change?.key ? `${change.key} ${change.before} → ${change.after}` : null;
}

function careerPrefix(entry) {
  const name = careerTitle(entry.career);
  return name ? name + " " : "";
}

function trainingResult(entry, next) {
  const match = entry.text.match(/^(Initial Service|Service|Specialist|Advanced Education) training$|^(New career Service) skill$/);
  if (!match || !entry.dice.length || !next) return null;
  const label = match[1] || match[2];
  const reward = skillOutcome(next.text);
  const gain = next.text.match(/^New career Service skill: (.+) 0\.$/);
  const retry = next.text.match(/^You already know (.+)\. Roll again|^(.+) already has level 1\.|^(.+) is at the skill cap\.|^(.+) is unavailable to this species\./);
  const outcome = reward ? `${reward.text.includes("→") ? "" : "Gained "}${reward.text}`
    : gain ? `Gained ${gain[1]} 0`
    : retry ? `${retry[1] || retry[2] || retry[3] || retry[4]} ${retry[4] ? "unavailable to this species"
      : retry[3] ? "at the skill cap" : "already known"} — reroll` : null;
  return outcome ? `${label} roll ${entry.dice[0]} · ${outcome}` : null;
}

function isCareerSwitch(entry) {
  return entry.text.startsWith("Switched to ");
}

function logTermNumber(entry) {
  // The switch is journaled at the end of the prior term, before the new term begins.
  return entry.term + Number(isCareerSwitch(entry));
}

const revenantReturn = "Returned as a Revenant after mustering out.";

function revenantChanges(entries = character.state.log) {
  const index = entries.findIndex(entry => entry.text === revenantReturn);
  if (index < 2) return [];
  return entries.slice(index - 2, index);
}

function logHighlights(entries, {scene = false} = {}) {
  const results = [];
  const lastReset = entries.findLastIndex(entry => entry.text.startsWith("Returned to characteristic assignment"));
  const lastBackground = entries.findLastIndex(entry => entry.text.startsWith("Background:"));
  const lastSpecies = entries.findLastIndex(entry => entry.text.startsWith("Species selected:"));
  const lastAssignment = entries.findLastIndex(entry => entry.text === "Assigned characteristics.");
  const adjustments = STATS.filter(key => Object.hasOwn(character.derived.species_adjustments, key))
    .map(key => `${key} ${sign(character.derived.species_adjustments[key])}`);
  const transformation = revenantChanges(entries);
  let eventTitle;
  for (let i = 0; i < entries.length; i++) {
    const entry = entries[i];
    const line = entry.text;
    const next = entries[i + 1];
    const reward = skillOutcome(line);
    const training = trainingResult(entry, next);
    const spentRoll = ["Gold roll", "Material roll"].includes(line);
    const event = character.narrative[entry.id];
    let text = line;
    if (line.startsWith("Species selected:")) {
      if (i === lastSpecies) {
        const species = character.state.species;
        results.push({entry, text: `Species: ${catalog.species[species].name}.`});
        if (species === "centaur" && lastAssignment <= Math.max(lastSpecies, lastReset)
            && Object.hasOwn(character.derived.species_adjustments, "STR")) {
          const {STR, END} = character.derived.species_adjustments;
          results.push({entry, text: `Centaur adjustment rolls · STR ${sign(STR)} · END ${sign(END)}.`});
        }
      }
      continue;
    }
    if (/^Centaur (STR|END) adjustment$/.test(line)) continue;
    if (i <= lastReset && !entry.dice.length) continue;
    if (line.includes(" starting adjustments:") || transformation.includes(entry)) continue;
    if (line === "Assigned characteristics." && i !== lastAssignment) continue;
    if (!entry.term && i === lastBackground && skillOutcome(next?.text)) {
      text = `${line} Gained ${skillOutcome(next.text).text}.`;
      i++;
    } else if (training) {
      text = training;
      i++;
    } else if (line === "Term length") {
      const mode = character.state.options.term_length === "d6" ? "1d6" : "2d3";
      text = `Term length (${mode}) · ${rollText(entry)} ${entry.total === 1 ? "year" : "years"}`;
    } else if (isCareerSwitch(entry)) {
      const priorCareer = careerTitle(character.state.terms[entry.term - 1]?.career);
      if (priorCareer) text = line.replace("Switched to ", `Switched from ${priorCareer} to `);
    } else if (line.startsWith("Career switch cost")) {
      const fallback = line.includes("old career had no benefits");
      text = `Career switch cost · ${careerPrefix(entry)}−1 benefit${fallback ? " (old career had no benefits left)" : ""}.`;
    } else if (line.endsWith(" rank modifier") && next?.text.startsWith(line.replace(" modifier", ":"))) {
      const career = catalog.careers.find(career => line === `${career.name} rank modifier`);
      const rank = character.state.ranks[career.id];
      text = `${career.name} rank · ${rollText(entry)} (${sign(rank.modifier)}) · ${rank.title}.`;
      i++;
    } else if (line.startsWith("Selected the ") && line.endsWith(" campaign package.") && skillOutcome(next?.text)) {
      const name = line.slice("Selected the ".length, -" campaign package.".length);
      const skill = skillOutcome(next.text).key;
      const prior = character.history_details[next.id]?.prior_skill ?? "Untrained";
      text = `${name} campaign package · ${skill} ${prior} → 1.`;
      i++;
    } else if (line === "Assigned characteristics." && character.initial_assignment) {
      text = `Assigned base characteristics · ${STATS.map((key, index) => `${key} ${character.initial_assignment[index]}`).join(" · ")}.`;
      if (adjustments.length) {
        results.push({entry, text});
        text = `${catalog.species[character.state.species].name} adjustments · ${adjustments.join(" · ")}.`;
      }
    } else if (line === revenantReturn) {
      const changes = transformation.map(transition).filter(Boolean);
      if (changes.length) text = `${line.slice(0, -1)} · ${changes.join(" · ")}.`;
    } else if (/^Chose language\.$/i.test(line) && next?.text === "Gained Language.") {
      text = `${eventTitle ? eventTitle + " · " : ""}Gained an additional language.`;
      i++;
    } else if (line === "Gained Language.") {
      text = `${eventTitle ? eventTitle + " · " : ""}Gained an additional language.`;
    } else if (line.startsWith("Saved a spell draft") || (!entry.dice.length &&
        (line.endsWith("?") || /^Choose |^Roll .*to /.test(line)))) {
      continue;
    } else if (event) {
      eventTitle = event.title;
      if (next?.text === event.title) i++;
      if (scene) continue;
      text = `${event.table} event · ${rollText(entry)} · ${event.title}`;
    } else if (line.startsWith("Spent on exchange") && skillOutcome(next?.text)) {
      text = entry.career ? `${careerPrefix(entry)}benefit exchange · ${skillOutcome(next.text).text}.`
        : `Exchanged 1 benefit · ${skillOutcome(next.text).text}.`;
      i++;
    } else if (line.startsWith("Spent on package")) {
      const coins = [];
      let allowance = null;
      let packageEnded = false;
      while (entries[i + 1]) {
        const item = entries[i + 1].text;
        const budget = item.match(/^Gained (\d+) × .*equipment package budget/);
        if (budget) {
          allowance = budget[1];
          packageEnded = true;
        } else if (item.startsWith("Equipment package includes ")) {
          packageEnded = true;
          const coin = item.slice("Equipment package includes ".length, -1);
          if (!/^0 /.test(coin)) coins.push(coin);
        } else if (packageEnded || !item.startsWith("Gained ")) {
          break;
        }
        i++;
      }
      const career = careerTitle(entry.career) || character.derived.career_name;
      text = allowance ? `${career} starting equipment allowance · ${allowance} GP for referee-approved gear and remaining coins.`
        : `Purchased ${career} equipment package${coins.length ? `, including ${coins.join(", ")}` : ""}.`;
    } else if (line.startsWith("Spent on ") && next?.dice.length) {
      continue;
    } else if ((line === "Potion tens" || line === "Familiar group") &&
        next?.text === (line === "Potion tens" ? "Potion units" : "Familiar result")) {
      const potion = line === "Potion tens";
      const faces = `${entry.total}, ${next.total}`;
      text = potion ? `Potion table · D66 (${faces}) = ${10 * entry.total + next.total}`
        : `Familiar table · Group ${entry.total}, result ${next.total}`;
      i++;
      if (entries[i + 1]?.text.startsWith(potion ? "Gained Potion: " : "Gained Familiar: ")) {
        text += ` · ${displayOutcome(entries[++i].text)}`;
      }
    } else if (spentRoll) {
      const source = careerPrefix(entry);
      text = source ? `${source}${line.toLowerCase()} ${rollText(entry)}` : `${line} · ${rollText(entry)}`;
      if (next && !next.dice.length && /^(?:Gained |Received |\w+ budget increased |[A-Z]{3} increased )/.test(next.text)) {
        text += ` · ${transition(next) || displayOutcome(next.text)}`;
        i++;
      }
    } else if (line === "Permanent injury detail" && injuryOutcomes.has(next?.text)) {
      const outcome = next.text.slice("Gained ".length, -1);
      text = `Permanent injury roll ${entry.total} · ${outcome}.`;
      i++;
    } else if (line === "Gained Physical injury." &&
               (next?.text.startsWith("Injury reduced ") || entries[i + 2]?.text.startsWith("Injury reduced "))) {
      continue;
    } else if (entry.dice.length) {
      text = `${line} · ${rollText(entry)}`;
      const avoided = character.history_details?.[entry.id]?.avoidance;
      if (!scene && avoided) text += ` · Avoided ${avoided}.`;
    } else if (next?.dice.length && next.target !== null &&
        line === `Chose ${next.text.replace(/ check$/, "")}.` && next.text.endsWith(" check")) {
      continue;
    } else if (line === "Chose Refuse." && eventTitle === "Duel" && next?.text.startsWith("SOC is now ") && transition(next)) {
      text = `Refused the duel · ${transition(next)}.`;
      i++;
    } else if (/^Chose (STR|DEX|END|INT|EDU|SOC)\./.test(line) &&
        next?.text.startsWith(`Injury reduced ${line.slice(6, 9)} to `)) {
      continue;
    } else if (line.startsWith("Injury reduced ") && transition(entry)) {
      const changes = [transition(entry)];
      while (entries[i + 1]?.term === entry.term && entries[i + 1].text.startsWith("Injury reduced ") &&
             transition(entries[i + 1])) changes.push(transition(entries[++i]));
      text = `Injury reduced ${changes.join(" · ")}.`;
    } else if (line.startsWith("Aging reduced ") && transition(entry)) {
      const changes = [transition(entry)];
      while (entries[i + 1]?.term === entry.term && entries[i + 1].text.startsWith("Aging reduced ") &&
             transition(entries[i + 1])) changes.push(transition(entries[++i]));
      text = `Aging reductions · ${changes.join(", ")}.`;
    } else if (transition(entry)) {
      const prefix = line.startsWith("Training raised ") ? "Training increased "
        : line.startsWith("Injury reduced ") ? "Injury reduced " : "";
      text = `${prefix}${transition(entry)}.`;
    } else if (line === "Selected Spells." && next?.text === "Gained two additional known spells from the Spells trait.") {
      text = "Selected Spells · Gained two additional known spells.";
      i++;
    } else if (line === `Chose ${skillOutcome(next?.text)?.key}.`) {
      text = `Gained ${skillOutcome(next.text).text}.`;
      i++;
    } else if (reward) {
      text = `Gained ${reward.text}.`;
    } else if (["Event adjustment", "All accrued benefits lost", "Gambling winnings", "Gambling loss",
      "Initial career benefit"].some(reason => line.startsWith(reason + ":"))) {
      const amount = Number(line.match(/: ([+-]\d+) benefit/)?.[1] || 0);
      if (!amount) {
        if (line.startsWith("Event adjustment")) text = entry.career
          ? `${careerTitle(entry.career)} had no remaining benefit for the event to take.`
          : "The event had no remaining benefit to take.";
        else continue;
      } else {
        const reason = line.split(":")[0];
        const label = entry.career ? careerPrefix(entry) + reason.toLowerCase() : reason;
        text = `${label} · ${amount > 0 ? "Gained" : "Lost"} ${counted(Math.abs(amount), "benefit")}.`;
      }
    } else if (/^Term \d+ benefit:/.test(line)) {
      text = `Earned 1 ${careerPrefix(entry)}benefit for the term.`;
    } else if (line.startsWith("Earned +1 on ") && entry.career) {
      text = displayOutcome(line.replace("benefit roll(s)", `${careerPrefix(entry)}benefit roll(s)`));
    } else {
      text = displayOutcome(line);
    }
    results.push({entry, text});
  }
  return results;
}

function renderLog(reset = false) {
  const history = byId("history");
  const panel = history.parentElement;
  const follow = reset || panel.scrollHeight - panel.clientHeight - panel.scrollTop < 45;
  const position = panel.scrollTop;
  history.replaceChildren();
  if (!character) return;
  let phase = "Background";
  let previous = "";
  let list;
  for (const {entry, text} of logHighlights(character.state.log)) {
    if (entry.text === "Retired from the career.") phase = "Retirement";
    else if (/^Selected |^Reduced |^Learned |^Completed character creation|remaining trait selection/.test(entry.text)) phase = "Finalization";
    let group = phase;
    if (phase === "Background" && entry.term) {
      const number = logTermNumber(entry);
      const term = character.state.terms[number - 1];
      const start = term?.start_age ?? (character.state.age - character.state.term_age_advance);
      const end = term?.end_age ?? (character.state.options.term_length === "fixed" ? start + 4 : null);
      const age = end === null ? `Age ${start}` : `Ages ${start}–${end}`;
      group = `Career term ${number} · ${careerTitle(term?.career) || character.derived.career_name} · ${age}`;
    }
    if (previous !== group) {
      list = element("ol");
      history.append(element("h3", group), list);
      previous = group;
    }
    list.append(element("li", text));
  }
  panel.scrollTop = follow ? panel.scrollHeight : position;
}

function consequenceList(nodes) {
  const list = element("ul");
  for (const node of nodes) {
    const item = element("li", node.children ? undefined : node.text);
    if (node.children) item.append(element("strong", node.text), consequenceList(node.children));
    list.append(item);
  }
  return list;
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
  if (!scene && state.phase !== "assign") {
    if (["train", "service", "switch_service", "event"].includes(state.phase)) {
      const [roll, result] = state.log.slice(-2);
      const outcome = roll && trainingResult(roll, result);
      if (outcome) rollPanel.append(element("p", outcome, "roll-readout"));
    }
    return;
  }
  const entries = scene ? state.log.slice(scene.first_entry - 1) :
    state.log.filter(entry => entry.text.startsWith("Characteristic roll "));
  for (const event of scene?.events || []) {
    const panel = element("article", undefined, "decision-card event-card");
    panel.append(element("h3", event.title), element("p", event.description));

    context.append(panel);
  }
  if (!scene && entries.length) {
    const dice = element("div", undefined, "assignment-rolls");
    entries.forEach((entry, index) => dice.append(element("span", `Roll ${index + 1}: ${entry.dice.join(" + ")} = ${entry.total}`)));
    rollPanel.append(dice);
  }
  const resolved = logHighlights(scene ? entries : [], {scene: true});
  const rolls = [
    ...(scene?.events || []).map(event => {
      const entry = entries.find(line => line.id === event.entry_id);
      return {entry, text: `${event.table} event · ${rollText(entry)}`};
    }), ...resolved,
  ].sort((a, b) => a.entry.id - b.entry.id);
  const effects = [];
  for (const {entry, text} of rolls) {
    if (entry.dice.length) {
      const type = entry.text === "Injury check" ? " injury-result"
        : entry.success === true ? " check-pass" : entry.success === false ? " check-fail" : "";
      rollPanel.append(element("p", text, "roll-readout" + type));
      const avoided = character.history_details?.[entry.id]?.avoidance;
      if (avoided) effects.push(`The successful check avoided ${avoided}.`);
    } else {
      effects.push(text);
    }
  }
  addList(rollPanel, "Applied outcomes", effects);
  if (scene?.kind === "benefit") {
    const spent = entries.some(entry => entry.text.startsWith("Spent on "));
    rollPanel.append(element("p", `${spent ? "Spent 1 benefit · " : ""}${counted(character.derived.benefits, "benefit")} remaining` +
      (state.spell_rewards ? ` · ${counted(state.spell_rewards, "additional known spell")}` : "")));
  }
  const newRewards = state.assets.filter(asset => scene && asset.id >= scene.first_entry && character.reward_references[asset.id]);
  for (const asset of newRewards) {
    const ref = character.reward_references[asset.id];
    rollPanel.append(referenceDetails(startingAllowanceTitle(asset) || asset.label.replace(/^Potion: /, ""),
      ref.description, ref.pages));
  }
  if (scene?.changes.length) {
    addList(rollPanel, "Characteristic and DM changes", scene.changes.map(changesText));
    const endurance = scene.changes.find(change => change.key === "END");
    if (endurance) rollPanel.append(element("p", healthChange(endurance.after - endurance.before, true)));
  }
  if (scene?.step) {
    rollPanel.append(element("p", scene.step[1], "next-step"));
    if (scene.step_outcomes.length) rollPanel.append(consequenceList(scene.step_outcomes));
  }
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

function effectiveScore(stat, base) {
  return base + (character.derived.species_adjustments[stat] || 0);
}

function scorePreview(stat, base) {
  const change = character.derived.species_adjustments[stat];
  const effective = effectiveScore(stat, base);
  const dm = sign(Math.floor(effective / 3) - 2);
  return change ? `Base ${base} ${sign(change)} → ${effective} · DM ${dm}` : `${effective} · DM ${dm}`;
}

function candidateCareers() {
  const {state} = character;
  const humanCareers = state.species === "human" || state.species === "revenant" || state.options.nonhuman_human_careers;
  const dedicated = catalog.careers.find(career => career.id === state.species);
  const humans = humanCareers ? catalog.careers.filter(career => !catalog.species[career.id]) : [];
  return dedicated ? [dedicated, ...humans] : humans;
}

const assignmentDraftKey = id => `soc2-assignment-${id}`;

function readAssignmentDraft() {
  try {
    const values = JSON.parse(sessionStorage.getItem(assignmentDraftKey(character.id)));
    return Array.isArray(values) && values.length === STATS.length ? values : null;
  } catch {
    return null;
  }
}

function saveAssignmentDraft(values) {
  sessionStorage.setItem(assignmentDraftKey(character.id), JSON.stringify(values));
}

function assignment() {
  const {state} = character;
  if (!assigned.length) {
    const saved = readAssignmentDraft();
    const sortScores = scores => [...scores].sort((a, b) => a - b).join(",");
    const validDraft = saved?.every(Number.isInteger) && sortScores(saved) === sortScores(state.scores);
    assigned = validDraft ? saved : [...(character.initial_assignment || state.scores)];
  }
  if (pickedStat !== null) byId("explanation").textContent = `Select a second characteristic to swap with ${catalog.stats[STATS[pickedStat]]}.`;
  else byId("explanation").textContent = "Select a characteristic, then select a second one to swap their scores.";
  const grid = element("div", undefined, "decision-grid");
  if (Object.keys(character.derived.species_adjustments).length) {
    controls.append(element("p", "Swap the base scores. Each species adjustment applies to its own characteristic. Reset restores the original base order and keeps any adjustment dice."));
  }
  STATS.forEach((stat, index) => {
    const button = decisionButton(stat, () => {
      if (pickedStat !== null && pickedStat !== index) {
        swapFeedback = `Swapped ${catalog.stats[STATS[pickedStat]]} and ${catalog.stats[stat]}.`;
        [assigned[index], assigned[pickedStat]] = [assigned[pickedStat], assigned[index]];
        saveAssignmentDraft(assigned);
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
      element("strong", scorePreview(stat, assigned[index])),
      element("span", index === pickedStat ? "↔ Selected for swap" : "↔ Select to swap"));
    grid.append(button);
  });
  const feedback = element("p", swapFeedback);
  feedback.setAttribute("role", "status");
  const end = effectiveScore("END", assigned[2]);
  const capacity = effectiveScore("INT", assigned[3]) + effectiveScore("EDU", assigned[4]);
  controls.append(grid, feedback, element("p",
    `Stamina ${end} · Lifeblood ${2 * end} · Total skill capacity ${capacity}`),
    decisionButton("Reset assignment", () => {
      assigned = [...state.scores];
      saveAssignmentDraft(assigned);
      pickedStat = null;
      swapFeedback = "Restored the original base score order. Species adjustments are unchanged.";
      renderControls();
    }, "btn"), decisionButton(labels.assign, () => submit({kind: "assign", scores: assigned})));
  if (state.species !== "human" && candidateCareers().some(career => Object.keys(career.prerequisites).length)) {
    controls.append(element("h3", "Restricted career eligibility"), eligibilityPreview(assigned));
  }
}

function skillCardDescription(skill) {
  return skill === "Athletics" ? "Perform physical feats such as climbing, running, balancing and throwing."
    : catalog.skills[skill] || "";
}

function skillDetail(skill) {
  const level = character.state.skills[skill];
  const preview = skill === "Athletics" ? ` ${healthChange(1)}` : "";
  return `${level ?? "Untrained"} → ${(level ?? 0) + 1}. ${skillCardDescription(skill)}${preview}`;
}

function choiceCards(kind, values, groups, container = controls) {
  const form = element("form", undefined, `choice-form choice-${kind}`);
  const button = element("button", labels[kind], "btn primary");
  const updateButton = () => {
    button.disabled = !selected;
    if (kind === "roll_training") button.textContent = selected
      ? `Roll on ${selected} Table` : "Choose a training table";
  };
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
      const tile = element("article", undefined, "decision-card option-card");
      const radio = element("input");
      radio.type = "radio";
      radio.name = `${kind}-${groupIndex}`;
      radio.value = card.value;
      radio.checked = available && card.value === selected;
      radios.push(radio);
      radio.disabled = !available;
      tile.dataset.available = String(available);
      tile.append(selectionLabel(radio, card.label || card.value));
      if (card.detail) tile.append(element("p", card.detail));
      if (card.content) tile.append(card.content);
      if (card.branches?.length) tile.append(consequenceList(card.branches));
      if (card.skill) tile.append(skillReference(card.skill, "Details", true));
      enableCardSelection(tile, radio);
      radio.addEventListener("change", () => {
        drafts.set(kind, card.value);
        selected = card.value;
        for (const option of radios) option.checked = !option.disabled && option.value === selected;
        updateButton();
      });
      grid.append(tile);
    }
    fieldset.append(grid);
    form.append(fieldset);
  }
  updateButton();
  form.append(button);
  form.addEventListener("submit", event => {
    event.preventDefault();
    if (selected) submit({kind, value: selected,
      ...(kind === "resolve" ? {choice_id: character.state.pending.id} : {})});
  });
  container.append(form);
}

function careerPreview(career) {
  const preview = element("div", undefined, "career-preview");
  const prereqs = Object.entries(career.prerequisites).map(([key, score]) =>
    `${key} ${score}+ (current ${character.state.characteristics[key]})`);
  preview.append(element("p", catalog.species[career.id] ? `Available to ${career.name} characters.`
    : prereqs.length ? `Entry requirement: ${prereqs.join(", ")}.` : "Open to all applicants."));
  preview.append(element("p", career.martial ? "Martial career: −1 on injury checks." : "No career modifier on injury checks."));
  if (career.special) preview.append(element("p", career.special));
  const table = element("table");
  table.append(element("caption", "Training tables"));
  const header = element("tr");
  for (const name of ["d6", "Service", "Specialist", "Advanced Education (EDU 8+)"]) {
    header.append(element("th", name));
  }
  table.append(header);
  career.service.forEach((skill, index) => {
    const row = element("tr");
    for (const value of [index + 1, skill, career.specialist[index], career.advanced[index]]) row.append(element("td", value));
    table.append(row);
  });
  preview.append(table, benefitTable(career));
  packagePreview(career, preview, {showTerms: true});
  return preview;
}

function switchCost(destination) {
  const {state, career_balances: balances} = character;
  if (state.options.switch_penalty === "none") return "No benefit is deducted.";
  if (state.options.switch_penalty === "new") return `Deduct 1 benefit from ${destination || "the new career"}.`;
  if (!balances[state.career]) {
    return `${careerTitle(state.career)} has no benefits left. Deduct 1 from ${destination || "the new career"} instead.`;
  }
  return `Deduct 1 benefit from ${careerTitle(state.career)}.`;
}

function careerPicker({switching = false} = {}) {
  const {actions, derived, state} = character;
  const key = switching ? "switch-career" : "career";
  const kind = switching ? "switch" : "enter";
  const careers = candidateCareers();
  const soleDedicated = !switching && careers.length === 1 && careers[0].id === state.species
    && actions.enter?.includes(careers[0].name);
  const selected = soleDedicated ? careers[0] : careers.find(career => career.id === drafts.get(key));
  const grid = element("div", undefined, "decision-grid career-grid");
  function cancelSwitch() {
    drafts.delete("switch-preview");
    drafts.delete(key);
    renderControls();
    controls.querySelector("[data-switch-start]")?.focus();
  }
  if (switching) {
    controls.append(element("h3", "Explore a career switch"),
      decisionButton("Cancel career switch", cancelSwitch, "btn"));
  }
  for (const career of careers) {
    const eligible = actions[kind]?.includes(career.name);
    const reasons = derived.eligible_careers[career.name] || [];
    const status = switching && career.id === state.career ? "Current career"
      : eligible ? "Eligible" : reasons.length ? `Requires ${reasons.join(", ")}` : "Unavailable under this save’s rules version";
    const card = decisionButton(career.name, () => {
      drafts.set(key, career.id);
      renderControls();
      controls.querySelector(`[data-career="${career.id}"]`).focus({preventScroll: true});
    }, "decision-card career-card");
    card.dataset.career = career.id;
    card.dataset.eligible = String(Boolean(eligible));
    card.setAttribute("aria-pressed", String(career === selected));
    card.append(element("span", career.description || "Live and travel in the wilderness."), element("strong", status, "eligibility"));
    grid.append(card);
  }
  controls.append(grid);
  if (state.species !== "human" && state.species !== "revenant" && !state.options.nonhuman_human_careers) {
    controls.append(element("p", "This lifepath uses its species career. Other careers require the referee option in Generation settings before creation."));
  }
  if (selected) {
    const details = element("section", undefined, "decision-card selected-career");
    details.append(element("h3", selected.name), careerPreview(selected));
    if (switching && actions.switch.includes(selected.name)) {
      const knowsService = selected.service.every(skill => Object.hasOwn(state.skills, skill));
      details.append(element("p", `Leave ${careerTitle(state.career)} and enter ${selected.name}. ${switchCost(selected.name)}`),
        element("p", knowsService ? "You already know every Service skill in this career, so no new Service skill is awarded."
          : `Gain one new ${selected.name} Service skill at level 0 by ${state.options.training === "roll" ? "rolling on the table" : "choosing an untrained skill"}.`),
        element("p", "Your existing skills and total term progression carry forward."));
    }
    const enter = decisionButton(switching ? "Confirm career switch" : "Confirm career",
      () => submit({kind, value: selected.name}));
    enter.disabled = !actions[kind]?.includes(selected.name);
    if (switching) {
      const buttons = element("div", undefined, "career-switch-buttons");
      buttons.append(enter, decisionButton("Cancel career switch", cancelSwitch, "btn"));
      details.append(buttons);
    } else {
      details.append(enter);
    }
    controls.append(details);
  }
  if (actions.back_to_stats) controls.append(decisionButton(labels.back_to_stats, () => submit({kind: "back_to_stats"}), "btn"));
}

function termDecision() {
  const {actions, derived, state} = character;
  if (drafts.get("switch-preview") && actions.switch) return careerPicker({switching: true});
  const grid = element("div", undefined, "decision-grid");
  function add(title, detail, action) {
    const button = decisionButton(title, action, "decision-card career-card");
    const description = element("span", detail);
    description.id = `term-decision-${grid.children.length}`;
    button.setAttribute("aria-label", title);
    button.setAttribute("aria-describedby", description.id);
    button.append(description);
    grid.append(button);
    return button;
  }
  if (actions.continue) add(`Continue as ${careerTitle(state.career)}`,
    `Term ${state.terms.length + 1} gives ${counted(derived.next_training_picks, "training pick")} and earns 1 benefit.`,
    () => submit({kind: "continue"}));
  if (actions.switch) {
    add("Switch career", switchCost(), () => {
      drafts.set("switch-preview", true);
      renderControls();
      controls.querySelector('[data-career]')?.focus();
    }).dataset.switchStart = "";
  }
  add("Retire", `${counted(derived.benefits, "benefit")} available and ${counted(derived.trait_allowance, "trait selection")} at finalization.`,
    () => submit({kind: "retire"}));
  controls.append(grid);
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
  const athleticsCheck = effect?.op === "check" && effect.key === "Athletics";
  const guaranteedAthletics = athleticsCheck && [effect.passed, effect.failed].every(branch =>
    branch.some(reward => reward.op === "skill" && reward.key === "Athletics"));
  if (effect?.op === "skill" || guaranteedAthletics) {
    const current = character.state.skills[effect.key] || 0;
    const ceiling = effect.key === "Jack o’ Trades" ? Math.min(3, character.derived.skill_limit ?? 3)
      : character.derived.skill_limit;
    if (ceiling !== null && current >= ceiling) {
      const description = effect.key === "Athletics" ? ` ${skillCardDescription(effect.key)}` : "";
      return `${effect.key} is at its cap of ${ceiling}. Choose an alternative when prompted.${description}`;
    }
    return skillDetail(effect.key);
  }
  if (!changes.length) return athleticsCheck ? skillCardDescription(effect.key) : "";
  const end = changes.find(change => change.key === "END");
  return changes.map(changesText).join(" · ") + (end ? ` ${healthChange(end.after - end.before)}` : "");
}

function benefitTable(career, mode = "preview") {
  const table = element("table");
  const materials = character.derived.career_materials[career.id] || career.materials;
  const numbered = mode !== "preview";
  const columns = [
    ...(numbered ? ["Roll"] : []),
    ...(mode !== "material" ? ["Gold"] : []),
    ...(mode !== "gold" ? ["Material reward"] : []),
  ];
  const caption = element("caption", numbered ? `${columns[1]} results` : "Retirement benefit tables");
  const headers = element("tr");
  for (const name of columns) {
    const head = element("th", name);
    head.scope = "col";
    headers.append(head);
  }
  const head = element("thead");
  head.append(headers);
  const body = element("tbody");
  career.gold.forEach((gold, index) => {
    const row = element("tr");
    const material = materials[index];
    if (numbered) row.append(element("td", index + 1));
    if (mode !== "material") row.append(element("td", `${gold} GP`));
    if (mode !== "gold") {
      const description = character.data_version === "human-2" && material === "Endurance"
        ? "Records an entitlement under the original rules for this save." : catalog.materials[material];
      const cell = element("td");
      cell.append(element("strong", material));
      if (description) cell.append(element("div", description));
      row.append(cell);
    }
    body.append(row);
  });
  table.append(caption, head, body);
  return table;
}

function packagePreview(career, panel, {showTerms = false} = {}) {
  if (career.package_budget) {
    panel.append(element("h3", "Starting equipment allowance"),
      element("p", `Spend one ${career.name} retirement benefit to receive a ${career.package_budget} GP allowance for referee-approved starting equipment and leftover coins.`),
      element("p", "Agree on gear and any unspent coins with your referee. Record the result in the allowance note. Core rulebook p. 56."));
    return;
  }
  const money = [
    ...(career.package_gold ? [`${career.package_gold} GP`] : []),
    ...(career.package_silver ? [`${career.package_silver} SP`] : []),
    ...(career.package_copper ? [`${career.package_copper} CP`] : []),
  ];
  panel.append(element("h3", "Equipment package"));
  if (showTerms) {
    const perCareer = ["human-6", "species-1"].includes(character.data_version);
    const purchased = character.equipment_packages.includes(career.id);
    if (purchased) panel.append(element("p", "This career’s equipment package has already been purchased."));
    else if (!perCareer && character.state.package) {
      panel.append(element("p", "This save’s one equipment package has already been purchased."));
    } else {
      panel.append(element("p", perCareer
        ? "At retirement, this package costs 1 benefit from this career. You can purchase one package per distinct career."
        : "At retirement, this package costs 1 benefit. This save allows one equipment package per character."));
    }
  }
  if (money.length || showTerms) panel.append(element("p", `Includes ${money.join(", ") || "0 GP"}.`));
  const items = element("ul", undefined, "package-items");
  for (const item of career.package_items) items.append(element("li", item));
  panel.append(items);
}

function groupsFor(kind, values) {
  const {state, scene} = character;
  const career = catalog.careers.find(row => row.id === state.career);
  const prohibited = character.derived.prohibited_skills;
  if (kind === "roll_training") {
    return [{
      detail: "Roll 1d6 in printed order. A capped result can be rerolled and leaves the training pick available. A table with no legal results is unavailable.",
      cards: Object.entries(character.training_rows).map(([name, rows]) => ({
        value: name, content: trainingTable(rows),
        detail: values.includes(name) ? "" : "Every result is at its skill cap.",
      })),
    }];
  }
  if (kind === "switch_service") {
    return [{cards: alphabetical(new Set(career.service)).map(skill => ({
      value: skill, skill, detail: Object.hasOwn(state.skills, skill)
        ? `Already known at level ${state.skills[skill]}. ${skillCardDescription(skill)}`
        : `Untrained → 0. ${skillCardDescription(skill)}`,
    }))}];
  }
  if (kind === "campaign_package") {
    return [{cards: alphabetical(values).map(name => ({
      value: name, detail: alphabetical(character.campaign_packages[name]).join(", "),
    }))}];
  }
  if (kind === "campaign_skill") {
    return [{cards: alphabetical(character.campaign_packages[state.campaign_package]).map(skill => ({
      value: skill, skill,
      detail: values.includes(skill) ? skillDetail(skill) : `Already at level ${state.skills[skill]}.`,
    }))}];
  }
  if (kind === "background") {
    return Object.entries(catalog.backgrounds).map(([name, skills]) => ({
      title: name, detail: catalog.background_text[name], cards: alphabetical(skills).map(skill => ({
        value: `${name}: ${skill}`, label: skill, skill, detail: skillDetail(skill),
      })),
    }));
  }
  if (kind === "train" || kind === "service") {
    const tables = [["Service", career.service]];
    if (kind === "train" && tables[0][1].some(skill => career.specialist.includes(skill) || career.advanced.includes(skill))) {
      controls.append(element("p", "A skill shared across tables is one selection and increases by one level."));
    }
    if (kind === "train") tables.push(["Specialist", career.specialist], ["Advanced Education", career.advanced]);
    return tables.map(([title, skills]) => ({
      title,
      detail: title === "Advanced Education" && state.characteristics.EDU < 8 ? "Requires Education 8." : "",
      cards: alphabetical(new Set(skills)).map(skill => {
        const unavailable = title === "Advanced Education" && state.characteristics.EDU < 8;
        return {value: skill, skill, disabled: unavailable, detail: unavailable
          ? `Requires EDU 8. ${skillCardDescription(skill)}`
          : prohibited.includes(skill) ? "This species cannot learn this skill."
          : !values.includes(skill) ? `${kind === "service" ? "Already trained." : "At the current skill cap."} ${skillCardDescription(skill)}`
          : skillDetail(skill)};
      }),
    }));
  }
  if (kind === "exchange") {
    return [{cards: alphabetical(new Set([...values, ...state.exchanged, ...Object.keys(state.skills)])).map(value => ({
      value, skill: value, detail: state.exchanged.includes(value) ? "Already exchanged."
        : values.includes(value) ? skillDetail(value) : "Cannot improve this skill further.",
    }))}];
  }
  return [{cards: (kind === "reduce" ? alphabetical(values) : values).map(value => ({
    value, skill: (kind === "reduce" || kind === "resolve") && catalog.skills[value] ? value : null, label: value === "language" ? "Language" : pluralizeBenefits(value), detail: kind === "raise_stat" ? statDetail(value)
      : kind === "reduce" ? `Level ${state.skills[value]} → ${state.skills[value] - 1}. ${skillCardDescription(value)}${value === "Athletics" ? " " + healthChange(-1) : ""}`
      : kind === "resolve" ? outcomeDetail(value) : "",
    branches: kind === "resolve" ? (scene?.choices[value]?.length || state.pending?.options[value]?.[0]?.op === "skill"
      ? scene?.choice_extras[value] : scene?.choice_details[value]) : null,
  }))}];
}

function trainingTable(rows) {
  const list = element("ol", undefined, "training-rows");
  for (const row of rows) {
    const item = element("li");
    const main = element("span", row.skill);
    item.append(main, element("span", row.reason
      ? `${row.current ?? "Untrained"} · ${row.reason}`
      : `${row.current ?? "Untrained"} → ${row.resulting}`, row.reason ? "training-reroll" : "training-result"));
    list.append(item);
  }
  return list;
}

function serviceTable(rows) {
  const table = element("table", undefined, "service-table");
  table.append(element("caption", "Service table"));
  const header = table.createTHead().insertRow();
  for (const title of ["Roll", "Skill", "Result"]) {
    const cell = element("th", title);
    cell.scope = "col";
    header.append(cell);
  }
  const body = table.createTBody();
  for (const [index, row] of rows.entries()) {
    const result = row.reason ? row.reason.replace(" · reroll", " — reroll")
      : `${row.current ?? "Untrained"} → ${row.resulting}`;
    body.insertRow().append(element("td", index + 1), element("td", row.skill),
      element("td", result, row.reason ? "training-reroll" : "training-result"));
  }
  return table;
}

function skillReference(skill, label, popover) {
  const ref = catalog.skill_reference[skill];
  return referenceDetails(label === "Details" ? skill : label, ref.description, ref.page, [ref.short], {popover, label});
}

function sourceExcerpt(pages) {
  if (pages) return element("p", `Core rulebook · ${/^\d+$/.test(String(pages)) ? "p." : "pp."} ${pages}`, "detail-source");
}

function referenceDetails(title, description, pages, extra = [], {popover = false, label = title, extraContent} = {}) {
  const draw = container => {
    for (const line of [...extra, description]) {
      if (line) container.append(element("p", line));
    }
    if (pages) container.append(sourceExcerpt(pages));
    extraContent?.(container);
  };
  if (popover) return detailPopover(title, draw, label);
  const details = element("details", undefined, "reference-detail");
  details.append(element("summary", title));
  draw(details);
  return details;
}

function detailMetadata(fields) {
  const list = element("dl", undefined, "spell-metadata");
  for (const [key, value] of fields) list.append(element("dt", key), element("dd", value));
  return list;
}

function spellDetails(name, {popover = false, label = name} = {}) {
  const ref = catalog.spell_reference[name];
  const draw = container => {
    const [time, channeling] = ref.casting.split("; ");
    const metadata = detailMetadata([
      ["Category", ref.category], ["Range", ref.range], ["Duration", ref.duration],
      ["Casting time", time], ["Channeling", channeling ? "Not permitted" : "See general casting rules"],
    ]);
    container.append(metadata, element("p", ref.description));
    if (ref.critical) container.append(element("h4", "Critical success", "detail-critical"), element("p", ref.critical));
    if (ref.pages) container.append(sourceExcerpt(ref.pages));
  };
  if (popover) return detailPopover(name, draw, label);
  const details = element("details", undefined, "reference-detail");
  details.append(element("summary", name));
  draw(details);
  return details;
}

function selectionLabel(input, title) {
  const label = element("label", undefined, "selection-label");
  input.setAttribute("aria-label", title);
  label.append(input, element("strong", title));
  return label;
}

function enableCardSelection(card, input) {
  card.addEventListener("click", event => {
    if (event.defaultPrevented || input.matches(":disabled") ||
        event.target.closest("button, a[href], label, input, select, textarea, summary, [contenteditable], [role=button], [role=link]")) return;
    input.focus({preventScroll: true});
    input.click();
  });
}

function mechanicSummary(description) {
  const first = description.match(/^.*?[.!?](?=\s|$)/)?.[0] || description;
  if (first.length <= 130) return first;
  return first.slice(0, 128).replace(/\s+\S*$/, "") + "…";
}

function referenceFilters(container, noun, options, initial, onChange) {
  const filters = element("div", undefined, "reference-filters");
  const search = element("input");
  search.type = "search";
  search.value = drafts.get(`${noun}-search`) || "";
  const filter = selection(options);
  filter.value = drafts.get(`${noun}-filter`) || initial;
  field(filters, `Search ${noun}`, search);
  field(filters, `Filter ${noun}`, filter);
  const update = () => {
    drafts.set(`${noun}-search`, search.value);
    drafts.set(`${noun}-filter`, filter.value);
    onChange(search.value.toLowerCase().trim(), filter.value);
  };
  search.addEventListener("input", update);
  filter.addEventListener("change", update);
  container.append(filters);
  return update;
}

const volatileTraitDrafts = new Map();
const traitDraftKey = id => `soc2-trait-draft-${id}`;
const namedAcquisitions = new Set(["profession", "field of knowledge", "trade"]);

function readTraitDraft(id) {
  try {
    return volatileTraitDrafts.get(id) ?? JSON.parse(localStorage.getItem(traitDraftKey(id)));
  } catch {
    return volatileTraitDrafts.get(id) ?? null;
  }
}

function writeTraitDraft(id, choices) {
  try {
    localStorage.setItem(traitDraftKey(id), JSON.stringify(choices));
    volatileTraitDrafts.delete(id);
  } catch {
    volatileTraitDrafts.set(id, choices);
    notice.textContent = "The browser could not store this trait draft. Export it before refreshing.";
  }
}

function forgetTraitDraft(id) {
  volatileTraitDrafts.delete(id);
  try { localStorage.removeItem(traitDraftKey(id)); }
  catch { /* The draft may only have been held in memory. */ }
}

function traitSelections({id, state, actions, derived}) {
  const remaining = derived.trait_allowance - state.traits.length - state.deferred_traits;
  const source = readTraitDraft(id) ?? state.trait_draft;
  return new Map((Array.isArray(source) ? source : [])
    .filter(pick => actions.trait?.includes(pick?.name))
    .map(pick => [pick.name, pick]).slice(0, remaining));
}

function traitPicker(values) {
  const {id, state, derived, trait_choices: choices, actions} = character;
  const modern = fullTraits();
  const pending = traitSelections(character);
  const remaining = derived.trait_allowance - state.traits.length - state.deferred_traits;
  const panel = element("section", undefined, "reference-picker");
  const grid = element("div", undefined, "decision-grid trait-grid");
  const toolbar = element("div", undefined, "selection-toolbar trait-toolbar");
  const counts = element("p");
  counts.setAttribute("role", "status");
  const review = element("details");
  const fields = element("div", undefined, "acquisition-fields");
  review.append(element("summary", "Review pending traits"), fields);
  const confirm = decisionButton("Confirm Selected Traits", () => {
    submit({kind: "traits_batch", trait_choices: [...pending.values()]});
  });
  toolbar.append(counts);
  if (values.length) toolbar.append(confirm, review);
  panel.append(toolbar);

  const acquisition = name => modern ? catalog.trait_reference[name].acquisition : "";

  function refreshSelection() {
    const complete = pick => {
      const kind = acquisition(pick.name);
      if (kind === "weapon") return Object.hasOwn(choices.weapons, pick.asset_id);
      if (namedAcquisitions.has(kind)) return Boolean(pick.description?.trim());
      return true;
    };
    counts.textContent = `Allowance ${derived.trait_allowance} · ${state.traits.length} confirmed · ${pending.size} pending · ${remaining - pending.size} unallocated`;
    confirm.disabled = !pending.size || ![...pending.values()].every(complete);
    review.hidden = !pending.size;
    for (const check of grid.querySelectorAll("input")) {
      check.checked = pending.has(check.value);
      check.disabled = !values.includes(check.value) || (!check.checked && pending.size >= remaining);
      check.closest("article").dataset.available = String(!check.disabled);
    }
  }

  function reviewPending() {
    fields.replaceChildren();
    for (const [name, pick] of pending) {
      const row = element("section", undefined, "trait-acquisition");
      const kind = acquisition(name);
      row.append(element("strong", name));
      if (kind === "weapon") {
        const select = element("select");
        select.add(new Option("Choose an owned weapon", ""));
        for (const [id, name] of Object.entries(choices.weapons)) select.add(new Option(name, id));
        select.value = String(pick.asset_id || "");
        select.addEventListener("change", () => {
          pick.asset_id = Number(select.value) || null;
          recordSelection();
        });
        field(row, "Signature weapon", select);
      } else if (namedAcquisitions.has(kind)) {
        const input = element("input");
        input.maxLength = 100;
        input.value = pick.description || "";
        input.addEventListener("input", () => {
          pick.description = input.value;
          recordSelection();
        });
        field(row, `Name your ${kind}`, input);
      }
      row.append(decisionButton(`Remove ${name}`, () => toggle(name, false), "reference-trigger"));
      fields.append(row);
    }
  }

  function recordSelection() {
    writeTraitDraft(id, [...pending.values()]);
    refreshSelection();
  }

  function toggle(name, checked) {
    if (busy || !values.includes(name) || (checked && pending.size >= remaining)) return refreshSelection();
    if (checked) {
      pending.set(name, {name, asset_id: null, description: null});
      if (acquisition(name) === "weapon" || namedAcquisitions.has(acquisition(name))) review.open = true;
    } else pending.delete(name);
    reviewPending();
    recordSelection();
  }

  const update = referenceFilters(panel, "traits", ["Eligible", "Unavailable", "All Traits"], values.length ? "Eligible" : "All Traits",
    (query, filter) => {
      closeMechanicalDetail();
      grid.replaceChildren();
      for (const name of alphabetical(Object.keys(modern ? catalog.trait_reference : catalog.traits))) {
        const ref = catalog.trait_reference[name];
        const available = values.includes(name);
        if ((filter === "Eligible" && !available) || (filter === "Unavailable" && available)
            || !`${name} ${ref.description}`.toLowerCase().includes(query)) continue;
        const card = element("article", undefined, "decision-card option-card");
        const check = element("input");
        check.type = "checkbox";
        check.value = name;
        enableCardSelection(card, check);
        check.addEventListener("change", () => toggle(name, check.checked));
        const requirement = choices.requirements[name].map(([key, need, current]) =>
          `${key} ${need}+ (current ${current})`).join(" or ");
        card.append(selectionLabel(check, name));
        if (state.traits.includes(name)) card.append(element("p", "Acquired"));
        if (requirement && (available || !choices.reasons[name]?.startsWith("Requires"))) {
          card.append(element("p", `Requires ${requirement}.`));
        }
        if (!requirement) card.append(element("p", "No prerequisites."));
        if (!available && choices.reasons[name]) card.append(element("p", choices.reasons[name]));
        card.append(element("p", mechanicSummary(ref.description), "mechanic-summary"),
          referenceDetails(name, ref.description, ref.page, [], {popover: true, label: "Details"}));
        grid.append(card);
      }
      if (!grid.children.length) grid.append(element("p", "No traits match these filters."));
      refreshSelection();
    });
  panel.append(grid);
  reviewPending();
  review.open = [...pending.keys()].some(name => acquisition(name) === "weapon" || namedAcquisitions.has(acquisition(name)));
  update();
  if (actions.defer_traits || (actions.finalize && !modern)) {
    const defer = element("details");
    defer.append(element("summary", "Defer remaining traits"),
      element("p", values.length
        ? "Eligible traits remain. Confirm to leave your remaining selections for the referee."
        : "You have no currently eligible traits. Confirm to record the remaining selections for the referee."),
      decisionButton("Confirm and record deferred traits", () => submit({kind: modern ? "defer_traits" : "finalize"})));
    panel.append(defer);
  }
  controls.append(panel);
}

const volatileSpellDrafts = new Map();

function draftStorageKey(id) {
  return `soc2-spell-draft-${id}`;
}

function localSpellDraft(id) {
  try {
    return volatileSpellDrafts.get(id) ?? JSON.parse(localStorage.getItem(draftStorageKey(id)));
  } catch {
    return volatileSpellDrafts.get(id) ?? null;
  }
}

function pendingSpells(game = character) {
  const {id, state, actions, derived} = game;
  const available = new Set(actions.spell || []);
  const selection = localSpellDraft(id) ?? state.spell_draft;
  const remaining = derived.spell_allowance - state.known_spells.length;
  return new Set(Array.from(new Set(Array.isArray(selection) ? selection : []))
    .filter(name => available.has(name)).slice(0, Math.max(0, remaining)));
}

function rememberPendingSpells(id, pending) {
  const spells = [...pending];
  try {
    localStorage.setItem(draftStorageKey(id), JSON.stringify(spells));
    volatileSpellDrafts.delete(id);
    return "Spell draft saved on this browser.";
  } catch {
    volatileSpellDrafts.set(id, spells);
    return "The browser could not save the spell draft. Export it before refreshing.";
  }
}

function spellPicker() {
  const {id, state, actions, derived} = character;
  const remaining = derived.spell_allowance - state.known_spells.length;
  const base = Math.max(0, state.skills.Sorcery || 0) * 2;
  const pending = pendingSpells();
  const panel = element("section", undefined, "reference-picker");
  panel.append(element("h3", "Starting spells"),
    element("p", `Sorcery ${state.skills.Sorcery || 0} · Base spells ${base} · Additional spells ${state.spell_rewards}` +
      (derived.species_spells ? ` · Innate spells ${derived.species_spells}` : "") +
      (state.forgotten_spells ? ` · Forgotten spells ${state.forgotten_spells}` : "")),
    referenceDetails("Casting and learning rules",
      "At character creation, select starting spells from either category. Roll Sorcery/INT 8+ to cast a known spell. Untrained casters take −3. A natural 12 or Effect +4 or better is a critical success and adds 1 Corruption. A natural 2 or Effect −4 or worse causes a Mishap. Default casting time is 10 minutes. Where an entry permits channeling, cast in one round at −2 (−6 for 2d6-turn rituals) and gain 1 Corruption total. Learning from a scroll or codex takes one week per attempt and a Sorcery/EDU 8+ check. A natural 2 destroys that formula and a natural 12 succeeds.", "177–180, 193"));
  const refereeNote = dwarvenSpellNotice(state);
  if (refereeNote) panel.append(refereeNote);
  if (state.thematic_spells) {
    panel.append(element("p", `${counted(state.thematic_spells, "spell")} must fit your spirit animal. Agree the choice with your referee and record it in its entitlement notes.`));
  }
  const toolbar = element("div", undefined, "selection-toolbar spell-toolbar");
  const status = element("p");
  status.setAttribute("role", "status");
  const review = element("details");
  const reviewList = element("ul");
  review.append(element("summary", "Review pending spells"), reviewList);
  const learn = decisionButton("Learn selected spells", () => submit({kind: "spells_batch", spells: [...pending]}));
  toolbar.append(status, learn, review);
  const results = element("div", undefined, "spell-results");
  function updateSelection() {
    status.textContent = `Allowance ${derived.spell_allowance} · ${state.known_spells.length} learned · ${pending.size} pending · ${remaining - pending.size} remaining`;
    learn.disabled = !pending.size;
    reviewList.replaceChildren(...alphabetical(pending).map(name => {
      const item = element("li");
      const remove = decisionButton(`Remove ${name}`, () => updateSpell(name, false), "reference-trigger");
      item.append(remove);
      return item;
    }));
    review.hidden = !pending.size;
    for (const input of results.querySelectorAll("input")) {
      input.checked = pending.has(input.value) || state.known_spells.includes(input.value);
      input.disabled = !actions.spell.includes(input.value) || (!input.checked && pending.size >= remaining);
      input.closest("article").dataset.available = String(!input.disabled);
    }
  }
  function updateSpell(name, checked) {
    if (busy || (checked && pending.size >= remaining)) return updateSelection();
    if (checked) pending.add(name);
    else pending.delete(name);
    notice.textContent = rememberPendingSpells(id, pending);
    updateSelection();
  }
  panel.append(toolbar);
  const update = referenceFilters(panel, "spells", ["All", "Arcane", "Eldritch"], "All", (query, filter) => {
    closeMechanicalDetail();
    results.replaceChildren();
    for (const category of ["Arcane", "Eldritch"]) {
      if (filter !== "All" && category !== filter) continue;
      const rows = alphabetical(Object.keys(catalog.spell_reference)).filter(name => {
        const ref = catalog.spell_reference[name];
        return ref.category === category && `${name} ${ref.description}`.toLowerCase().includes(query);
      });
      if (!rows.length) continue;
      const grid = element("div", undefined, "decision-grid spell-grid");
      results.append(element("h3", category), grid);
      for (const name of rows) {
        const card = element("article", undefined, "decision-card option-card spell-card");
        const check = element("input");
        check.type = "checkbox";
        check.value = name;
        enableCardSelection(card, check);
        check.addEventListener("change", () => updateSpell(name, check.checked));
        const label = selectionLabel(check, name);
        const learned = state.known_spells.includes(name);
        check.setAttribute("aria-label", `${learned ? "Learned" : "Select"} ${name}`);
        card.append(label, element("p", mechanicSummary(catalog.spell_reference[name].description), "mechanic-summary"));
        if (learned) {
          card.dataset.learned = "true";
          card.append(element("p", "Learned", "choice-status"));
        }
        card.append(spellDetails(name, {popover: true, label: "Details"}));
        grid.append(card);
      }
    }
    if (!results.querySelector("article")) results.replaceChildren(element("p", "No spells match these filters."));
    updateSelection();
  });
  panel.append(results);
  update();
  controls.append(panel);
}

function retirementControls() {
  const {state, actions, derived} = character;
  const selected = drafts.get("benefit-menu");
  const source = character.benefit_career || state.career;
  const career = catalog.careers.find(career => career.id === source);
  const balance = character.career_balances[source] ?? derived.benefits;
  controls.append(element("p", `${counted(derived.benefits, "benefit")} remaining in total`));
  if (Object.keys(character.career_balances).length > 1) {
    const pools = element("div", undefined, "decision-grid benefit-pools");
    pools.setAttribute("role", "group");
    pools.setAttribute("aria-label", "Retirement benefit pools");
    for (const [id, remaining] of Object.entries(character.career_balances)) {
      const name = careerTitle(id);
      const current = id === source;
      const pool = decisionButton(name, () => {
        if (!current) submit({kind: "benefit_career", value: name});
      }, "decision-card career-card");
      pool.setAttribute("aria-pressed", String(current));
      pool.disabled = !remaining;
      const allowance = catalog.careers.find(item => item.id === id)?.package_budget;
      const packageStatus = character.equipment_packages.includes(id)
        ? allowance ? "Starting equipment allowance claimed" : "Equipment package purchased"
        : state.package && character.data_version === "human-5" ? "Legacy package limit reached"
          : allowance ? "Starting equipment allowance unclaimed" : "Equipment package unclaimed";
      pool.append(element("span", counted(remaining, "benefit")), element("span", packageStatus));
      pools.append(pool);
    }
    controls.append(pools);
  }
  controls.append(element("h3", `Spend from ${career.name}`));
  const options = [
    ["gold", "Roll for gold", "Gain spendable gold."],
    ["material", "Roll for a material benefit", "Gain an allowance, item, ally, or other career reward."],
    ["exchange", "Exchange a benefit for a skill", "Raise one eligible skill by one level."],
    ["package", career.package_budget ? "Claim starting equipment allowance" : "Purchase the equipment package",
      career.package_budget ? `${career.package_budget} GP for referee-approved gear and leftover coins.` : "Receive your career’s starting gear and coins."],
  ];
  const grid = element("div", undefined, "decision-grid");
  for (const [kind, title, detail] of options) {
    const button = decisionButton(title, () => {
      drafts.set("benefit-menu", kind);
      renderControls();
      byId("benefit-details").focus({preventScroll: true});
    }, "decision-card career-card");
    button.setAttribute("aria-pressed", String(selected === kind));
    button.disabled = !(kind in actions);
    button.dataset.benefitMode = kind;
    button.append(element("span", `${detail} Costs 1 benefit.`));
    if (button.disabled) button.append(element("span", kind === "exchange"
      ? state.retirement_rolling ? "Unavailable after random benefit rolling begins." : "No eligible improvements remain."
      : career.package_budget ? "Starting equipment allowance already claimed." : "Equipment package already purchased."));
    grid.append(button);
  }
  controls.append(grid);
  if (!selected || !actions[selected]) return;
  const panel = element("section", undefined, "decision-card benefit-details");
  panel.id = "benefit-details";
  panel.tabIndex = -1;
  panel.append(element("h3", options.find(([kind]) => kind === selected)[1]),
    element("p", `Spend 1 ${career.name} benefit · ${balance} → ${balance - 1} remaining`));
  if (selected === "exchange") {
    panel.append(element("p", "Each skill can be improved at most once this way. Purchased skills may come from outside your career tables."));
    choiceCards("exchange", actions.exchange, groupsFor("exchange", actions.exchange), panel);
  } else {
    const bonus = element("input");
    bonus.type = "checkbox";
    if (selected === "package") {
      packagePreview(career, panel);
      panel.append(element("p", career.package_budget ? "You can claim this allowance once for this career."
        : ["human-6", "species-1"].includes(character.data_version)
          ? "You can purchase one equipment package per distinct career."
          : "This save allows one equipment package per character."));
    } else {
      panel.append(benefitTable(career, selected),
        element("p", selected === "gold"
          ? "Roll 1d6 for the listed amount."
          : "Roll 1d6 for the listed reward. Rewards that grant choices or further rolls resolve before another benefit can be spent."));
      if (derived.benefit_bonuses) {
        bonus.checked = drafts.get(`bonus-${selected}`) || false;
        bonus.addEventListener("change", () => drafts.set(`bonus-${selected}`, bonus.checked));
        field(panel, `Use +1 bonus (${derived.benefit_bonuses} available, highest table row 6)`, bonus);
      }
      if (character.data_version !== "barbarian-1" && !state.retirement_rolling) {
        panel.append(element("p", "Confirming your first random roll permanently closes skill exchanges.", "next-step"));
      }
    }
    const confirm = selected === "package" && career.package_budget ? "Claim starting equipment allowance" : labels[selected];
    panel.append(decisionButton(`Confirm: ${confirm}`, () =>
      submit({kind: selected, ...(bonus.checked ? {use_bonus: true} : {})})));
  }
  panel.append(decisionButton("Cancel benefit choice", () => {
    drafts.delete("benefit-menu");
    renderControls();
    controls.querySelector(`[data-benefit-mode="${selected}"]`)?.focus();
  }, "btn"));
  controls.append(panel);
}

function finalSummary() {
  const {state, derived} = character;
  const deceased = state.phase === "dead";
  const hasEntitlements = state.assets.some(asset => /^Referee review|^Magic Item|^Holding|^Freehold|^Ship:/.test(asset.label));
  controls.append(decisionButton(deceased ? "Export lifepath history" : "Export character sheet JSON",
    () => byId("export-character").click()), decisionButton("Start a new character", () => byId("new-character").click(), "btn"));
  const bio = element("section", undefined, "decision-card");
  overview(bio, state, derived);
  if (deceased) {
    bio.prepend(element("p", `Deceased · Age at death ${state.age} · Cause: aging crisis · ${counted(derived.benefits, "unclaimed benefit")}`, "check-fail"));
  } else if (hasEntitlements) {
    bio.append(element("p", "Completed with rewards or choices to resolve with your referee. See the relevant sections below."));
  }
  const careers = element("section", undefined, "career-sheet");
  careers.append(element("h3", "Career summary"));
  const cards = element("div", undefined, "decision-grid");
  for (const [id, item] of careerHistory()) {
    const card = element("article", undefined, "decision-card");
    card.append(element("h4", item.name),
      element("p", `${counted(item.terms, "term")} · ${counted(item.years, "year")} served`));
    if (state.ranks[id]) card.append(rankReference(id, state.ranks[id]));
    else if (state.options.rank && !derived.rank_supported.includes(id)) {
      card.append(element("p", "Rank is subject to the referee. This career has no printed rank table."));
    }
    cards.append(card);
  }
  careers.append(cards);
  bio.append(careers);
  addList(bio, "Career history", timeline());
  if (state.campaign_skill) {
    bio.append(element("p", `Campaign skill · ${state.campaign_package} · ${state.campaign_skill}`));
  }
  controls.append(bio);
  const sections = element("div", undefined, "completed-sheet");
  renderAbilities(sections, state, derived, true);
  renderAssets(sections, state, true);
  if (deceased) {
    const history = element("ul");
    for (const event of Object.values(character.narrative)) history.append(element("li", event.title));
    if (history.children.length) renderReferences(sections, "Life events", [history]);
  }
  controls.append(sections);
}

function renderControls() {
  closeMechanicalDetail();
  controls.replaceChildren();
  const {state, actions, scene, derived} = character;
  if (state.phase === "career") return careerPicker();
  if (state.phase === "continue") return termDecision();
  if (state.phase === "benefits") return retirementControls();
  if (state.phase === "campaign") {
    const kind = state.campaign_package ? "campaign_skill" : "campaign_package";
    if (state.campaign_package) controls.append(element("h3", state.campaign_package));
    const values = actions[kind] || [];
    if (values.length || state.campaign_package) choiceCards(kind, values, groupsFor(kind, values));
    if (actions.change_campaign) controls.append(decisionButton("Change Package", () => submit({kind: "change_campaign"}), "btn"));
    controls.append(element("p", "Each skill in a campaign package may be claimed only once in the party. Coordinate availability with your referee and other players."));
    controls.append(decisionButton(labels.skip_campaign, () => submit({kind: "skip_campaign"}), "btn"));
    return;
  }
  if (!scene && ["done", "dead"].includes(state.phase)) return finalSummary();
  if (actions.spell) return spellPicker();
  if (actions.roll_service || actions.roll_switch_service) {
    const kind = actions.roll_service ? "roll_service" : "roll_switch_service";
    controls.append(serviceTable(character.training_rows.Service),
      element("p", "Roll 1d6. Previously trained results marked reroll leave the award available."),
      decisionButton(labels[kind], () => submit({kind})));
    return;
  }
  if (state.phase === "train" && state.options.training === "roll" && !actions.roll_training) {
    controls.append(element("p", "No eligible training table has a result below the skill cap."));
    choiceCards("roll_training", [], groupsFor("roll_training", []));
  }
  if (state.phase === "train" && state.stat_bought) {
    controls.append(element("p", "You have already used this term’s characteristic increase."));
  }
  if (state.trait_issues.length && state.phase === "traits" && !scene) {
    addList(controls, "Trait selections needing review", state.trait_issues);
  }
  const legacyDeferral = state.phase === "traits" && actions.finalize
    && state.traits.length < derived.trait_allowance && !fullTraits();
  if (actions.trait || actions.defer_traits || legacyDeferral) traitPicker(actions.trait || []);
  for (const [kind, values] of Object.entries(actions)) {
    if (["trait", "defer_traits", "change_species"].includes(kind) || (kind === "finalize" && legacyDeferral)) continue;
    if (kind === "assign") {
      if (state.options.generation === "points") pointAssignment();
      else assignment();
    } else if (values.length) {
      if (kind === "raise_stat" && state.options.training === "roll") controls.append(element("h3", "Characteristic improvement"));
      choiceCards(kind, values, groupsFor(kind, values));
    } else {
      const title = kind === "roll_step" ? scene.step[0]
        : kind === "acknowledge" ? {event: "Acknowledge event", aging: "Acknowledge aging",
          benefit: "Acknowledge reward", trait: "Acknowledge trait reward"}[scene.kind] : labels[kind];
      controls.append(decisionButton(title, () => submit({kind})));
    }
  }
  if (actions.change_species) {
    controls.append(decisionButton("Change Species", () => {
      drafts.set("species-picker-open", true);
      renderStage();
    }, "btn"));
  }
}

function eligibilityPreview(values, usable = Number.isInteger) {
  const list = element("ul", undefined, "allocation-eligibility");
  for (const career of candidateCareers().filter(career => Object.keys(career.prerequisites).length)) {
    const misses = Object.entries(career.prerequisites).filter(([key, need]) => {
      const value = values[STATS.indexOf(key)];
      return !usable(value) || effectiveScore(key, value) < need;
    });
    list.append(element("li", `${career.name} · ${misses.length ? `Needs ${misses.map(([key, need]) => `${key} ${need}+`).join(", ")}` : "Eligible"}`));
  }
  return list;
}

function pointAssignment() {
  const [minimum, maximum] = character.point_limits;
  const budget = 42;
  byId("explanation").textContent = `Allocate exactly ${budget} points. Each starting score must be a whole number from ${minimum} to ${maximum}.`;
  const grid = element("div", undefined, "points-grid");
  const status = element("p");
  status.setAttribute("role", "status");
  const derived = element("p", undefined, "allocation-derived");
  const eligibility = element("div");
  const saved = readAssignmentDraft();
  const slots = STATS.map((stat, index) => {
    const card = element("div", undefined, "decision-card point-card");
    const input = element("input");
    input.type = "number";
    input.min = String(minimum);
    input.max = String(maximum);
    input.step = "1";
    input.value = saved?.[index] ?? character.initial_assignment?.[index] ?? 7;
    input.setAttribute("aria-label", stat);
    function step(delta) {
      const before = input.valueAsNumber;
      input.value = String((Number.isInteger(before) ? before : minimum) + delta);
      update();
    }
    const minus = decisionButton("−", () => step(-1), "btn");
    const plus = decisionButton("+", () => step(1), "btn");
    minus.setAttribute("aria-label", `Decrease ${stat}`);
    plus.setAttribute("aria-label", `Increase ${stat}`);
    const adjustment = element("div", undefined, "point-adjustment");
    adjustment.append(minus, input, plus);
    const modifier = element("strong");
    card.append(element("strong", stat), element("span", catalog.stats[stat]), adjustment, modifier);
    grid.append(card);
    return {stat, input, minus, plus, modifier};
  });
  const scores = () => slots.map(({input}) => input.valueAsNumber);
  const save = decisionButton(labels.assign, () => submit({kind: "assign", scores: scores()}));
  const reset = decisionButton("Reset allocation", () => {
    for (const {input} of slots) input.value = "7";
    update();
  }, "btn");
  function update() {
    const values = scores();
    saveAssignmentDraft(slots.map(({input}) => input.value));
    const total = values.reduce((sum, score) => sum + (Number.isFinite(score) ? score : 0), 0);
    const usable = score => Number.isInteger(score) && score >= minimum && score <= maximum;
    slots.forEach(({stat, input, minus, plus, modifier}, index) => {
      const score = values[index];
      input.setAttribute("aria-invalid", String(!usable(score)));
      modifier.textContent = usable(score) ? character.derived.species_adjustments[stat] ? scorePreview(stat, score) : `DM ${sign(Math.floor(score / 3) - 2)}` : "DM —";
      minus.disabled = !Number.isInteger(score) || score <= minimum;
      plus.disabled = !Number.isInteger(score) || score < minimum || score >= maximum;
    });
    const difference = budget - total;
    const valid = values.every(usable);
    const progress = difference > 0 ? `${counted(difference, "point")} remaining`
      : difference < 0 ? `${counted(-difference, "point")} over budget`
      : valid ? "Allocation complete" : "Check individual scores";
    status.textContent = `${total} / ${budget} allocated · ${progress}`;
    status.classList.toggle("allocation-over-budget", difference < 0);
    const [,, end, int, edu] = values.map((value, index) => usable(value) ? effectiveScore(STATS[index], value) : null);
    derived.textContent = end !== null ? `Stamina ${end} · Lifeblood ${2 * end}` : "Stamina — · Lifeblood —";
    derived.textContent += int !== null && edu !== null ? ` · Total skill capacity ${int + edu}` : " · Total skill capacity —";
    eligibility.replaceChildren(eligibilityPreview(values, usable));
    save.disabled = difference !== 0 || !valid;
  }
  slots.forEach(({input}) => input.addEventListener("input", update));
  const buttons = element("div", undefined, "allocation-buttons");
  buttons.append(reset, save);
  controls.append(grid, status, derived);
  if (Object.keys(character.derived.species_adjustments).length) {
    controls.append(element("p", "The inputs are base scores. Reset restores the base allocation and preserves species adjustments."));
  }
  if (candidateCareers().some(career => Object.keys(career.prerequisites).length)) {
    controls.append(element("h3", "Restricted career eligibility"), eligibility);
  }
  controls.append(buttons);
  update();
}

function speciesPicker(initial, onChange) {
  const panel = element("fieldset", undefined, "species-picker");
  const legend = element("legend", "Species");
  const grid = element("div", undefined, "decision-grid");
  let selected = initial;
  const cached = character?.state.log.filter(entry => /^Centaur (STR|END) adjustment$/.test(entry.text)) || [];
  const order = Object.keys(catalog.species).filter(key => key !== "human")
    .sort((first, second) => catalog.species[first].name.localeCompare(catalog.species[second].name));
  for (const key of ["human", ...order]) {
    const spec = catalog.species[key];
    const card = element("article", undefined, "decision-card option-card");
    const input = element("input");
    input.type = "radio";
    input.name = "lifepath-species";
    input.checked = key === initial;
    input.addEventListener("change", () => {
      selected = key;
      onChange(key);
    });
    const adjustments = [
      ...Object.entries(spec.adjustments).map(([stat, value]) => `${stat} ${sign(value)}`),
      ...spec.random_adjustments.map(stat => {
        const prior = cached.find(entry => entry.text === `Centaur ${stat} adjustment`);
        return prior ? `${stat} ${sign(prior.total)} (rolled)` : `${stat} +1d6`;
      }),
    ];
    const route = key === "human" ? "Human careers and a background skill."
      : spec.after_retirement ? "Human career first. Abilities apply after mustering out."
      : "Dedicated career. Human careers with referee permission.";
    card.dataset.available = "true";
    card.dataset.species = key;
    card.append(selectionLabel(input, spec.name), element("p", spec.description),
      element("p", adjustments.join(" · ") || "Standard characteristics"),
      element("p", route));
    if (spec.abilities.length) card.append(element("p", spec.abilities.slice(0, 2).map(ability => ability.name).join(" · ")));
    card.append(detailPopover(spec.name, container => {
      container.append(element("p", route));
      if (key !== "human") container.append(element("p", "Species replaces the background skill. One fewer trait."));
      for (const ability of spec.abilities) {
        const text = element("p", undefined, "species-ability-detail");
        text.append(element("strong", `${ability.name}: `), ability.description);
        container.append(text);
      }
      container.append(sourceExcerpt(spec.page));
    }, "Details"));
    enableCardSelection(card, input);
    grid.append(card);
  }
  panel.append(legend, grid);
  return {panel, value: () => selected};
}

function speciesChangeForm() {
  byId("phase-title").textContent = "Change species";
  byId("explanation").textContent = "Review a species and confirm to return to your base scores.";
  byId("last-roll").replaceChildren();
  const current = character.state.species;
  const picker = speciesPicker(current, selection => { confirm.disabled = selection === current; });
  const confirm = decisionButton("Confirm species change", () => submit({kind: "change_species", value: picker.value()}));
  confirm.disabled = true;
  controls.append(picker.panel, confirm, decisionButton("Cancel species change", () => {
    drafts.delete("species-picker-open");
    renderStage();
  }, "btn"));
}

function readCreationDraft() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(CREATION_DRAFT));
    return typeof saved?.name === "string" ? saved : {};
  }
  catch { return {}; }
}

function updateCreationDraft(fields) {
  Object.assign(creationDraft, fields);
  sessionStorage.setItem(CREATION_DRAFT, JSON.stringify(creationDraft));
}

function clearCreationDraft() {
  creationDraft = {};
  sessionStorage.removeItem(CREATION_DRAFT);
}

function renderStage() {
  render();
  resetStagePosition();
  byId("phase-title").focus({preventScroll: true});
}

function characterSetup() {
  byId("phase-title").textContent = "Character setup";
  byId("explanation").textContent = "Characters are saved in this browser. Export JSON to keep a portable backup.";
  const form = element("form", undefined, "settings-start-form");
  const name = element("input");
  name.required = true;
  name.maxLength = 100;
  name.pattern = ".*\\S.*";
  name.value = creationDraft.name || "";
  name.addEventListener("input", () => updateCreationDraft({name: name.value}));
  field(form, "Name", name);
  const review = element("section");
  review.id = "generation-settings-review";
  const update = () => review.replaceChildren(settingsReview(savedGenerationSettings()));
  update();
  const dialog = byId("generation-settings-dialog");
  controls.append(form);
  form.append(element("h3", "Review generation settings"), review,
    decisionButton("Adjust generation settings", () => {
      byId("generation-settings-content").replaceChildren(generationSettingsForm(() => {
        update();
        dialog.close();
      }));
      dialog.showModal();
    }, "btn"), element("button", "Continue to species selection", "btn primary"));
  form.addEventListener("submit", event => {
    event.preventDefault();
    updateCreationDraft({name: name.value, selectingSpecies: true});
    renderStage();
  });
}

function characterSpeciesSelection() {
  byId("phase-title").textContent = "Choose a species";
  byId("explanation").textContent = "Review species abilities and adjustments before generating characteristics.";
  const form = element("form", undefined, "settings-start-form");
  const picker = speciesPicker(Object.hasOwn(catalog.species, creationDraft.species) ? creationDraft.species : "human",
    species => updateCreationDraft({species}));
  form.append(picker.panel, decisionButton("Back to character setup", () => {
    updateCreationDraft({selectingSpecies: false});
    renderStage();
  }, "btn"), element("button", "Confirm species and begin lifepath", "btn primary"));
  form.addEventListener("submit", event => {
    event.preventDefault();
    perform(async () => {
      const save = await keepBrowserPacket(await api("/local/characters", {
        name: creationDraft.name, options: savedGenerationSettings(), species: picker.value(),
      }));
      clearCreationDraft();
      useCharacter(save);
      byId("phase-title").focus({preventScroll: true});
    });
  });
  controls.append(form);
}

window.addEventListener("storage", event => {
  if (event.key === generationSettingsKey) {
    byId("generation-settings-review")?.replaceChildren(settingsReview(savedGenerationSettings()));
  }
});

function render(resetLog = false) {
  closeMechanicalDetail();
  controls.replaceChildren();
  byId("export-character").disabled = !character;
  renderSummary();
  renderLog(resetLog);
  renderScene();
  byId("term-context").textContent = "";
  if (!character) {
    byId("explanation").textContent = "";
    if (creationDraft.selectingSpecies && creationDraft.name?.trim()) characterSpeciesSelection();
    else characterSetup();
    return;
  }
  const {state, actions, derived, scene} = character;
  if (actions.change_species && drafts.has("species-picker-open")) return speciesChangeForm();
  let [title, description] = phases[state.phase];
  if (state.career && ["service", "switch_service", "train", "event", "continue", "resolve"].includes(state.phase)
      && scene?.kind !== "benefit") {
    const last = state.terms.at(-1);
    const active = ["service", "switch_service", "train", "event"].includes(state.phase) || scene?.kind === "event";
    const term = active ? {number: state.terms.length + 1, start_age: state.age - state.term_age_advance,
      end_age: state.options.term_length === "fixed" ? state.age + 4 : null} : last;
    if (term) {
      const age = term.end_age === null ? `Starts at age ${term.start_age}` : `Ages ${term.start_age}–${term.end_age}`;
      byId("term-context").textContent = `${careerTitle(term.career) || derived.career_name} · Term ${term.number} · ${age}`;
    }
  }
  if (state.phase === "assign" && state.options.generation === "points") {
    title = "Allocate characteristic points";
    description = "Distribute 42 points among STR, DEX, END, INT, EDU, and SOC.";
  } else if (state.phase === "service" && state.options.training === "roll") {
    title = "Roll a Service skill";
    description = "Roll on the printed Service table. A result already at level 1 leaves your background skill intact and allows another roll.";
  } else if (scene?.kind === "event") {
    title = "Career event";
    description = state.pending?.prompt || (scene.step ? "Resolve the next step when ready."
      : state.options.term_length === "fixed" ? "Review the outcome and acknowledge it to complete the term."
      : "Review the outcome. Acknowledging it rolls the term length.");
  } else if (scene?.kind === "aging") {
    const crisis = scene.step?.[0] === "Roll aging crisis"
      || state.log.slice(scene.first_entry - 1).some(entry => entry.text === "Aging crisis survival");
    title = crisis ? "Aging Crisis" : "Aging";
    description = state.pending?.prompt || (scene.step ? "Starting in term four, aging follows the career event."
      : "Review the result before continuing.");
  } else if (scene?.kind === "trait") {
    title = "Trait reward";
    description = "Resolve the reward granted by your trait.";
  } else if (scene?.kind === "benefit") {
    title = "Benefit reward";
    description = state.pending?.prompt || "Review your reward before spending another benefit or choosing traits.";
  } else if (state.phase === "continue") {
    title = "Term complete";
    description = state.forced ? "Your character must retire." : actions.continue ? phases.continue[1] : "You have reached the term limit.";
    const highlights = logHighlights(state.log.filter(entry =>
      logTermNumber(entry) === state.terms.length))
      .map(({text}) => text).filter(text => !/^Term \d+ completed|^Initial career benefit/.test(text));
    addList(byId("event-context"), "This term", highlights);
  } else if (state.phase === "benefits") {
    description += " Exchange at most once per skill, within the skill cap. Gold rolls have no separate limit.";
  } else if (state.phase === "traits") {
    description += ` Skill levels ${derived.skill_total}/${derived.skill_budget}.`;
    if (state.species !== "human" && !derived.trait_allowance) {
      description += " This species has no selectable traits after this number of terms.";
    }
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
  return prefix ? `${prefix}-fantasy-lifepath-character.json` : "fantasy-lifepath-character.json";
}

byId("new-character").addEventListener("click", () => {
  if (busy) return;
  if (activeBrowserSave() === character?.id) setActiveBrowserSave(null);
  clearCreationDraft();
  clearCharacter();
  resetStagePosition();
  notice.textContent = "Existing characters remain available under Resume.";
  byId("phase-title").focus({preventScroll: true});
});

async function readSaveView(id) {
  const save = await readBrowserSave(id);
  if (!save) throw new Error("This character is no longer in this browser.");
  const data = validBrowserPacket(await api("/local/resume", save));
  if (data.id !== id || !sameBrowserRevision(await readBrowserSave(id), save) || !sameBrowserRevision(save, data)) {
    throw staleBrowserSave();
  }
  return data;
}

async function loadCharacter(id) {
  if (!await readBrowserSave(id)) {
    saveIndex.delete(id);
    if (activeBrowserSave() === id) setActiveBrowserSave(null);
    if (character?.id === id) clearCharacter();
    else renderLibrary();
    notice.textContent = "This character is no longer in this browser.";
    return false;
  }
  useCharacter(await readSaveView(id));
  return true;
}

function resume(id) {
  if (id) return perform(() => loadCharacter(id));
}

saveChanges?.addEventListener("message", async ({data: id}) => {
  if (!CHARACTER_ID.test(id)) return;
  try {
    const row = await readBrowserStore("characters", "get", id);
    if (row) saveIndex.set(id, row.summary);
    else saveIndex.delete(id);
    if (character?.id === id && !row) {
      clearCharacter();
      notice.textContent = "This character was deleted in another tab.";
    } else if (character?.id === id && character.revision !== row?.save.revision) {
      notice.textContent = "This character changed in another tab. Resume it to see the latest progress.";
    }
    document.dispatchEvent(new Event("soc2-library-change"));
  } catch (error) {
    notice.textContent = error.message;
  }
});

document.addEventListener("soc2-library-change", renderLibrary);

byId("saved-character").addEventListener("change", event => resume(event.target.value));
byId("import-character").addEventListener("change", event => {
  const input = event.target;
  const file = input.files[0];
  if (file) perform(async () => {
    try {
      if (file.size > 2 * 1024 * 1024) throw new Error("This character file exceeds 2 MiB.");
      useCharacter(await keepBrowserPacket(await api("/local/import", JSON.parse(await file.text()))));
    }
    finally { input.value = ""; }
  });
});

async function syncSpellDraft(id) {
  if (localSpellDraft(id) === null) return;
  for (let attempt = 0; attempt < 3; attempt++) {
    const latest = await readSaveView(id);
    if (!latest.actions.spell) return;
    const spells = [...pendingSpells(latest)];
    if (spells.length === latest.state.spell_draft.length &&
        spells.every((name, index) => name === latest.state.spell_draft[index])) {
      if (character?.id === id && character.revision !== latest.revision) useCharacter(latest);
      return;
    }
    try {
      const updated = await applyBrowserCommand(id, {
        action_id: actionId(), revision: latest.revision, action: {kind: "spell_draft", spells},
      });
      if (character?.id === id) useCharacter(updated);
      const current = [...pendingSpells(updated)];
      if (current.length === spells.length && current.every((name, index) => name === spells[index])) return;
    } catch (error) {
      if (error.status !== 409) throw error;
    }
  }
  throw new Error("The spell draft is changing. Try exporting again after your selections settle.");
}

async function syncTraitDraft(id) {
  if (readTraitDraft(id) === null) return;
  for (let attempt = 0; attempt < 3; attempt++) {
    const latest = await readSaveView(id);
    if (!latest.actions.trait) return;
    const picks = [...traitSelections(latest).values()];
    if (JSON.stringify(picks) === JSON.stringify(latest.state.trait_draft)) {
      if (character?.id === id && character.revision !== latest.revision) useCharacter(latest);
      return;
    }
    try {
      const updated = await applyBrowserCommand(id, {
        action_id: actionId(), revision: latest.revision, action: {kind: "trait_draft", trait_choices: picks},
      });
      if (character?.id === id) useCharacter(updated);
      if (JSON.stringify([...traitSelections(updated).values()]) === JSON.stringify(picks)) return;
    } catch (error) {
      if (error.status !== 409) throw error;
    }
  }
  throw new Error("The trait draft is changing. Try exporting again after your selections settle.");
}

async function downloadCharacter(id) {
  try {
    await syncSpellDraft(id);
    await syncTraitDraft(id);
  } catch {
    throw new Error("The draft could not be included in the export. Your selections are still in this browser. Try exporting again.");
  }
  const data = await readBrowserSave(id);
  if (!data) throw new Error("This character is no longer in this browser.");
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type: "application/json"}));
  const link = element("a");
  link.href = url;
  link.download = exportName(data.state.name);
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  return data;
}

byId("export-character").addEventListener("click", () => {
  if (character) perform(() => downloadCharacter(character.id));
});

renderLibrary();
render();
perform(async () => {
  await initializeBrowserSaves();
  renderLibrary();
  const savedActive = activeBrowserSave();
  if (globalThis.fantasyRules) {
    notice.textContent = "Loading the browser rules engine…";
    await globalThis.fantasyRules.connect();
    notice.textContent = "";
  }
  if (savedActive) await loadCharacter(savedActive);
});
