#!/usr/bin/env python3
"""Illustrate an enterprise architecture with the Gemini image API.

Three kinds, all derived from the architecture's own model so labels match the
repository:

- overview  One enterprise context map for the start page: customers on the left,
            the enterprise as stacked TOGAF layers (business capabilities,
            application domains, data subject areas, technology categories) and
            partners and regulators on the right.
- plateaus  One picture per plateau (baseline, transitions, target), drawn as a
            consistent series so the roadmap reads as a before/after story.
- icons     Black line-art icons for top-level capabilities, application domains,
            data subject areas and technology categories.

Images are saved under <architecture>/media/ with a .prompt.txt and .alt.txt beside
each one; the build copies media/ into the site and pages show the images when they
exist. Existing images are reused unless --overwrite is given. --dry-run calls no
API and writes nothing. The core build never calls this script.
"""
from __future__ import annotations

import argparse
import base64
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

TOOLKIT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(TOOLKIT / '_wiring'))
import project_paths
from architecture_paths import resolve_architecture_dir
from ea_model import load_metamodel, load_repository

DEFAULT_MODEL = 'gemini-3-pro-image-preview'
KINDS = ('overview', 'plateaus', 'icons')
IMAGE_FORMATS = ('png', 'jpg', 'jpeg', 'webp')
MIME_TO_FORMAT = {'image/png': 'png', 'image/jpeg': 'jpg', 'image/jpg': 'jpg', 'image/webp': 'webp'}
# Image models garble text when there are many labels, so each band shows only its largest entries.
LIMITS = {'customers': 3, 'capabilities': 5, 'domains': 5, 'subject_areas': 4, 'tech': 4, 'partners': 3}
DANGLING_WORDS = {'and', 'or', 'of', 'for', 'the', 'with', 'to', 'in', 'on', 'a', 'an', 'by', 'via', '&'}

STYLE = '''Style:
- Background: pure white (#FFFFFF) across the whole canvas, with no cream, beige, paper tint,
  texture, or vignette. Only boundaries, bands and tiles may have a light fill.
- Clean flat editorial illustration with isometric hints: crisp navy outlines, restrained teal, blue,
  and warm amber accents, soft shadows, no photorealism and no 3D rendering.
- Labels in a clear sans-serif, large enough to read at half size on a laptop screen.
- Generic, inclusive people and generic devices. No brand logos, trademarks, or watermarks anywhere,
  even for named vendors, partners, or products: draw generic icons instead of company marks.'''


# ---------------------------------------------------------------- arguments

def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('architecture', help='Architecture ID or <group>/<id>.')
    parser.add_argument('--project', type=Path, help='Data project root (default: EASCAPES_PROJECT or cwd).')
    parser.add_argument('--kind', nargs='+', choices=KINDS + ('all',), default=['all'])
    parser.add_argument('--only', nargs='+', metavar='ID', help='Limit plateaus or icons to these IDs.')
    parser.add_argument('--limit', type=int, default=0, help='Maximum new images; 0 means all.')
    parser.add_argument('--model', default=DEFAULT_MODEL, help='Gemini image model.')
    parser.add_argument('--image-size', choices=('1K', '2K', '4K'), default='2K')
    parser.add_argument('--max-width', type=int, default=1600,
                        help='Shrink pictures to this width as JPEG with macOS sips; 0 keeps the original.')
    parser.add_argument('--icon-size', type=int, default=320, help='Saved icon width in pixels (sips); 0 keeps it.')
    parser.add_argument('--dry-run', action='store_true', help='Print actions without writes or API calls.')
    parser.add_argument('--show-prompts', action='store_true', help='Print the complete prompts.')
    parser.add_argument('--overwrite', action='store_true', help='Regenerate existing images.')
    parser.add_argument('--api-key-env', choices=('GEMINI_API_KEY', 'GOOGLE_API_KEY'), default='GEMINI_API_KEY')
    parser.add_argument('--max-retries', type=int, default=4)
    parser.add_argument('--retry-delay-seconds', type=float, default=5.0)
    args = parser.parse_args(argv)
    for name in ('limit', 'max_retries', 'retry_delay_seconds', 'max_width', 'icon_size'):
        value = getattr(args, name)
        if not math.isfinite(value) or value < 0:
            parser.error(f'--{name.replace("_", "-")} must be finite and nonnegative')
    if 'all' in args.kind:
        args.kind = list(KINDS)
    return args


