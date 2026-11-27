# Type stubs for jsonpath (0.82.x), which ships without types.
# Only the function used by the library is described.

from typing import Any, Literal

def jsonpath(
    obj: object,
    expr: str,
    result_type: Literal['VALUE', 'IPATH', 'PATH'] = 'VALUE',
    debug: int = 0,
    use_eval: bool = True,
) -> list[Any] | Literal[False]: ...
