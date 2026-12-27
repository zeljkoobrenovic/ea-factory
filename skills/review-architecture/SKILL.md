---
name: review-architecture
description: "Review an ea-factory architecture for traceability, realism and balance across ADM phases: motivation-to-roadmap chains, capability coverage, data mastering, portfolio health, standards compliance, roadmap feasibility and governance coverage. Use when an architecture is drafted, before sharing it, or when asked what is missing."
---

Read [workspace paths](../_references/workspace.md) when using this skill in a separate data project.

# Review an architecture

Read the [model reference](../_references/metamodel.md). Run `validate` and `stats`
first, then build and inspect the pages, or query the repository directly:

```python
import sys; sys.path.insert(0, '<toolkit>/_wiring')
from ea_model import load_repository
repo = load_repository('_config/architectures/<group>/<id>')
repo.related('app-x', 'serves')            # outgoing targets of one relation type
```

## Checklist

Review only the parts that are modelled. A missing optional part is a finding only when
the request needs it.

1. **Traceability** — pick three drivers (or objectives, without drivers); follow each through goal → objective →
   work package → changed elements → plateau. Breaks are findings.
2. **Business** — heatmap variety; high-importance, low-maturity capabilities have
   investment and work packages; no leaf capability is unsupported without reason.
3. **Data** — one system of record per entity; restricted/personal entities have
   owners, retention and realizing requirements.
4. **Applications** — TIME agrees with fit scores or is explained; every
   `eliminate` has `retiredIn` and a successor; critical apps have owners.
5. **Technology** — each category has a standard; containment/retired usage is
   planned out or under dispensation; end-of-support dates precede retirement.
6. **Roadmap** — dates and dependencies are feasible; budget bands plausible for the
   organization; plateaus show visible change; no orphan gaps.
7. **Governance** — principles are applied in decisions; superseded decisions are
   linked; top risks have owners and mitigations; must-requirements are realized.
8. **Honesty** — sourced facts, inferences and inventions are labelled in
   `ARCHITECTURE.md` and the disclaimer.

Report findings ranked by impact with the file and ID to change; fix them only
when asked.
