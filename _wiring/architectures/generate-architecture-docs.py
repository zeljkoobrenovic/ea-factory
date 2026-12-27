"""Render one architecture into docs/<group>/<architecture-id>/.

Every page reads the same repository.js (elements, relations, metamodel and the
raw sources) and renders its views in the browser, so a page needs no data
replacements beyond names. Sections are replaced wholesale; repository.js is
rewritten on every build.
"""
import argparse
import datetime
import html
import json
import os
from pathlib import Path
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import project_paths
from architecture_paths import resolve_architecture_dir
from ea_model import load_metamodel, load_repository, read_json

SECTIONS = ('start', 'preliminary', 'vision', 'business', 'data', 'applications', 'technology', 'roadmap',
            'governance', 'elements')
IMPORTS = {
    'tokens_style': 'tokens/style',
    'tabs_style': 'tabs/style',
    'tabs_script': 'tabs/script',
    'breadcrumbs_style': 'breadcrumbs/style',
    'breadcrumbs_script': 'breadcrumbs/script',
    'ea_style': 'ea/style',
    'ea_script': 'ea/script',
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('architecture', help='Architecture ID.')
    parser.add_argument('--project', type=Path, help='Data project root (default: EASCAPES_PROJECT or cwd).')
    parser.add_argument('--sections', nargs='+', choices=SECTIONS)
    project_paths.add_render_arguments(parser)
    return parser.parse_args()


def imports():
    root = project_paths.TEMPLATES_ROOT / '_imports'
    return {key: (root / (name + '.html')).read_text(encoding='utf-8') for key, name in IMPORTS.items()}


def fill(template, values):
    for key, value in values.items():
        template = template.replace('${' + key + '}', value)
    return template


TAB_BUTTON = re.compile(r'[ \t]*<button class="tablinks" id="tab_([\w-]+)" data-needs="([^"]+)"[^>]*>([^<]+)</button>\n')


def shown_tabs(template, repository):
    """Drop the tabs with nothing to show; return the template and its remaining views [{id, name}].

    data-needs lists what a view shows: element types, relation types or <file>:<field>,
    separated by spaces when it needs all of them and by | when any one is enough."""
    views = []

    def keep(match):
        tab, needs, label = match.groups()
        if not all(any(map(repository.has, need.split('|'))) for need in needs.split()):
            return ''
        views.append({'id': tab, 'name': html.unescape(label.strip())})
        return match.group(0)

    return TAB_BUTTON.sub(keep, template), views


IMAGE_SUFFIXES = ('.png', '.jpg', '.jpeg', '.webp', '.svg')


def publish_media(source, target):
    """Copy optional illustrations (media/overview, media/plateaus/<id>, media/icons/<id>) into the
    site and return their manifest: {overview: {src, alt}, plateaus: {id: {src, alt}}, icons: {...}}.
    Prompts and alt-text files stay in the source tree; alt text goes into the manifest."""
    if target.exists():
        shutil.rmtree(target)
    manifest = {'overview': None, 'plateaus': {}, 'icons': {}}
    if not source.is_dir():
        return manifest

    def entry(image):
        relative = image.relative_to(source.parent).as_posix()
        destination = target / image.relative_to(source)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(image, destination)
        alt = image.with_name(image.stem + '.alt.txt')
        return {'src': relative, 'alt': alt.read_text(encoding='utf-8').strip() if alt.is_file() else ''}

    images = lambda folder: sorted(p for p in folder.glob('*') if p.suffix.lower() in IMAGE_SUFFIXES and p.stat().st_size)
    overview = [p for p in images(source) if p.stem == 'overview']
    if overview:
        manifest['overview'] = entry(overview[0])
    for kind in ('plateaus', 'icons'):
        if (source / kind).is_dir():
            for image in images(source / kind):
                manifest[kind].setdefault(image.stem, entry(image))
    return manifest


def breadcrumbs(items):
    return json.dumps({'breadcrumbs': items}, ensure_ascii=False)


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def main():
    args = parse_args()
    project = project_paths.resolve_project_root(args.project)
    project_paths.configure(project, output_dir=args.output_dir, templates_dir=args.templates_dir,
                            shared_config_dir=args.shared_config_dir)
    source = resolve_architecture_dir(args.architecture, project_paths.ARCHITECTURES_ROOT)
    sections = list(args.sections or SECTIONS)
    templates = [s if s != 'elements' else 'element' for s in sections]
    project_paths.validate_render_paths([source], templates)

    config = read_json(source / 'start/config.json')
    metamodel = load_metamodel(project_paths.SHARED_CONFIG_ROOT / 'ea-metamodel.json')
    repository = load_repository(source, metamodel)
    if repository.errors:
        for error in repository.errors:
            print(f'ERROR {source.name}: {error}', file=sys.stderr)
        sys.exit(f'{source.name}: fix {len(repository.errors)} model error(s) before building.')

    build_date = datetime.date.today().isoformat()
    config = dict(config, id=source.name, group=source.parent.name, buildDate=build_date)
    output = project_paths.DOCS_ROOT / source.parent.name / source.name
    output.mkdir(parents=True, exist_ok=True)
    payload = repository.as_payload(config)
    pages = {s['id']: shown_tabs((project_paths.TEMPLATES_ROOT / s['id'] / 'index.html').read_text(encoding='utf-8'), repository)
             for s in metamodel['sections']}
    payload['views'] = {section: views for section, (_, views) in pages.items() if views}
    payload['media'] = publish_media(source / 'media', output / 'media')
    write(output / 'repository.js', '/* Generated by ea-factory; edit the JSON sources instead. */\n'
          'window.EA_REPOSITORY = ' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';\n')

    shared = imports()
    name = config['name']
    section_names = {s['id']: s['name'] for s in metamodel['sections']}
    base = dict(shared, architecture_name=html.escape(name), architecture_description=html.escape(config['description']),
                build_date=build_date)
    home = {'link': '../start/index.html', 'label': name + ' Home'}

    for section in sections:
        if section == 'elements':
            continue
        target = output / section
        if target.exists():
            shutil.rmtree(target)
        if section in pages:
            template, views = pages[section]
            if not views:
                continue  # nothing modelled, so no page
        else:
            template = (project_paths.TEMPLATES_ROOT / section / 'index.html').read_text(encoding='utf-8')
        crumbs = [{'label': name}] if section == 'start' else [home, {'label': section_names.get(section, section)}]
        write(target / 'index.html', fill(template, dict(base, breadcrumbs=breadcrumbs(crumbs))))
        assets = project_paths.TEMPLATES_ROOT / section / 'assets'
        if assets.is_dir():
            shutil.copytree(assets, target / 'assets')

    if 'elements' in sections:
        template = (project_paths.TEMPLATES_ROOT / 'element' / 'index.html').read_text(encoding='utf-8')
        target = output / 'elements'
        if target.exists():
            shutil.rmtree(target)
        types = {t['id']: t for t in metamodel['elementTypes']}
        for element_id in repository.order:
            element = repository.elements[element_id]
            element_type = types[element['type']]
            crumbs = [home, {'link': f'../{element_type["section"]}/index.html#{element_type["tab"]}',
                             'label': section_names.get(element_type['section'], element_type['section'])},
                      {'label': html.escape(element['name'])}]
            write(target / f'{element_id}.html', fill(template, dict(
                base, breadcrumbs=breadcrumbs(crumbs), element_id=element_id,
                element_name=html.escape(element['name']), element_type=html.escape(element_type['name']))))
    print(f'Rendered {source.parent.name}/{source.name}: {", ".join(x for x in sections if x not in pages or pages[x][1])} '
          f'({len(repository.elements)} elements, {len(repository.relations)} relations, '
          f'{len(repository.warnings)} warnings)')


if __name__ == '__main__':
    os.environ.setdefault('PYTHONUTF8', '1')
    main()