# ---------------------------------------------------------------- text helpers

def short_label(text, limit=38):
    """Drop parentheticals and trailing detail so labels stay short and legible."""
    text = re.sub(r'\s*\([^)]*\)', '', str(text or '')).strip()
    text = re.split(r'\s+[-–—]\s+', text)[0].strip()
    if len(text) <= limit:
        return text
    words = text[:limit + 1].rsplit(' ', 1)[0].rstrip(' ,;/&').split()
    while len(words) > 1 and words[-1].lower() in DANGLING_WORDS:
        words.pop()
    return ' '.join(words).rstrip(' ,;/&')


def first_sentence(text, limit=180):
    text = ' '.join(str(text or '').split())
    text = re.split(r'(?<=[.;:])\s+(?=[A-Z])', text)[0].rstrip('.;:')
    return text if len(text) <= limit else text[:limit - 1].rstrip() + '…'


def bullets(values):
    return '\n'.join(f'  - {value}' for value in values) or '  - (none)'


def plateau_title(name):
    """'Transition 1 (end 2027): single front door' -> 'Single front door'."""
    title = str(name or '').split(':', 1)[-1].strip()
    return (title[:1].upper() + title[1:]) if title else str(name or '')


# ---------------------------------------------------------------- model summaries

class Model:
    def __init__(self, architecture_dir):
        self.dir = architecture_dir
        self.repository = load_repository(architecture_dir, load_metamodel(project_paths.SHARED_CONFIG_ROOT / 'ea-metamodel.json'))
        if self.repository.errors:
            raise ValueError(f'{architecture_dir.name}: fix {len(self.repository.errors)} model error(s) first '
                             '(run eascapes.py validate).')
        self.sources = self.repository.sources
        self.config = self.sources.get('start/config.json', {})
        self.name = self.config.get('name') or architecture_dir.name
        self.elements = [self.repository.elements[i] for i in self.repository.order]

    def of_type(self, element_type):
        return [e for e in self.elements if e['type'] == element_type]

    def source(self, path, key):
        return (self.sources.get(path) or {}).get(key, []) or []

    def capability_roots(self):
        return self.source('business/capabilities.json', 'capabilities')

    def domains(self):
        return self.source('applications/applications.json', 'domains')

    def categories(self):
        return self.source('technology/technology.json', 'categories')

    def subject_areas(self):
        return self.source('data/data-entities.json', 'subjectAreas')

    def stakeholders(self):
        return self.source('vision/stakeholders.json', 'stakeholders') or self.source('vision/vision.json', 'stakeholders')


def stakeholder_category(item):
    return str(item.get('category') or (item.get('props') or {}).get('category') or '').lower()


def collect_overview(model):
    # Capabilities keep their authored order, which usually runs from customer-facing to enterprise support.
    caps = model.capability_roots()
    domains = sorted(model.domains(), key=lambda d: -len(d.get('applications', []) or []))
    areas = sorted(model.subject_areas(), key=lambda s: -len(s.get('entities', []) or []))
    categories = sorted(model.categories(), key=lambda c: -len(c.get('components', []) or []))
    stakeholders = model.stakeholders()
    customers = [s for s in stakeholders if stakeholder_category(s) in ('customer', 'customers', 'client')]
    partners = [s for s in stakeholders if stakeholder_category(s) in ('partner', 'external', 'regulator', 'supplier')]
    vision = model.sources.get('vision/vision.json', {})

    def pick(items, key, width=32):
        return [short_label(item.get('name'), width) for item in items][:LIMITS[key]]
    return {
        'name': model.name,
        'description': model.config.get('description', ''),
        'industry': (model.config.get('organization') or {}).get('industry', ''),
        'vision': vision.get('statement', ''),
        'customers': pick(customers, 'customers'),
        'partners': pick(partners, 'partners'),
        'capabilities': pick(caps, 'capabilities', 44),
        'domains': pick(domains, 'domains', 44),
        'subject_areas': pick(areas, 'subject_areas', 24),
        'tech': pick(categories, 'tech'),
        'counts': {
            'capabilities': len(model.of_type('capability')), 'applications': len(model.of_type('application')),
            'entities': len(model.of_type('data-entity')), 'technology': len(model.of_type('technology')),
        },
    }


