#!/usr/bin/env python3
"""Validate architectures: JSON schemas, the shared metamodel, IDs and references.

Usage: validate-architecture.py <architecture-id>... [--strict] [--quiet-warnings]

Errors (exit 1): invalid JSON, schema violations, malformed or duplicate IDs,
unknown references, references to the wrong element type, values outside the
metamodel vocabularies, malformed dates and scores. Warnings are modelling gaps
(an application supporting no capability, an objective no work package serves,
an orphan element); --strict turns them into errors.
"""
import argparse
import os
from pathlib import Path
import sys

TOOLKIT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TOOLKIT / '_wiring'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import project_paths
from architecture_paths import resolve_architecture_dir
from ea_model import ARTIFACTS, load_metamodel, load_repository, read_json
from schema_check import load_schema, validate as schema_validate


def schema_for(relative):
    name = Path(relative).stem
    return TOOLKIT / '_config/_schema' / f'{name}.schema.json'


def check(architecture_dir, metamodel):
    errors = []
    for relative in ARTIFACTS:
        path = architecture_dir / relative
        if not path.is_file():
            continue
        try:
            data = read_json(path)
        except ValueError as error:
            errors.append(f'{relative}: invalid JSON: {error}')
            continue
        schema_path = schema_for(relative)
        if schema_path.is_file():
            errors.extend(f'{relative} {problem}' for problem in schema_validate(data, load_schema(schema_path)))
    config_path = architecture_dir / 'start/config.json'
    if config_path.is_file():
        config_id = read_json(config_path).get('id')
        if config_id != architecture_dir.name:
            errors.append(f'start/config.json: id {config_id!r} must equal the folder name {architecture_dir.name!r}')
    if errors:
        return errors, []
    repository = load_repository(architecture_dir, metamodel)
    return repository.errors, repository.warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('architectures', nargs='+')
    parser.add_argument('--strict', action='store_true', help='Treat modelling warnings as errors.')
    parser.add_argument('--quiet-warnings', action='store_true', help='Print only the warning count.')
    args = parser.parse_args()
    project_paths.configure(project_paths.resolve_project_root())
    metamodel = load_metamodel(project_paths.SHARED_CONFIG_ROOT / 'ea-metamodel.json')
    failed = False
    for architecture_id in args.architectures:
        architecture_dir = resolve_architecture_dir(architecture_id, project_paths.ARCHITECTURES_ROOT)
        errors, warnings = check(architecture_dir, metamodel)
        if args.strict:
            errors, warnings = errors + [f'(strict) {w}' for w in warnings], []
        for error in errors:
            print(f'ERROR {architecture_id}: {error}', file=sys.stderr)
        if warnings and not args.quiet_warnings:
            for warning in warnings:
                print(f'warning {architecture_id}: {warning}')
        status = 'FAILED' if errors else 'ok'
        print(f'{architecture_id}: {status} ({len(errors)} errors, {len(warnings)} warnings)')
        failed = failed or bool(errors)
    return 1 if failed else 0


if __name__ == '__main__':
    os.environ.setdefault('PYTHONUTF8', '1')
    sys.exit(main())
