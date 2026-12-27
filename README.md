# EA Factory

Reusable skills, a shared metamodel and scripts for turning enterprise
architecture work into structured JSON and a static website. The structure
follows the TOGAF Architecture Development Method (ADM): principles and
governance, architecture vision, business, data, application and technology
architecture, gap analysis and migration roadmap, and governance with
requirements, decisions, risks and change requests.

**Requires Python 3.10+.** Creating, validating and building architectures uses
only the Python standard library. No frontend framework, package installation or
API key is required. Generated pages are plain HTML, CSS and vanilla JavaScript
that work as static files.

## Create your first architecture

```sh
git clone <this repository> ea-factory
cd ea-factory
python3 eascapes.py new my-org --group my-group --name "My Organization" --project ../my-architectures
cd ../my-architectures
python3 eascapes.py validate my-org
python3 eascapes.py build my-org
python3 -m http.server 8000 --directory docs
```

`new` creates a data project with a thin `eascapes.py` launcher, `eascapes.json`
(toolkit path and pinned commit), `AGENTS.md` and an empty, valid core scaffold under
`_config/architectures/my-group/my-org/`. It does **not** research or invent an
organization. To author one, ask your coding assistant:

```text
Use skills/new-architecture/SKILL.md to model the enterprise architecture of <organization>.
Sources: <links>. Mode: <sourced | illustrative>. Horizon: <baseline> to <target>.
Author _config/architectures/<group>/<id>/, validate it and build the site.
```

[ea-examples](../ea-examples) uses this same interface for its example
architectures (an illustrative architecture for the Dutch operator Odido).

## The model

### Start with the core

`new` creates only the core: seven element types that answer why, what, who, with
which systems and data, and when.

| Question | Element | Source |
| --- | --- | --- |
| Why? | objective | `vision/vision.json` |
| What must we be able to do? | capability | `business/capabilities.json` |
| Who owns it? | organization unit | `business/organization.json` |
| On which information? | data entity (in subject areas) | `data/data-entities.json` |
| With which systems? | application | `applications/applications.json` |
| What changes? | work package | `roadmap/roadmap.json` |
| By when? | plateau | `roadmap/roadmap.json` |

Everything else is optional. Add a part when someone asks a question the core cannot
answer:

| Add | When the question is |
| --- | --- |
| `technology` | What do our systems run on, and what goes out of support? |
| `interfaces` | What breaks if this system changes? |
| `value-streams` | Where in the flow to the customer does this matter? |
| `risks`, `requirements` | What could go wrong, and what must hold? |
| `decisions`, `principles` | Why did we choose this, and by which rule? |
| `stakeholders`, `governance` | Who must agree, and who decides? |

```sh
python3 eascapes.py add my-org technology risks
```

Drivers and goals (in `vision.json`) and gaps (in `roadmap.json`) are optional too. A
source file that is absent is a part you have not modelled, and the site shows only
views that have something in them. `new --full` creates every file at once.

### Every part

Each architecture is one folder, one JSON file per ADM deliverable:

| ADM phase | Source | Elements |
| --- | --- | --- |
| Preliminary | `preliminary/principles.json`, `preliminary/governance.json` | principles, governance bodies (+ ADM tailoring, compliance) |
| A — Architecture Vision | `vision/vision.json`, `vision/stakeholders.json` | drivers, goals, objectives, stakeholders |
| B — Business | `business/capabilities.json`, `value-streams.json`, `organization.json` | capabilities, value streams, organization units |
| C — Data | `data/data-entities.json` | subject areas, data entities |
| C — Applications | `applications/applications.json`, `interfaces.json` | applications, interfaces |
| D — Technology | `technology/technology.json` | technology components |
| E/F — Opportunities, Migration | `roadmap/roadmap.json` | plateaus, gaps, work packages |
| G/H, Requirements | `governance/decisions.json`, `requirements.json`, `risks.json` | decisions, dispensations, change requests, requirements, risks |

Element types, relation types, layers, ADM phases and vocabularies are defined once
in [`_config/_shared/ea-metamodel.json`](_config/_shared/ea-metamodel.json). Element
IDs share one namespace per architecture, so a field such as `capabilityIds`,
`changesIds` or `elementIds` can reference any element of an allowed type. The
loader (`_wiring/ea_model.py`) turns the files into a typed repository of elements
and directed relations; the validator, the generator and the browser views all read
that same repository. The [model reference](skills/_references/metamodel.md)
documents every file, reference and check.

## The website

For each architecture, `build` writes `docs/<group>/<id>/`. A page or view without content is
left out; in the ADM cycle its phase is grey.

- `start/` — the productscape-style shell: a searchable left sidebar (ADM phases
  with their views, then the repository by element type down to every element), a
  top bar and an inline page viewer. Its overview shows the ADM cycle as
  navigation, the vision, the layer mix and phase cards with counts. Section and
  element pages hide their own top navigation when shown inside the viewer.
- `preliminary/` — principles by domain, governance bodies, tailored ADM, metamodel.
- `vision/` — vision and scope, the driver → goal → objective chain, objectives with
  targets, and a power/interest stakeholder map.
- `business/` — capability map with heatmap lenses (importance, maturity, maturity
  gap, investment, application support, portfolio health), value streams,
  organization, and the capability × application matrix.
