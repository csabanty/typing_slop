"""Helpers that classify Python/Pydantic type hints."""

from __future__ import annotations

import sys
from enum import Enum
from logging import getLogger
from types import UnionType
from typing import Annotated, Any, Literal, Union, cast, get_args, get_origin

from typing_extensions import TypeAliasType

if sys.version_info >= (3, 15):
    from typing import (
        TypeForm,  # pragma: no cover - skip version-dependent import coverage so other versions aren't penalized
    )
else:
    from typing_extensions import (
        TypeForm,  # pragma: no cover - skip version-dependent import coverage so other versions aren't penalized
    )

from typing_slop import get_type_hint, is_python_type, types

_LOG = getLogger(__name__)


def is_any_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is typing.Any.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is typing.Any; otherwise False.

    Examples:
        >>> from typing import Annotated, Any
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_any_type_hint(Any)
        True

        >>> is_type_hint.is_any_type_hint(Any | None)
        True

        >>> is_type_hint.is_any_type_hint(Annotated[Any, 'x'])
        True

        >>> is_type_hint.is_any_type_hint(str)
        False
    """
    result = is_python_type.is_any_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_any_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_bool_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is bool.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is bool; otherwise False.

    See Also:
        - [`is_int_type_hint`][typing_slop.is_type_hint.is_int_type_hint]
        - [`is_numeric_type_hint`][typing_slop.is_type_hint.is_numeric_type_hint]

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_bool_type_hint(bool)
        True

        >>> is_type_hint.is_bool_type_hint(bool | None)
        True

        >>> is_type_hint.is_bool_type_hint(Annotated[bool, 'x'])
        True

        >>> is_type_hint.is_bool_type_hint(int)
        False
    """
    result = is_python_type.is_bool_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_bool_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_bytes_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is bytes.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is bytes; otherwise False.

    See Also:
        - [`is_secret_type_hint`][typing_slop.is_type_hint.is_secret_type_hint]
        - [`is_serialized_str_type_hint`][typing_slop.is_type_hint.is_serialized_str_type_hint]
        - [`is_str_type_hint`][typing_slop.is_type_hint.is_str_type_hint]

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_bytes_type_hint(bytes)
        True

        >>> is_type_hint.is_bytes_type_hint(bytes | None)
        True

        >>> is_type_hint.is_bytes_type_hint(Annotated[bytes, 'x'])
        True

        >>> is_type_hint.is_bytes_type_hint(str)
        False
    """
    result = is_python_type.is_bytes_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_bytes_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_callable_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is Callable.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is Callable; otherwise False.

    Examples:
        >>> from collections.abc import Callable
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_callable_type_hint(Callable[[int], str])
        True

        >>> is_type_hint.is_callable_type_hint(Callable[[int], str] | None)
        True

        >>> is_type_hint.is_callable_type_hint(Annotated[Callable[..., object], 'x'])
        True

        >>> is_type_hint.is_callable_type_hint(str)
        False
    """
    result = is_python_type.is_callable_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_callable_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_collection_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a Collection, including mappings, sequences, and sets.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True for a Collection class or alias, including concrete subclasses; otherwise False.

    See Also:
        - [`is_frozenset_type_hint`][typing_slop.is_type_hint.is_frozenset_type_hint]
        - [`is_iterable_type_hint`][typing_slop.is_type_hint.is_iterable_type_hint]
        - [`is_list_like_type_hint`][typing_slop.is_type_hint.is_list_like_type_hint]
        - [`is_list_type_hint`][typing_slop.is_type_hint.is_list_type_hint]
        - [`is_sequence_type_hint`][typing_slop.is_type_hint.is_sequence_type_hint]
        - [`is_set_like_type_hint`][typing_slop.is_type_hint.is_set_like_type_hint]
        - [`is_set_type_hint`][typing_slop.is_type_hint.is_set_type_hint]

    Examples:
        >>> from collections.abc import Collection, Iterable
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_collection_type_hint(Collection[str])
        True

        >>> is_type_hint.is_collection_type_hint(dict[str, int])
        True

        >>> is_type_hint.is_collection_type_hint(Iterable[str])
        False

        >>> is_type_hint.is_collection_type_hint(int)
        False

        >>> is_type_hint.is_collection_type_hint(Collection[str] | None)
        True

        >>> is_type_hint.is_collection_type_hint(Annotated[Collection[str], 'x'])
        True
    """
    result = is_python_type.is_collection_type(
        get_type_hint.unwrap_type_hint(type_hint)
    )
    _LOG.debug(
        "is_collection_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_complex_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is complex.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is complex; otherwise False.

    See Also:
        - [`is_decimal_like_type_hint`][typing_slop.is_type_hint.is_decimal_like_type_hint]
        - [`is_decimal_type_hint`][typing_slop.is_type_hint.is_decimal_type_hint]
        - [`is_float_type_hint`][typing_slop.is_type_hint.is_float_type_hint]
        - [`is_fraction_type_hint`][typing_slop.is_type_hint.is_fraction_type_hint]
        - [`is_int_type_hint`][typing_slop.is_type_hint.is_int_type_hint]
        - [`is_numeric_type_hint`][typing_slop.is_type_hint.is_numeric_type_hint]

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_complex_type_hint(complex)
        True

        >>> is_type_hint.is_complex_type_hint(complex | None)
        True

        >>> is_type_hint.is_complex_type_hint(Annotated[complex, 'x'])
        True

        >>> is_type_hint.is_complex_type_hint(float)
        False
    """
    result = is_python_type.is_complex_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_complex_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_dataclass_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the type is a dataclass class after unwrapping.

    Covers stdlib and Pydantic dataclasses.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the type is a dataclass class after unwrapping; otherwise False.

    See Also:
        - [`is_pydantic_model_type_hint`][typing_slop.is_type_hint.is_pydantic_model_type_hint]

    Examples:
        >>> from dataclasses import dataclass
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> @dataclass(frozen=True, kw_only=True, slots=True)
        ... class SomeDataclass:
        ...     value: str

        >>> is_type_hint.is_dataclass_type_hint(SomeDataclass)
        True

        >>> is_type_hint.is_dataclass_type_hint(SomeDataclass | None)
        True

        >>> is_type_hint.is_dataclass_type_hint(Annotated[SomeDataclass, 'x'])
        True

        >>> is_type_hint.is_dataclass_type_hint(int)
        False

        >>> is_type_hint.is_dataclass_type_hint(list[SomeDataclass])  # container, not a dataclass field type
        False
    """
    result = is_python_type.is_dataclass_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_dataclass_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_date_like_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a date or datetime base.

    Includes date/datetime subclasses and Pydantic date/datetime markers.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is a date or datetime base; otherwise False.

    See Also:
        - [`is_date_type_hint`][typing_slop.is_type_hint.is_date_type_hint]
        - [`is_datetime_type_hint`][typing_slop.is_type_hint.is_datetime_type_hint]

    Examples:
        >>> from datetime import date, datetime
        >>> from typing import Annotated
        >>> from pydantic import BeforeValidator
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_date_like_type_hint(date)
        True

        >>> is_type_hint.is_date_like_type_hint(datetime)
        True

        >>> is_type_hint.is_date_like_type_hint(date | None)
        True

        >>> is_type_hint.is_date_like_type_hint(Annotated[date, BeforeValidator(lambda value: value)])
        True

        >>> is_type_hint.is_date_like_type_hint(Annotated[date | None, 'x'])
        True

        >>> is_type_hint.is_date_like_type_hint(int)
        False

        >>> is_type_hint.is_date_like_type_hint(str | None)
        False

        >>> is_type_hint.is_date_like_type_hint(list[date])  # container, not a date scalar
        False
    """
    result = is_python_type.is_date_like_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_date_like_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_date_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is date, FutureDate, or PastDate.

    Includes date subclasses, excluding datetime and its subclasses.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is date, FutureDate, or PastDate; otherwise False.

    See Also:
        - [`is_date_like_type_hint`][typing_slop.is_type_hint.is_date_like_type_hint]
        - [`is_datetime_type_hint`][typing_slop.is_type_hint.is_datetime_type_hint]

    Examples:
        >>> from datetime import date, datetime
        >>> from typing import Annotated
        >>> from pydantic import FutureDate, PastDate
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_date_type_hint(date)
        True

        >>> is_type_hint.is_date_type_hint(FutureDate)
        True

        >>> is_type_hint.is_date_type_hint(PastDate)
        True

        >>> is_type_hint.is_date_type_hint(date | None)
        True

        >>> is_type_hint.is_date_type_hint(Annotated[date, 'x'])
        True

        >>> is_type_hint.is_date_type_hint(datetime)
        False
    """
    result = is_python_type.is_date_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_date_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_datetime_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is datetime or a datetime marker.

    Includes datetime subclasses, excluding date-only types.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is datetime or a datetime marker; otherwise False.

    See Also:
        - [`is_date_like_type_hint`][typing_slop.is_type_hint.is_date_like_type_hint]
        - [`is_date_type_hint`][typing_slop.is_type_hint.is_date_type_hint]

    Examples:
        >>> from datetime import date, datetime
        >>> from typing import Annotated
        >>> from pydantic import AwareDatetime, FutureDatetime
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_datetime_type_hint(datetime)
        True

        >>> is_type_hint.is_datetime_type_hint(AwareDatetime | None)
        True

        >>> is_type_hint.is_datetime_type_hint(FutureDatetime)
        True

        >>> is_type_hint.is_datetime_type_hint(Annotated[datetime, 'x'])
        True

        >>> is_type_hint.is_datetime_type_hint(date)
        False
    """
    result = is_python_type.is_datetime_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_datetime_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_decimal_like_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is Decimal or Fraction.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is Decimal or Fraction; otherwise False.

    See Also:
        - [`is_complex_type_hint`][typing_slop.is_type_hint.is_complex_type_hint]
        - [`is_decimal_type_hint`][typing_slop.is_type_hint.is_decimal_type_hint]
        - [`is_float_type_hint`][typing_slop.is_type_hint.is_float_type_hint]
        - [`is_fraction_type_hint`][typing_slop.is_type_hint.is_fraction_type_hint]
        - [`is_int_type_hint`][typing_slop.is_type_hint.is_int_type_hint]
        - [`is_numeric_type_hint`][typing_slop.is_type_hint.is_numeric_type_hint]

    Examples:
        >>> from decimal import Decimal
        >>> from fractions import Fraction
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_decimal_like_type_hint(Decimal)
        True

        >>> is_type_hint.is_decimal_like_type_hint(Fraction)
        True

        >>> is_type_hint.is_decimal_like_type_hint(Decimal | None)
        True

        >>> is_type_hint.is_decimal_like_type_hint(Annotated[Decimal, 'x'])
        True

        >>> is_type_hint.is_decimal_like_type_hint(float)
        False
    """
    result = is_python_type.is_decimal_like_type(
        get_type_hint.unwrap_type_hint(type_hint)
    )
    _LOG.debug(
        "is_decimal_like_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_decimal_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is exactly Decimal, excluding Fraction.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True for exactly Decimal, excluding Fraction and Decimal subclasses; otherwise False.

    See Also:
        - [`is_complex_type_hint`][typing_slop.is_type_hint.is_complex_type_hint]
        - [`is_decimal_like_type_hint`][typing_slop.is_type_hint.is_decimal_like_type_hint]
        - [`is_float_type_hint`][typing_slop.is_type_hint.is_float_type_hint]
        - [`is_fraction_type_hint`][typing_slop.is_type_hint.is_fraction_type_hint]
        - [`is_int_type_hint`][typing_slop.is_type_hint.is_int_type_hint]
        - [`is_numeric_type_hint`][typing_slop.is_type_hint.is_numeric_type_hint]

    Examples:
        >>> from decimal import Decimal
        >>> from fractions import Fraction
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_decimal_type_hint(Decimal)
        True

        >>> is_type_hint.is_decimal_type_hint(Fraction)
        False

        >>> is_type_hint.is_decimal_type_hint(float)
        False

        >>> is_type_hint.is_decimal_type_hint(Decimal | None)
        True

        >>> is_type_hint.is_decimal_type_hint(Annotated[Decimal, 'x'])
        True
    """
    result = is_python_type.is_decimal_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_decimal_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_dict_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is exactly dict, excluding Mapping and dict subclasses.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True for exactly dict or a dict alias, excluding subclasses and abstract mappings; otherwise False.

    See Also:
        - [`is_mapping_type_hint`][typing_slop.is_type_hint.is_mapping_type_hint]

    Examples:
        >>> from collections import Counter
        >>> from collections.abc import Mapping
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_dict_type_hint(dict)
        True

        >>> is_type_hint.is_dict_type_hint(dict[str, int])
        True

        >>> is_type_hint.is_dict_type_hint(Counter[str])
        False

        >>> is_type_hint.is_dict_type_hint(Mapping[str, int])
        False

        >>> is_type_hint.is_dict_type_hint(dict[str, int] | None)
        True

        >>> is_type_hint.is_dict_type_hint(Annotated[dict[str, int], 'x'])
        True
    """
    result = is_python_type.is_dict_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_dict_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_enum_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is an Enum class.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is an Enum class; otherwise False.

    Examples:
        >>> from enum import Enum
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_enum_type_hint(Enum)
        True

        >>> is_type_hint.is_enum_type_hint(Enum | None)
        True

        >>> is_type_hint.is_enum_type_hint(Annotated[Enum, 'x'])
        True

        >>> is_type_hint.is_enum_type_hint(str)
        False
    """
    result = is_python_type.is_enum_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_enum_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_float_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is float.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is float; otherwise False.

    See Also:
        - [`is_complex_type_hint`][typing_slop.is_type_hint.is_complex_type_hint]
        - [`is_decimal_like_type_hint`][typing_slop.is_type_hint.is_decimal_like_type_hint]
        - [`is_decimal_type_hint`][typing_slop.is_type_hint.is_decimal_type_hint]
        - [`is_fraction_type_hint`][typing_slop.is_type_hint.is_fraction_type_hint]
        - [`is_int_type_hint`][typing_slop.is_type_hint.is_int_type_hint]
        - [`is_numeric_type_hint`][typing_slop.is_type_hint.is_numeric_type_hint]

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_float_type_hint(float)
        True

        >>> is_type_hint.is_float_type_hint(float | None)
        True

        >>> is_type_hint.is_float_type_hint(Annotated[float, 'x'])
        True

        >>> is_type_hint.is_float_type_hint(int)
        False
    """
    result = is_python_type.is_float_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_float_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_fraction_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is Fraction or a Fraction subclass.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        True if the unwrapped base type is Fraction or a Fraction subclass; otherwise False.

    See Also:
        - [`is_complex_type_hint`][typing_slop.is_type_hint.is_complex_type_hint]
        - [`is_decimal_like_type_hint`][typing_slop.is_type_hint.is_decimal_like_type_hint]
        - [`is_decimal_type_hint`][typing_slop.is_type_hint.is_decimal_type_hint]
        - [`is_float_type_hint`][typing_slop.is_type_hint.is_float_type_hint]
        - [`is_fraction_type`][typing_slop.is_python_type.is_fraction_type]
        - [`is_int_type_hint`][typing_slop.is_type_hint.is_int_type_hint]
        - [`is_numeric_type_hint`][typing_slop.is_type_hint.is_numeric_type_hint]

    Examples:
        >>> from fractions import Fraction
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_fraction_type_hint(Fraction)
        True

        >>> is_type_hint.is_fraction_type_hint(Fraction | None)
        True

        >>> is_type_hint.is_fraction_type_hint(Annotated[Fraction, 'x'])
        True

        >>> is_type_hint.is_fraction_type_hint(float)
        False
    """
    result = is_python_type.is_fraction_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_fraction_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_frozenset_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is exactly frozenset, excluding set.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True for exactly frozenset or a frozenset alias, excluding set and subclasses; otherwise False.

    See Also:
        - [`is_collection_type_hint`][typing_slop.is_type_hint.is_collection_type_hint]
        - [`is_iterable_type_hint`][typing_slop.is_type_hint.is_iterable_type_hint]
        - [`is_list_like_type_hint`][typing_slop.is_type_hint.is_list_like_type_hint]
        - [`is_list_type_hint`][typing_slop.is_type_hint.is_list_type_hint]
        - [`is_sequence_type_hint`][typing_slop.is_type_hint.is_sequence_type_hint]
        - [`is_set_like_type_hint`][typing_slop.is_type_hint.is_set_like_type_hint]
        - [`is_set_type_hint`][typing_slop.is_type_hint.is_set_type_hint]

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_frozenset_type_hint(frozenset)
        True

        >>> is_type_hint.is_frozenset_type_hint(frozenset[str])
        True

        >>> is_type_hint.is_frozenset_type_hint(set[str])
        False

        >>> is_type_hint.is_frozenset_type_hint(frozenset[str] | None)
        True

        >>> is_type_hint.is_frozenset_type_hint(Annotated[frozenset[str], 'x'])
        True
    """
    result = is_python_type.is_frozenset_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_frozenset_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_int_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is an int (excluding bool).

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is an int (excluding bool); otherwise False.

    See Also:
        - [`is_bool_type_hint`][typing_slop.is_type_hint.is_bool_type_hint]
        - [`is_complex_type_hint`][typing_slop.is_type_hint.is_complex_type_hint]
        - [`is_decimal_like_type_hint`][typing_slop.is_type_hint.is_decimal_like_type_hint]
        - [`is_decimal_type_hint`][typing_slop.is_type_hint.is_decimal_type_hint]
        - [`is_float_type_hint`][typing_slop.is_type_hint.is_float_type_hint]
        - [`is_fraction_type_hint`][typing_slop.is_type_hint.is_fraction_type_hint]
        - [`is_numeric_type_hint`][typing_slop.is_type_hint.is_numeric_type_hint]

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_int_type_hint(int)
        True

        >>> is_type_hint.is_int_type_hint(int | None)
        True

        >>> is_type_hint.is_int_type_hint(Annotated[int, 'x'])
        True

        >>> is_type_hint.is_int_type_hint(bool)
        False
    """
    result = is_python_type.is_int_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_int_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_ip_address_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a standard-library or Pydantic IP address type.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is a standard-library or Pydantic IP address type; otherwise False.

    See Also:
        - [`is_ip_interface_type_hint`][typing_slop.is_type_hint.is_ip_interface_type_hint]
        - [`is_ip_network_type_hint`][typing_slop.is_type_hint.is_ip_network_type_hint]

    Examples:
        >>> from ipaddress import IPv4Address, IPv4Network
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_ip_address_type_hint(IPv4Address)
        True

        >>> is_type_hint.is_ip_address_type_hint(IPv4Address | None)
        True

        >>> is_type_hint.is_ip_address_type_hint(Annotated[IPv4Address, 'x'])
        True

        >>> is_type_hint.is_ip_address_type_hint(IPv4Network)
        False
    """
    result = is_python_type.is_ip_address_type(
        get_type_hint.unwrap_type_hint(type_hint)
    )
    _LOG.debug(
        "is_ip_address_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_ip_interface_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a standard-library or Pydantic IP interface type.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is a standard-library or Pydantic IP interface type; otherwise False.

    See Also:
        - [`is_ip_address_type_hint`][typing_slop.is_type_hint.is_ip_address_type_hint]
        - [`is_ip_network_type_hint`][typing_slop.is_type_hint.is_ip_network_type_hint]

    Examples:
        >>> from ipaddress import IPv4Address, IPv4Interface
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_ip_interface_type_hint(IPv4Interface)
        True

        >>> is_type_hint.is_ip_interface_type_hint(IPv4Interface | None)
        True

        >>> is_type_hint.is_ip_interface_type_hint(Annotated[IPv4Interface, 'x'])
        True

        >>> is_type_hint.is_ip_interface_type_hint(IPv4Address)
        False
    """
    result = is_python_type.is_ip_interface_type(
        get_type_hint.unwrap_type_hint(type_hint)
    )
    _LOG.debug(
        "is_ip_interface_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_ip_network_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a standard-library or Pydantic IP network type.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is a standard-library or Pydantic IP network type; otherwise False.

    See Also:
        - [`is_ip_address_type_hint`][typing_slop.is_type_hint.is_ip_address_type_hint]
        - [`is_ip_interface_type_hint`][typing_slop.is_type_hint.is_ip_interface_type_hint]

    Examples:
        >>> from ipaddress import IPv4Address, IPv4Network
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_ip_network_type_hint(IPv4Network)
        True

        >>> is_type_hint.is_ip_network_type_hint(IPv4Network | None)
        True

        >>> is_type_hint.is_ip_network_type_hint(Annotated[IPv4Network, 'x'])
        True

        >>> is_type_hint.is_ip_network_type_hint(IPv4Address)
        False
    """
    result = is_python_type.is_ip_network_type(
        get_type_hint.unwrap_type_hint(type_hint)
    )
    _LOG.debug(
        "is_ip_network_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_iterable_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is an Iterable, including strings, bytes, mappings, and Pydantic models with __iter__.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True for an Iterable class or alias, including concrete subclasses; otherwise False.

    See Also:
        - [`is_collection_type_hint`][typing_slop.is_type_hint.is_collection_type_hint]
        - [`is_frozenset_type_hint`][typing_slop.is_type_hint.is_frozenset_type_hint]
        - [`is_list_like_type_hint`][typing_slop.is_type_hint.is_list_like_type_hint]
        - [`is_list_type_hint`][typing_slop.is_type_hint.is_list_type_hint]
        - [`is_sequence_type_hint`][typing_slop.is_type_hint.is_sequence_type_hint]
        - [`is_set_like_type_hint`][typing_slop.is_type_hint.is_set_like_type_hint]
        - [`is_set_type_hint`][typing_slop.is_type_hint.is_set_type_hint]

    Examples:
        >>> from collections.abc import Iterable
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_iterable_type_hint(Iterable[str])
        True

        >>> is_type_hint.is_iterable_type_hint(dict[str, int])
        True

        >>> is_type_hint.is_iterable_type_hint(str)
        True

        >>> is_type_hint.is_iterable_type_hint(int)
        False

        >>> is_type_hint.is_iterable_type_hint(Iterable[str] | None)
        True

        >>> is_type_hint.is_iterable_type_hint(Annotated[Iterable[str], 'x'])
        True
    """
    result = is_python_type.is_iterable_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_iterable_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_list_like_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is list, deque, Iterable, MutableSequence, or Sequence.

    Matches these exact origins for list conversion. Use is_sequence_type_hint or
    is_iterable_type_hint for broader checks that include tuples and strings.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is list, deque, Iterable, MutableSequence, or Sequence; otherwise False.

    See Also:
        - [`is_collection_type_hint`][typing_slop.is_type_hint.is_collection_type_hint]
        - [`is_frozenset_type_hint`][typing_slop.is_type_hint.is_frozenset_type_hint]
        - [`is_iterable_type_hint`][typing_slop.is_type_hint.is_iterable_type_hint]
        - [`is_list_type_hint`][typing_slop.is_type_hint.is_list_type_hint]
        - [`is_sequence_type_hint`][typing_slop.is_type_hint.is_sequence_type_hint]
        - [`is_set_like_type_hint`][typing_slop.is_type_hint.is_set_like_type_hint]
        - [`is_set_type_hint`][typing_slop.is_type_hint.is_set_type_hint]

    Examples:
        >>> from collections import deque
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_list_like_type_hint(list[str])
        True

        >>> is_type_hint.is_list_like_type_hint(deque[int] | None)
        True

        >>> is_type_hint.is_list_like_type_hint(Annotated[list[str], 'x'])
        True

        >>> is_type_hint.is_list_like_type_hint(set[int])
        False
    """
    result = is_python_type.is_list_like_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_list_like_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_list_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is exactly list, excluding deque and abstract sequences.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True for exactly list or a list alias, excluding subclasses and abstract sequences; otherwise False.

    See Also:
        - [`is_collection_type_hint`][typing_slop.is_type_hint.is_collection_type_hint]
        - [`is_frozenset_type_hint`][typing_slop.is_type_hint.is_frozenset_type_hint]
        - [`is_iterable_type_hint`][typing_slop.is_type_hint.is_iterable_type_hint]
        - [`is_list_like_type_hint`][typing_slop.is_type_hint.is_list_like_type_hint]
        - [`is_sequence_type_hint`][typing_slop.is_type_hint.is_sequence_type_hint]
        - [`is_set_like_type_hint`][typing_slop.is_type_hint.is_set_like_type_hint]
        - [`is_set_type_hint`][typing_slop.is_type_hint.is_set_type_hint]

    Examples:
        >>> from collections import deque
        >>> from collections.abc import Sequence
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_list_type_hint(list)
        True

        >>> is_type_hint.is_list_type_hint(list[str])
        True

        >>> is_type_hint.is_list_type_hint(deque[str])
        False

        >>> is_type_hint.is_list_type_hint(Sequence[str])
        False

        >>> is_type_hint.is_list_type_hint(list[str] | None)
        True

        >>> is_type_hint.is_list_type_hint(Annotated[list[str], 'x'])
        True
    """
    result = is_python_type.is_list_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_list_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_literal_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a Literal alias.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is a Literal alias; otherwise False.

    Examples:
        >>> from typing import Literal
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_literal_type_hint(Literal['active', 'closed'])
        True

        >>> is_type_hint.is_literal_type_hint(Literal['active', 'closed'] | None)
        True

        >>> is_type_hint.is_literal_type_hint(Annotated[Literal['active', 'closed'], 'x'])
        True

        >>> is_type_hint.is_literal_type_hint(str)
        False
    """
    result = is_python_type.is_literal_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_literal_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_mapping_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is dict/Mapping/Counter-like.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is dict/Mapping/Counter-like; otherwise False.

    See Also:
        - [`is_dict_type_hint`][typing_slop.is_type_hint.is_dict_type_hint]

    Examples:
        >>> from collections import Counter
        >>> from collections.abc import Mapping
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_mapping_type_hint(dict[str, int])
        True

        >>> is_type_hint.is_mapping_type_hint(Counter[str] | None)
        True

        >>> is_type_hint.is_mapping_type_hint(Annotated[Mapping[str, float], 'x'])
        True

        >>> is_type_hint.is_mapping_type_hint(list[str])
        False
    """
    result = is_python_type.is_mapping_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_mapping_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_model_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True when unwrapping a hint leaves one Pydantic model, dataclass, or TypedDict class.

    Args:
        type_hint: A Pydantic model, dataclass, or TypedDict hint, optionally wrapped.

    Returns:
        bool: True for one Pydantic model, dataclass, or TypedDict; False for containers and multi-member unions.

    Examples:
        >>> from typing import Annotated
        >>> from typing_extensions import TypedDict
        >>> from typing_slop import is_type_hint

        >>> class User(TypedDict):
        ...     name: str

        >>> is_type_hint.is_model_type_hint(Annotated[User | None, 'user'])
        True

        >>> is_type_hint.is_model_type_hint(list[User])
        False
    """
    result = is_python_type.is_model_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_model_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_none_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is type(None) (NoneType).

    Args:
        type_hint: The type hint to inspect.

    Returns:
        True if the unwrapped base type is type(None); otherwise False.

    See Also:
        - [`is_none_type`][typing_slop.is_python_type.is_none_type]
        - [`is_nullable_type_hint`][typing_slop.is_type_hint.is_nullable_type_hint]
        - [`unwrap_type_hint`][typing_slop.get_type_hint.unwrap_type_hint]

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_none_type_hint(type(None))
        True

        >>> is_type_hint.is_none_type_hint(Annotated[type(None), 'x'])
        True

        >>> is_type_hint.is_none_type_hint(int | None)
        False

        >>> is_type_hint.is_none_type_hint(int)
        False
    """
    result = is_python_type.is_none_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_none_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_nullable_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return whether a type hint permits None as a value.

    Required and NotRequired describe key presence, so neither changes whether
    the value itself accepts None. Any accepts None; object is left opaque.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True for Any, None, nullable unions, and literals or enums containing None.
            Only the outer value is inspected; nullable container elements do not
            make the container nullable. Enum members are inspected by value, so
            a nullable Enum class is recognized even though None is not a member.
            object and unresolved forward references return False.

    Raises:
        TypeError: If outer aliases form a recursive cycle.
        NameError: If a native type alias contains an unresolved name.

    See Also:
        - [`is_none_type_hint`][typing_slop.is_type_hint.is_none_type_hint]
        - [`is_optional_type_hint`][typing_slop.is_type_hint.is_optional_type_hint]
        - [`unwrap_type_hint_wrappers`][typing_slop.get_type_hint.unwrap_type_hint_wrappers]
        - [`unwrap_type_hint`][typing_slop.get_type_hint.unwrap_type_hint]

    Examples:
        >>> from typing import Any, Literal
        >>> from typing_extensions import NotRequired
        >>> from typing_slop.is_type_hint import is_nullable_type_hint

        >>> is_nullable_type_hint(int | None)
        True

        >>> is_nullable_type_hint(list[int | None])
        False

        >>> is_nullable_type_hint(NotRequired[int])
        False

        >>> is_nullable_type_hint(Literal[1, None])
        True

        >>> is_nullable_type_hint(Any)
        True

        >>> is_nullable_type_hint(type(None))
        True

        >>> is_nullable_type_hint(object)
        False

        >>> from enum import Enum
        >>> class Status(Enum):
        ...     ACTIVE = 'active'
        ...     UNKNOWN = None

        >>> is_nullable_type_hint(Status)
        True
    """
    unwrapped_type_hint = get_type_hint.unwrap_type_hint_wrappers(type_hint)
    if unwrapped_type_hint is Any or (
        unwrapped_type_hint is None or unwrapped_type_hint is type(None)
    ):
        return True

    if get_origin(unwrapped_type_hint) in (Union, UnionType):
        return any(
            is_nullable_type_hint(member) for member in get_args(unwrapped_type_hint)
        )

    if isinstance(unwrapped_type_hint, type) and issubclass(unwrapped_type_hint, Enum):
        return any(member.value is None for member in unwrapped_type_hint)

    return get_origin(unwrapped_type_hint) is Literal and None in get_args(
        unwrapped_type_hint
    )


def is_numeric_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True for Number subclasses or Decimal after unwrapping, excluding bool.

    Supported numeric types:

    - issubclass(Number) covers int, float, complex, Fraction, and numeric subtypes
    - explicit Decimal inclusion

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True for Number subclasses or Decimal, excluding bool; otherwise False.

    See Also:
        - [`is_bool_type_hint`][typing_slop.is_type_hint.is_bool_type_hint]
        - [`is_complex_type_hint`][typing_slop.is_type_hint.is_complex_type_hint]
        - [`is_decimal_like_type_hint`][typing_slop.is_type_hint.is_decimal_like_type_hint]
        - [`is_decimal_type_hint`][typing_slop.is_type_hint.is_decimal_type_hint]
        - [`is_float_type_hint`][typing_slop.is_type_hint.is_float_type_hint]
        - [`is_fraction_type_hint`][typing_slop.is_type_hint.is_fraction_type_hint]
        - [`is_int_type_hint`][typing_slop.is_type_hint.is_int_type_hint]

    Examples:
        >>> from datetime import date
        >>> from decimal import Decimal
        >>> from typing import Annotated
        >>> from pydantic import Field
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_numeric_type_hint(int)
        True

        >>> is_type_hint.is_numeric_type_hint(float | None)
        True

        >>> is_type_hint.is_numeric_type_hint(Decimal)
        True

        >>> is_type_hint.is_numeric_type_hint(Annotated[int, Field(ge=0)])
        True

        >>> is_type_hint.is_numeric_type_hint(bool)
        False

        >>> is_type_hint.is_numeric_type_hint(str)
        False

        >>> is_type_hint.is_numeric_type_hint(date)
        False

        >>> is_type_hint.is_numeric_type_hint(list[int])
        False
    """
    result = is_python_type.is_numeric_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_numeric_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_optional_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the type includes None at the top Annotated/Union layer.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the type includes None at the top Annotated/Union layer; otherwise False.

    See Also:
        - [`is_nullable_type_hint`][typing_slop.is_type_hint.is_nullable_type_hint]
        - [`is_union_type_hint`][typing_slop.is_type_hint.is_union_type_hint]

    Examples:
        >>> from typing import Annotated, Optional, Union
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_optional_type_hint(int | None)
        True

        >>> is_type_hint.is_optional_type_hint(Optional[str])
        True

        >>> is_type_hint.is_optional_type_hint(Annotated[str | None, 'x'])
        True

        >>> is_type_hint.is_optional_type_hint(Annotated[list[int], 'x'] | None)
        True

        >>> is_type_hint.is_optional_type_hint(None | Annotated[int, 'x'])
        True

        >>> is_type_hint.is_optional_type_hint(str)
        False

        >>> is_type_hint.is_optional_type_hint(list[str])
        False

        >>> is_type_hint.is_optional_type_hint(list[int | None])  # None is inside the list arg
        False

        >>> is_type_hint.is_optional_type_hint(Annotated[str, 'x'])
        False

        >>> is_type_hint.is_optional_type_hint(Union[int, str])  # no None member
        False
    """
    current: object = type_hint

    while True:
        if isinstance(current, types.TYPING_SLOP_TYPE_ALIAS_TYPES):
            current = cast(TypeAliasType, current).__value__
            continue

        origin = get_origin(current)
        if origin is None:
            # Plain types with no wrapping are never optional by themselves.
            # e.g. int, str, or class User(BaseModel): ... -> False
            return False

        # Annotated only adds metadata; peel it off and keep checking the inner type.
        # e.g. Annotated[str | None, 'x'] -> keep checking str | None (optional)
        # e.g. Annotated[str, 'x'] -> keep checking str (not optional)
        if origin is Annotated:
            args = get_args(current)
            current = args[0] if args else current
            continue

        # Optional means one branch of the union is literally None.
        # e.g. int | None -> True; Optional[str] -> True; Union[int, str] -> False
        if origin in {Union, UnionType}:
            args = get_args(current)
            return bool(args and any(arg is type(None) for arg in args))

        # Containers are not optional fields even if an inner arg allows None.
        # e.g. list[int | None] -> False (it is a list, not "maybe missing")
        # e.g. dict[str, str | None] -> False
        return False

    # throw an error despite a non-breaking "while True" to satisfy IDEs
    raise ValueError(
        f"is_optional_type_hint exhausted without returning for type_hint={type_hint!r}"
    )


def is_path_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a filesystem path or PathLike type.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is a filesystem path or PathLike type; otherwise False.

    See Also:
        - [`is_serialized_str_type_hint`][typing_slop.is_type_hint.is_serialized_str_type_hint]
        - [`is_url_type_hint`][typing_slop.is_type_hint.is_url_type_hint]

    Examples:
        >>> from pathlib import Path
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_path_type_hint(Path)
        True

        >>> is_type_hint.is_path_type_hint(Path | None)
        True

        >>> is_type_hint.is_path_type_hint(Annotated[Path, 'x'])
        True

        >>> is_type_hint.is_path_type_hint(str)
        False
    """
    result = is_python_type.is_path_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_path_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_pydantic_model_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the type is a Pydantic BaseModel class after unwrapping.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the type is a Pydantic BaseModel class after unwrapping; otherwise False.

    See Also:
        - [`is_dataclass_type_hint`][typing_slop.is_type_hint.is_dataclass_type_hint]

    Examples:
        >>> from typing import Annotated, Union
        >>> from pydantic import BaseModel
        >>> from typing_slop import is_type_hint

        >>> class SomeModel(BaseModel):
        ...     value: str

        >>> is_type_hint.is_pydantic_model_type_hint(SomeModel)
        True

        >>> is_type_hint.is_pydantic_model_type_hint(SomeModel | None)
        True

        >>> is_type_hint.is_pydantic_model_type_hint(Annotated[SomeModel, 'x'])
        True

        >>> is_type_hint.is_pydantic_model_type_hint(Annotated[SomeModel | None, 'x'])
        True

        >>> is_type_hint.is_pydantic_model_type_hint(BaseModel)
        True

        >>> is_type_hint.is_pydantic_model_type_hint(int)
        False

        >>> is_type_hint.is_pydantic_model_type_hint(list[SomeModel])  # container, not a Pydantic model field type
        False

        >>> is_type_hint.is_pydantic_model_type_hint(Union[int, SomeModel])  # multi-member non-optional union kept intact
        False
    """
    result = is_python_type.is_pydantic_model_type(
        get_type_hint.unwrap_type_hint(type_hint)
    )
    _LOG.debug(
        "is_pydantic_model_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_secret_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a Pydantic secret type.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is a Pydantic secret type; otherwise False.

    See Also:
        - [`is_bytes_type_hint`][typing_slop.is_type_hint.is_bytes_type_hint]
        - [`is_serialized_str_type_hint`][typing_slop.is_type_hint.is_serialized_str_type_hint]
        - [`is_str_type_hint`][typing_slop.is_type_hint.is_str_type_hint]

    Examples:
        >>> from pydantic import SecretStr
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_secret_type_hint(SecretStr)
        True

        >>> is_type_hint.is_secret_type_hint(SecretStr | None)
        True

        >>> is_type_hint.is_secret_type_hint(Annotated[SecretStr, 'x'])
        True

        >>> is_type_hint.is_secret_type_hint(str)
        False
    """
    result = is_python_type.is_secret_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_secret_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_sequence_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a Sequence, including strings, bytes, tuples, lists, and deque.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True for a Sequence class or alias, including concrete subclasses; otherwise False.

    See Also:
        - [`is_collection_type_hint`][typing_slop.is_type_hint.is_collection_type_hint]
        - [`is_frozenset_type_hint`][typing_slop.is_type_hint.is_frozenset_type_hint]
        - [`is_iterable_type_hint`][typing_slop.is_type_hint.is_iterable_type_hint]
        - [`is_list_like_type_hint`][typing_slop.is_type_hint.is_list_like_type_hint]
        - [`is_list_type_hint`][typing_slop.is_type_hint.is_list_type_hint]
        - [`is_set_like_type_hint`][typing_slop.is_type_hint.is_set_like_type_hint]
        - [`is_set_type_hint`][typing_slop.is_type_hint.is_set_type_hint]

    Examples:
        >>> from collections.abc import Iterable, Sequence
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_sequence_type_hint(Sequence[str])
        True

        >>> is_type_hint.is_sequence_type_hint(tuple[str, ...])
        True

        >>> is_type_hint.is_sequence_type_hint(str)
        True

        >>> is_type_hint.is_sequence_type_hint(set[str])
        False

        >>> is_type_hint.is_sequence_type_hint(Iterable[str])
        False

        >>> is_type_hint.is_sequence_type_hint(Sequence[str] | None)
        True

        >>> is_type_hint.is_sequence_type_hint(Annotated[Sequence[str], 'x'])
        True
    """
    result = is_python_type.is_sequence_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_sequence_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_serialized_str_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a non-str type represented as a string in JSON schemas.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is a non-str type represented as a string in JSON schemas; otherwise False.

    See Also:
        - [`is_bytes_type_hint`][typing_slop.is_type_hint.is_bytes_type_hint]
        - [`is_path_type_hint`][typing_slop.is_type_hint.is_path_type_hint]
        - [`is_secret_type_hint`][typing_slop.is_type_hint.is_secret_type_hint]
        - [`is_str_type_hint`][typing_slop.is_type_hint.is_str_type_hint]
        - [`is_url_type_hint`][typing_slop.is_type_hint.is_url_type_hint]

    Examples:
        >>> from uuid import UUID
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_serialized_str_type_hint(UUID)
        True

        >>> is_type_hint.is_serialized_str_type_hint(UUID | None)
        True

        >>> is_type_hint.is_serialized_str_type_hint(Annotated[UUID, 'x'])
        True

        >>> is_type_hint.is_serialized_str_type_hint(str)
        False
    """
    result = is_python_type.is_serialized_str_type(
        get_type_hint.unwrap_type_hint(type_hint)
    )
    _LOG.debug(
        "is_serialized_str_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_set_like_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a collections.abc.Set class or alias.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is a collections.abc.Set class or alias; otherwise False.

    See Also:
        - [`is_collection_type_hint`][typing_slop.is_type_hint.is_collection_type_hint]
        - [`is_frozenset_type_hint`][typing_slop.is_type_hint.is_frozenset_type_hint]
        - [`is_iterable_type_hint`][typing_slop.is_type_hint.is_iterable_type_hint]
        - [`is_list_like_type_hint`][typing_slop.is_type_hint.is_list_like_type_hint]
        - [`is_list_type_hint`][typing_slop.is_type_hint.is_list_type_hint]
        - [`is_sequence_type_hint`][typing_slop.is_type_hint.is_sequence_type_hint]
        - [`is_set_type_hint`][typing_slop.is_type_hint.is_set_type_hint]

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_set_like_type_hint(set[int])
        True

        >>> is_type_hint.is_set_like_type_hint(frozenset[str] | None)
        True

        >>> is_type_hint.is_set_like_type_hint(Annotated[set[str], 'x'])
        True

        >>> is_type_hint.is_set_like_type_hint(list[str])
        False
    """
    result = is_python_type.is_set_like_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_set_like_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_set_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is exactly set, excluding frozenset.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True for exactly set or a set alias, excluding frozenset and subclasses; otherwise False.

    See Also:
        - [`is_collection_type_hint`][typing_slop.is_type_hint.is_collection_type_hint]
        - [`is_frozenset_type_hint`][typing_slop.is_type_hint.is_frozenset_type_hint]
        - [`is_iterable_type_hint`][typing_slop.is_type_hint.is_iterable_type_hint]
        - [`is_list_like_type_hint`][typing_slop.is_type_hint.is_list_like_type_hint]
        - [`is_list_type_hint`][typing_slop.is_type_hint.is_list_type_hint]
        - [`is_sequence_type_hint`][typing_slop.is_type_hint.is_sequence_type_hint]
        - [`is_set_like_type_hint`][typing_slop.is_type_hint.is_set_like_type_hint]

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_set_type_hint(set)
        True

        >>> is_type_hint.is_set_type_hint(set[str])
        True

        >>> is_type_hint.is_set_type_hint(frozenset[str])
        False

        >>> is_type_hint.is_set_type_hint(set[str] | None)
        True

        >>> is_type_hint.is_set_type_hint(Annotated[set[str], 'x'])
        True
    """
    result = is_python_type.is_set_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_set_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_str_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is str or a str subclass.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is str or a str subclass; otherwise False.

    See Also:
        - [`is_bytes_type_hint`][typing_slop.is_type_hint.is_bytes_type_hint]
        - [`is_secret_type_hint`][typing_slop.is_type_hint.is_secret_type_hint]
        - [`is_serialized_str_type_hint`][typing_slop.is_type_hint.is_serialized_str_type_hint]

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_str_type_hint(str)
        True

        >>> is_type_hint.is_str_type_hint(str | None)
        True

        >>> is_type_hint.is_str_type_hint(Annotated[str, 'x'])
        True

        >>> is_type_hint.is_str_type_hint(bytes)
        False
    """
    result = is_python_type.is_str_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_str_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result


def is_subclass_type_hint(type_hint: TypeForm[object], expected_type: type) -> bool:
    """Return True when every possible type is a subclass of the required class.

    For containers, compare the container class; list[str] can match list, but not str.
    Any returns False because it does not promise a particular class.

    Args:
        type_hint: The annotation to check, including wrapped types and unions.
        expected_type: The required class, such as str or collections.abc.Mapping.

    Returns:
        bool: True when all non-optional choices match the required class.

    Raises:
        TypeError: If expected_type is not a concrete class.

    Examples:
        >>> from collections.abc import Mapping
        >>> from typing_slop import is_type_hint
        >>> is_type_hint.is_subclass_type_hint(dict[str, int] | None, Mapping)
        True
        >>> is_type_hint.is_subclass_type_hint(int | str, str)
        False
    """
    _LOG.debug(
        "is_subclass_type_hint called.",
        extra={"type_hint": type_hint, "expected_type": expected_type},
    )
    return all(
        is_python_type.is_subclass_type(possible_type_hint, expected_type)
        for possible_type_hint in get_type_hint.unwrap_type_hints(type_hint)
    )


def is_type_hint_with_marker(type_hint: TypeForm[object], marker: type) -> bool:
    """Return True if type_hint carries marker as Annotated metadata.

    A marker is a plain class used only as Annotated metadata for tooling,
    not as a runtime value type.

    Args:
        type_hint: The type hint to inspect.
        marker: The metadata class to match, including subclasses.

    Returns:
        bool: True if type_hint carries marker as Annotated metadata; otherwise False.

    Examples:
        >>> from collections.abc import Mapping
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> class BigTextField:
        ...     pass
        >>> class FlattenedDictField:
        ...     pass
        >>> class CustomBigTextField(BigTextField):
        ...     pass

        >>> is_type_hint.is_type_hint_with_marker(
        ...     Annotated[str, BigTextField],
        ...     BigTextField,
        ... )
        True

        >>> is_type_hint.is_type_hint_with_marker(
        ...     Annotated[str | None, BigTextField] | None,
        ...     BigTextField,
        ... )
        True

        >>> # Union-wrapped Annotated, e.g. User.bio: Annotated[str | None, ...] | None
        >>> is_type_hint.is_type_hint_with_marker(
        ...     Annotated[Mapping[str, float] | None, FlattenedDictField],
        ...     FlattenedDictField,
        ... )
        True

        >>> is_type_hint.is_type_hint_with_marker(str | None, BigTextField)
        False

        >>> is_type_hint.is_type_hint_with_marker(
        ...     Annotated[str, BigTextField],
        ...     FlattenedDictField,
        ... )
        False

        >>> is_type_hint.is_type_hint_with_marker(
        ...     Annotated[str, CustomBigTextField],
        ...     BigTextField,
        ... )
        True

        >>> # CustomBigTextField subclasses BigTextField
        >>> is_type_hint.is_type_hint_with_marker(
        ...     Annotated[str, 'other'],
        ...     BigTextField,
        ... )
        False
    """
    return any(
        metadata is marker
        or (isinstance(metadata, type) and issubclass(metadata, marker))
        for metadata in get_type_hint.get_type_hint_metadata(type_hint)
    )


def is_type_var_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a typing.TypeVar.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True if the unwrapped base type is a typing.TypeVar; otherwise False.

    Examples:
        >>> from typing import TypeVar
        >>> from typing import Annotated
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_type_var_type_hint(TypeVar('ExampleType'))
        True

        >>> is_type_hint.is_type_var_type_hint(Annotated[TypeVar('ExampleType'), "x"])
        True

        >>> is_type_hint.is_type_var_type_hint(Annotated[TypeVar('ExampleType'), 'x'])
        True

        >>> is_type_hint.is_type_var_type_hint(str)
        False
    """
    result = is_python_type.is_type_var_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_type_var_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_typed_dict_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True when a possibly wrapped hint describes one TypedDict class.

    Args:
        type_hint: The annotation to inspect.

    Returns:
        bool: True for TypedDict and its optional/Annotated forms; False for ordinary dictionaries.

    Examples:
        >>> from typing import Annotated
        >>> from typing_extensions import TypedDict
        >>> from typing_slop import is_type_hint

        >>> class User(TypedDict):
        ...     name: str

        >>> is_type_hint.is_typed_dict_type_hint(Annotated[User | None, 'user'])
        True

        >>> is_type_hint.is_typed_dict_type_hint(dict[str, str])
        False
    """
    result = is_python_type.is_typed_dict_type(
        get_type_hint.unwrap_type_hint(type_hint)
    )
    _LOG.debug(
        "is_typed_dict_type_hint called.",
        extra={"type_hint": type_hint, "result": result},
    )
    return result


def is_union_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True when unwrapping leaves a union of multiple non-None choices.

    Args:
        type_hint: The annotation to inspect, including outer wrappers.

    Returns:
        bool: True for int | str, but False for int | None or list[int | str].

    See Also:
        - [`is_optional_type_hint`][typing_slop.is_type_hint.is_optional_type_hint]

    Examples:
        >>> from typing_slop import is_type_hint
        >>> is_type_hint.is_union_type_hint(int | str | None)
        True
        >>> is_type_hint.is_union_type_hint(int | None)
        False
    """
    _LOG.debug("is_union_type_hint called.", extra={"type_hint": type_hint})
    return is_python_type.is_union_type(get_type_hint.unwrap_type_hint(type_hint))


def is_url_type_hint(type_hint: TypeForm[object]) -> bool:
    """Return True if the unwrapped base type is a Pydantic URL or DSN class.

    Args:
        type_hint: The type hint to inspect.

    Returns:
        bool: True for AnyUrl subclasses or multi-host DSN classes; otherwise False.

    See Also:
        - [`is_path_type_hint`][typing_slop.is_type_hint.is_path_type_hint]
        - [`is_serialized_str_type_hint`][typing_slop.is_type_hint.is_serialized_str_type_hint]

    Examples:
        >>> from typing import Annotated
        >>> from pydantic import AmqpDsn, AnyHttpUrl, AnyUrl
        >>> from typing_slop import is_type_hint

        >>> is_type_hint.is_url_type_hint(AnyUrl)
        True

        >>> is_type_hint.is_url_type_hint(AmqpDsn | None)
        True

        >>> is_type_hint.is_url_type_hint(Annotated[AnyHttpUrl, 'x'])
        True

        >>> is_type_hint.is_url_type_hint(str)
        False
    """
    result = is_python_type.is_url_type(get_type_hint.unwrap_type_hint(type_hint))
    _LOG.debug(
        "is_url_type_hint called.", extra={"type_hint": type_hint, "result": result}
    )
    return result
