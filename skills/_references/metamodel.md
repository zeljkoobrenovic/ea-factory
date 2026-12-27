# Enterprise architecture model — shared reference

Single source of truth for files, element types, IDs, references and the
validate → build loop that every architecture skill relies on. Read it once per
session before editing an architecture.

## Repository shape

```
_config/architectures/<group>/<id>/   JSON source of truth (edit here)
_templates/<section>/                 HTML views (presentation only)
_wiring/ea_model.py                   loader: elements, relations, checks
_wiring/architectures/                generator
docs/<group>/<id>/                    generated site (never hand-edit)
```

The pipeline is one-directional: sources + metamodel + templates → `docs/`. The
generator writes `repository.js` (every element, relation and source) and one
page per section plus one page per element. Sections are replaced on rebuild.

## Core and optional parts

Required: `start/config.json`, `vision/vision.json`, `business/capabilities.json`,
`business/organization.json`, `data/data-entities.json`,
`applications/applications.json` and `roadmap/roadmap.json`. They hold the seven core
types: `objective`, `capability`, `organization-unit`, `data-entity`, `application`,
`work-package`, `plateau`.

Every other file is optional, as are `drivers`, `goals` and `gaps` inside the core
files. An absent file is a part not modelled: no page, no menu entry, no warning. Add
one with `python3 eascapes.py add <id> <part>`, where the part is the file name without
`.json`. References into a part that is absent fail, so leave those fields out.

## Files by ADM phase

| Phase | File | Elements it defines |
|---|---|---|
| Identity | `start/config.json` | – (name, description, organization, horizon, disclaimer) |
| Preliminary | `preliminary/principles.json` | `principle` |
| Preliminary | `preliminary/governance.json` | `governance-body` (+ ADM tailoring, compliance levels, review points, repository) |
| A Vision | `vision/vision.json` | `driver`, `goal`, `objective` (+ statement, scope) |
| A Vision | `vision/stakeholders.json` | `stakeholder` |
| B Business | `business/capabilities.json` | `capability` (nested `children`, any depth) |
| B Business | `business/value-streams.json` | `value-stream` (stages are local, not elements) |
| B Business | `business/organization.json` | `organization-unit` (nested `children`) |
| C Data | `data/data-entities.json` | `subject-area`, `data-entity` |
| C Application | `applications/applications.json` | `application` (grouped in domains; domains are not elements) |
| C Application | `applications/interfaces.json` | `interface` |
| D Technology | `technology/technology.json` | `technology` (grouped in reference-model categories) |
| E/F Roadmap | `roadmap/roadmap.json` | `plateau`, `gap`, `work-package` |
| G/H Governance | `governance/decisions.json` | `decision`, `dispensation`, `change-request` |
| Requirements | `governance/requirements.json` | `requirement` |
| H Change | `governance/risks.json` | `risk` |
| Narrative | `_architecture/ARCHITECTURE.md` | – (request, scope, sources, assumptions, open questions) |

Exact shapes: `_config/_schema/<file>.schema.json` (closed objects: unknown keys
fail). Allowed enumerations: `vocabularies` in `_config/_shared/ea-metamodel.json`.

## IDs

- One namespace per architecture: every element ID is unique across all files.
- Lowercase slug `^[a-z0-9][a-z0-9-]*$`. Use type prefixes so references read well:
  `pr-` principle, `gb-` governance body, `sh-` stakeholder, `drv-` driver,
  `goal-`, `obj-` objective, `cap-` capability, `vs-` value stream, `org-` unit,
  `sa-` subject area, `de-` data entity, `app-`, `if-` interface, `tech-`,
  `pl-` plateau, `gap-`, `wp-` work package, `adr-` decision, `disp-`
  dispensation, `cr-` change request, `req-`, `risk-`.
- Value-stream stage IDs and application-domain / technology-category IDs are
  local grouping keys, not elements.
- IDs are stable. Renaming one breaks every reference; search all files first.

