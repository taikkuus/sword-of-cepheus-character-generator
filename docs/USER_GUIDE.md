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

## Storage and privacy

The library is in IndexedDB. Browser storage also keeps generation and interface preferences. Browsers and devices have separate libraries, as do different hostnames, ports and protocols. Clearing site data, privacy mode, or storage limits can remove or prevent saves. A failed write leaves the last valid revision in the library.

Character data is sent to the backend for new actions, validation and rebuilding the active view. The standalone service keeps no character save files and has no accounts, analytics or advertising. Hosting providers and reverse proxies can keep their own logs. Already saved JSON can be downloaded from an open character while offline when there is no pending draft to validate.

## Migrate older server saves

Back up the original files and start the updated **combined** app with access to the old save directory at the original browser address. Use **Manage characters → Migrate older saves** and check the results. The migration retains original IDs and files. Export JSON before switching to a different address or browser. When the old list or server is unavailable, import individual JSON backups on the new installation. [Detailed migration and recovery procedure](MILESTONE_7_1.md#backup-and-migration)
