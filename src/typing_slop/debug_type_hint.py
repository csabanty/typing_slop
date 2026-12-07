"""Helpers for inspecting and debugging Python/Pydantic type hints."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, get_args, get_origin


def collect_type_debug_info(
    value: Any,
    *,
    compare_types: Sequence[type[Any]] = (),
) -> dict[str, Any]:
    """Build a diagnostic dict describing value and optional comparison types.

    Useful when identity/issubclass/origin behavior for a hint looks wrong.
    Does a lot of reflection; prefer not to call on hot paths.

    Args:
        value: The type hint or type object to inspect.
        compare_types: Optional classes to compare against with is/eq/isinstance/issubclass.

    Returns:
        dict[str, Any]: Diagnostic fields including repr, origin, args, and optional comparisons.

    Examples:
        >>> from pprint import pprint
        >>> from typing_slop import debug_type_hint

        >>> pprint(debug_type_hint.collect_type_debug_info(int, compare_types=(int,)))  # doctest: +ELLIPSIS
        {'compare_types': {'builtins.int': {'compare_id': ...,
                                            'eq': True,
                                            'is': True,
                                            'isinstance': False,
                                            'issubclass': True}},
         'isinstance_type': True,
         'module': 'builtins',
         'mro': ['builtins.int', 'builtins.object'],
         'name': 'int',
         'qualname': 'int',
         'typing_args_repr': [],
         'typing_origin_repr': 'None',
         'value_id': ...,
         'value_repr': "<class 'int'>",
         'value_str': "<class 'int'>",
         'value_type_name': 'builtins.type',
         'value_type_repr': "<class 'type'>"}

        >>> pprint(debug_type_hint.collect_type_debug_info(dict[str, list[int | None]]))  # doctest: +ELLIPSIS
        {'compare_types': {},
         'isinstance_type': False,
         'module': 'builtins',
         'mro': None,
         'name': 'dict',
         'qualname': 'dict',
         'typing_args_repr': ["<class 'str'>", 'list[int | None]'],
         'typing_origin_repr': "<class 'dict'>",
         'value_id': ...,
         'value_repr': 'dict[str, list[int | None]]',
         'value_str': 'dict[str, list[int | None]]',
         'value_type_name': 'types.GenericAlias',
         'value_type_repr': "<class 'types.GenericAlias'>"}
    """
    compare_debug: dict[str, Any] = {}
    for compare_type in compare_types:
        label = _type_name(compare_type)
        compare_debug[label] = {
            "compare_id": id(compare_type),
            "eq": value == compare_type,
            "is": value is compare_type,
            "isinstance": isinstance(value, compare_type),
            "issubclass": _safe_issubclass(value, compare_type),
        }

    if len(compare_types) > 1:
        compare_debug["issubclass_any"] = _safe_issubclass(value, tuple(compare_types))

    return {
        "compare_types": compare_debug,
        "isinstance_type": isinstance(value, type),
        "module": getattr(value, "__module__", None),
        "mro": [f"{c.__module__}.{c.__qualname__}" for c in value.__mro__]
        if isinstance(value, type)
        else None,
        "name": getattr(value, "__name__", None),
        "qualname": getattr(value, "__qualname__", None),
        "typing_args_repr": [repr(x) for x in get_args(value)],
        "typing_origin_repr": repr(get_origin(value)),
        "value_id": id(value),
        "value_repr": repr(value),
        "value_str": str(value),
        "value_type_name": _type_name(type(value)),
        "value_type_repr": repr(type(value)),
    }


def _safe_issubclass(obj: Any, cls: type[Any] | tuple[type[Any], ...]) -> bool:
    """Return issubclass(obj, cls), or False when obj is not a class.

    Args:
        obj: Object passed to issubclass as the candidate subclass.
        cls: Class or tuple of classes passed to issubclass.

    Returns:
        bool: issubclass result, or False when obj is not a class.

    Examples:
        >>> from typing_slop import debug_type_hint

        >>> debug_type_hint._safe_issubclass(bool, int)
        True

        >>> debug_type_hint._safe_issubclass(list[str], list)
        False
    """
    try:
        return issubclass(obj, cls)
    except TypeError:
        return False


def _type_name(obj: Any) -> str:
    """Return a best-effort module.qualname (or repr fallback) for obj.

    Args:
        obj: Object to name, typically a class or typing construct.

    Returns:
        str: module.qualname when available; otherwise repr(obj).

    Examples:
        >>> from typing_slop import debug_type_hint

        >>> debug_type_hint._type_name(int)
        'builtins.int'

        >>> debug_type_hint._type_name(object())  # doctest: +ELLIPSIS
        '<object object at 0x...>'
    """
    try:
        return f"{obj.__module__}.{obj.__qualname__}"
    except Exception:  # noqa: BLE001 - debug helper only; don't let formatting crash the caller
        # Debug helper: weird typing objects may lack __module__/__qualname__.
        return repr(obj)
