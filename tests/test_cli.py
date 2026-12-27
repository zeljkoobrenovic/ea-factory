"""Exercise the public commands with isolated data projects and no example checkout."""
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit

TOOLKIT = Path(__file__).resolve().parents[1]
CLI = TOOLKIT / 'eascapes.py'
sys.path.insert(0, str(TOOLKIT / '_wiring'))
from ea_model import ARTIFACTS, CORE, load_repository  # noqa: E402

# A small but complete architecture touching every element type and relation family.
MINI = {
    'preliminary/principles.json': {'principles': [
        {'id': 'pr-reuse', 'name': 'Reuse before buy before build', 'domain': 'application', 'statement': 'Prefer reuse.',
         'rationale': 'Lower cost.', 'implications': ['Check the catalogue first.']}]},
    'preliminary/governance.json': {'bodies': [
        {'id': 'gb-arb', 'name': 'Architecture Board', 'purpose': 'Approve architecture.', 'chairId': 'sh-cio', 'memberIds': ['sh-cio']}],
        'admTailoring': [{'phaseId': 'a', 'approach': 'Light.'}], 'compliance': {'levels': [{'name': 'Compliant'}], 'reviewPoints': []},
        'repository': {'description': 'Git.', 'tools': ['ea-factory']}},
    'vision/vision.json': {'statement': 'Simple.', 'summary': '', 'scope': {'inScope': ['All']},
        'drivers': [{'id': 'drv-cost', 'name': 'Cost pressure', 'kind': 'external'}],
        'goals': [{'id': 'goal-lean', 'name': 'Lean IT', 'driverIds': ['drv-cost']}],
        'objectives': [{'id': 'obj-apps', 'name': 'Fewer apps', 'goalIds': ['goal-lean'], 'measure': 'Count', 'target': '1', 'dueDate': '2028-12'}]},
    'vision/stakeholders.json': {'stakeholders': [
        {'id': 'sh-cio', 'name': 'CIO', 'category': 'Executive', 'power': 'high', 'interest': 'high', 'concerns': ['Cost']}]},
    'business/capabilities.json': {'capabilities': [
        {'id': 'cap-sell', 'name': 'Sell', 'importance': 'high', 'maturity': 2, 'targetMaturity': 4, 'investment': 'invest', 'ownerId': 'org-sales',
         'children': [{'id': 'cap-quote', 'name': 'Quote', 'maturity': 2, 'targetMaturity': 3}]}]},
    'business/value-streams.json': {'valueStreams': [
        {'id': 'vs-order', 'name': 'Order to cash', 'stakeholderIds': ['sh-cio'], 'stages': [{'id': 'quote', 'name': 'Quote', 'capabilityIds': ['cap-quote']}]}]},
    'business/organization.json': {'units': [{'id': 'org-hq', 'name': 'HQ', 'children': [{'id': 'org-sales', 'name': 'Sales'}]}]},
    'data/data-entities.json': {'subjectAreas': [{'id': 'sa-customer', 'name': 'Customer', 'entities': [
        {'id': 'de-customer', 'name': 'Customer', 'classification': 'confidential', 'personalData': True, 'systemOfRecordId': 'app-crm',
         'relationships': [{'targetId': 'de-quote', 'label': 'requests', 'cardinality': '1..*'}]},
        {'id': 'de-quote', 'name': 'Quote', 'classification': 'internal', 'systemOfRecordId': 'app-new'}]}]},
    'applications/applications.json': {'domains': [{'id': 'sales', 'name': 'Sales', 'applications': [
        {'id': 'app-crm', 'name': 'Old CRM', 'kind': 'cots', 'lifecycle': 'phasing-out', 'time': 'eliminate', 'businessFit': 2, 'technicalFit': 1,
         'capabilityIds': ['cap-quote'], 'dataAccess': [{'entityId': 'de-customer', 'access': 'CRUD'}], 'technologyIds': ['tech-db'], 'retiredIn': 'pl-target'},
        {'id': 'app-new', 'name': 'New CRM', 'kind': 'saas', 'lifecycle': 'planned', 'time': 'invest', 'businessFit': 4, 'technicalFit': 5,
         'capabilityIds': ['cap-quote'], 'replacesIds': ['app-crm'], 'introducedIn': 'pl-target',
         'dataAccess': [{'entityId': 'de-quote', 'access': 'CRU'}]}]}]},
    'applications/interfaces.json': {'interfaces': [
        {'id': 'if-sync', 'name': 'Customer sync', 'sourceId': 'app-crm', 'targetId': 'app-new', 'pattern': 'batch', 'dataEntityIds': ['de-customer'], 'viaId': 'tech-db'}]},
    'technology/technology.json': {'categories': [{'id': 'data', 'name': 'Data', 'components': [
        {'id': 'tech-db', 'name': 'Legacy DB', 'standardStatus': 'containment', 'endOfSupport': '2027-06'}]}]},
    'roadmap/roadmap.json': {
        'plateaus': [{'id': 'pl-base', 'name': 'Baseline', 'kind': 'baseline', 'date': '2026-12'},
                     {'id': 'pl-target', 'name': 'Target', 'kind': 'target', 'date': '2028-12'}],
        'gaps': [{'id': 'gap-crm', 'name': 'Two CRMs', 'kind': 'consolidate', 'domain': 'application', 'elementIds': ['app-crm', 'app-new']}],
        'workPackages': [{'id': 'wp-crm', 'name': 'Replace CRM', 'status': 'approved', 'start': '2027-01', 'end': '2028-06', 'sponsorId': 'sh-cio',
                          'objectiveIds': ['obj-apps'], 'gapIds': ['gap-crm'], 'changesIds': ['app-crm', 'app-new'], 'plateauId': 'pl-target'}]},
    'governance/decisions.json': {
        'decisions': [{'id': 'adr-saas', 'title': 'Adopt SaaS CRM', 'status': 'accepted', 'date': '2026-11', 'decision': 'Buy SaaS.',
                       'bodyId': 'gb-arb', 'principleIds': ['pr-reuse'], 'elementIds': ['app-new']}],
        'dispensations': [{'id': 'disp-db', 'title': 'Keep legacy DB', 'reason': 'Until migration.', 'waivesIds': ['tech-db'], 'elementIds': ['app-crm']}],
        'changeRequests': [{'id': 'cr-1', 'title': 'Add quoting', 'status': 'submitted', 'changeClass': 'incremental', 'raisedById': 'sh-cio', 'elementIds': ['cap-quote']}]},
    'governance/requirements.json': {'requirements': [
        {'id': 'req-gdpr', 'name': 'GDPR', 'statement': 'Protect personal data.', 'kind': 'constraint', 'priority': 'must',
         'sourceIds': ['sh-cio'], 'realizedByIds': ['app-new']}]},
    'governance/risks.json': {'risks': [
        {'id': 'risk-cut', 'name': 'Cutover fails', 'likelihood': 3, 'impact': 4, 'status': 'open', 'ownerId': 'sh-cio',
         'elementIds': ['app-crm'], 'mitigatedByIds': ['wp-crm']}]},
}


