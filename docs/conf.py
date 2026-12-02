"""Sphinx configuration for the derafu-selector documentation."""

from importlib import import_module
from importlib.metadata import version as package_version
from pkgutil import iter_modules
from types import FunctionType, ModuleType

from docutils.nodes import Element, TextElement
from sphinx.addnodes import pending_xref
from sphinx.application import Sphinx
from sphinx.environment import BuildEnvironment

project = 'derafu-selector'
author = 'Derafu'
# Sphinx alias of `copyright`, which would shadow the Python builtin
project_copyright = '2026, Derafu'
release = package_version(project)
version = release

extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.intersphinx',
    'sphinx.ext.viewcode',
]

exclude_patterns = ['_build']
language = 'en'

# API reference generated from the docstrings, in source order
autodoc_member_order = 'bysource'

# links to the Python documentation for standard library types
# 'docs.python.org/3' is always the newest Python release
intersphinx_mapping = {'python': ('https://docs.python.org/3', None)}

# report every reference that cannot be resolved
nitpicky = True

html_theme = 'sphinx_rtd_theme'


def _package_modules(package_name: str) -> list[ModuleType]:
    """
    Import a package and all its modules.

    :param package_name: Name of the package.
    :return: The package followed by its modules.
    """
    package = import_module(package_name)
    return [
        package,
        *(
            import_module(f'{package_name}.{info.name}')
            for info in iter_modules(package.__path__)
        ),
    ]


def _type_parameter_names(*modules: ModuleType) -> frozenset[str]:
    """
    Collect the names of the type parameters (PEP 695) of the modules.

    :param modules: Documented modules.
    :return: Names such as ``V`` in ``def f[V](...)``.
    """
    names: set[str] = set()
    for module in modules:
        for member in vars(module).values():
            if isinstance(member, FunctionType | type):
                names.update(p.__name__ for p in member.__type_params__)
    return frozenset(names)


_TYPE_PARAMETERS = _type_parameter_names(*_package_modules('derafu_selector'))


def _resolve_type_parameter(
    _app: Sphinx,
    _env: BuildEnvironment,
    node: pending_xref,
    contnode: TextElement,
) -> Element | None:
    """
    Render type parameters as plain text instead of as broken references.

    A type parameter is not a documented object, so there is nothing to link
    to. Any other unresolved reference is still reported (``nitpicky``).

    :param _app: Sphinx application.
    :param _env: Build environment.
    :param node: Reference that could not be resolved.
    :param contnode: Text of the reference.
    :return: The plain text for a type parameter, otherwise None.
    """
    if node.get('refdomain') == 'py' and node.get('reftarget') in (
        _TYPE_PARAMETERS
    ):
        return contnode
    return None


def setup(app: Sphinx) -> None:
    """
    Register the handler for type parameter references.

    :param app: Sphinx application.
    """
    app.connect('missing-reference', _resolve_type_parameter)
