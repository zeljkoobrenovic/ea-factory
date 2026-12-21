---
name: edit-data-architecture
description: "TOGAF Phase C (data) for an ea-factory architecture: subject areas and business data entities with classification, personal data, owner, steward unit, retention, key attributes, relationships with cardinality and the system-of-record application, in data/data-entities.json; aligns CRUD access in the application portfolio."
---

Read [workspace paths](../_references/workspace.md) when using this skill in a separate data project.

# Edit the data architecture (Phase C, data)

Read the [model reference](../_references/metamodel.md), the file and the
applications file first.

## Method

- Subject areas (6–10) are business-meaningful groupings (Party, Product &
  Offer, Order, Subscription, Usage, Billing, Network Resource, Service
  Assurance). Telecom architectures can lean on the TM Forum SID; other
  industries on their reference models. Each area has an owner unit.
- Entities are conceptual/logical business objects, not tables. Give each:
  `classification` (`public|internal|confidential|restricted`), `personalData`,
  `ownerId` (accountable unit), `systemOfRecordId` (the one application that
  masters it), `retention`, 3–6 `keyAttributes` and `relationships` with a verb
  `label` and `cardinality` (`1..*`, `0..1`, `*..*`).
- Exactly one system of record per entity in the target state. Where the baseline
  has several (typical after a merger), mark the surviving one as system of
  record, give the others C/U access in `dataAccess`, and record the
  consolidation as a gap.
- Keep `dataAccess` in applications consistent: the system of record should hold
  at least `C`; readers hold `R`. The CRUD matrix shows conflicts as several `C`s.

```json
{"subjectAreas": [{"id": "sa-party", "name": "Party", "ownerId": "org-customer-data",
  "entities": [{"id": "de-customer", "name": "Customer", "classification": "confidential",
    "personalData": true, "ownerId": "org-consumer", "systemOfRecordId": "app-crm",
    "retention": "Contract + 2 years", "keyAttributes": ["customer id", "legal name"],
    "relationships": [{"targetId": "de-account", "label": "holds", "cardinality": "1..*"}]}]}]}
```
