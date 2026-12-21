"""Separate toolkit resources from the architecture project being authored or built.

The CLI passes resolved project and render paths to subprocesses through
EASCAPES_* environment variables. Never infer the data project from the
generator's installation directory.
"""
import os
from pathlib import Path

TOOLKIT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(os.environ.get('EASCAPES_PROJECT', TOOLKIT_ROOT)).expanduser().resolve()
ARCHITECTURES_ROOT = PROJECT_ROOT / '_config' / 'architectures'
TEMPLATES_ROOT = TOOLKIT_ROOT / '_templates'
SHARED_CONFIG_ROOT = TOOLKIT_ROOT / '_config' / '_shared'
DOCS_ROOT = PROJECT_ROOT / 'docs'
_OUTPUT_IS_SYMLINK = False


def add_render_arguments(parser):
    parser.add_argument('--output-dir', type=Path,
                        help='Site output root (default: <project>/docs); keeps <group>/<architecture>/<section> paths.')
    parser.add_argument('--templates-dir', type=Path,
                        help='Template root containing section folders and _imports (default: toolkit _templates).')
    parser.add_argument('--shared-config-dir', type=Path,
                        help='Directory holding ea-metamodel.json (default: toolkit _config/_shared).')


def resolve_project_root(project=None):
    return Path(project or os.environ.get('EASCAPES_PROJECT', Path.cwd())).expanduser().resolve()


def configure(project, *, output_dir=None, templates_dir=None, shared_config_dir=None):
    """Resolve command-line paths before generators change working directory."""
    global PROJECT_ROOT, ARCHITECTURES_ROOT, DOCS_ROOT, TEMPLATES_ROOT, SHARED_CONFIG_ROOT, _OUTPUT_IS_SYMLINK
    PROJECT_ROOT = Path(project).expanduser().resolve()
    ARCHITECTURES_ROOT = PROJECT_ROOT / '_config/architectures'
    output = Path(output_dir or os.environ.get('EASCAPES_OUTPUT', PROJECT_ROOT / 'docs')).expanduser()
    _OUTPUT_IS_SYMLINK = output.is_symlink()
    DOCS_ROOT = output.resolve()
    TEMPLATES_ROOT = Path(templates_dir or os.environ.get('EASCAPES_TEMPLATES', TOOLKIT_ROOT / '_templates')).expanduser().resolve()
    SHARED_CONFIG_ROOT = Path(shared_config_dir or os.environ.get('EASCAPES_SHARED_CONFIG', TOOLKIT_ROOT / '_config/_shared')).expanduser().resolve()


def render_environment():
    return {
        'EASCAPES_OUTPUT': str(DOCS_ROOT),
        'EASCAPES_TEMPLATES': str(TEMPLATES_ROOT),
        'EASCAPES_SHARED_CONFIG': str(SHARED_CONFIG_ROOT),
    }


def validate_render_paths(architectures, sections):
    """Check explicit inputs and output boundaries before replacing pages."""
    if _OUTPUT_IS_SYMLINK:
        raise ValueError('The docs output directory must not be a symlink.')
    for folder in (TEMPLATES_ROOT, SHARED_CONFIG_ROOT):
        if not folder.is_dir():
            raise ValueError(f'Input directory does not exist: {folder}')
    if not (SHARED_CONFIG_ROOT / 'ea-metamodel.json').is_file():
        raise ValueError(f'Metamodel does not exist: {SHARED_CONFIG_ROOT / "ea-metamodel.json"}')
    for section in sections:
        template = TEMPLATES_ROOT / section / 'index.html'
        if not template.is_file():
            raise ValueError(f'Template does not exist: {template}')
    if DOCS_ROOT.exists() and not DOCS_ROOT.is_dir():
        raise ValueError(f'Output is not a directory: {DOCS_ROOT}')
    for source in (PROJECT_ROOT / '_config', TEMPLATES_ROOT, SHARED_CONFIG_ROOT, *architectures):
        source = source.resolve()
        if DOCS_ROOT.is_relative_to(source) or source.is_relative_to(DOCS_ROOT):
            raise ValueError(f'Output directory overlaps an input: {DOCS_ROOT} and {source}')


configure(PROJECT_ROOT)
