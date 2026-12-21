---
name: edit-application-architecture
description: "TOGAF Phase C (applications) for an ea-factory architecture: application portfolio by domain with sourcing, vendor, lifecycle, TIME disposition, criticality, business and technical fit, owner, capabilities served, CRUD data access, technologies, successors and plateau timing; plus the interface catalogue with patterns, protocols, data carried and integration platform."
---

Read [workspace paths](../_references/workspace.md) when using this skill in a separate data project.

# Edit the application architecture (Phase C, applications)

Read the [model reference](../_references/metamodel.md), `applications.json`,
`interfaces.json` and the capability and data files first.

## Applications

- Group by application domain (CRM & Sales, Order Management, Billing, Network
  OSS, Digital Channels, Data & Analytics, ERP, Integration, ...). Domains are
  display groups, not elements.
- Required: `kind` (`custom|cots|saas|open-source|platform`), `lifecycle`
  (`planned|active|phasing-out|retired`) and `time`
  (`tolerate|invest|migrate|eliminate`). Also set `criticality`,
  `businessFit`/`technicalFit` (1–5, consistent with TIME), `ownerId`,
  `vendor`/`product`, `costBand` (S–XL) and `users`.
- `capabilityIds`: the leaf capabilities it really supports. `dataAccess`:
  `{entityId, access}` with access a CRUD subset in order (`CRUD`, `CRU`, `R`).
  `technologyIds`: the platforms it runs on or depends on.
- Migration timing: `introducedIn` for planned applications, `retiredIn` for
  phasing-out/eliminate ones (plateau IDs), and `replacesIds` on the successor.
  The Transition Architectures view derives live applications per plateau from
  these fields.
- Retired applications stay in the file only when history matters; give them
  `lifecycle: retired`.

## Interfaces

- One entry per significant flow: `sourceId` → `targetId`, `pattern`
  (`api|event|batch|file|database|manual`), `protocol`, `frequency`,
  `dataEntityIds` carried and `viaId` (integration platform, event broker or API
  gateway technology). Name them by business meaning ("Order handover to
  provisioning"), not by technology.
- Prefer modelling the hub explicitly via `viaId` rather than drawing every
  application to the middleware.

```json
{"domains": [{"id": "billing", "name": "Billing & Revenue", "applications": [
  {"id": "app-billing-legacy", "name": "...", "kind": "cots", "vendor": "...", "lifecycle": "phasing-out",
   "time": "eliminate", "criticality": "mission-critical", "businessFit": 2, "technicalFit": 1,
   "ownerId": "org-it-bss", "capabilityIds": ["cap-rating"], "dataAccess": [{"entityId": "de-invoice", "access": "CRUD"}],
   "technologyIds": ["tech-oracle-db"], "retiredIn": "pl-t2"}]}]}
```

Validate, then check the TIME page for dispositions that disagree with scores and
the CRUD matrix for multiple creators.
