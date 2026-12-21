---
name: define-architecture-vision
description: "TOGAF Phase A for an ea-factory architecture: vision statement, scope, constraints and assumptions, stakeholder map with power, interest and concerns, and the motivation chain of drivers, goals and measurable objectives in vision/vision.json and vision/stakeholders.json."
---

Read [workspace paths](../_references/workspace.md) when using this skill in a separate data project.

# Define the architecture vision (Phase A)

Read the [model reference](../_references/metamodel.md) and both files first.

## Method

- **Statement**: one or two sentences describing the target state in business
  terms, not technology. `summary` explains the bet. `scope` lists in/out of scope,
  the time horizon, constraints (regulation, contracts, budget) and assumptions.
- **Stakeholders**: executives, business owners, regulators, partners, delivery and
  operations. `power` and `interest` are `low|medium|high`; the page places `high`
  as the upper half. Concerns are questions this stakeholder needs answered; they
  should be answerable by some view of the architecture.
- **Drivers** (`external` or `internal`) are forces: regulation, competition,
  integration after a merger, cost of run, customer expectations. Cite `source`
  when sourced.
- **Goals** are qualitative intents and cite the drivers that motivate them
  (`driverIds`). 4–7 goals is typical.
- **Objectives** are SMART: `measure`, `baseline`, `target`, `dueDate`, and the
  goals they realize. Every objective should later receive at least one work
  package (`objectiveIds` in the roadmap); the validator warns otherwise.

## Shape

```json
{"statement": "...", "summary": "...",
 "scope": {"timeHorizon": "2027–2029", "inScope": [], "outOfScope": [], "constraints": [], "assumptions": []},
 "drivers": [{"id": "drv-merger", "name": "...", "kind": "internal", "description": "...", "source": "..."}],
 "goals": [{"id": "goal-one-stack", "name": "...", "description": "...", "driverIds": ["drv-merger"]}],
 "objectives": [{"id": "obj-bss-count", "name": "...", "goalIds": ["goal-one-stack"], "ownerIds": ["sh-cio"],
                 "measure": "Number of billing stacks", "baseline": "3", "target": "1", "dueDate": "2029-06"}]}
```

```json
{"stakeholders": [{"id": "sh-cio", "name": "Chief Information Officer", "category": "Executive",
  "power": "high", "interest": "high", "concerns": ["..."], "viewpoints": ["applications", "roadmap"]}]}
```

Never fabricate baselines for a real organization in sourced mode; say
"to be measured" instead.
