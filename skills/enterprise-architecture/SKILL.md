---
name: enterprise-architecture
description: "Router and index for TOGAF-inspired enterprise architecture work with ea-factory: principles, vision, business, data, application and technology architecture, roadmaps and governance. Use for architecture work without a named phase, to orient in an architecture repository, or for the model, ID conventions and validate/build loop."
---

Read [workspace paths](../_references/workspace.md) when using this skill in a separate data project.

# Enterprise architecture (router)

Architectures are JSON under `_config/architectures/<group>/<id>/`, one file per
TOGAF ADM deliverable, typed by the shared metamodel and compiled into a static
site with a page per phase and per element. Read the
[model reference](../_references/metamodel.md) first; every skill depends on it.

## Pick a skill

| You want to… | Skill | ADM phase |
|---|---|---|
| Model a whole organization from scratch | `new-architecture` | all |
| Principles, governance bodies, ADM tailoring, compliance levels | `define-architecture-capability` | Preliminary |
| Vision statement, scope, stakeholders, drivers, goals, objectives | `define-architecture-vision` | A |
| Capability map and heatmap scores, value streams, organization | `edit-business-architecture` | B |
| Subject areas, data entities, classification, systems of record | `edit-data-architecture` | C (data) |
| Application portfolio, TIME, CRUD, interfaces | `edit-application-architecture` | C (applications) |
| Technology reference model, standards lifecycle, platforms | `edit-technology-architecture` | D |
| Gaps, work packages, plateaus, roadmap | `plan-migration-roadmap` | E, F |
| Decisions (ADRs), dispensations, change requests, requirements, risks | `govern-architecture` | G, H, Requirements |
| Check traceability, realism and balance | `review-architecture` | all |
| Validate references and build the site | `validate-architecture` | all |

## Working loop

1. Read `_architecture/ARCHITECTURE.md` and the files of the phase you will change.
2. Edit JSON; keep IDs stable and globally unique; use the reference map.
3. `python3 eascapes.py validate <id>`; fix every error, then review warnings.
4. `python3 eascapes.py build <id>` when the user wants the site or a view check.

Later phases reference earlier ones (applications → capabilities → owners; work
packages → objectives, gaps, elements; decisions → principles). When an ID changes,
update every file that cites it before validating.
