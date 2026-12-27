"""Load an architecture's JSON sources into one typed repository.

Every artifact contributes elements (typed by the shared metamodel) and directed
relations between them. Element IDs share one namespace per architecture, so any
field ending in Id/Ids can point at any element of an allowed type. The same pass
collects reference, vocabulary and date errors, plus modelling warnings, so the
validator and the generators agree on what a valid architecture is.
"""
import json
import re
from pathlib import Path

TOOLKIT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_METAMODEL = TOOLKIT_ROOT / '_config/_shared/ea-metamodel.json'

ID_PATTERN = re.compile(r'^[a-z0-9][a-z0-9-]*$')
DATE_PATTERN = re.compile(r'^\d{4}-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?$')

# Source files in ADM order. Only the core must exist; an absent file is a part not modelled.
ARTIFACTS = (
    'start/config.json',
    'preliminary/principles.json',
    'preliminary/governance.json',
    'vision/vision.json',
    'vision/stakeholders.json',
    'business/capabilities.json',
    'business/value-streams.json',
    'business/organization.json',
    'data/data-entities.json',
    'applications/applications.json',
    'applications/interfaces.json',
    'technology/technology.json',
    'roadmap/roadmap.json',
    'governance/decisions.json',
    'governance/requirements.json',
    'governance/risks.json',
)

CORE = (
    'start/config.json',
    'vision/vision.json',
    'business/capabilities.json',
    'business/organization.json',
    'data/data-entities.json',
    'applications/applications.json',
    'roadmap/roadmap.json',
)

# Field -> vocabulary name in the metamodel, checked wherever the field appears on an element.
FIELD_VOCABULARY = {
    ('principle', 'domain'): 'principleDomain',
    ('driver', 'kind'): 'driverKind',
    ('stakeholder', 'power'): 'stakeholderLevel',
    ('stakeholder', 'interest'): 'stakeholderLevel',
    ('capability', 'importance'): 'importance',
    ('capability', 'investment'): 'investment',
    ('data-entity', 'classification'): 'classification',
    ('application', 'kind'): 'applicationKind',
    ('application', 'lifecycle'): 'lifecycle',
    ('application', 'time'): 'time',
    ('application', 'criticality'): 'criticality',
    ('interface', 'pattern'): 'interfacePattern',
    ('interface', 'lifecycle'): 'lifecycle',
    ('technology', 'standardStatus'): 'standardStatus',
    ('technology', 'hosting'): 'hosting',
    ('plateau', 'kind'): 'plateauKind',
    ('gap', 'kind'): 'gapKind',
    ('work-package', 'status'): 'workPackageStatus',
    ('work-package', 'budgetBand'): 'budgetBand',
    ('decision', 'status'): 'decisionStatus',
    ('requirement', 'kind'): 'requirementKind',
    ('requirement', 'priority'): 'priority',
    ('requirement', 'status'): 'requirementStatus',
    ('risk', 'status'): 'riskStatus',
    ('change-request', 'status'): 'changeRequestStatus',
    ('change-request', 'changeClass'): 'changeClass',
}
DATE_FIELDS = ('date', 'dueDate', 'start', 'end', 'expires', 'endOfSupport')
SCORE_FIELDS = {('capability', 'maturity'): 5, ('capability', 'targetMaturity'): 5,
                ('application', 'businessFit'): 5, ('application', 'technicalFit'): 5,
                ('risk', 'likelihood'): 5, ('risk', 'impact'): 5}
CRUD = re.compile(r'^C?R?U?D?$')

ANY = None  # any element type
MOTIVATION = ('driver', 'goal', 'objective')
ARCHITECTURE_ELEMENTS = ('capability', 'value-stream', 'organization-unit', 'subject-area', 'data-entity',
                         'application', 'interface', 'technology')


def load_metamodel(path=None):
    return json.loads(Path(path or DEFAULT_METAMODEL).read_text(encoding='utf-8'))


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


