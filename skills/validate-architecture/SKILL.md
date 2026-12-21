---
name: validate-architecture
description: "Validate an ea-factory architecture (JSON, schemas, IDs, references, vocabularies, dates, scores) and build its static site. Use after any edit, before reporting work as done, or when a build fails."
---

Read [workspace paths](../_references/workspace.md) when using this skill in a separate data project.

# Validate and build

```sh
python3 eascapes.py validate <id>            # all checks; exit 1 on errors
python3 eascapes.py validate <id> --strict   # modelling warnings fail too
python3 eascapes.py validate --all
python3 eascapes.py stats <id>
python3 eascapes.py build <id> [--sections start business elements ...]
python3 -m http.server 8000 --directory docs
```

Error messages name the file and JSON path, e.g.
`applications/applications.json domains[2].applications[4].capabilityIds[0]: unknown reference 'cap-x'`.
Fix the source, not the generated site. The [model reference](../_references/metamodel.md)
lists every check and warning.

A build refuses to run while model errors remain, rewrites `repository.js`, and
replaces only the selected sections. Element pages are the `elements` section.
After building, open `docs/<group>/<id>/start/index.html`. Report remaining warnings
with the reason each is accepted.
