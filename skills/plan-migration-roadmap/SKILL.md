---
name: plan-migration-roadmap
description: "TOGAF Phases E and F for an ea-factory architecture: plateaus (baseline, transition and target architectures), consolidated gap analysis by domain, and work packages with programme, dates, status, budget band, sponsor, objectives served, gaps resolved, elements changed, dependencies and delivering plateau, in roadmap/roadmap.json; aligns application introducedIn/retiredIn."
---

Read [workspace paths](../_references/workspace.md) when using this skill in a separate data project.

# Plan the migration roadmap (Phases E and F)

Read the [model reference](../_references/metamodel.md) and all earlier phases
first; the roadmap is where they meet.

## Plateaus

A baseline (the architecture date), one to three transitions, and a target, each
with `date`, `description` and 2–4 `highlights` saying what is true at that point.
List them in date order. Plateaus are coherent, operable states, not quarters.

## Gaps (Phase E)

Consolidate gaps from every domain: `kind`
(`new|enhance|retire|consolidate|replace`), `domain` (a metamodel layer id:
`business`, `data`, `application`, `technology`, ...), `baseline` → `target` in a
sentence each, and the `elementIds` concerned. Typical sources: capabilities with
a large maturity gap, entities with several masters, `eliminate`/`migrate`
applications, `containment` technology near end of support, unmet requirements.

## Work packages (Phase F)

- Group into 3–6 `programme`s. Each package: `start`/`end` (`YYYY-MM`), `status`
  (`proposed|approved|in-progress|done|on-hold`), `budgetBand` (S–XL),
  `sponsorId`, `objectiveIds`, `gapIds`, `changesIds` (elements created,
  changed or retired), `dependsOnIds`, `plateauId` and concrete `deliverables`.
- Dependencies must respect dates (a package starts after what it depends on
  is done, or overlaps deliberately). Sequence by business value, risk and
  dependency, not by system.
- Every objective needs a contributing package; every gap should be resolved by
  one; packages that touch no objective are suspect.
- Set `introducedIn` / `retiredIn` on applications to the plateau the package
  delivers, so the Transition Architectures view shows +/− per plateau.

```json
{"plateaus": [{"id": "pl-baseline", "name": "Baseline 2026", "kind": "baseline", "date": "2026-12"}],
 "gaps": [{"id": "gap-two-billing", "name": "...", "kind": "consolidate", "domain": "application",
           "baseline": "...", "target": "...", "elementIds": ["app-billing-a", "app-billing-b"]}],
 "workPackages": [{"id": "wp-billing-migration", "name": "...", "programme": "One Stack", "status": "approved",
   "start": "2027-03", "end": "2028-09", "budgetBand": "XL", "sponsorId": "sh-cfo", "objectiveIds": ["obj-bss-count"],
   "gapIds": ["gap-two-billing"], "changesIds": ["app-billing-a"], "dependsOnIds": [], "plateauId": "pl-t2"}]}
```

Validate, build `roadmap`, and read the Gantt for impossible sequencing.