## Reference map (field → relation → allowed target)

```
governance-body.chairId / memberIds   stakeholder  -member-of->  body
goal.driverIds                        driver       -motivates->  goal
objective.goalIds                     objective    -realizes->   goal
objective.ownerIds                    stakeholder|organization-unit -owns-> objective
capability.children                   capability   -composes->   capability
capability.ownerId                    organization-unit -owns->  capability
value-stream.stakeholderIds           value-stream -serves->     stakeholder
stage.capabilityIds                   capability   -enables->    value-stream
organization-unit.children            unit         -composes->   unit
subject-area.ownerId, entity.ownerId  organization-unit -owns->  area / entity
entity.systemOfRecordId               application  -masters->    data-entity
entity.relationships[].targetId       data-entity  -associated-> data-entity
application.capabilityIds             application  -serves->     capability
application.ownerId                   organization-unit -owns->  application
application.dataAccess[].entityId     application  -accesses->   data-entity  (note = CRUD subset)
application.technologyIds             application  -uses->       technology
application.replacesIds               application  -replaces->   application
application.introducedIn / retiredIn  application  -introduced-in / retired-in-> plateau
interface.sourceId / targetId         application -sends-> interface -delivers-to-> application
interface.dataEntityIds / viaId       interface -carries-> entity, -implemented-with-> technology
technology.dependsOnIds / replacesIds technology -depends-on / replaces-> technology
gap.elementIds                        gap -concerns-> architecture element or requirement
work-package.objectiveIds             -contributes-to-> objective
work-package.gapIds / changesIds      -resolves-> gap, -changes-> architecture element
work-package.dependsOnIds / plateauId -depends-on-> work-package, -delivers-> plateau
work-package.sponsorId                stakeholder|organization-unit -sponsors-> work-package
decision.principleIds / elementIds    -applies-> principle, -affects-> any element
decision.supersedesId / bodyId        -supersedes-> decision; body -governs-> decision
dispensation.waivesIds / elementIds   -waives-> principle|decision|technology, -affects-> any
change-request.raisedById / elementIds stakeholder -raises-> CR; CR -affects-> any
requirement.sourceIds                 stakeholder|driver|principle -raises-> requirement
requirement.realizedByIds             architecture element|work-package -realizes-> requirement
risk.ownerId / elementIds / mitigatedByIds  owner -owns->, -affects-> any, work-package -mitigates->
```

"Architecture element" means capability, value-stream, organization-unit,
subject-area, data-entity, application, interface or technology.

## Scores and dates

- `maturity`, `targetMaturity` (capability), `businessFit`, `technicalFit`
  (application), `likelihood`, `impact` (risk): integers 1–5.
- Dates are `YYYY-MM` or `YYYY-MM-DD`. Work packages need `end >= start`.
  List plateaus in date order: baseline, transitions, target.
- TIME should agree with fit scores (invest: both ≥ 3; migrate: business ≥ 3,
  technical < 3; tolerate: business < 3, technical ≥ 3; eliminate: both < 3).
  A deliberate override is allowed but appears on the TIME page.

## Validation

`validate` runs, in order: JSON parsing, schemas, `start/config.json` id = folder
name, then the loader — ID syntax and uniqueness, reference existence and target
type, vocabularies, dates and scores, CRUD strings. Errors block builds.

Warnings are modelling gaps: an application supporting no capability, an
`eliminate` application without `retiredIn`, a leaf capability with no supporting
application, a data entity without system of record, an objective without a
contributing work package, plateaus out of date order, and orphan elements
(principles and plateaus exempt). Resolve them or record why in
`_architecture/ARCHITECTURE.md`.

## Facts, inferences and inventions

An architecture may be sourced, inferred or illustrative. Say which in
`start/config.json` `disclaimer` and in `ARCHITECTURE.md`. Never present an
invented system, vendor, budget, metric or decision as a verified fact about a
real organization.