def overview_prompt(summary, aspect_ratio='16:9'):
    labels = [
        ('Customers (left, outside the boundary)', summary['customers']),
        ('Business capabilities (top band)', summary['capabilities']),
        ('Application domains (second band)', summary['domains']),
        ('Data subject areas (third band)', summary['subject_areas']),
        ('Technology platforms (bottom band)', summary['tech']),
        ('Partners and regulators (right, outside the boundary)', summary['partners']),
    ]
    label_text = '\n'.join(f'{title}:\n{bullets(values)}' for title, values in labels if values)
    counts = summary['counts']
    context = '\n'.join(filter(None, [
        f"What the enterprise is: {summary['description']}",
        f"Industry: {summary['industry']}" if summary['industry'] else '',
        f"Architecture vision: {summary['vision']}" if summary['vision'] else '',
        f"Repository size: {counts['capabilities']} capabilities, {counts['applications']} applications, "
        f"{counts['entities']} data entities, {counts['technology']} technology components.",
    ]))
    return f'''Draw the picture described below for the top of an enterprise-architecture website.
Enterprise: {summary['name']}
Reader: an executive or engineer who needs the big picture of the enterprise in ten seconds.

Background (for understanding only; do not write it in the image):
{context}

Composition: one wide "enterprise context map" read from left to right.
- Left, outside the boundary: each customer group as ONE small cluster of two or three generic people
  with exactly one label, the group name.
- Center: one large rounded boundary for the enterprise, holding four stacked horizontal bands like
  layers of a building, top to bottom:
  1. Business capabilities: a row of rounded capability tiles, each with a small pictogram.
  2. Application domains: a row of application windows or screens, one per domain.
  3. Data: a row of database cylinders, one per subject area.
  4. Technology: a base row of platform shapes (cloud, servers, network tower, shield).
  Each band has a distinct light tint; the bands touch, so the enterprise reads as one stack.
- Right, outside the boundary: partners and regulators as separate tiles (a handshake, a building with
  columns), each connected to the boundary with a two-way connector line.
- Arrows: customers <-> the business capability band; partners and regulators <-> the boundary.
  No other arrows.

Text in the image: write the enterprise name "{summary['name']}" once as a small title at the top of
the boundary, plus exactly these labels, spelled exactly as given, each next to its element:
{label_text}
Write no other text anywhere: no band captions (such as "Business", "Applications", "Data" or
"Technology"), no headline or caption, no arrow labels, numbers, legends or invented names. Never
write the words overview, diagram, illustration, architecture or picture.

{STYLE}
- Aspect ratio {aspect_ratio}, generous margins, everything inside the frame.
'''.strip()


def overview_alt(summary):
    parts = [f"Enterprise overview of {summary['name']}"]
    for title, key in (('customers', 'customers'), ('capabilities', 'capabilities'), ('application domains', 'domains'),
                       ('data', 'subject_areas'), ('technology', 'tech'), ('partners and regulators', 'partners')):
        if summary[key]:
            parts.append(f"{title}: {', '.join(summary[key])}")
    return '. '.join(parts) + '.'


PLATEAU_MOOD = {
    'baseline': '''The starting state: busy and duplicated. Several separate, overlapping stacks of systems
  stand side by side under the one roof, joined by a tangle of crossing cables; some tiles are worn
  and grey; people work around the clutter.''',
    'transition': '''A state under construction: scaffolding and a small crane at the edges, some old grey crates
  being carried out on a conveyor or trolley, new bright blocks being slotted in. Fewer stacks than
  before and visibly fewer crossing cables, but work is clearly still in progress.''',
    'target': '''The end state: calm, modular and tidy. One clean platform of neatly aligned, interchangeable
  blocks under the roof, a few short straight connections, cloud shapes above, no scaffolding and
  no clutter.''',
}