class Repository:
    def __init__(self, architecture_dir, metamodel):
        self.dir = Path(architecture_dir)
        self.metamodel = metamodel
        self.types = {t['id']: t for t in metamodel['elementTypes']}
        self.relation_types = {r['id'] for r in metamodel['relationTypes']}
        self.vocab = metamodel['vocabularies']
        self.sources = {}
        self.elements = {}
        self.order = []
        self.relations = []
        self.pending = []
        self.errors = []
        self.warnings = []

    # ---------- collection ----------

    def error(self, where, message):
        self.errors.append(f'{where}: {message}')

    def add(self, type_id, item, where, group='', parent=None, name_field='name', extra=None):
        if not isinstance(item, dict):
            self.error(where, 'expected an object')
            return None
        element_id = item.get('id')
        if not isinstance(element_id, str) or not ID_PATTERN.match(element_id):
            self.error(where, f'id {element_id!r} must be a lowercase slug (a-z, 0-9, hyphen)')
            return None
        if element_id in self.elements:
            self.error(where, f'duplicate id {element_id!r} (already a {self.elements[element_id]["type"]}); '
                              'IDs are unique across the whole architecture')
            return None
        name = item.get(name_field) or item.get('name') or element_id
        properties = {k: v for k, v in item.items() if k not in ('id', 'children', 'entities', 'applications',
                                                                 'components', 'stages')}
        properties.update(extra or {})
        element = {'id': element_id, 'type': type_id, 'name': name, 'description': item.get('description', ''),
                   'group': group, 'parent': parent, 'where': where, 'props': properties}
        self.elements[element_id] = element
        self.order.append(element_id)
        for (vocab_type, field), vocab in FIELD_VOCABULARY.items():
            if vocab_type == type_id and field in item and item[field] not in self.vocab[vocab]:
                self.error(where, f'{field} {item[field]!r} is not one of {self.vocab[vocab]}')
        for field in DATE_FIELDS:
            if field in item and item[field] not in ('', None) and not DATE_PATTERN.match(str(item[field])):
                self.error(where, f'{field} {item[field]!r} must be YYYY-MM or YYYY-MM-DD')
        for (score_type, field), maximum in SCORE_FIELDS.items():
            if score_type == type_id and field in item:
                value = item[field]
                if not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= maximum:
                    self.error(where, f'{field} must be an integer from 1 to {maximum}')
        return element

    def ref(self, source, target, relation, allowed, where, reverse=False, note=''):
        """Record source -relation-> target (or target -> source when reverse)."""
        if source is None or target in (None, ''):
            return
        if relation not in self.relation_types:
            raise ValueError(f'Unknown relation type in loader: {relation}')
        self.pending.append((source['id'], target, relation, allowed, where, reverse, note))

    def refs(self, source, item, field, relation, allowed, where, reverse=False):
        values = item.get(field, [])
        if values in (None, ''):
            return
        if not isinstance(values, list):
            self.error(where, f'{field} must be a list of IDs')
            return
        for index, target in enumerate(values):
            if not isinstance(target, str):
                self.error(f'{where}.{field}[{index}]', 'expected an ID string')
                continue
            self.ref(source, target, relation, allowed, f'{where}.{field}[{index}]', reverse)

    def resolve(self):
        seen = set()
        for source_id, target_id, relation, allowed, where, reverse, note in self.pending:
            target = self.elements.get(target_id)
            if target is None:
                self.error(where, f'unknown reference {target_id!r}')
                continue
            if allowed is not ANY and target['type'] not in allowed:
                self.error(where, f'{target_id!r} is a {target["type"]}; expected {" or ".join(allowed)}')
                continue
            pair = (target_id, source_id) if reverse else (source_id, target_id)
            key = (*pair, relation)
            if key in seen:
                continue
            seen.add(key)
            self.relations.append({'source': pair[0], 'target': pair[1], 'type': relation, 'note': note})

    # ---------- artifacts ----------

    def load(self):
        for relative in ARTIFACTS:
            path = self.dir / relative
            if not path.is_file():
                if relative in CORE:
                    self.error(relative, 'missing required source file')
                continue
            try:
                self.sources[relative] = read_json(path)
            except json.JSONDecodeError as error:
                self.error(relative, f'invalid JSON: {error}')
        if self.errors:
            return self
        s = {relative: self.sources.get(relative, {}) for relative in ARTIFACTS}
        self.load_preliminary(s['preliminary/principles.json'], s['preliminary/governance.json'])
        self.load_vision(s['vision/vision.json'], s['vision/stakeholders.json'])
        self.load_business(s['business/capabilities.json'], s['business/value-streams.json'],
                           s['business/organization.json'])
        self.load_data(s['data/data-entities.json'])
        self.load_applications(s['applications/applications.json'], s['applications/interfaces.json'])
        self.load_technology(s['technology/technology.json'])
        self.load_roadmap(s['roadmap/roadmap.json'])
        self.load_governance(s['governance/decisions.json'], s['governance/requirements.json'],
                             s['governance/risks.json'])
        self.resolve()
        self.check_semantics()
        return self

    def load_preliminary(self, principles, governance):
        for i, item in enumerate(principles.get('principles', [])):
            self.add('principle', item, f'preliminary/principles.json principles[{i}]', group=item.get('domain', ''))
        for i, body in enumerate(governance.get('bodies', [])):
            where = f'preliminary/governance.json bodies[{i}]'
            element = self.add('governance-body', body, where)
            self.ref(element, body.get('chairId'), 'member-of', ('stakeholder',), where + '.chairId', reverse=True, note='chair')
            self.refs(element, body, 'memberIds', 'member-of', ('stakeholder',), where, reverse=True)
        phase_ids = {p['id'] for p in self.metamodel['phases']}
        for i, tailoring in enumerate(governance.get('admTailoring', [])):
            if tailoring.get('phaseId') not in phase_ids:
                self.error(f'preliminary/governance.json admTailoring[{i}]', f'unknown phaseId {tailoring.get("phaseId")!r}')

    def load_vision(self, vision, stakeholders):
        for i, item in enumerate(stakeholders.get('stakeholders', [])):
            self.add('stakeholder', item, f'vision/stakeholders.json stakeholders[{i}]', group=item.get('category', ''))
        for i, item in enumerate(vision.get('drivers', [])):
            self.add('driver', item, f'vision/vision.json drivers[{i}]', group=item.get('kind', ''))
        for i, item in enumerate(vision.get('goals', [])):
            where = f'vision/vision.json goals[{i}]'
            element = self.add('goal', item, where)
            self.refs(element, item, 'driverIds', 'motivates', ('driver',), where, reverse=True)
        for i, item in enumerate(vision.get('objectives', [])):
            where = f'vision/vision.json objectives[{i}]'
            element = self.add('objective', item, where)
            self.refs(element, item, 'goalIds', 'realizes', ('goal',), where)
            self.refs(element, item, 'ownerIds', 'owns', ('stakeholder', 'organization-unit'), where, reverse=True)

    def load_business(self, capabilities, streams, organization):
        def walk_units(units, path, parent, group):
            for i, unit in enumerate(units or []):
                where = f'{path}[{i}]'
                element = self.add('organization-unit', unit, where, group=group or unit.get('name', ''),
                                   parent=parent, extra={'kind': unit.get('kind', '')})
                if element and parent:
                    self.ref(self.elements[parent], element['id'], 'composes', ('organization-unit',), where)
                walk_units(unit.get('children'), where + '.children', element and element['id'], group or unit.get('name', ''))

        walk_units(organization.get('units'), 'business/organization.json units', None, '')

        def walk_capabilities(items, path, parent, level, root):
            for i, item in enumerate(items or []):
                where = f'{path}[{i}]'
                element = self.add('capability', item, where, group=root or item.get('name', ''), parent=parent,
                                   extra={'level': level})
                if element is None:
                    continue
                if parent:
                    self.ref(self.elements[parent], element['id'], 'composes', ('capability',), where)
                self.ref(element, item.get('ownerId'), 'owns', ('organization-unit',), where + '.ownerId', reverse=True)
                walk_capabilities(item.get('children'), where + '.children', element['id'], level + 1,
                                  root or item.get('name', ''))

        walk_capabilities(capabilities.get('capabilities'), 'business/capabilities.json capabilities', None, 1, '')

        for i, stream in enumerate(streams.get('valueStreams', [])):
            where = f'business/value-streams.json valueStreams[{i}]'
            element = self.add('value-stream', stream, where)
            self.refs(element, stream, 'stakeholderIds', 'serves', ('stakeholder',), where)
            stage_ids = set()
            for j, stage in enumerate(stream.get('stages', [])):
                stage_where = f'{where}.stages[{j}]'
                if stage.get('id') in stage_ids or not ID_PATTERN.match(str(stage.get('id', ''))):
                    self.error(stage_where, 'stage needs a unique lowercase id within its value stream')
                stage_ids.add(stage.get('id'))
                for k, capability in enumerate(stage.get('capabilityIds', [])):
                    self.ref(element, capability, 'enables', ('capability',), f'{stage_where}.capabilityIds[{k}]',
                             reverse=True, note=stage.get('name', ''))

    def load_data(self, data):
        for i, area in enumerate(data.get('subjectAreas', [])):
            where = f'data/data-entities.json subjectAreas[{i}]'
            area_element = self.add('subject-area', area, where)
            self.ref(area_element, area.get('ownerId'), 'owns', ('organization-unit',), where + '.ownerId', reverse=True)
            for j, entity in enumerate(area.get('entities', [])):
                entity_where = f'{where}.entities[{j}]'
                element = self.add('data-entity', entity, entity_where, group=area.get('name', ''),
                                   parent=area_element and area_element['id'])
                if element is None:
                    continue
                if area_element:
                    self.ref(area_element, element['id'], 'composes', ('data-entity',), entity_where)
                self.ref(element, entity.get('ownerId'), 'owns', ('organization-unit',), entity_where + '.ownerId', reverse=True)
                self.ref(element, entity.get('systemOfRecordId'), 'masters', ('application',),
                         entity_where + '.systemOfRecordId', reverse=True)
                for k, link in enumerate(entity.get('relationships', [])):
                    self.ref(element, link.get('targetId'), 'associated', ('data-entity',),
                             f'{entity_where}.relationships[{k}]',
                             note=' '.join(filter(None, [link.get('label', ''), link.get('cardinality', '')])))

    def load_applications(self, applications, interfaces):
        for i, domain in enumerate(applications.get('domains', [])):
            for j, app in enumerate(domain.get('applications', [])):
                where = f'applications/applications.json domains[{i}].applications[{j}]'
                element = self.add('application', app, where, group=domain.get('name', ''))
                self.refs(element, app, 'capabilityIds', 'serves', ('capability',), where)
                self.ref(element, app.get('ownerId'), 'owns', ('organization-unit',), where + '.ownerId', reverse=True)
                self.refs(element, app, 'technologyIds', 'uses', ('technology',), where)
                self.refs(element, app, 'replacesIds', 'replaces', ('application',), where)
                self.ref(element, app.get('introducedIn'), 'introduced-in', ('plateau',), where + '.introducedIn')
                self.ref(element, app.get('retiredIn'), 'retired-in', ('plateau',), where + '.retiredIn')
                for k, access in enumerate(app.get('dataAccess', [])):
                    mode = str(access.get('access', '')).upper()
                    if not mode or not CRUD.match(mode):
                        self.error(f'{where}.dataAccess[{k}]', f'access {access.get("access")!r} must be a subset of CRUD, in order')
                    self.ref(element, access.get('entityId'), 'accesses', ('data-entity',),
                             f'{where}.dataAccess[{k}]', note=mode)
        for i, item in enumerate(interfaces.get('interfaces', [])):
            where = f'applications/interfaces.json interfaces[{i}]'
            element = self.add('interface', item, where, group=item.get('pattern', ''))
            self.ref(element, item.get('sourceId'), 'sends', ('application',), where + '.sourceId', reverse=True)
            self.ref(element, item.get('targetId'), 'delivers-to', ('application',), where + '.targetId')
            self.refs(element, item, 'dataEntityIds', 'carries', ('data-entity',), where)
            self.ref(element, item.get('viaId'), 'implemented-with', ('technology',), where + '.viaId')

    def load_technology(self, technology):
        for i, category in enumerate(technology.get('categories', [])):
            for j, component in enumerate(category.get('components', [])):
                where = f'technology/technology.json categories[{i}].components[{j}]'
                element = self.add('technology', component, where, group=category.get('name', ''),
                                   extra={'category': category.get('id', '')})
                self.refs(element, component, 'dependsOnIds', 'depends-on', ('technology',), where)
                self.refs(element, component, 'replacesIds', 'replaces', ('technology',), where)

    def load_roadmap(self, roadmap):
        for i, item in enumerate(roadmap.get('plateaus', [])):
            self.add('plateau', item, f'roadmap/roadmap.json plateaus[{i}]', group=item.get('kind', ''))
        for i, item in enumerate(roadmap.get('gaps', [])):
            where = f'roadmap/roadmap.json gaps[{i}]'
            element = self.add('gap', item, where, group=item.get('domain', ''))
            self.refs(element, item, 'elementIds', 'concerns', ARCHITECTURE_ELEMENTS + ('requirement',), where)
            layers = {layer['id'] for layer in self.metamodel['layers']}
            if 'domain' in item and item['domain'] not in layers:
                self.error(where, f'domain {item["domain"]!r} must be a metamodel layer id')
        for i, item in enumerate(roadmap.get('workPackages', [])):
            where = f'roadmap/roadmap.json workPackages[{i}]'
            element = self.add('work-package', item, where, group=item.get('programme', ''))
            self.refs(element, item, 'objectiveIds', 'contributes-to', ('objective',), where)
            self.refs(element, item, 'gapIds', 'resolves', ('gap',), where)
            self.refs(element, item, 'changesIds', 'changes', ARCHITECTURE_ELEMENTS, where)
            self.refs(element, item, 'dependsOnIds', 'depends-on', ('work-package',), where)
            self.ref(element, item.get('plateauId'), 'delivers', ('plateau',), where + '.plateauId')
            self.ref(element, item.get('sponsorId'), 'sponsors', ('stakeholder', 'organization-unit'), where + '.sponsorId', reverse=True)

    def load_governance(self, decisions, requirements, risks):
        for i, item in enumerate(decisions.get('decisions', [])):
            where = f'governance/decisions.json decisions[{i}]'
            element = self.add('decision', item, where, name_field='title', group=item.get('status', ''))
            self.refs(element, item, 'principleIds', 'applies', ('principle',), where)
            self.refs(element, item, 'elementIds', 'affects', ANY, where)
            self.ref(element, item.get('supersedesId'), 'supersedes', ('decision',), where + '.supersedesId')
            self.ref(element, item.get('bodyId'), 'governs', ('governance-body',), where + '.bodyId', reverse=True)
        for i, item in enumerate(decisions.get('dispensations', [])):
            where = f'governance/decisions.json dispensations[{i}]'
            element = self.add('dispensation', item, where, name_field='title')
            self.refs(element, item, 'waivesIds', 'waives', ('principle', 'decision', 'technology'), where)
            self.refs(element, item, 'elementIds', 'affects', ANY, where)
            self.ref(element, item.get('bodyId'), 'governs', ('governance-body',), where + '.bodyId', reverse=True)
        for i, item in enumerate(decisions.get('changeRequests', [])):
            where = f'governance/decisions.json changeRequests[{i}]'
            element = self.add('change-request', item, where, name_field='title', group=item.get('status', ''))
            self.ref(element, item.get('raisedById'), 'raises', ('stakeholder',), where + '.raisedById', reverse=True)
            self.refs(element, item, 'elementIds', 'affects', ANY, where)
        for i, item in enumerate(requirements.get('requirements', [])):
            where = f'governance/requirements.json requirements[{i}]'
            element = self.add('requirement', item, where, group=item.get('kind', ''))
            self.refs(element, item, 'sourceIds', 'raises', ('stakeholder', 'driver', 'principle'), where, reverse=True)
            self.refs(element, item, 'realizedByIds', 'realizes', ARCHITECTURE_ELEMENTS + ('work-package',), where, reverse=True)
        for i, item in enumerate(risks.get('risks', [])):
            where = f'governance/risks.json risks[{i}]'
            element = self.add('risk', item, where, group=item.get('category', ''))
            self.ref(element, item.get('ownerId'), 'owns', ('stakeholder', 'organization-unit'), where + '.ownerId', reverse=True)
            self.refs(element, item, 'elementIds', 'affects', ANY, where)
            self.refs(element, item, 'mitigatedByIds', 'mitigates', ('work-package',), where, reverse=True)

    # ---------- semantics ----------

    def related(self, element_id, relation, outgoing=True):
        key, other = ('source', 'target') if outgoing else ('target', 'source')
        return [r[other] for r in self.relations if r[key] == element_id and r['type'] == relation]

    def of_type(self, type_id):
        return [self.elements[i] for i in self.order if self.elements[i]['type'] == type_id]

    def check_semantics(self):
        warn = self.warnings.append
        for app in self.of_type('application'):
            if app['props'].get('lifecycle') != 'retired' and not self.related(app['id'], 'serves'):
                warn(f'application {app["id"]} supports no capability')
            if app['props'].get('time') == 'eliminate' and not app['props'].get('retiredIn'):
                warn(f'application {app["id"]} is marked eliminate but has no retiredIn plateau')
        for capability in self.of_type('capability'):
            is_leaf = not self.related(capability['id'], 'composes')
            if is_leaf and not self.related(capability['id'], 'serves', outgoing=False):
                warn(f'leaf capability {capability["id"]} is not supported by any application')
        for entity in self.of_type('data-entity'):
            if not self.related(entity['id'], 'masters', outgoing=False):
                warn(f'data entity {entity["id"]} has no system of record')
        for objective in self.of_type('objective'):
            if not self.related(objective['id'], 'contributes-to', outgoing=False):
                warn(f'objective {objective["id"]} has no contributing work package')
        for package in self.of_type('work-package'):
            start, end = package['props'].get('start'), package['props'].get('end')
            if start and end and str(end) < str(start):
                self.error(package['where'], f'end {end} is before start {start}')
        plateaus = self.of_type('plateau')
        dates = [p['props'].get('date', '') for p in plateaus]
        if dates != sorted(dates):
            warn('plateaus should be listed in date order')
        linked = {r['source'] for r in self.relations} | {r['target'] for r in self.relations}
        for element_id in self.order:
            element = self.elements[element_id]
            if element_id not in linked and element['type'] not in ('principle', 'plateau'):
                warn(f'{element["type"]} {element_id} has no relationships')

    # ---------- output ----------

    def has(self, need):
        """Whether the model contains an element type, a relation type, or a value at <file>:<field>."""
        def filled(value):
            values = value.values() if isinstance(value, dict) else value if isinstance(value, list) else None
            return bool(value) if values is None else any(filled(v) for v in values)

        if ':' in need:
            relative, field = need.split(':')
            return filled(self.sources.get(relative, {}).get(field))
        if need in self.types:
            return any(e['type'] == need for e in self.elements.values())
        if need in self.relation_types:
            return any(r['type'] == need for r in self.relations)
        raise ValueError(f'Unknown element or relation type in data-needs: {need}')

    def as_payload(self, config):
        return {
            'architecture': config,
            'metamodel': self.metamodel,
            'elements': [{k: v for k, v in self.elements[i].items() if k != 'where'} for i in self.order],
            'relations': self.relations,
            'sources': {key: value for key, value in self.sources.items() if key != 'start/config.json'},
        }


def load_repository(architecture_dir, metamodel=None):
    return Repository(architecture_dir, metamodel or load_metamodel()).load()
