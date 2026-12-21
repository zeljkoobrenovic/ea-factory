---
name: govern-architecture
description: "TOGAF Phases G and H and Requirements Management for an ea-factory architecture: architecture decisions (ADRs) with context, decision, consequences, alternatives, principles applied and elements affected; dispensations; change requests classified for Phase H; requirements traced to sources and realizing elements; and the risk register with likelihood, impact, owner and mitigating work packages."
---

Read [workspace paths](../_references/workspace.md) when using this skill in a separate data project.

# Govern the architecture (Phases G, H and Requirements)

Read the [model reference](../_references/metamodel.md) and the governance files.

## Decisions (`governance/decisions.json` → `decisions`)

ADR style: `title` as the decision ("Adopt a cloud-native BSS suite for consumer
billing"), `status` (`proposed|accepted|superseded|rejected`), `date`, `bodyId`,
`context` (forces), `decision`, `consequences` (positive and negative),
`alternatives` considered, `principleIds` applied and `elementIds` affected. When a
decision replaces an earlier one, set `supersedesId` on the new one and mark the old
one `superseded`.

## Dispensations and change requests

- `dispensations`: time-boxed exceptions with `reason`, `conditions`, `expires`,
  `waivesIds` (principle, decision or technology) and `elementIds`. Grant them for
  real findings on the Compliance tab, not hypothetically.
- `changeRequests`: Phase H triggers with `changeClass`
  (`simplification|incremental|re-architecting`), `status`, `raisedById`,
  affected elements and `outcome`. Re-architecting changes start a new cycle.

## Requirements (`governance/requirements.json`)

`kind` (`functional|quality|constraint|assumption`), `priority`
(`must|should|could|wont`), `status`, the `statement`, `acceptance` criteria,
`sourceIds` (stakeholders, drivers or principles that raise it) and
`realizedByIds` (architecture elements or work packages). Regulatory constraints
(privacy, lawful interception, telecom security, accessibility) belong here.

## Risks (`governance/risks.json`)

`likelihood` and `impact` 1–5, `category`, `status`
(`open|mitigating|accepted|closed`), `ownerId`, `elementIds` and
`mitigatedByIds` (work packages). Architecture risks are about the change itself
(cutover, vendor lock-in, data migration quality, skills) as well as the run state.
