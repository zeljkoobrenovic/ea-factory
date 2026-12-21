# EA Factory toolkit

This repository contains the TOGAF-inspired enterprise architecture toolkit:
authoring skills, JSON schemas, the shared metamodel, HTML templates and Python
generators. Example architectures live in the separate **ea-examples** repository.

`eascapes.py` is the public CLI. It reads project data from the current directory
or `--project` and passes `EASCAPES_PROJECT` to child scripts.
`_wiring/project_paths.py` distinguishes toolkit resources from project data.
Never infer the data project from the generator's installation directory.

- `_config/_shared/ea-metamodel.json`: layers, ADM phases, sections, element and
  relation types, vocabularies. Code and templates read it; do not hard-code them.
- `_config/_schema/`: closed JSON schemas, one per source file.
- `_wiring/ea_model.py`: the loader that builds elements and relations and checks
  references; the validator, generator and tests share it.
- `_wiring/architectures/generate-architecture-docs.py`: renders sections, element
  pages and `repository.js`.
- `_templates/`: one folder per section, `element/`, `catalog/`, `architecture/`
  (the empty starter) and `_imports/` (tokens, tabs, breadcrumbs, the `ea` library).
- `skills/`: canonical authoring and review instructions and validators.
- `project-template/`: launcher and agent instructions for data projects.
- `tests/`: CLI integration tests with a small complete fixture.

When adding an element type or relation, change the metamodel, the loader, the
schema, the starter, the reference map in `skills/_references/metamodel.md` and the
views that show it, together. Keep IDs lowercase and globally unique per
architecture. Preserve the HTML/CSS/vanilla-JavaScript approach; generated pages
must work from `file://` and static hosting. `docs/` is generated.
Optional illustrations come from
`_config/scripts/image-generation/generate_architecture_images_gemini_api.py`
(`eascapes.py images`); run it with `--dry-run` first and only spend API calls when
the user asks. The core workflow must never require an API key.

Run `python3 -m unittest discover -s tests -v` and
`python3 skills/scripts/validate-skills.py` after changes. To check rendered pages
for script errors, build an architecture and load the pages in a headless browser.
