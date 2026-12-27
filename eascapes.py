#!/usr/bin/env python3
"""Create, validate and build TOGAF-inspired enterprise architectures with Python 3.10+ and its standard library."""
import argparse
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

TOOLKIT = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLKIT / '_wiring'))
from architecture_paths import discover_architecture_dirs, resolve_architecture_dir
import project_paths
from ea_model import ARTIFACTS, CORE, read_json

SECTIONS = ('start', 'preliminary', 'vision', 'business', 'data', 'applications', 'technology', 'roadmap',
            'governance', 'elements')
# Parts to add to the core when a question needs them: {name: source file}.
PARTS = {Path(name).stem: name for name in ARTIFACTS if name not in CORE}
# Groups whose architectures build normally but stay out of the shared site index.
UNLISTED_GROUPS = frozenset({'hidden'})
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def revision():
    result = subprocess.run(['git', '-C', str(TOOLKIT), 'rev-parse', '--show-toplevel'], capture_output=True, text=True)
    if result.returncode or Path(result.stdout.strip()).resolve() != TOOLKIT:
        return None
    return subprocess.check_output(['git', '-C', str(TOOLKIT), 'rev-parse', 'HEAD'], text=True).strip()


def run_script(relative, arguments, project, quiet=False):
    env = dict(os.environ, EASCAPES_PROJECT=str(project), PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1')
    env.update(project_paths.render_environment())
    result = subprocess.run([sys.executable, str(TOOLKIT / relative), *arguments], cwd=project,
                            env=env, capture_output=quiet, text=True)
    if result.returncode:
        if quiet:
            sys.stderr.write(result.stdout + result.stderr)
        raise RuntimeError(f'{relative} failed (exit {result.returncode}).')
    if quiet and result.stdout.strip():
        print(result.stdout.strip().splitlines()[-1])


def architectures_root(project):
    return project / '_config/architectures'


def selected(args):
    root = architectures_root(args.project)
    if args.architecture:
        return [resolve_architecture_dir(args.architecture, root)]
    if not args.all:
        raise ValueError('Choose an architecture ID or pass --all.')
    found = [p for p in discover_architecture_dirs(root) if (p / 'start/config.json').is_file()]
    if not found:
        raise ValueError('No registered architectures. Create one with: python3 eascapes.py new <id> --group <group>')
    return found


def preflight(architectures):
    """Check inputs before generators replace previously built pages."""
    for architecture in architectures:
        missing = [name for name in CORE if not (architecture / name).is_file()]
        if missing:
            raise ValueError(f'{architecture.name}: missing required sources: {", ".join(missing)}')
        for path in architecture.rglob('*.json'):
            try:
                read_json(path)
            except ValueError as error:
                raise ValueError(f'{path}: invalid JSON: {error}') from error
        config = read_json(architecture / 'start/config.json')
        for field in ('name', 'description'):
            if not isinstance(config.get(field), str) or not config[field].strip():
                raise ValueError(f'{architecture.name}: start/config.json needs a nonempty {field}.')


def init_project(project):
    project.mkdir(parents=True, exist_ok=True)
    if project == TOOLKIT:
        return
    if not (project / 'eascapes.json').exists():
        write_json(project / 'eascapes.json', {'toolkit': os.path.relpath(TOOLKIT, project), 'revision': revision()})
    if not (project / 'eascapes.py').exists():
        shutil.copy2(TOOLKIT / 'project-template/eascapes.py', project / 'eascapes.py')
    for name in ('AGENTS.md', '.gitignore'):
        if not (project / name).exists():
            shutil.copy2(TOOLKIT / 'project-template' / name, project / name)


def new_architecture(args):
    for label, value in (('architecture ID', args.architecture), ('group', args.group)):
        if not SLUG.fullmatch(value) or value == 'start':
            raise ValueError(f'{label} must be a lowercase slug; "start" is reserved.')
    root = architectures_root(args.project)
    if any(p.name == args.architecture for p in discover_architecture_dirs(root)):
        raise ValueError(f'Architecture ID {args.architecture!r} already exists. IDs are unique across groups.')
    destination = root / args.group / args.architecture
    if destination.exists():
        raise ValueError(f'Refusing to overwrite {destination}.')
    name = args.name or args.architecture.replace('-', ' ').title()
    description = args.description or f'{name}: an unauthored enterprise architecture scaffold.'
    replacements = {'__ARCHITECTURE_ID__': args.architecture, '__ARCHITECTURE_NAME__': name,
                    '__ARCHITECTURE_DESCRIPTION__': description}
    init_project(args.project)
    starter = TOOLKIT / '_templates/architecture'
    for source in starter.rglob('*'):
        if source.is_file() and (args.full or source.relative_to(starter).as_posix() not in PARTS.values()):
            content = source.read_text(encoding='utf-8')
            for token, replacement in replacements.items():
                value = json.dumps(replacement)[1:-1] if source.suffix == '.json' else replacement
                content = content.replace(token, value)
            target = destination / source.relative_to(starter)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding='utf-8')
    print(f'Created {destination}\nThe scaffold has empty collections. '
          'Author it with skills/new-architecture/SKILL.md, phase by phase.')
    if not args.full:
        print(f'It is the core. Add a part when a question needs it: python3 eascapes.py add {args.architecture} <part>\n'
              f'Parts: {", ".join(PARTS)}')


