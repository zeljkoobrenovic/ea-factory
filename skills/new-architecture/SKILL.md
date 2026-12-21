---
name: new-architecture
description: "Create and author a complete TOGAF-inspired enterprise architecture with ea-factory, phase by phase through the ADM: principles and governance, vision and stakeholders, business, data, application and technology architecture, gaps, roadmap and governance. Use for a new architecture of an organization from scratch; use the phase skills for narrower edits."
---

# New enterprise architecture

Read [workspace paths](../_references/workspace.md) and the
[model reference](../_references/metamodel.md). This works in a fresh toolkit
clone or a separate data project; examples are optional references.

## Frame and scaffold

Establish the organization, the request for architecture work (who needs which
decision, by when), the enterprise scope, the time horizon and whether the result
is sourced, inferred or illustrative. Ask only when the answer changes the model;
the [input prompt](ARCHITECTURE-PROMPT.md) lists what to capture.

```sh
python3 eascapes.py new my-org --group my-group --name "My Organization" --description "..."
```

Record scope, sources with access dates, assumptions, inventions and open questions
in `_architecture/ARCHITECTURE.md`, and a one-sentence `disclaimer` plus
`organization`, `baselineDate` and `targetDate` in `start/config.json`. A passing
scaffold validation is not evidence of an authored architecture.

## Author in ADM order

Read each phase skill when entering its phase.

1. **Preliminary** — `define-architecture-capability`: 10–16 principles across
   business, data, application, technology and security; the architecture board and
   design authorities; tailoring for every ADM phase.
2. **A Vision** — `define-architecture-vision`: stakeholders with power, interest and
   concerns; drivers → goals → measurable objectives; statement and scope.
3. **B Business** — `edit-business-architecture`: a 2–3 level capability map with
   heatmap scores and owners; value streams whose stages cite capabilities; the
   organization units that own things.
4. **C Data** — `edit-data-architecture`: subject areas and entities with
   classification, owner and a planned system of record.
5. **C Applications** — `edit-application-architecture`: the portfolio by domain with
   TIME, fit scores, capabilities served, CRUD and technology; then interfaces.
   Return to data and set each entity's `systemOfRecordId`.
6. **D Technology** — `edit-technology-architecture`: reference-model categories,
   standards status, hosting and end of support. Return to applications and fill
   `technologyIds`.
7. **E/F Roadmap** — `plan-migration-roadmap`: plateaus, consolidated gaps, work
   packages with dates, dependencies, objectives and changed elements; then set
   `introducedIn` / `retiredIn` on applications.
8. **G/H Governance** — `govern-architecture`: decisions citing principles,
   dispensations for real non-compliance, change requests, requirements traced to
   realizing elements, and risks mitigated by work packages.

Keep the story coherent: a driver should be visible as a goal, an objective, a gap,
a work package and finally a plateau that changes the landscape.

## Check and build

```sh
python3 eascapes.py validate my-org
python3 eascapes.py stats my-org
python3 eascapes.py build my-org
```

Then run `review-architecture`. Summarize scope, element counts, the
sourced/invented split, validation and build results, and remaining gaps.
