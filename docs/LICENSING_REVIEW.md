# Licensing and distribution review

This is a technical inventory for the project owner. The release candidate is for local acceptance. Public distribution needs the decisions below.

## Inventory

| Area | Evidence and current handling |
|---|---|
| Software | The fork preserves the inherited MIT notice and the original project credit. This covers the software license, including the unchanged MIT text in the release image. The inherited software notice does not resolve rights to separately sourced game data or artwork. |
| Fantasy rules | The current rules declaration identifies mechanical tables, paraphrases and corresponding procedures as Open Game Content under OGL 1.0a. The full license and Section 15 are bundled and available from About. Comparing the current Section 15 entries with the printed core pages 361–364 found matching entry text after normalizing layout. The core front matter also reserves Product Identity. |
| SRD 5.1 and condensed reference | The printed core front matter credits Wizards of the Coast LLC for SRD 5.1 under CC BY 4.0. The repository identifies adaptations in its rules-content notice and links to the source and license. The condensed reference credits T.W.Wombat and is used to compare character generation choices and inform the documented career classification. Its house-rule tables have not been shipped as core data. Trace specific SRD-derived portions and independently check any condensed-guide contributions before publication. |
| Names and descriptive content | The fantasy data use species and career identifiers, spell and trait labels, and original mechanical paraphrases with page citations. Earlier work replaced some proper names with neutral labels. Core Product Identity can include marks, setting and story elements even if a term is used in a mechanical table. Event, spell and trait labels need a focused final review. |
| Branding and assets | The browser, container and filenames use the approved working name **Fantasy Lifepath**. The new open-book favicon is original. The release screenshots show generated test characters. The production image contains no publisher artwork or Traveller screenshots. Source-title and publisher references remain in provenance and the required notices. |
| Inherited repository | The preserved Traveller documentation, historical tables, names, data, screenshots, spreadsheet, and two-page generated `demo_sheet.pdf` remain in the source fork or its history. The MIT code notice does not establish redistribution rights for this material. The standalone image and CI jobs exclude the inherited Traveller assets from distribution artifacts. |

[MIT software notice](../LICENSE) · [OGL 1.0a and Section 15](../licenses/OGL-1.0a.txt) · [Rules-content and SRD acknowledgements](../licenses/RULES-CONTENT.md) · [Milestone 4 source map](MILESTONE_4.md#rules-coverage-and-source-audit)

## What to confirm before wider distribution

- Have the project owner verify the OGL declaration and exact notices for each redistributed rules component. Confirm how the project should identify its own Open Game Content and any independently adapted SRD 5.1 elements.
- Confirm with Stellagama Publishing which names, descriptions, examples and species or career terms can appear in the public app, screenshots and marketing. Ask about any planned compatibility wording and distinguish permission to describe the rules source from permission to advertise compatibility. Publisher permission is unconfirmed. The unofficial status statement does not grant rights.
- The current fork slug contains the game title. Confirm whether this can remain public and appear in Docker source labels, attribution links and documentation. Keep the standalone app name separate from the source title. A neutral repository or distribution location may be needed after the owner decides.
- Review inherited Traveller material separately with the relevant rights holders or a qualified reviewer. Confirm the use of original descriptions, proper names, screenshots, the generated PDF and other inherited samples before promoting the combined repository. GitHub Releases can expose automatic source archives of the fork, so this review applies even when only the standalone image is intended for distribution. Use a separately cleared source distribution if needed.
- Unresolved Product Identity or trademark use in a planned artifact, uncertain notice coverage, or unresolved Traveller content in a promoted source archive blocks public distribution of that artifact. Record the owner’s clearance or remove the affected material before that release.

## Distribution controls checked

The current Git inventory and reachable history checks found `demo_sheet.pdf` as the inherited PDF. No private rulebook, complete private extract or personal character export was identified by the path and save-envelope review. That check is a focused inventory, with no claim of an exhaustive legal audit of every historical blob.

The standalone Docker build context is allowlisted. The standalone image copies only the selected fantasy data and assets, plus applicable notices. Its application routes expose those notices and named assets. The CI workflow publishes no artifacts from ordinary verification. The manual registry job builds only the standalone image from the reviewed source tag. Local PDFs and historical exports used in acceptance were kept outside tracked source. [Docker build context allowlist](../Dockerfile.fantasy.dockerignore)