def collect_plateaus(model):
    plateaus = sorted(model.of_type('plateau'), key=lambda p: str(p['props'].get('date', '')))
    order = {p['id']: i for i, p in enumerate(plateaus)}
    apps = model.of_type('application')

    def live(app, index):
        props = app['props']
        intro = order.get(props.get('introducedIn'), len(plateaus) - 1 if props.get('lifecycle') == 'planned' else 0)
        retired = order.get(props.get('retiredIn'), math.inf)
        return intro <= index < retired

    result = []
    for index, plateau in enumerate(plateaus):
        props = plateau['props']
        introduced = [a['name'] for a in apps if a['props'].get('introducedIn') == plateau['id']]
        retired = [a['name'] for a in apps if a['props'].get('retiredIn') == plateau['id']]
        result.append({
            'id': plateau['id'], 'name': plateau['name'], 'title': plateau_title(plateau['name']),
            'kind': props.get('kind') or ('baseline' if index == 0 else 'target' if index == len(plateaus) - 1 else 'transition'),
            'date': str(props.get('date', '')), 'description': plateau.get('description', ''),
            # Highlights are written whole on badges; a cut badge reads as a mistake.
            'highlights': [' '.join(str(h).split()) for h in (props.get('highlights') or [])][:3],
            'live': sum(live(a, index) for a in apps), 'introduced': introduced, 'retired': retired,
            'step': index + 1, 'steps': len(plateaus),
        })
    return result


def plateau_prompt(model_name, plateau, aspect_ratio='16:9'):
    context = '\n'.join(filter(None, [
        f"What this state is: {plateau['description']}",
        f"Applications live in this state: {plateau['live']}.",
        # Counts only: models write any system name they are given onto the boxes.
        f"Systems introduced by this state: {len(plateau['introduced'])}." if plateau['introduced'] else '',
        f"Systems retired by this state: {len(plateau['retired'])}." if plateau['retired'] else '',
    ]))
    labels = [f"Title (top left): {plateau['title']}", f"Date badge (top right): {plateau['date']}"]
    if plateau['highlights']:
        labels.append('Three small badges along the bottom edge, one per highlight:\n' + bullets(plateau['highlights']))
    return f'''Draw one picture in a series of {plateau['steps']} that tell the transformation story of the enterprise
"{model_name}". This is picture {plateau['step']} of {plateau['steps']}: the {plateau['kind']} state.
All pictures in the series share the same frame: a wide gabled roof with one plain circular emblem in
its gable (a simple ring, no letters, no wordmark, no logo), customers as small generic people on the
left, and the platform of systems under the roof. Only the platform changes from picture to picture.

Background (for understanding only; do not write it in the image):
{context}

Mood of this state:
  {PLATEAU_MOOD.get(plateau['kind'], PLATEAU_MOOD['transition'])}

Text in the image: exactly these labels, spelled exactly as given:
{chr(10).join('- ' + label for label in labels)}
Write no other text anywhere: no system names or labels on boxes, crates or screens, no captions,
arrow labels, numbers outside the badges, legends, letters in the emblem or invented names. Never write the words baseline, transition, target, plateau, diagram,
illustration or picture unless they appear in the title above.

{STYLE}
- Aspect ratio {aspect_ratio}, generous margins, everything inside the frame.
'''.strip()


def plateau_alt(model_name, plateau):
    text = f"{model_name}, {plateau['kind']} state {plateau['date']}: {plateau['title']}"
    if plateau['highlights']:
        text += ' (' + '; '.join(plateau['highlights']) + ')'
    return text + '.'


ICON_SUBJECTS = {
    'capability': 'business capability',
    'domain': 'application domain (a group of software applications)',
    'subject-area': 'data subject area',
    'category': 'technology platform category',
}


def collect_icons(model):
    icons = []
    for item in model.capability_roots():
        icons.append({'id': item['id'], 'kind': 'capability', 'name': item['name'], 'description': item.get('description', '')})
    for item in model.domains():
        icons.append({'id': item['id'], 'kind': 'domain', 'name': item['name'], 'description': item.get('description', '')})
    for item in model.subject_areas():
        icons.append({'id': item['id'], 'kind': 'subject-area', 'name': item['name'], 'description': item.get('description', '')})
    for item in model.categories():
        icons.append({'id': item['id'], 'kind': 'category', 'name': item['name'], 'description': item.get('description', '')})
    return icons


