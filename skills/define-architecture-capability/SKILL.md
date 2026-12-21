---
name: define-architecture-capability
description: "TOGAF Preliminary phase for an ea-factory architecture: architecture principles (statement, rationale, implications), governance bodies with chairs, members and decision rights, ADM tailoring per phase, compliance levels, review points and the repository, in preliminary/principles.json and preliminary/governance.json."
---

Read [workspace paths](../_references/workspace.md) when using this skill in a separate data project.

# Define the architecture capability (Preliminary)

Read the [model reference](../_references/metamodel.md), the two files and their
schemas before editing.

## What good looks like

- **Principles** are few, durable and contestable. Each has a one-sentence
  `statement`, a `rationale` tied to this organization's drivers and 2–4
  `implications` that cost something ("new applications publish events to the
  integration platform; point-to-point file transfers need a dispensation").
  Spread them over `business`, `data`, `application`, `technology`, `security`.
  Avoid motherhood statements nobody would argue against.
- **Governance bodies**: usually an Architecture Board (executive decisions,
  dispensations), one or more design authorities (solution reviews) and perhaps a
  data governance council. Chairs and members are `stakeholder` IDs, so author
  stakeholders (Phase A) in the same pass. `decisionRights` say what each body may
  approve.
- **ADM tailoring**: one entry per metamodel phase id (`preliminary`, `a`, `b`,
  `c-data`, `c-app`, `d`, `e`, `f`, `g`, `h`, `requirements`) with the approach,
  depth and artifacts this organization actually produces. Missing phases render
  with the default TOGAF purpose.
- **Compliance levels** follow TOGAF wording (Irrelevant, Consistent, Compliant,
  Conformant, Fully Conformant, Non-conformant) or the organization's own.
  `reviewPoints` name when projects meet the board (`bodyId`).

## Shape

```json
{"principles": [{"id": "pr-integrate-via-platform", "name": "Integrate through the platform",
  "domain": "application", "statement": "...", "rationale": "...", "implications": ["..."]}]}
```

```json
{"bodies": [{"id": "gb-arb", "name": "Architecture Board", "purpose": "...", "chairId": "sh-cto",
  "memberIds": ["sh-cio"], "cadence": "Monthly", "decisionRights": ["Approve dispensations"]}],
 "admTailoring": [{"phaseId": "b", "approach": "...", "depth": "...", "artifacts": ["..."]}],
 "compliance": {"levels": [{"name": "Compliant", "description": "..."}],
                "reviewPoints": [{"name": "Solution outline review", "when": "...", "bodyId": "gb-arb"}]},
 "repository": {"description": "...", "tools": ["ea-factory"]}}
```

Decisions reference principles through `principleIds`; a principle nobody applies
after Phase G may be decoration. Validate after editing.
