"""Locate sources in _config/architectures/<group>/<architecture-id>/.

Group names come from the filesystem. Architecture IDs stay globally unique so
moving an architecture between groups does not change CLI arguments. Published
pages live in docs/<group>/<architecture-id>/.
"""
from pathlib import Path

MARKERS = ('start/config.json', '_architecture', 'business/capabilities.json', 'applications/applications.json')


def discover_architecture_dirs(root):
    """Return architecture directories, including ones still being authored."""
    found = {}
    root = Path(root)
    if not root.exists():
        return []
    for group in sorted(root.iterdir()):
        if not group.is_dir() or group.name.startswith(('.', '_')) or group.name == 'start':
            continue
        if any((group / marker).exists() for marker in MARKERS):
            raise ValueError(f'Architecture {group.name!r} is directly under {root}; '
                             'move it into a group: <group>/<architecture-id>/.')
        for architecture in sorted(group.iterdir()):
            if not architecture.is_dir() or architecture.name.startswith(('.', '_')):
                continue
            if architecture.name in found:
                raise ValueError(f'Duplicate architecture ID {architecture.name!r}: {found[architecture.name]} and '
                                 f'{architecture}. IDs must be unique across groups.')
            found[architecture.name] = architecture
    return [found[name] for name in sorted(found)]


def resolve_architecture_dir(architecture_id, root):
    for architecture in discover_architecture_dirs(root):
        if architecture.name == architecture_id:
            return architecture
    raise ValueError(f'Unknown architecture {architecture_id!r}; expected {root}/<group>/{architecture_id}/.')
