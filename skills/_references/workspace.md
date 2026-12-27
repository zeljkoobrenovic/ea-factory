# Toolkit and data workspace

Run `python3 eascapes.py info` from the data project to locate its toolkit.
Source `_config/architectures/` and generated `docs/` paths refer to the data
project. `skills/`, `_wiring/`, `_templates/`, `_config/_schema/` and
`_config/_shared/ea-metamodel.json` refer to the toolkit. Installed skills use
relative links for shared references.

Use the project launcher for executable commands:

```sh
python3 eascapes.py list
python3 eascapes.py new my-architecture --group my-group --name "My Organization"
python3 eascapes.py add my-architecture technology   # an optional part, when needed
python3 eascapes.py validate my-architecture          # errors stop; warnings are gaps
python3 eascapes.py validate my-architecture --strict # warnings become errors
python3 eascapes.py stats my-architecture             # element counts per type
python3 eascapes.py build my-architecture
python3 eascapes.py build my-architecture --sections business elements
```

Use the schemas and `_templates/architecture/` for source shapes. The core scaffold has
empty collections, not a mature model. An ea-examples checkout can show depth and
structure, but it is optional; never assume a named example exists in a fresh
toolkit clone. Choose depth appropriate to the request instead of matching
example counts.
