---
name: edit-business-architecture
description: "TOGAF Phase B for an ea-factory architecture: levelled capability map with importance, maturity, target maturity, investment and owners; value streams whose stages are enabled by capabilities; nested organization units, in business/capabilities.json, business/value-streams.json and business/organization.json."
---

Read [workspace paths](../_references/workspace.md) when using this skill in a separate data project.

# Edit the business architecture (Phase B)

Read the [model reference](../_references/metamodel.md) and the three files first.

## Capabilities

- A capability is *what* the business does, stable across reorganizations and
  technology: "Order Orchestration", not "SAP Order Module" or "Sales Team".
- Level 1: 6–10 strategic areas (customer-facing, product/service delivery,
  operations, management/support). Level 2: 4–7 each. Level 3 only where the
  heatmap needs finer resolution. Use nested `children`.
- Score every level-2 (and the level-1 parents): `importance` (`low|medium|high`),
  `maturity` and `targetMaturity` (1–5; 1 initial … 5 optimized), `investment`
  (`invest|maintain|divest`) and `ownerId` (organization unit). Vary the scores
  honestly; a uniformly amber map tells no story. High importance + low maturity
  + invest is where the roadmap should concentrate.
- Each leaf should be supported by at least one application; zero support is a
  gap, more than two supporting applications suggests redundancy.

## Value streams

- 3–7 end-to-end streams named from the stakeholder's view ("Acquire a
  subscriber", "Restore service"). `trigger`, `valueProposition`, `stakeholderIds`.
- 4–7 `stages`, each with a local `id` and the `capabilityIds` that enable it.
  Stages are not elements; capabilities they cite are.

## Organization

- Nested `units` with `kind` (business-unit, function, shared-service, partner,
  external), `location`, optional `headcount` band. Units own capabilities,
  applications, data and risks through those elements' `ownerId`.

```json
{"capabilities": [{"id": "cap-customer", "name": "Customer Management", "importance": "high",
  "maturity": 2, "targetMaturity": 4, "investment": "invest", "ownerId": "org-consumer",
  "children": [{"id": "cap-customer-onboarding", "name": "Customer Onboarding", "...": "..."}]}]}
```

After editing, rebuild `business` and check the heatmap lenses (maturity gap,
application support, portfolio health) for a credible picture.