- `data/` — entities by subject area, application × entity CRUD matrix, conceptual
  relationships, classification and ownership.
- `applications/` — landscape coloured by TIME, lifecycle, criticality or sourcing; a
  TIME quadrant from business and technical fit; an integration graph and interface
  catalogue; the full catalogue.
- `technology/` — reference model, standards radar with end-of-support findings, and
  the application × technology matrix.
- `roadmap/` — a Gantt roadmap with plateaus and dependencies, transition
  architectures derived from application introduce/retire plateaus, gap analysis
  and work packages.
- `governance/` — architecture decisions (ADRs), requirements traceability, risk
  heatmap and register, dispensations and standards findings, change requests.
- `elements/<id>.html` — one page per element: properties, every relationship in
  both directions, and its neighbourhood.
- `repository.js` — the generated repository every page reads.

## Commands

Run from the data project root, or from the toolkit with `--project PATH`.

| Command | Purpose |
| --- | --- |
| `new ID --group GROUP [--name --description --full]` | Create an empty core scaffold, or every part with `--full`; refuses duplicate IDs |
| `add ID PART ...` | Add optional parts, such as `technology` or `risks`, as empty source files |
| `list` | List registered architectures and their groups |
| `info` | Locate the toolkit, project, schemas, metamodel and skills |
| `validate ID` / `validate --all` | JSON, schemas, IDs, references, vocabularies, dates; warnings for modelling gaps |
| `validate ID --strict` | Treat modelling warnings as errors |
| `stats ID` | Element counts per metamodel type |
| `build ID` / `build --all` | Generate the site and the catalog at `docs/index.html` |
| `build ID --sections business elements` | Rebuild selected sections only |
| `images ID [--kind overview plateaus icons] [--dry-run]` | Optional Gemini illustrations (see below) |
| `skills --target .claude/skills` | Copy the portable skills into the data project |
| `pin` | Record the checked-out toolkit commit in `eascapes.json` |

Builds stop on model errors before replacing any page. Groups named `hidden` build
but stay out of the catalog.

## Illustrations (optional)

Like Productscape, an architecture can carry Gemini-generated pictures. The prompts
are built from the model, so labels match the repository:

- `overview`: an enterprise context map at the top of the start page (customers,
  the enterprise as stacked capability, application, data and technology bands,
  partners and regulators).
- `plateaus`: one picture per plateau, drawn as one before/after series, at the
  top of each card in Roadmap → Transition Architectures.
- `icons`: black line-art icons for top-level capabilities, application domains,
  data subject areas and technology categories, used in group headers, the
  sidebar and element pages.

```sh
python3 eascapes.py images odido --dry-run --show-prompts   # no API calls, no writes
GEMINI_API_KEY=... python3 eascapes.py images odido --kind overview
python3 eascapes.py build odido
```

Images go to `<architecture>/media/` (`overview.*`, `plateaus/<id>.*`,
`icons/<id>.*`) with a `.prompt.txt` and `.alt.txt` beside each. Existing images
are reused unless `--overwrite` is given; `--only ID ...` narrows plateaus or icons.
The build copies the images into the site and lists them in `repository.js`; pages
fall back to the built-in SVG icons when an image is missing. Neither `validate`
nor `build` needs a key.

## Skills

Start with [enterprise-architecture](skills/enterprise-architecture/SKILL.md) to route
a request, or [new-architecture](skills/new-architecture/SKILL.md) for a complete
architecture. One skill per ADM phase covers narrower edits:
`define-architecture-capability`, `define-architecture-vision`,
`edit-business-architecture`, `edit-data-architecture`,
`edit-application-architecture`, `edit-technology-architecture`,
`plan-migration-roadmap`, `govern-architecture`, plus `validate-architecture` and
`review-architecture`.

| Toolkit owns | Data project owns |
| --- | --- |
| `skills/`, `_wiring/`, `_templates/` | `_config/architectures/<group>/<id>/` |
| `_config/_schema/`, `_config/_shared/ea-metamodel.json` | Generated `docs/` |
| `project-template/` | `eascapes.json`, the launcher, `AGENTS.md` |

## Reproducible toolkit selection

`eascapes.json` pins the toolkit commit; the launcher refuses a different commit.
`EASCAPES_HOME` changes the checkout path, keeping the pin check. Set
`EASCAPES_ALLOW_UNPINNED=1` for toolkit development, and run `python3 eascapes.py pin`
after verifying an upgrade. A `null` revision (for example, a toolkit that is not a
git checkout) disables the check.

## Verify the toolkit

```sh
python3 -m unittest discover -s tests -v
python3 skills/scripts/validate-skills.py
```

## Relationship to Productscape

EA Factory follows the conventions of productscape-factory: JSON sources in a
separate data project, a pinned toolkit, `${placeholder}` HTML templates with shared
`_imports`, standard-library generators, portable skills and validators. Productscape
models a product domain from the customer outward (customer-centric); EA Factory models
an enterprise through the ADM phases and a typed architecture repository
(portfolio-centric). A unified architecture (see
[unified-architecture-factory](https://github.com/zeljkoobrenovic/unified-architecture-factory)
and [unified-architecture-examples](https://github.com/zeljkoobrenovic/unified-architecture-examples))
reads both published sites, links them and checks them against evidence; EA Factory
itself does not depend on either.

MIT licensed; see [LICENSE](LICENSE).