def icon_prompt(industry, icon):
    return f'''Create a square {ICON_SUBJECTS[icon['kind']]} icon for an enterprise-architecture website.

Subject: {icon['name']}
Meaning: {first_sentence(icon['description']) or icon['name']}
{f'Industry: {industry}' if industry else ''}

Icon requirements:
- A minimalist icon in a clean, professional line-art style, one simple recognisable metaphor.
- No text, letters, numbers or labels.
- Without borders, frames or background shapes.
- Bold, consistent black outlines with rounded stroke ends; thick, uniform line weights and simple
  geometric shapes.
- No shading, no gradients and no colors: only high-contrast black on a pure white background.
- No brand logos or trademarks.
'''.strip()


# ---------------------------------------------------------------- Gemini and files

def extract_image(payload):
    for candidate in payload.get('candidates') or []:
        for part in ((candidate or {}).get('content') or {}).get('parts') or []:
            if not isinstance(part, dict) or part.get('thought'):
                continue
            inline = part.get('inlineData') or part.get('inline_data') or {}
            fmt = MIME_TO_FORMAT.get(str(inline.get('mimeType') or inline.get('mime_type') or '').lower())
            if fmt and inline.get('data'):
                return base64.b64decode(inline['data'], validate=True), fmt
    raise RuntimeError('Gemini response did not contain a supported inline image (PNG, JPEG or WebP).')


def call_gemini(api_key, prompt, args, aspect_ratio, image_size):
    url = ('https://generativelanguage.googleapis.com/v1beta/models/' +
           urllib.parse.quote(args.model, safe='') + ':generateContent')
    body = json.dumps({
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {'responseModalities': ['IMAGE'],
                             'imageConfig': {'aspectRatio': aspect_ratio, 'imageSize': image_size}},
    }).encode('utf-8')
    attempts = args.max_retries + 1

    def redacted(detail):
        return str(detail).replace(api_key, '[redacted]')

    for attempt in range(attempts):
        request = urllib.request.Request(url, data=body, method='POST', headers={
            'Content-Type': 'application/json', 'x-goog-api-key': api_key})
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                return extract_image(json.loads(response.read().decode('utf-8')))
        except urllib.error.HTTPError as error:
            detail = redacted(error.read().decode('utf-8', errors='replace'))
            if error.code not in (429, 500, 502, 503, 504) or attempt + 1 == attempts:
                raise RuntimeError(f'Gemini API error {error.code}: {detail}') from None
        except (urllib.error.URLError, ConnectionError, TimeoutError) as error:
            if attempt + 1 == attempts:
                raise RuntimeError(f'Network error calling Gemini: {redacted(error)}') from None
        delay = min(60.0, args.retry_delay_seconds * 2 ** attempt)
        print(f'  Transient Gemini failure; retry {attempt + 1}/{args.max_retries} in {delay:g}s.', flush=True)
        time.sleep(delay)
    raise RuntimeError('Gemini request failed.')