PLACEHOLDERS = (r'\$\{(tokens_style|tabs_style|tabs_script|breadcrumbs_style|breadcrumbs_script|breadcrumbs|ea_style|'
                r'ea_script|architecture_name|architecture_description|build_date|element_id|element_name|element_type)\}')


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        self.urls.extend(value for key, value in attrs if key in ('href', 'src') and value)


class ToolkitCLI(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='eascapes test ')
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name) / 'data project'
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('EASCAPES_')}
        self.env['PYTHONDONTWRITEBYTECODE'] = '1'

    def command(self, *args, ok=True, launcher=False):
        entry = self.project / 'eascapes.py' if launcher else CLI
        extra = [] if launcher or args[0] == 'new' else ['--project', str(self.project)]
        if args[0] == 'new':
            extra = ['--project', str(self.project)]
        result = subprocess.run([sys.executable, str(entry), *args, *extra], cwd=self.project if launcher else TOOLKIT,
                                env=self.env, capture_output=True, text=True)
        if ok and result.returncode:
            self.fail(f'{args} failed:\n{result.stdout}\n{result.stderr}')
        if not ok and not result.returncode:
            self.fail(f'{args} unexpectedly passed:\n{result.stdout}')
        return result

    def populate(self, architecture='mini', group='demo', overrides=None):
        self.command('new', architecture, '--group', group, '--name', 'Mini Corp')
        root = self.project / '_config/architectures' / group / architecture
        for relative, data in {**MINI, **(overrides or {})}.items():
            (root / relative).parent.mkdir(exist_ok=True)
            (root / relative).write_text(json.dumps(data, indent=2), encoding='utf-8')
        return root

    def test_scaffold_validates_builds_and_lists(self):
        self.command('new', 'empty', '--group', 'demo')
        self.assertTrue((self.project / 'eascapes.json').is_file())
        self.assertTrue((self.project / 'AGENTS.md').is_file())
        self.assertIn('ok', self.command('validate', 'empty').stdout)
        self.command('build', 'empty')
        self.assertTrue((self.project / 'docs/demo/empty/start/index.html').is_file())
        self.assertIn('demo/empty', self.command('list').stdout)
        self.command('new', 'empty', '--group', 'other', ok=False)

    def test_core_scaffold_grows_by_adding_parts(self):
        self.command('new', 'core', '--group', 'demo')
        root = self.project / '_config/architectures/demo/core'
        self.assertEqual({p.relative_to(root).as_posix() for p in root.rglob('*.json')}, set(CORE))
        for relative in CORE[1:]:
            (root / relative).write_text(json.dumps(MINI[relative]), encoding='utf-8')
        # What the core cites must be in the core.
        vision, roadmap, apps = (json.loads(json.dumps(MINI[name])) for name in (
            'vision/vision.json', 'roadmap/roadmap.json', 'applications/applications.json'))
        del vision['drivers'], vision['goals'], vision['objectives'][0]['goalIds'], roadmap['gaps']
        del roadmap['workPackages'][0]['gapIds'], apps['domains'][0]['applications'][0]['technologyIds']
        roadmap['workPackages'][0]['sponsorId'] = 'org-hq'
        for name, value in (('vision/vision.json', vision), ('roadmap/roadmap.json', roadmap), ('applications/applications.json', apps)):
            (root / name).write_text(json.dumps(value), encoding='utf-8')
        self.assertIn('0 errors', self.command('validate', 'core', '--strict').stdout)
        self.command('build', 'core')
        docs = self.project / 'docs/demo/core'
        views = lambda: {section: [v['id'] for v in tabs] for section, tabs in json.loads(
            (docs / 'repository.js').read_text(encoding='utf-8').split('window.EA_REPOSITORY = ', 1)[1].rstrip().rstrip(';'))['views'].items()}
        self.assertEqual(views(), {
            'vision': ['vision', 'objectives'], 'business': ['capabilities', 'organization', 'support'],
            'data': ['entities', 'crud', 'relationships', 'governance'], 'applications': ['landscape', 'time', 'catalogue'],
            'roadmap': ['roadmap', 'transitions', 'work-packages']})
        self.assertEqual({p.name for p in docs.iterdir() if p.is_dir()}, {'start', 'elements', *views()})
        self.assertNotIn('id="tab_gaps"', (docs / 'roadmap/index.html').read_text(encoding='utf-8'))

        self.command('add', 'core', 'principles')
        self.command('add', 'core', 'principles', ok=False)
        self.command('add', 'core', 'nonsense', ok=False)
        (root / 'preliminary/principles.json').write_text(json.dumps(MINI['preliminary/principles.json']), encoding='utf-8')
        self.command('build', 'core')
        self.assertEqual(views()['preliminary'], ['principles', 'metamodel'])
        self.assertTrue((docs / 'preliminary/index.html').is_file())
        (root / 'business/capabilities.json').unlink()
        self.assertIn('missing required', self.command('validate', 'core', ok=False).stderr)

    def test_full_scaffold_has_every_part(self):
        self.command('new', 'all', '--group', 'demo', '--full')
        root = self.project / '_config/architectures/demo/all'
        self.assertEqual({p.relative_to(root).as_posix() for p in root.rglob('*.json')}, set(ARTIFACTS))
        self.command('build', 'all')

    def test_populated_architecture_builds_every_page_with_resolvable_links(self):
        root = self.populate()
        result = self.command('validate', 'mini', '--strict')
        self.assertIn('0 errors', result.stdout)
        self.command('build', 'mini')
        docs = self.project / 'docs/demo/mini'
        repository = load_repository(root)
        self.assertEqual(repository.errors, [])
        for element_id in repository.order:
            self.assertTrue((docs / 'elements' / f'{element_id}.html').is_file(), element_id)
        for page in docs.rglob('*.html'):
            text = page.read_text(encoding='utf-8')
            self.assertNotRegex(text, PLACEHOLDERS, f'unfilled placeholder in {page}')
            parser = Links()
            parser.feed(text)
            for url in parser.urls:
                parts = urlsplit(url)
                if parts.scheme or url.startswith(('#', 'data:', 'javascript:')) or '${' in url:
                    continue
                target = (page.parent / unquote(parts.path)).resolve()
                self.assertTrue(target.exists(), f'{page.relative_to(docs)} links to missing {url}')
        payload = (docs / 'repository.js').read_text(encoding='utf-8')
        self.assertIn('"app-new"', payload)
        self.assertTrue((self.project / 'docs/index.html').read_text(encoding='utf-8').count('Mini Corp'))

    def test_reference_and_vocabulary_errors_stop_validation_and_build(self):
        broken = json.loads(json.dumps(MINI['applications/applications.json']))
        broken['domains'][0]['applications'][0]['capabilityIds'] = ['cap-missing']
        broken['domains'][0]['applications'][1]['time'] = 'keep'
        broken['domains'][0]['applications'][1]['technologyIds'] = ['cap-sell']
        self.populate(overrides={'applications/applications.json': broken})
        result = self.command('validate', 'mini', ok=False)
        self.assertIn("unknown reference 'cap-missing'", result.stderr)
        self.assertIn("time 'keep'", result.stderr)
        self.assertIn('expected technology', result.stderr)
        self.command('build', 'mini', ok=False)

    def test_schema_rejects_unknown_fields_and_duplicate_ids(self):
        principles = {'principles': [MINI['preliminary/principles.json']['principles'][0],
                                     dict(MINI['preliminary/principles.json']['principles'][0], colour='red')]}
        self.populate(overrides={'preliminary/principles.json': principles})
        result = self.command('validate', 'mini', ok=False)
        self.assertIn('unknown property "colour"', result.stderr)
        principles['principles'][1].pop('colour')
        (self.project / '_config/architectures/demo/mini/preliminary/principles.json').write_text(json.dumps(principles))
        self.assertIn("duplicate id 'pr-reuse'", self.command('validate', 'mini', ok=False).stderr)

    def test_images_dry_run_and_published_media(self):
        root = self.populate()
        self.env.pop('GEMINI_API_KEY', None)
        self.env.pop('GOOGLE_API_KEY', None)
        result = self.command('images', 'mini', '--dry-run', '--show-prompts')
        self.assertIn('Generate: enterprise overview', result.stdout)
        self.assertIn('Generate: plateau', result.stdout)
        self.assertIn('icon', result.stdout)
        self.assertFalse((root / 'media').exists(), 'a dry run must not write')
        self.command('images', 'mini', ok=False)  # no key and no --dry-run
        plateau = load_repository(root).of_type('plateau')[0]['id']
        (root / 'media/plateaus').mkdir(parents=True)
        (root / 'media/overview.jpg').write_bytes(b'jpeg')
        (root / 'media/overview.alt.txt').write_text('Overview alt\n', encoding='utf-8')
        (root / 'media/overview.prompt.txt').write_text('prompt\n', encoding='utf-8')
        (root / f'media/plateaus/{plateau}.png').write_bytes(b'png')
        self.command('build', 'mini')
        docs = self.project / 'docs/demo/mini'
        payload = json.loads((docs / 'repository.js').read_text(encoding='utf-8')
                             .split('window.EA_REPOSITORY = ', 1)[1].rstrip().rstrip(';'))
        self.assertEqual(payload['media']['overview'], {'src': 'media/overview.jpg', 'alt': 'Overview alt'})
        self.assertEqual(payload['media']['plateaus'][plateau]['src'], f'media/plateaus/{plateau}.png')
        self.assertTrue((docs / 'media/overview.jpg').is_file())
        self.assertFalse((docs / 'media/overview.prompt.txt').exists())

    def test_launcher_forwards_to_toolkit(self):
        self.command('new', 'launched', '--group', 'demo')
        config = json.loads((self.project / 'eascapes.json').read_text())
        config['toolkit'] = str(TOOLKIT)
        config['revision'] = None
        (self.project / 'eascapes.json').write_text(json.dumps(config))
        self.assertIn('demo/launched', self.command('list', launcher=True).stdout)

    def test_skills_install(self):
        self.command('new', 'skilled', '--group', 'demo')
        result = self.command('skills', '--target', '.claude/skills')
        self.assertIn('Installed', result.stdout)
        self.assertTrue((self.project / '.claude/skills/new-architecture/SKILL.md').is_file())
        self.command('skills', '--target', '.claude/skills', ok=False)


if __name__ == '__main__':
    unittest.main()