def add_parts(args):
    destination = resolve_architecture_dir(args.architecture, architectures_root(args.project))
    existing = [part for part in args.parts if (destination / PARTS[part]).exists()]
    if existing:
        raise ValueError(f'{args.architecture} already has: {", ".join(existing)}.')
    for part in dict.fromkeys(args.parts):
        target = destination / PARTS[part]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(TOOLKIT / '_templates/architecture' / PARTS[part], target)
        print(f'Added {target}')


def validate(args):
    architectures = selected(args)
    preflight(architectures)
    arguments = [p.name for p in architectures] + (['--strict'] if args.strict else [])
    run_script('skills/scripts/validate-architecture.py', arguments, args.project)


def build(args):
    architectures = selected(args)
    preflight(architectures)
    failures = []
    for architecture in architectures:
        arguments = [architecture.name] + (['--sections', *args.sections] if args.sections else [])
        try:
            run_script('_wiring/architectures/generate-architecture-docs.py', arguments, args.project, quiet=not args.verbose)
        except RuntimeError as error:
            failures.append(architecture.name)
            print(str(error), file=sys.stderr)
    build_index(args.project)
    if failures:
        raise RuntimeError(f'Build finished with {len(failures)} failure(s): {", ".join(failures)}')
    print(f'Site: {project_paths.DOCS_ROOT / "index.html"}')


def build_index(project):
    docs = project_paths.DOCS_ROOT
    groups = {}
    for architecture in discover_architecture_dirs(architectures_root(project)):
        page = Path(architecture.parent.name) / architecture.name / 'start/index.html'
        if architecture.parent.name in UNLISTED_GROUPS or not (docs / page).is_file():
            continue
        config = read_json(architecture / 'start/config.json')
        organization = (config.get('organization') or {}).get('industry', '')
        groups.setdefault(architecture.parent.name, []).append(
            '<li><a href="' + html.escape(page.as_posix(), quote=True) + '">' + html.escape(config['name']) +
            '</a><span class="meta">' + html.escape(organization) + '</span><p>' + html.escape(config['description']) +
            '</p></li>')
    content = '\n'.join('<section><h2>' + html.escape(group.replace('-', ' ').title()) + '</h2><ul>' +
                        '\n'.join(cards) + '</ul></section>' for group, cards in sorted(groups.items()))
    template = (project_paths.TEMPLATES_ROOT / 'catalog/index.html').read_text(encoding='utf-8')
    docs.mkdir(parents=True, exist_ok=True)
    (docs / 'index.html').write_text(template.replace('${architectures}', content), encoding='utf-8')
    (docs / '.nojekyll').touch()


def pin(args):
    config_path = args.project / 'eascapes.json'
    if args.project == TOOLKIT or not config_path.is_file():
        raise ValueError(f'No eascapes.json in {args.project}; run pin from a data project root.')
    current = revision()
    if not current:
        raise ValueError(f'The toolkit at {TOOLKIT} is not a git checkout, so there is no commit to pin.')
    config = read_json(config_path)
    previous = config.get('revision')
    config['revision'] = current
    write_json(config_path, config)
    print(f'Already pinned to {current}' if previous == current else f'Pinned toolkit {previous or "(none)"} -> {current}')


def images(args):
    """Optional Gemini illustrations; the core workflow never needs them."""
    architecture = resolve_architecture_dir(args.architecture, architectures_root(args.project))
    arguments = [architecture.name, '--kind', *args.kind]
    for flag in ('dry_run', 'overwrite', 'show_prompts'):
        if getattr(args, flag):
            arguments.append('--' + flag.replace('_', '-'))
    if args.only:
        arguments += ['--only', *args.only]
    if args.limit:
        arguments += ['--limit', str(args.limit)]
    if args.api_key_env:
        arguments += ['--api-key-env', args.api_key_env]
    run_script('_config/scripts/image-generation/generate_architecture_images_gemini_api.py', arguments, args.project)


def install_skills(args):
    """Copy portable instructions and shared references, keeping scripts in the toolkit."""
    destination = args.project / args.target
    sources = [p for p in sorted((TOOLKIT / 'skills').iterdir())
               if p.is_dir() and ((p / 'SKILL.md').is_file() or p.name == '_references')]
    conflicts = [p.name for p in sources if (destination / p.name).exists()]
    if conflicts and not args.update:
        raise ValueError(f'Skills already exist in {destination}: {", ".join(conflicts)}. Use --update to refresh them.')
    for source in sources:
        shutil.copytree(source, destination / source.name, dirs_exist_ok=args.update)
    print(f'Installed {len(sources) - 1} skills in {destination}')