def write_bytes(path, data):
    """Replace a file only after its complete contents have been written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f'.{path.name}.', delete=False) as handle:
        temporary = Path(handle.name)
    try:
        temporary.write_bytes(data)
        temporary.chmod(0o644)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def resize(image_bytes, width, fmt):
    """(bytes, format) resized with macOS sips, or None when sips is unavailable or fails."""
    sips = shutil.which('sips')
    if not width or not sips:
        return None
    with tempfile.TemporaryDirectory() as folder:
        source, output = Path(folder) / 'source', Path(folder) / f'output.{fmt}'
        source.write_bytes(image_bytes)
        probe = subprocess.run([sips, '-g', 'pixelWidth', str(source)], capture_output=True, text=True)
        match = re.search(r'pixelWidth:\s*(\d+)', probe.stdout)
        command = [sips, '-s', 'format', 'jpeg' if fmt == 'jpg' else fmt]
        if fmt == 'jpg':
            command += ['-s', 'formatOptions', '85']
        if match and int(match.group(1)) > width:
            command += ['--resampleWidth', str(width)]
        result = subprocess.run(command + [str(source), '--out', str(output)], capture_output=True, text=True)
        if result.returncode or not output.is_file():
            print(f'  Could not resize with sips; keeping the original. {result.stderr.strip()}', flush=True)
            return None
        return output.read_bytes(), fmt


def existing(stem):
    for fmt in IMAGE_FORMATS:
        candidate = stem.with_name(f'{stem.name}.{fmt}')
        if candidate.is_file() and candidate.stat().st_size:
            return candidate
    return None


def save(stem, image, prompt, alt):
    """Write one image (removing other formats of the same stem) with its prompt and alt text."""
    data, fmt = image
    path = stem.with_name(f'{stem.name}.{fmt}')
    write_bytes(path, data)
    for other in IMAGE_FORMATS:
        stale = stem.with_name(f'{stem.name}.{other}')
        if stale != path and stale.exists():
            stale.unlink()
    write_bytes(stem.with_name(f'{stem.name}.prompt.txt'), (prompt + '\n').encode('utf-8'))
    write_bytes(stem.with_name(f'{stem.name}.alt.txt'), (alt + '\n').encode('utf-8'))
    return path


# ---------------------------------------------------------------- run

def targets(model, args):
    """(kind, stem, prompt, alt, aspect, size, label) for every requested image."""
    media = model.dir / 'media'
    out = []
    if 'overview' in args.kind:
        summary = collect_overview(model)
        out.append(('overview', media / 'overview', overview_prompt(summary), overview_alt(summary), '16:9',
                    args.image_size, 'enterprise overview'))
    if 'plateaus' in args.kind:
        for plateau in collect_plateaus(model):
            if args.only and plateau['id'] not in args.only:
                continue
            out.append(('plateaus', media / 'plateaus' / plateau['id'], plateau_prompt(model.name, plateau),
                        plateau_alt(model.name, plateau), '16:9', args.image_size, f"plateau {plateau['id']}"))
    if 'icons' in args.kind:
        industry = (model.config.get('organization') or {}).get('industry', '')
        for icon in collect_icons(model):
            if args.only and icon['id'] not in args.only:
                continue
            out.append(('icons', media / 'icons' / icon['id'], icon_prompt(industry, icon),
                        f"{icon['name']} icon", '1:1', '1K', f"{icon['kind']} icon {icon['id']}"))
    return out


def run(args, api_key):
    project = project_paths.resolve_project_root(args.project)
    project_paths.configure(project)
    architecture_dir = resolve_architecture_dir(args.architecture, project_paths.ARCHITECTURES_ROOT)
    model = Model(architecture_dir)
    planned = targets(model, args)
    pending = [t for t in planned if args.overwrite or not existing(t[1])]
    if pending and not (args.dry_run or api_key):
        raise ValueError(f'Set {args.api_key_env} in the environment, or use --dry-run.')
    generated = 0
    for kind, stem, prompt, alt, aspect, size, label in planned:
        current = existing(stem)
        generate = (args.overwrite or not current) and (not args.limit or generated < args.limit)
        action = 'Generate' if generate else ('Reuse' if current else 'Skip (limit reached)')
        print(f'{action}: {label}\n  {current or stem.with_name(stem.name + ".png")}', flush=True)
        if args.show_prompts:
            print(prompt + '\n', flush=True)
        if not generate:
            continue
        if not args.dry_run:
            image = call_gemini(api_key, prompt, args, aspect, size)
            if kind == 'icons':
                image = resize(image[0], args.icon_size, 'png') or image
            else:
                image = resize(image[0], args.max_width, 'jpg') or image
            print(f'  Saved: {save(stem, image, prompt, alt)}', flush=True)
        generated += 1
    verb = 'Would generate' if args.dry_run else 'Generated'
    print(f'{verb} {generated} of {len(planned)} image(s) for {model.name}. '
          'Rebuild the architecture to show them.')
    return 0


def main(argv=None):
    args = parse_args(argv)
    try:
        return run(args, os.environ.get(args.api_key_env, '').strip())
    except (OSError, RuntimeError, ValueError) as error:
        print(f'Error: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
