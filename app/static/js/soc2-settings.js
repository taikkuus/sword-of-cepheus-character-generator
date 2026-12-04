"use strict";

const generationSettingsKey = "soc2-generation-settings-v1";
const generationSettingsGroups = [
  ["Starting characteristics", [
    ["generation", "Generation method", [
      ["fixed", "Fixed Array", "Core Rulebook · default", "Assign 5, 6, 7, 8, 9, and 10 in any order."],
      ["rolled", "Random", "Core Rulebook · optional rule", "Roll 2d6 six times and assign the results."],
      ["points", "42-Point Allocation", "Core Rulebook · optional rule + project bounds", "Distribute exactly 42 points with each starting characteristic between 2 and 12."],
    ]],
  ]],
  ["Training and terms", [
    ["training", "Skill training", [
      ["choose", "Choose", "Core Rulebook · default", "Choose a skill for each available training pick."],
      ["roll", "Roll", "Condensed Guide variant", "Choose an eligible table, then roll 1d6 in printed row order. Capped results leave the pick available."],
    ]],
    ["cap_three", "Level-3 starting skill cap", [
      [false, "Disabled", "Core Rulebook · default", "The first-term level-2 limit and final INT + EDU limit still apply."],
      [true, "Enabled", "Core Rulebook · optional rule", "Limit individual starting skills to level 3 after term one."],
    ], "Limit starting skills to level 3"],
    ["term_length", "Term length", [
      ["fixed", "Fixed 4 years", "Core Rulebook · default", "Every term lasts four years."],
      ["d6", "1d6 years", "Core Rulebook · optional rule", "Roll one six-sided die for the length of each term."],
      ["2d3", "2d3 years", "Project-specific option", "Roll two three-sided dice for the length of each term."],
    ]],
  ]],
  ["Careers and retirement", [
    ["nonhuman_human_careers", "Human careers for non-human species", [
      [false, "Disabled", "Core Rulebook · default", "Non-human characters use their dedicated career. Revenants always use a human lifepath."],
      [true, "Enabled", "Core Rulebook · referee permission", "Allow non-human characters to qualify for human careers and use their event tables."],
    ], "Allow non-human characters to pursue human careers"],
    ["switching", "Career switching", [
      [false, "Disabled", "Core Rulebook · default", "Finish the lifepath in one career."],
      [true, "Enabled", "Core Rulebook · optional rule", "Switch after a completed term and gain one new career Service skill at level 0."],
    ], "Allow career switching"],
    ["switch_penalty", "Career-switch benefit penalty", [
      ["new", "Remove benefit from new career", "Project-specific option · default", "Spend one benefit from the career you enter."],
      ["old", "Remove benefit from old career", "Project-specific option", "Spend one from the career you leave, or from the new term if the old balance is empty."],
      ["none", "Do not reduce benefits", "Project-specific option", "Keep the benefits from both careers."],
    ]],
    ["rank", "Rank", [
      [false, "Disabled", "Core Rulebook · default", "Retire without determining rank."],
      [true, "Enabled", "Core Rulebook · optional rule", "Roll separately for each career at finalization. Every two benefits exchanged for skills from that career grant one promotion."],
    ], "Determine career ranks"],
    ["campaign_packages", "Campaign skill packages", [
      [false, "Disabled", "Core Rulebook · default", "Finalize using the skills from the lifepath."],
      [true, "Enabled", "Core Rulebook · optional rule", "Choose one eligible package skill at level 1 or skip the package."],
    ], "Allow campaign skill packages"],
  ]],
];

function savedGenerationSettings() {
  let saved;
  try { saved = JSON.parse(localStorage.getItem(generationSettingsKey)); }
  catch { saved = {}; }
  return Object.fromEntries(generationSettingsGroups.flatMap(([, settings]) => settings.map(([key, , options]) => [
    key, options.find(([value]) => value === saved?.[key])?.[0] ?? options[0][0],
  ])));
}

function settingsNode(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function settingsReview(settings, {legacy = false, unrestrictedPoints = false, speciesProfile = true} = {}) {
  const review = settingsNode("dl", "", "settings-review");
  for (const [, group] of generationSettingsGroups) {
    for (const [key, name, options] of group) {
      if (key === "switch_penalty" && !settings.switching) continue;
      if (key === "nonhuman_human_careers" && !speciesProfile) continue;
      const [, value, source] = options.find(([value]) => value === settings[key]);
      const detail = settingsNode("dd", value);
      detail.append(settingsNode("small", key === "generation" && settings.generation === "points" && unrestrictedPoints
        ? "Core Rulebook · original point allocation bounds" : source));
      if (legacy && !["generation", "cap_three"].includes(key)) {
        detail.append(settingsNode("small", "Legacy default inferred"));
      }
      review.append(settingsNode("dt", name), detail);
    }
  }
  return review;
}

function generationSettingsForm(onSave) {
  const values = savedGenerationSettings();
  const form = settingsNode("form", "", "generation-settings");
  const status = settingsNode("p");
  status.setAttribute("role", "status");
  const inputs = {};
  const updateDependencies = () => {
    if (inputs.switch_penalty) inputs.switch_penalty.disabled = !values.switching;
  };
  for (const [title, group] of generationSettingsGroups) {
    const section = settingsNode("fieldset");
    section.append(settingsNode("legend", title));
    for (const [key, label, options, checkboxLabel] of group) {
      const row = settingsNode("div", "", "settings-field");
      const toggle = Boolean(checkboxLabel);
      const control = settingsNode(toggle ? "input" : "select");
      inputs[key] = control;
      control.setAttribute("aria-label", checkboxLabel || label);
      const field = settingsNode("label", "", toggle ? "settings-toggle" : "settings-select");
      const name = settingsNode("span", label);
      if (toggle) {
        control.type = "checkbox";
        control.checked = values[key];
        field.append(name, control, settingsNode("span", checkboxLabel));
      } else {
        for (const [value, title] of options) control.add(new Option(title, String(value)));
        control.value = String(values[key]);
        field.append(name, control);
      }
      const source = settingsNode("small");
      const description = settingsNode("p");
      description.id = `generation-setting-${key}`;
      control.setAttribute("aria-describedby", description.id);
      const update = () => {
        const [selected, , citation, text] = options.find(([choice]) =>
          toggle ? choice === control.checked : choice === control.value);
        values[key] = selected;
        source.textContent = citation;
        description.textContent = text;
        updateDependencies();
      };
      update();
      control.addEventListener("change", update);
      row.append(field, source, description);
      section.append(row);
    }
    form.append(section);
  }
  const save = settingsNode("button", "Save settings", "btn primary");
  form.append(save, status);
  form.addEventListener("submit", event => {
    event.preventDefault();
    try {
      localStorage.setItem(generationSettingsKey, JSON.stringify(values));
      status.textContent = "Settings saved.";
      onSave?.();
    } catch {
      status.textContent = "The browser could not save these settings.";
    }
  });
  return form;
}

document.getElementById("generation-settings-page")?.append(generationSettingsForm());