def stats(args):
    """Print element counts per type, for reviewing an architecture's balance."""
    sys.path.insert(0, str(TOOLKIT / '_wiring'))
    from ea_model import load_metamodel, load_repository
    architecture = resolve_architecture_dir(args.architecture, architectures_root(args.project))
    repository = load_repository(architecture, load_metamodel(project_paths.SHARED_CONFIG_ROOT / 'ea-metamodel.json'))
    counts = {}
    for element in repository.elements.values():
        counts[element['type']] = counts.get(element['type'], 0) + 1
    for element_type in repository.metamodel['elementTypes']:
        print(f'{element_type["plural"]:<26} {counts.get(element_type["id"], 0):>4}')
    print(f'{"Relations":<26} {len(repository.relations):>4}')
    print(f'{"Errors / warnings":<26} {len(repository.errors):>4} / {len(repository.warnings)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', action='version', version='eascapes 0.1.0')
    commands = parser.add_subparsers(dest='command', required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument('--project', type=Path, help='Data project root (default: current directory).')

    new = commands.add_parser('new', parents=[common], help='Create an empty, buildable architecture with the core parts.')
    new.add_argument('architecture')
    new.add_argument('--group', required=True)
    new.add_argument('--name')
    new.add_argument('--description')
    new.add_argument('--full', action='store_true', help='Include every optional part.')
    new.set_defaults(action=new_architecture)
    add = commands.add_parser('add', parents=[common], help='Add optional parts to an architecture, as empty source files.')
    add.add_argument('architecture')
    add.add_argument('parts', nargs='+', choices=PARTS, metavar='PART', help=', '.join(PARTS))
    add.set_defaults(action=add_parts)

    for command, action in (('build', build), ('validate', validate)):
        sub = commands.add_parser(command, parents=[common])
        selection = sub.add_mutually_exclusive_group()
        selection.add_argument('architecture', nargs='?')
        selection.add_argument('--all', action='store_true')
        sub.set_defaults(action=action)
        if command == 'build':
            project_paths.add_render_arguments(sub)
            sub.add_argument('--sections', nargs='+', choices=SECTIONS)
            sub.add_argument('--verbose', action='store_true')
        else:
            sub.add_argument('--strict', action='store_true', help='Treat modelling warnings as errors.')

    listing = commands.add_parser('list', parents=[common], help='List registered architectures with their groups.')
    listing.set_defaults(action=lambda args: [print(f'{p.parent.name}/{p.name}') for p in
                                              discover_architecture_dirs(architectures_root(args.project))
                                              if (p / 'start/config.json').is_file()])
    info = commands.add_parser('info', parents=[common], help='Show toolkit and project paths.')
    info.set_defaults(action=lambda args: print(json.dumps({
        'toolkit': str(TOOLKIT), 'project': str(args.project), 'schemas': str(TOOLKIT / '_config/_schema'),
        'metamodel': str(project_paths.SHARED_CONFIG_ROOT / 'ea-metamodel.json'), 'skills': str(TOOLKIT / 'skills'),
        'revision': revision()}, indent=2)))
    statistics = commands.add_parser('stats', parents=[common], help='Count elements per metamodel type.')
    statistics.add_argument('architecture')
    statistics.set_defaults(action=stats)
    pinning = commands.add_parser('pin', parents=[common], help='Pin this project to the checked-out toolkit commit.')
    pinning.set_defaults(action=pin)
    media = commands.add_parser('images', parents=[common], help='Optional Gemini illustrations (requires credentials).')
    media.add_argument('architecture')
    media.add_argument('--kind', nargs='+', choices=('overview', 'plateaus', 'icons', 'all'), default=['all'])
    media.add_argument('--only', nargs='+', metavar='ID', help='Limit plateaus or icons to these IDs.')
    media.add_argument('--limit', type=int, default=0, help='Maximum new images; 0 means all.')
    media.add_argument('--dry-run', action='store_true', help='List targets without API calls or writes.')
    media.add_argument('--show-prompts', action='store_true')
    media.add_argument('--overwrite', action='store_true', help='Regenerate existing images.')
    media.add_argument('--api-key-env', choices=('GEMINI_API_KEY', 'GOOGLE_API_KEY'))
    media.set_defaults(action=images)
    skills = commands.add_parser('skills', parents=[common], help='Install portable skills into this project.')
    skills.add_argument('--target', default='.agents/skills', help='Skill directory, e.g. .agents/skills or .claude/skills.')
    skills.add_argument('--update', action='store_true', help='Refresh existing installed skills.')
    skills.set_defaults(action=install_skills)

    args = parser.parse_args()
    try:
        args.project = project_paths.resolve_project_root(args.project)
        project_paths.configure(args.project, **{name: getattr(args, name, None)
                                                 for name in ('output_dir', 'templates_dir', 'shared_config_dir')})
        args.action(args)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f'Error: {error}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
