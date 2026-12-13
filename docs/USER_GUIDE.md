# Fantasy Lifepath user guide

## Start and resume

Choose **New character**, enter a name, review settings, and select a species. Assign characteristics and follow the choices through career terms, retirement and the final summary. **Resume** opens a saved character at its recorded step. Selecting **New character** leaves the previous save in your browser library.

**Generation settings** sets defaults for future characters in this browser. Existing characters keep the settings captured at creation. Their summary shows which settings they use.

## Generation settings

| Setting | Choices and effect |
|---|---|
| Characteristics | Fixed array, six 2d6 rolls, or a 42-point allocation. Species adjustments apply after assigning the base scores. |
| Skill training | Choose skills or roll on the printed tables. The optional level-3 ceiling is separate from career and first-term limits. |
| Term length | Fixed four years, 1d6 years, or the project’s optional 2d3 years. |
| Human careers | A referee can allow non-human characters to enter eligible human careers. Revenants already follow a human career before transformation. |
| Career switching | Optional. The settings describe how the project assigns the benefit cost across careers. |
| Rank and campaign packages | Optional. Rank is determined at finalization where a table exists. A campaign package adds an eligible skill at level 1. |

[Core rules, project options and referee decisions](RULES.md)

## Manage and move characters

Use **Manage characters** to search, rename, resume, export, or delete a save. Completed, deceased and in-progress characters appear together. Deletion removes the selected browser copies after confirmation. **Export JSON** downloads one portable backup. **Import JSON** validates its journal and opens a separate copy. Keep your own exports if you want to recover deleted characters or move to a new browser.

When the sheet marks a reward for referee review, open its details and record the result agreed at your table. Examples include a named language, a relationship, the use of an equipment allowance, a Revenant mission, or the nature of a magic item.

## Browser storage and privacy

Fantasy Lifepath generates characters and validates exports within the browser. It uses IndexedDB for characters and browser storage for settings and drafts. A static host serves the program and rules catalog and may log file requests. Character contents and dice are processed locally. The optional HTTP/Docker fallback sends the save and action to the rules server.

Browsers, devices, and addresses with different hostnames, ports or protocols have separate libraries. Paths on one origin share site storage, so the previous `/soc2` library can carry forward to the static site on that same origin. Clearing site data, privacy mode and quota changes can affect saves. A failed action or write leaves the previous valid revision in place.

### Move from /soc2 or to a new device

1. Open the old address and choose **Manage characters**. Export the characters you want to keep and save the downloaded JSON files outside browser storage.
2. Open the new site and choose **Import JSON** for each backup. Each import is validated and added as a separate copy.
3. Resume each imported character, check its current step, and verify annotations on completed sheets. Keep the backups until the new setup is verified.

If you still have pre-IndexedDB filesystem saves, back up the original files and use **Manage characters → Migrate older saves** on the old combined app before exporting. The standalone test harness exposes the local legacy migration route for maintainer testing. Prefer JSON import if you already have exports.

[Setup](../README.md) · [Release notes](RELEASE_1_0_0_RC_2.md)
