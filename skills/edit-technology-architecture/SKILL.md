---
name: edit-technology-architecture
description: "TOGAF Phase D for an ea-factory architecture: technology reference model categories and components with vendor, version, hosting, standards status (emerging, standard, containment, retired), end of support, dependencies and replacements in technology/technology.json; aligns application technologyIds and dispensations."
---

Read [workspace paths](../_references/workspace.md) when using this skill in a separate data project.

# Edit the technology architecture (Phase D)

Read the [model reference](../_references/metamodel.md) and the technology and
applications files first.

## Method

- Categories form the technology reference model: e.g. Cloud & Hosting, Compute &
  Containers, Data Platforms, Databases, Integration & Messaging, Identity &
  Security, Observability, Developer Platform, End-user & Collaboration, Network
  (as IT sees it). 6–12 categories.
- Components are products or platform services the organization standardizes on.
  `standardStatus` is the Standards Information Base lifecycle:
  `emerging` (trial, limited use), `standard` (default choice),
  `containment` (no new use; existing allowed), `retired` (exit required).
  Each category should usually have one clear standard.
- Set `vendor`, `version`, `hosting` (`on-premises|private-cloud|public-cloud|
  saas|hybrid|edge`) and `endOfSupport` where vendor support ends inside the
  horizon; those appear as findings.
- `replacesIds` links a standard to the containment component it supersedes;
  `dependsOnIds` captures platform layering (Kubernetes → cloud landing zone).
- Every live application on a `containment` or `retired` component appears on the
  Compliance tab; either plan its migration (`retiredIn`, work package) or grant a
  dispensation that `waivesIds` the component.

```json
{"categories": [{"id": "databases", "name": "Databases", "description": "...", "components": [
  {"id": "tech-postgres", "name": "PostgreSQL", "vendor": "Open source", "version": "16",
   "standardStatus": "standard", "hosting": "public-cloud", "replacesIds": ["tech-oracle-11"]}]}]}
```
