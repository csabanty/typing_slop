"""Helpers that classify concrete Python/Pydantic type objects (not wrapped hints)."""

from __future__ import annotations

import numbers
import os
import sys
from collections import Counter, deque
from collections.abc import (
    Callable,
    Collection,
    Iterable,
    Mapping,
    MutableSequence,
    Sequence,
)
from collections.abc import (
    Set as AbstractSet,
)
from dataclasses import is_dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from enum import Enum
from fractions import Fraction
from ipaddress import (
    IPv4Address,
    IPv4Interface,
    IPv4Network,
    IPv6Address,
    IPv6Interface,
    IPv6Network,
)
from logging import getLogger
from pathlib import Path, PurePath
from re import Pattern
from types import UnionType
from typing import Annotated, Any, Literal, TypeVar, Union, cast, get_origin
from uuid import UUID

from pydantic import (
    AnyUrl,
    AwareDatetime,
    BaseModel,
    FutureDate,
    FutureDatetime,
    IPvAnyAddress,
    IPvAnyInterface,
    IPvAnyNetwork,
    NaiveDatetime,
    PastDate,
    PastDatetime,
    RootModel,
    Secret,
    SecretBytes,
    SecretStr,
)

# typing.is_typeddict misses typing_extensions.TypedDict on Python < 3.12.
from typing_extensions import is_typeddict

if sys.version_info >= (3, 15):
    from typing import (
        TypeForm,  # pragma: no cover - skip version-dependent import coverage so other versions aren't penalized
    )
else:
    from typing_extensions import (
        TypeForm,  # pragma: no cover - skip version-dependent import coverage so other versions aren't penalized
    )

try:
    # Private API; present since pydantic 2.10. Older 2.7-2.9 builds omit it.
    from pydantic.networks import _BaseMultiHostUrl
except (
    ImportError
):  # pragma: no cover - skip old-pydantic fallback; tested floor is >=2.12

    class _BaseMultiHostUrl:  # type: ignore[no-redef]  # pragma: no cover - skip old-pydantic fallback; tested floor is >=2.12
        """Sentinel when pydantic.networks._BaseMultiHostUrl is unavailable."""


_LOG = getLogger(__name__)

# Exact origins only: do not use issubclass(Iterable) (Mapping/Set would match).
_LIST_TYPES: frozenset[type] = frozenset(
    {Iterable, MutableSequence, Sequence, deque, list}
)


def _safe_issubclass(candidate: object, classinfo: type | tuple[type, ...]) -> bool:
    """Return issubclass(candidate, classinfo), or False when candidate is not a class.

    Python 3.10: GenericAlias can pass isinstance(..., type) then raise TypeError here.
    Python 3.11+: GenericAlias is not a type, but callers may still pass unions/aliases.
    """
    try:
        return issubclass(candidate, classinfo)  # type: ignore[arg-type]
    except TypeError:
        return False


def is_any_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is typing.Any.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is typing.Any; otherwise False.

    Examples:
        >>> from typing import Any
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_any_type(Any)
        True

        >>> is_python_type.is_any_type(object)
        False

        >>> is_python_type.is_any_type(Any | None)  # still wrapped; use is_any_type_hint
        False
    """
    _LOG.debug("is_any_type called.", extra={"python_type": python_type})
    return python_type is Any


def is_bool_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is exactly bool.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is exactly bool; otherwise False.

    See Also:
        - [`is_int_type`][typing_slop.is_python_type.is_int_type]
        - [`is_numeric_type`][typing_slop.is_python_type.is_numeric_type]

    Examples:
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_bool_type(bool)
        True

        >>> is_python_type.is_bool_type(int)
        False

        >>> is_python_type.is_bool_type(bool | None)  # still wrapped; use is_bool_type_hint
        False
    """
    _LOG.debug("is_bool_type called.", extra={"python_type": python_type})
    return python_type is bool


def is_bytes_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is exactly bytes.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is exactly bytes; otherwise False.

    See Also:
        - [`is_secret_type`][typing_slop.is_python_type.is_secret_type]
        - [`is_serialized_str_type`][typing_slop.is_python_type.is_serialized_str_type]
        - [`is_str_type`][typing_slop.is_python_type.is_str_type]

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_bytes_type(bytes)
        True

        >>> is_python_type.is_bytes_type(bytearray)
        False

        >>> is_python_type.is_bytes_type(Annotated[bytes, 'x'])  # still wrapped; use is_bytes_type_hint
        False
    """
    _LOG.debug("is_bytes_type called.", extra={"python_type": python_type})
    return python_type is bytes


def is_callable_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is Callable or a Callable[...] alias.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is Callable or a Callable[...] alias; otherwise False.

    Examples:
        >>> from collections.abc import Callable
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_callable_type(Callable)
        True

        >>> is_python_type.is_callable_type(Callable[[int], str])
        True

        >>> is_python_type.is_callable_type(str)
        False

        >>> is_python_type.is_callable_type(Callable[[int], str] | None)  # still wrapped
        False
    """
    _LOG.debug("is_callable_type called.", extra={"python_type": python_type})
    # Callable is a typing special form; cast so identity compares against TypeForm[object].
    return (
        python_type is cast(TypeForm[object], Callable)
        or get_origin(python_type) is Callable
    )


def is_collection_type(python_type: TypeForm[object]) -> bool:
    """Return True for Collection classes or aliases, including concrete subclasses.

    TypedDict classes are structured field definitions and are excluded.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for a Collection class or alias, including concrete subclasses; otherwise False.

    See Also:
        - [`is_frozenset_type`][typing_slop.is_python_type.is_frozenset_type]
        - [`is_iterable_type`][typing_slop.is_python_type.is_iterable_type]
        - [`is_list_like_type`][typing_slop.is_python_type.is_list_like_type]
        - [`is_list_type`][typing_slop.is_python_type.is_list_type]
        - [`is_sequence_type`][typing_slop.is_python_type.is_sequence_type]
        - [`is_set_like_type`][typing_slop.is_python_type.is_set_like_type]
        - [`is_set_type`][typing_slop.is_python_type.is_set_type]

    Examples:
        >>> from collections.abc import Collection, Iterable
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_collection_type(Collection[str])
        True

        >>> is_python_type.is_collection_type(dict[str, int])
        True

        >>> is_python_type.is_collection_type(Iterable[str])
        False

        >>> is_python_type.is_collection_type(int)
        False

        >>> is_python_type.is_collection_type(Collection[str] | None)  # still wrapped; use is_collection_type_hint
        False
    """
    _LOG.debug("is_collection_type called.", extra={"python_type": python_type})
    if is_typed_dict_type(python_type):
        return False

    origin = get_origin(python_type)
    base_type = python_type if origin is None else origin
    # enum.Flag/IntFlag became Collection subclasses in Python 3.11; on 3.10 this is False.
    return _safe_issubclass(base_type, Collection)


def is_complex_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is exactly complex.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is exactly complex; otherwise False.

    See Also:
        - [`is_decimal_like_type`][typing_slop.is_python_type.is_decimal_like_type]
        - [`is_decimal_type`][typing_slop.is_python_type.is_decimal_type]
        - [`is_float_type`][typing_slop.is_python_type.is_float_type]
        - [`is_fraction_type`][typing_slop.is_python_type.is_fraction_type]
        - [`is_int_type`][typing_slop.is_python_type.is_int_type]
        - [`is_numeric_type`][typing_slop.is_python_type.is_numeric_type]

    Examples:
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_complex_type(complex)
        True

        >>> is_python_type.is_complex_type(float)
        False

        >>> is_python_type.is_complex_type(complex | None)  # still wrapped; use is_complex_type_hint
        False
    """
    _LOG.debug("is_complex_type called.", extra={"python_type": python_type})
    return python_type is complex


def is_dataclass_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is a dataclass class (stdlib or Pydantic).

    Instances return False.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is a dataclass class; otherwise False.

    See Also:
        - [`is_pydantic_model_type`][typing_slop.is_python_type.is_pydantic_model_type]

    Examples:
        >>> from dataclasses import dataclass
        >>> from pydantic import BaseModel
        >>> from typing_slop import is_python_type

        >>> @dataclass(frozen=True, kw_only=True, slots=True)
        ... class SomeDataclass:
        ...     value: str

        >>> is_python_type.is_dataclass_type(SomeDataclass)
        True

        >>> is_python_type.is_dataclass_type(SomeDataclass(value='x'))
        False

        >>> is_python_type.is_dataclass_type(BaseModel)
        False

        >>> is_python_type.is_dataclass_type(str)
        False

        >>> is_python_type.is_dataclass_type(SomeDataclass | None)  # still wrapped
        False
    """
    _LOG.debug("is_dataclass_type called.", extra={"python_type": python_type})

    if not isinstance(python_type, type):
        return False

    return is_dataclass(python_type)


def is_date_like_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is a Python date-like scalar.

    Args:
        python_type: An already-unwrapped type expression, rather than an instance.

    Returns:
        bool: True if python_type is a Python date-like scalar; otherwise False.

    See Also:
        - [`is_date_type`][typing_slop.is_python_type.is_date_type]
        - [`is_datetime_type`][typing_slop.is_python_type.is_datetime_type]

    Examples:
        >>> from datetime import date, datetime
        >>> from typing import Annotated
        >>> from pydantic import AwareDatetime, FutureDate, FutureDatetime
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_date_like_type(date)
        True

        >>> is_python_type.is_date_like_type(datetime)  # datetime subclasses date
        True

        >>> is_python_type.is_date_like_type(AwareDatetime)  # Pydantic marker class, not a datetime subclass
        True

        >>> is_python_type.is_date_like_type(FutureDate)  # Pydantic marker class, not a date subclass
        True

        >>> is_python_type.is_date_like_type(FutureDatetime)  # Pydantic marker class, not a datetime subclass
        True

        >>> is_python_type.is_date_like_type(int)
        False

        >>> is_python_type.is_date_like_type(Annotated[date, 'x'])  # not unwrapped here
        False

        >>> is_python_type.is_date_like_type(list[str])
        False
    """
    _LOG.debug("is_date_like_type called.", extra={"python_type": python_type})

    # Pydantic marker classes used as types; they are not date/datetime subclasses.
    if python_type in {
        AwareDatetime,
        FutureDate,
        FutureDatetime,
        NaiveDatetime,
        PastDate,
        PastDatetime,
    }:
        return True

    # Note: datetime is a subclass of date, so issubclass(datetime, date) is True.
    #
    # Non-classes (GenericAlias, unions, instances) return False via _safe_issubclass.
    return _safe_issubclass(python_type, date)


def is_date_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is datetime.date or a Pydantic date marker.

    This is the narrow date check, excluding datetime subclasses. FutureDate/PastDate are Pydantic marker classes, not date subclasses.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is date, FutureDate, or PastDate; otherwise False.

    See Also:
        - [`is_date_like_type`][typing_slop.is_python_type.is_date_like_type]
        - [`is_datetime_type`][typing_slop.is_python_type.is_datetime_type]

    Examples:
        >>> from datetime import date, datetime
        >>> from pydantic import AwareDatetime, FutureDate, PastDate
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_date_type(date)
        True

        >>> is_python_type.is_date_type(FutureDate)
        True

        >>> is_python_type.is_date_type(PastDate)
        True

        >>> is_python_type.is_date_type(datetime)
        False

        >>> is_python_type.is_date_type(AwareDatetime)
        False

        >>> is_python_type.is_date_type(date | None)  # still wrapped; use is_date_type_hint
        False
    """
    _LOG.debug("is_date_type called.", extra={"python_type": python_type})
    return python_type in (FutureDate, PastDate) or (
        _safe_issubclass(python_type, date)
        and not _safe_issubclass(python_type, datetime)
    )


def is_datetime_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is datetime or a Pydantic datetime marker.

    Covers datetime, AwareDatetime, FutureDatetime, NaiveDatetime, and PastDatetime.
    The Pydantic *Datetime markers are marker classes, not datetime subclasses.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is datetime or a Pydantic datetime marker; otherwise False.

    See Also:
        - [`is_date_like_type`][typing_slop.is_python_type.is_date_like_type]
        - [`is_date_type`][typing_slop.is_python_type.is_date_type]

    Examples:
        >>> from datetime import date, datetime
        >>> from pydantic import AwareDatetime, FutureDatetime, NaiveDatetime, PastDatetime
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_datetime_type(datetime)
        True

        >>> is_python_type.is_datetime_type(AwareDatetime)
        True

        >>> is_python_type.is_datetime_type(FutureDatetime)
        True

        >>> is_python_type.is_datetime_type(NaiveDatetime)
        True

        >>> is_python_type.is_datetime_type(PastDatetime)
        True

        >>> is_python_type.is_datetime_type(date)
        False

        >>> is_python_type.is_datetime_type(datetime | None)  # still wrapped
        False
    """
    _LOG.debug("is_datetime_type called.", extra={"python_type": python_type})
    return (
        _safe_issubclass(python_type, datetime)
        or python_type is AwareDatetime
        or python_type is FutureDatetime
        or python_type is NaiveDatetime
        or python_type is PastDatetime
    )


def is_decimal_like_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is Decimal or Fraction.

    Returning true for Fraction because it is an exact rational.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is Decimal or Fraction; otherwise False.

    See Also:
        - [`is_complex_type`][typing_slop.is_python_type.is_complex_type]
        - [`is_decimal_type`][typing_slop.is_python_type.is_decimal_type]
        - [`is_float_type`][typing_slop.is_python_type.is_float_type]
        - [`is_fraction_type`][typing_slop.is_python_type.is_fraction_type]
        - [`is_int_type`][typing_slop.is_python_type.is_int_type]
        - [`is_numeric_type`][typing_slop.is_python_type.is_numeric_type]

    Examples:
        >>> from decimal import Decimal
        >>> from fractions import Fraction
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_decimal_like_type(Decimal)
        True

        >>> is_python_type.is_decimal_like_type(Fraction)
        True

        >>> is_python_type.is_decimal_like_type(float)
        False

        >>> is_python_type.is_decimal_like_type(Decimal | None)  # still wrapped
        False
    """
    _LOG.debug("is_decimal_like_type called.", extra={"python_type": python_type})
    return python_type is Decimal or python_type is Fraction


def is_decimal_type(python_type: TypeForm[object]) -> bool:
    """Return True for exactly Decimal.

    Subclasses and other types in the same family are excluded.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for exactly Decimal, excluding Fraction and Decimal subclasses; otherwise False.

    See Also:
        - [`is_complex_type`][typing_slop.is_python_type.is_complex_type]
        - [`is_decimal_like_type`][typing_slop.is_python_type.is_decimal_like_type]
        - [`is_float_type`][typing_slop.is_python_type.is_float_type]
        - [`is_fraction_type`][typing_slop.is_python_type.is_fraction_type]
        - [`is_int_type`][typing_slop.is_python_type.is_int_type]
        - [`is_numeric_type`][typing_slop.is_python_type.is_numeric_type]

    Examples:
        >>> from decimal import Decimal
        >>> from fractions import Fraction
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_decimal_type(Decimal)
        True

        >>> is_python_type.is_decimal_type(Fraction)
        False

        >>> is_python_type.is_decimal_type(float)
        False

        >>> is_python_type.is_decimal_type(Decimal | None)  # still wrapped; use is_decimal_type_hint
        False
    """
    _LOG.debug("is_decimal_type called.", extra={"python_type": python_type})
    return python_type is Decimal


def is_dict_type(python_type: TypeForm[object]) -> bool:
    """Return True for exactly dict, including parameterized aliases where applicable.

    Subclasses and other types in the same family are excluded.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for exactly dict or a dict alias, excluding subclasses and abstract mappings; otherwise False.

    See Also:
        - [`is_mapping_type`][typing_slop.is_python_type.is_mapping_type]

    Examples:
        >>> from collections import Counter
        >>> from collections.abc import Mapping
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_dict_type(dict)
        True

        >>> is_python_type.is_dict_type(dict[str, int])
        True

        >>> is_python_type.is_dict_type(Counter[str])
        False

        >>> is_python_type.is_dict_type(Mapping[str, int])
        False

        >>> is_python_type.is_dict_type(dict[str, int] | None)  # still wrapped; use is_dict_type_hint
        False
    """
    _LOG.debug("is_dict_type called.", extra={"python_type": python_type})
    return python_type is dict or get_origin(python_type) is dict


def is_enum_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is an Enum class (including concrete members' class).

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is an Enum class; otherwise False.

    Examples:
        >>> from enum import Enum
        >>> from typing_slop import is_python_type

        >>> class Color(str, Enum):
        ...     RED = 'red'

        >>> is_python_type.is_enum_type(Color)
        True

        >>> is_python_type.is_enum_type(Enum)
        True

        >>> is_python_type.is_enum_type(str)
        False

        >>> is_python_type.is_enum_type(Color | None)  # still wrapped
        False
    """
    _LOG.debug("is_enum_type called.", extra={"python_type": python_type})
    return _safe_issubclass(python_type, Enum)


def is_float_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is exactly float.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is exactly float; otherwise False.

    See Also:
        - [`is_complex_type`][typing_slop.is_python_type.is_complex_type]
        - [`is_decimal_like_type`][typing_slop.is_python_type.is_decimal_like_type]
        - [`is_decimal_type`][typing_slop.is_python_type.is_decimal_type]
        - [`is_fraction_type`][typing_slop.is_python_type.is_fraction_type]
        - [`is_int_type`][typing_slop.is_python_type.is_int_type]
        - [`is_numeric_type`][typing_slop.is_python_type.is_numeric_type]

    Examples:
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_float_type(float)
        True

        >>> is_python_type.is_float_type(int)
        False

        >>> is_python_type.is_float_type(float | None)  # still wrapped
        False
    """
    _LOG.debug("is_float_type called.", extra={"python_type": python_type})
    return python_type is float


def is_fraction_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is Fraction or a Fraction subclass.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        True when python_type is Fraction or a Fraction subclass; otherwise False.

    See Also:
        - [`is_complex_type`][typing_slop.is_python_type.is_complex_type]
        - [`is_decimal_like_type`][typing_slop.is_python_type.is_decimal_like_type]
        - [`is_decimal_type`][typing_slop.is_python_type.is_decimal_type]
        - [`is_float_type`][typing_slop.is_python_type.is_float_type]
        - [`is_fraction_type_hint`][typing_slop.is_type_hint.is_fraction_type_hint]
        - [`is_int_type`][typing_slop.is_python_type.is_int_type]
        - [`is_numeric_type`][typing_slop.is_python_type.is_numeric_type]

    Examples:
        >>> from fractions import Fraction
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_fraction_type(Fraction)
        True

        >>> is_python_type.is_fraction_type(float)
        False

        >>> is_python_type.is_fraction_type(Fraction | None)  # still wrapped; use is_fraction_type_hint
        False
    """
    _LOG.debug("is_fraction_type called.", extra={"python_type": python_type})
    return _safe_issubclass(python_type, Fraction)


def is_frozenset_type(python_type: TypeForm[object]) -> bool:
    """Return True for exactly frozenset, including parameterized aliases where applicable.

    Subclasses and other types in the same family are excluded.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for exactly frozenset or a frozenset alias, excluding set and subclasses; otherwise False.

    See Also:
        - [`is_collection_type`][typing_slop.is_python_type.is_collection_type]
        - [`is_iterable_type`][typing_slop.is_python_type.is_iterable_type]
        - [`is_list_like_type`][typing_slop.is_python_type.is_list_like_type]
        - [`is_list_type`][typing_slop.is_python_type.is_list_type]
        - [`is_sequence_type`][typing_slop.is_python_type.is_sequence_type]
        - [`is_set_like_type`][typing_slop.is_python_type.is_set_like_type]
        - [`is_set_type`][typing_slop.is_python_type.is_set_type]

    Examples:
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_frozenset_type(frozenset)
        True

        >>> is_python_type.is_frozenset_type(frozenset[str])
        True

        >>> is_python_type.is_frozenset_type(set[str])
        False

        >>> is_python_type.is_frozenset_type(frozenset[str] | None)  # still wrapped; use is_frozenset_type_hint
        False
    """
    _LOG.debug("is_frozenset_type called.", extra={"python_type": python_type})
    return python_type is frozenset or get_origin(python_type) is frozenset


def is_int_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is int or an int subclass, excluding bool.

    ByteSize and similar int subclasses return True. bool is excluded even though it
    subclasses int.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is int or an int subclass (excluding bool); otherwise False.

    See Also:
        - [`is_bool_type`][typing_slop.is_python_type.is_bool_type]
        - [`is_complex_type`][typing_slop.is_python_type.is_complex_type]
        - [`is_decimal_like_type`][typing_slop.is_python_type.is_decimal_like_type]
        - [`is_decimal_type`][typing_slop.is_python_type.is_decimal_type]
        - [`is_float_type`][typing_slop.is_python_type.is_float_type]
        - [`is_fraction_type`][typing_slop.is_python_type.is_fraction_type]
        - [`is_numeric_type`][typing_slop.is_python_type.is_numeric_type]

    Examples:
        >>> from pydantic import ByteSize
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_int_type(int)
        True

        >>> is_python_type.is_int_type(ByteSize)
        True

        >>> is_python_type.is_int_type(bool)
        False

        >>> is_python_type.is_int_type(int | None)  # still wrapped; use is_int_type_hint
        False
    """
    _LOG.debug("is_int_type called.", extra={"python_type": python_type})

    if python_type is int:
        return True

    if python_type is bool:
        return False

    # Keep the bool exclusion in case a future path skips the early return above.
    return _safe_issubclass(python_type, int) and python_type is not bool


def is_ip_address_type(python_type: TypeForm[object]) -> bool:
    """Return True for standard-library and Pydantic IP address types.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for IPv4Address/IPv6Address/IPvAnyAddress; otherwise False.

    See Also:
        - [`is_ip_interface_type`][typing_slop.is_python_type.is_ip_interface_type]
        - [`is_ip_network_type`][typing_slop.is_python_type.is_ip_network_type]

    Examples:
        >>> from ipaddress import IPv4Address, IPv4Network, IPv6Address
        >>> from pydantic import IPvAnyAddress
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_ip_address_type(IPv4Address)
        True

        >>> is_python_type.is_ip_address_type(IPv6Address)
        True

        >>> is_python_type.is_ip_address_type(IPvAnyAddress)
        True

        >>> is_python_type.is_ip_address_type(IPv4Network)
        False

        >>> is_python_type.is_ip_address_type(str)
        False
    """
    _LOG.debug("is_ip_address_type called.", extra={"python_type": python_type})
    return python_type in {IPv4Address, IPv6Address, IPvAnyAddress}


def is_ip_interface_type(python_type: TypeForm[object]) -> bool:
    """Return True for standard-library and Pydantic IP interface types.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for IPv4Interface/IPv6Interface/IPvAnyInterface; otherwise False.

    See Also:
        - [`is_ip_address_type`][typing_slop.is_python_type.is_ip_address_type]
        - [`is_ip_network_type`][typing_slop.is_python_type.is_ip_network_type]

    Examples:
        >>> from ipaddress import IPv4Address, IPv4Interface, IPv6Interface
        >>> from pydantic import IPvAnyInterface
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_ip_interface_type(IPv4Interface)
        True

        >>> is_python_type.is_ip_interface_type(IPv6Interface)
        True

        >>> is_python_type.is_ip_interface_type(IPvAnyInterface)
        True

        >>> is_python_type.is_ip_interface_type(IPv4Address)
        False

        >>> is_python_type.is_ip_interface_type(str)
        False
    """
    _LOG.debug("is_ip_interface_type called.", extra={"python_type": python_type})
    return python_type in {IPv4Interface, IPv6Interface, IPvAnyInterface}


def is_ip_network_type(python_type: TypeForm[object]) -> bool:
    """Return True for standard-library and Pydantic IP network types.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for IPv4Network/IPv6Network/IPvAnyNetwork; otherwise False.

    See Also:
        - [`is_ip_address_type`][typing_slop.is_python_type.is_ip_address_type]
        - [`is_ip_interface_type`][typing_slop.is_python_type.is_ip_interface_type]

    Examples:
        >>> from ipaddress import IPv4Address, IPv4Network, IPv6Network
        >>> from pydantic import IPvAnyNetwork
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_ip_network_type(IPv4Network)
        True

        >>> is_python_type.is_ip_network_type(IPv6Network)
        True

        >>> is_python_type.is_ip_network_type(IPvAnyNetwork)
        True

        >>> is_python_type.is_ip_network_type(IPv4Address)
        False

        >>> is_python_type.is_ip_network_type(str)
        False
    """
    _LOG.debug("is_ip_network_type called.", extra={"python_type": python_type})
    return python_type in {IPv4Network, IPv6Network, IPvAnyNetwork}


def is_iterable_type(python_type: TypeForm[object]) -> bool:
    """Return True for Iterable classes or aliases, including concrete subclasses.

    TypedDict classes are structured field definitions and are excluded.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for an Iterable class or alias, including concrete subclasses; otherwise False.

    See Also:
        - [`is_collection_type`][typing_slop.is_python_type.is_collection_type]
        - [`is_frozenset_type`][typing_slop.is_python_type.is_frozenset_type]
        - [`is_list_like_type`][typing_slop.is_python_type.is_list_like_type]
        - [`is_list_type`][typing_slop.is_python_type.is_list_type]
        - [`is_sequence_type`][typing_slop.is_python_type.is_sequence_type]
        - [`is_set_like_type`][typing_slop.is_python_type.is_set_like_type]
        - [`is_set_type`][typing_slop.is_python_type.is_set_type]

    Examples:
        >>> from collections.abc import Iterable
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_iterable_type(Iterable[str])
        True

        >>> is_python_type.is_iterable_type(dict[str, int])
        True

        >>> is_python_type.is_iterable_type(str)
        True

        >>> is_python_type.is_iterable_type(int)
        False

        >>> is_python_type.is_iterable_type(Iterable[str] | None)  # still wrapped; use is_iterable_type_hint
        False
    """
    _LOG.debug("is_iterable_type called.", extra={"python_type": python_type})
    if is_typed_dict_type(python_type):
        return False

    origin = get_origin(python_type)
    base_type = python_type if origin is None else origin
    return _safe_issubclass(base_type, Iterable)


def is_list_like_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is a list-like sequence origin or alias.

    Covers list, deque, Iterable, MutableSequence, and Sequence (bare or parameterized).
    set/frozenset are not lists; use is_set_like_type for those. Matches exact origins
    only so Mapping/Set (which are Iterable) do not classify as lists.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is a list-like sequence; otherwise False.

    See Also:
        - [`is_collection_type`][typing_slop.is_python_type.is_collection_type]
        - [`is_frozenset_type`][typing_slop.is_python_type.is_frozenset_type]
        - [`is_iterable_type`][typing_slop.is_python_type.is_iterable_type]
        - [`is_list_type`][typing_slop.is_python_type.is_list_type]
        - [`is_sequence_type`][typing_slop.is_python_type.is_sequence_type]
        - [`is_set_like_type`][typing_slop.is_python_type.is_set_like_type]
        - [`is_set_type`][typing_slop.is_python_type.is_set_type]

    Examples:
        >>> from collections import deque
        >>> from collections.abc import Iterable, Mapping, MutableSequence, Sequence
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_list_like_type(list)
        True

        >>> is_python_type.is_list_like_type(list[str])
        True

        >>> is_python_type.is_list_like_type(deque)
        True

        >>> is_python_type.is_list_like_type(deque[str])
        True

        >>> is_python_type.is_list_like_type(Iterable[str])
        True

        >>> is_python_type.is_list_like_type(MutableSequence[int])
        True

        >>> is_python_type.is_list_like_type(Sequence[str])
        True

        >>> is_python_type.is_list_like_type(set[int])
        False

        >>> is_python_type.is_list_like_type(Mapping[str, int])
        False

        >>> is_python_type.is_list_like_type(list[str] | None)  # still wrapped
        False
    """
    _LOG.debug("is_list_like_type called.", extra={"python_type": python_type})
    origin = get_origin(python_type)
    return python_type in _LIST_TYPES or origin in _LIST_TYPES


def is_list_type(python_type: TypeForm[object]) -> bool:
    """Return True for exactly list, including parameterized aliases where applicable.

    Subclasses and other types in the same family are excluded.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for exactly list or a list alias, excluding subclasses and abstract sequences; otherwise False.

    See Also:
        - [`is_collection_type`][typing_slop.is_python_type.is_collection_type]
        - [`is_frozenset_type`][typing_slop.is_python_type.is_frozenset_type]
        - [`is_iterable_type`][typing_slop.is_python_type.is_iterable_type]
        - [`is_list_like_type`][typing_slop.is_python_type.is_list_like_type]
        - [`is_sequence_type`][typing_slop.is_python_type.is_sequence_type]
        - [`is_set_like_type`][typing_slop.is_python_type.is_set_like_type]
        - [`is_set_type`][typing_slop.is_python_type.is_set_type]

    Examples:
        >>> from collections import deque
        >>> from collections.abc import Sequence
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_list_type(list)
        True

        >>> is_python_type.is_list_type(list[str])
        True

        >>> is_python_type.is_list_type(deque[str])
        False

        >>> is_python_type.is_list_type(Sequence[str])
        False

        >>> is_python_type.is_list_type(list[str] | None)  # still wrapped; use is_list_type_hint
        False
    """
    _LOG.debug("is_list_type called.", extra={"python_type": python_type})
    return python_type is list or get_origin(python_type) is list


def is_literal_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is a Literal[...] alias.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is a Literal[...] alias; otherwise False.

    Examples:
        >>> from typing import Literal
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_literal_type(Literal['a', 'b'])
        True

        >>> is_python_type.is_literal_type(Literal[1])
        True

        >>> is_python_type.is_literal_type(str)
        False

        >>> is_python_type.is_literal_type(Literal['a'] | None)  # still wrapped
        False
    """
    _LOG.debug("is_literal_type called.", extra={"python_type": python_type})
    return get_origin(python_type) is Literal


def is_mapping_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is dict, Mapping, Counter, or a Mapping alias.

    Counter is treated as a dict-like mapping (keys -> counts). TypedDict classes
    subclass dict but are excluded here; treat them as structured objects instead.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is dict/Mapping/Counter-like; otherwise False.

    See Also:
        - [`is_dict_type`][typing_slop.is_python_type.is_dict_type]

    Examples:
        >>> from collections import Counter
        >>> from collections.abc import Mapping
        >>> from typing import TypedDict
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_mapping_type(dict)
        True

        >>> is_python_type.is_mapping_type(dict[str, int])
        True

        >>> is_python_type.is_mapping_type(Mapping[str, float])
        True

        >>> is_python_type.is_mapping_type(Counter)
        True

        >>> is_python_type.is_mapping_type(Counter[str])
        True

        >>> class SomeTypedDict(TypedDict):
        ...     name: str

        >>> is_python_type.is_mapping_type(SomeTypedDict)
        False

        >>> is_python_type.is_mapping_type(list[str])
        False

        >>> is_python_type.is_mapping_type(dict[str, int] | None)  # still wrapped
        False
    """
    _LOG.debug("is_mapping_type called.", extra={"python_type": python_type})

    if is_typed_dict_type(python_type):
        return False

    origin = get_origin(python_type)

    if python_type is dict or python_type is Counter or python_type is Mapping:
        return True

    if origin in {dict, Mapping, Counter}:
        return True

    if isinstance(origin, type) and issubclass(origin, Mapping):
        return True

    # Bare Mapping subclasses (and 3.10 GenericAlias oddities) land here after origin checks.
    if python_type is type:
        return False

    return _safe_issubclass(python_type, Mapping)


def is_model_type(python_type: TypeForm[object]) -> bool:
    """Return True for a structured class whose declared fields can be inspected.

    Includes Pydantic models, standard/Pydantic dataclasses, and TypedDict classes.
    RootModel, arbitrary classes, containers, and wrapped annotations are excluded.

    Args:
        python_type: An already-unwrapped type expression.

    Returns:
        bool: Whether python_type declares structured fields.

    Examples:
        >>> from typing_extensions import TypedDict
        >>> from typing_slop import is_python_type

        >>> class User(TypedDict):
        ...     name: str

        >>> is_python_type.is_model_type(User)
        True

        >>> is_python_type.is_model_type(dict[str, str])
        False
    """
    result = (
        is_pydantic_model_type(python_type)
        or is_dataclass_type(python_type)
        or is_typed_dict_type(python_type)
    )
    _LOG.debug(
        "is_model_type called.",
        extra={"python_type": python_type, "result": result},
    )
    return result


def is_none_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is type(None) (NoneType).

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        True when python_type is type(None); otherwise False.

    See Also:
        - [`is_none_type_hint`][typing_slop.is_type_hint.is_none_type_hint]
        - [`is_nullable_type_hint`][typing_slop.is_type_hint.is_nullable_type_hint]

    Examples:
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_none_type(type(None))
        True

        >>> is_python_type.is_none_type(None)
        False

        >>> is_python_type.is_none_type(int | None)  # still wrapped; use is_none_type_hint
        False
    """
    _LOG.debug("is_none_type called.", extra={"python_type": python_type})
    return python_type is type(None)


def is_numeric_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is a supported numeric scalar.

    Args:
        python_type: An already-unwrapped type expression, rather than an instance.

    Returns:
        bool: True if python_type is a supported numeric scalar; otherwise False.

    See Also:
        - [`is_bool_type`][typing_slop.is_python_type.is_bool_type]
        - [`is_complex_type`][typing_slop.is_python_type.is_complex_type]
        - [`is_decimal_like_type`][typing_slop.is_python_type.is_decimal_like_type]
        - [`is_decimal_type`][typing_slop.is_python_type.is_decimal_type]
        - [`is_float_type`][typing_slop.is_python_type.is_float_type]
        - [`is_fraction_type`][typing_slop.is_python_type.is_fraction_type]
        - [`is_int_type`][typing_slop.is_python_type.is_int_type]

    Examples:
        >>> from datetime import date
        >>> from decimal import Decimal
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_numeric_type(int)
        True

        >>> is_python_type.is_numeric_type(float)
        True

        >>> is_python_type.is_numeric_type(Decimal)
        True

        >>> is_python_type.is_numeric_type(bool)  # bool subclasses int; excluded intentionally
        False

        >>> is_python_type.is_numeric_type(str)
        False

        >>> is_python_type.is_numeric_type(date)
        False
    """
    _LOG.debug("is_numeric_type called.", extra={"python_type": python_type})

    # Exclude bool, even though bool is a subclass of int in Python.
    if python_type is bool:
        return False
    if python_type is Decimal:
        return True

    return _safe_issubclass(python_type, numbers.Number)


def is_path_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is a filesystem path type or PathLike protocol.

    Covers Path, PurePath, and os.PathLike (bare or parameterized).

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is a path type or PathLike; otherwise False.

    See Also:
        - [`is_serialized_str_type`][typing_slop.is_python_type.is_serialized_str_type]
        - [`is_url_type`][typing_slop.is_python_type.is_url_type]

    Examples:
        >>> import os
        >>> from pathlib import Path, PurePath
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_path_type(Path)
        True

        >>> is_python_type.is_path_type(PurePath)
        True

        >>> is_python_type.is_path_type(os.PathLike)
        True

        >>> is_python_type.is_path_type(os.PathLike[str])
        True

        >>> is_python_type.is_path_type(str)
        False

        >>> is_python_type.is_path_type(Path | None)  # still wrapped
        False
    """
    _LOG.debug("is_path_type called.", extra={"python_type": python_type})

    origin = get_origin(python_type)

    if python_type is Path or python_type is PurePath or python_type is os.PathLike:
        return True

    if origin is Path or origin is PurePath or origin is os.PathLike:
        return True

    return _safe_issubclass(python_type, PurePath) or _safe_issubclass(
        python_type, os.PathLike
    )


def is_pydantic_model_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is a Pydantic BaseModel class.

    RootModel is excluded: it always wraps a single root value and is treated as an
    opaque custom object for schema conversion (like NamedTuple), not a nested Pydantic model.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is a BaseModel class excluding RootModel; otherwise False.

    See Also:
        - [`is_dataclass_type`][typing_slop.is_python_type.is_dataclass_type]

    Examples:
        >>> from typing import Annotated
        >>> from pydantic import BaseModel, RootModel
        >>> from typing_slop import is_python_type

        >>> class SomeModel(BaseModel):
        ...     value: str

        >>> is_python_type.is_pydantic_model_type(BaseModel)
        True

        >>> is_python_type.is_pydantic_model_type(SomeModel)
        True

        >>> is_python_type.is_pydantic_model_type(RootModel[str])
        False

        >>> is_python_type.is_pydantic_model_type(str)
        False

        >>> is_python_type.is_pydantic_model_type(list[str])
        False

        >>> is_python_type.is_pydantic_model_type(SomeModel | None)  # still wrapped; use is_pydantic_model_type_hint
        False

        >>> is_python_type.is_pydantic_model_type(Annotated[SomeModel, 'x'])  # still wrapped
        False
    """
    _LOG.debug("is_pydantic_model_type called.", extra={"python_type": python_type})

    if not _safe_issubclass(python_type, BaseModel):
        return False

    # RootModel subclasses BaseModel but is a single-value wrapper, not a nested Pydantic model.
    return not _safe_issubclass(python_type, RootModel)


def is_secret_type(python_type: TypeForm[object]) -> bool:
    """Return True for Pydantic secret string, bytes, and generic values.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for SecretStr/SecretBytes/Secret[...]; otherwise False.

    See Also:
        - [`is_bytes_type`][typing_slop.is_python_type.is_bytes_type]
        - [`is_serialized_str_type`][typing_slop.is_python_type.is_serialized_str_type]
        - [`is_str_type`][typing_slop.is_python_type.is_str_type]

    Examples:
        >>> from pydantic import Secret, SecretBytes, SecretStr
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_secret_type(SecretStr)
        True

        >>> is_python_type.is_secret_type(SecretBytes)
        True

        >>> is_python_type.is_secret_type(Secret[str])
        True

        >>> is_python_type.is_secret_type(str)
        False

        >>> is_python_type.is_secret_type(bytes)
        False
    """
    _LOG.debug("is_secret_type called.", extra={"python_type": python_type})
    origin = get_origin(python_type)
    return python_type in {SecretBytes, SecretStr} or origin is Secret


def is_sequence_type(python_type: TypeForm[object]) -> bool:
    """Return True for Sequence classes or aliases, including concrete subclasses.

    TypedDict classes are structured field definitions and are excluded.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for a Sequence class or alias, including concrete subclasses; otherwise False.

    See Also:
        - [`is_collection_type`][typing_slop.is_python_type.is_collection_type]
        - [`is_frozenset_type`][typing_slop.is_python_type.is_frozenset_type]
        - [`is_iterable_type`][typing_slop.is_python_type.is_iterable_type]
        - [`is_list_like_type`][typing_slop.is_python_type.is_list_like_type]
        - [`is_list_type`][typing_slop.is_python_type.is_list_type]
        - [`is_set_like_type`][typing_slop.is_python_type.is_set_like_type]
        - [`is_set_type`][typing_slop.is_python_type.is_set_type]

    Examples:
        >>> from collections.abc import Iterable, Sequence
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_sequence_type(Sequence[str])
        True

        >>> is_python_type.is_sequence_type(tuple[str, ...])
        True

        >>> is_python_type.is_sequence_type(str)
        True

        >>> is_python_type.is_sequence_type(set[str])
        False

        >>> is_python_type.is_sequence_type(Iterable[str])
        False

        >>> is_python_type.is_sequence_type(Sequence[str] | None)  # still wrapped; use is_sequence_type_hint
        False
    """
    _LOG.debug("is_sequence_type called.", extra={"python_type": python_type})
    if is_typed_dict_type(python_type):
        return False

    origin = get_origin(python_type)
    base_type = python_type if origin is None else origin
    return _safe_issubclass(base_type, Sequence)


def is_serialized_str_type(python_type: TypeForm[object]) -> bool:
    """Return True for non-str values represented as strings in JSON schemas.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for UUID/Pattern/time/timedelta/IP-interface types; otherwise False.

    See Also:
        - [`is_bytes_type`][typing_slop.is_python_type.is_bytes_type]
        - [`is_path_type`][typing_slop.is_python_type.is_path_type]
        - [`is_secret_type`][typing_slop.is_python_type.is_secret_type]
        - [`is_str_type`][typing_slop.is_python_type.is_str_type]
        - [`is_url_type`][typing_slop.is_python_type.is_url_type]

    Examples:
        >>> from datetime import time, timedelta
        >>> from ipaddress import IPv4Interface
        >>> from re import Pattern
        >>> from uuid import UUID
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_serialized_str_type(UUID)
        True

        >>> is_python_type.is_serialized_str_type(Pattern[str])
        True

        >>> is_python_type.is_serialized_str_type(time)
        True

        >>> is_python_type.is_serialized_str_type(timedelta)
        True

        >>> is_python_type.is_serialized_str_type(IPv4Interface)
        True

        >>> is_python_type.is_serialized_str_type(str)
        False
    """
    _LOG.debug("is_serialized_str_type called.", extra={"python_type": python_type})
    origin = get_origin(python_type)
    return (
        python_type
        in {
            IPv4Interface,
            IPv6Interface,
            IPvAnyInterface,
            Pattern,
            time,
            timedelta,
            UUID,
        }
        or origin is Pattern
    )


def is_set_like_type(python_type: TypeForm[object]) -> bool:
    """Return True for Set classes or aliases, including concrete subclasses.

    TypedDict classes are structured field definitions and are excluded.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for a collections.abc.Set class or alias, including concrete subclasses; otherwise False.

    See Also:
        - [`is_collection_type`][typing_slop.is_python_type.is_collection_type]
        - [`is_frozenset_type`][typing_slop.is_python_type.is_frozenset_type]
        - [`is_iterable_type`][typing_slop.is_python_type.is_iterable_type]
        - [`is_list_like_type`][typing_slop.is_python_type.is_list_like_type]
        - [`is_list_type`][typing_slop.is_python_type.is_list_type]
        - [`is_sequence_type`][typing_slop.is_python_type.is_sequence_type]
        - [`is_set_type`][typing_slop.is_python_type.is_set_type]

    Examples:
        >>> from collections.abc import Set
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_set_like_type(Set[str])
        True

        >>> is_python_type.is_set_like_type(set[str])
        True

        >>> is_python_type.is_set_like_type(frozenset[str])
        True

        >>> is_python_type.is_set_like_type(list[str])
        False

        >>> is_python_type.is_set_like_type(Set[str] | None)  # still wrapped; use is_set_like_type_hint
        False
    """
    _LOG.debug("is_set_like_type called.", extra={"python_type": python_type})
    if is_typed_dict_type(python_type):
        return False

    origin = get_origin(python_type)
    base_type = python_type if origin is None else origin
    return _safe_issubclass(base_type, AbstractSet)


def is_set_type(python_type: TypeForm[object]) -> bool:
    """Return True for exactly set, including parameterized aliases where applicable.

    Subclasses and other types in the same family are excluded.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True for exactly set or a set alias, excluding frozenset and subclasses; otherwise False.

    See Also:
        - [`is_collection_type`][typing_slop.is_python_type.is_collection_type]
        - [`is_frozenset_type`][typing_slop.is_python_type.is_frozenset_type]
        - [`is_iterable_type`][typing_slop.is_python_type.is_iterable_type]
        - [`is_list_like_type`][typing_slop.is_python_type.is_list_like_type]
        - [`is_list_type`][typing_slop.is_python_type.is_list_type]
        - [`is_sequence_type`][typing_slop.is_python_type.is_sequence_type]
        - [`is_set_like_type`][typing_slop.is_python_type.is_set_like_type]

    Examples:
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_set_type(set)
        True

        >>> is_python_type.is_set_type(set[str])
        True

        >>> is_python_type.is_set_type(frozenset[str])
        False

        >>> is_python_type.is_set_type(set[str] | None)  # still wrapped; use is_set_type_hint
        False
    """
    _LOG.debug("is_set_type called.", extra={"python_type": python_type})
    return python_type is set or get_origin(python_type) is set


def is_str_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is str or a str subclass.

    PaymentCardNumber and similar str subclasses return True. Callers that need to
    prefer Enum over str (e.g. PtType.from_python_type) must check is_enum_type first.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is str or a str subclass; otherwise False.

    See Also:
        - [`is_bytes_type`][typing_slop.is_python_type.is_bytes_type]
        - [`is_secret_type`][typing_slop.is_python_type.is_secret_type]
        - [`is_serialized_str_type`][typing_slop.is_python_type.is_serialized_str_type]

    Examples:
        >>> from pydantic import PaymentCardNumber
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_str_type(str)
        True

        >>> is_python_type.is_str_type(PaymentCardNumber)
        True

        >>> is_python_type.is_str_type(bytes)
        False

        >>> is_python_type.is_str_type(str | None)  # still wrapped
        False
    """
    _LOG.debug("is_str_type called.", extra={"python_type": python_type})

    if python_type is str:
        return True

    return _safe_issubclass(python_type, str)


def is_subclass_type(python_type: TypeForm[object], expected_type: type) -> bool:
    """Return True when the class described by an unwrapped hint is a subclass.

    Args:
        python_type: An already-unwrapped annotation.
        expected_type: The required concrete class.

    Returns:
        bool: True when the annotation describes a subclass of expected_type.

    Raises:
        TypeError: If expected_type is not a concrete class.

    Examples:
        >>> from collections.abc import Mapping
        >>> from typing_slop import is_python_type
        >>> is_python_type.is_subclass_type(dict[str, int], Mapping)
        True
        >>> is_python_type.is_subclass_type(list[str], str)
        False
    """
    if (
        not isinstance(expected_type, type)
        or get_origin(expected_type) is not None
        or is_any_type(expected_type)
    ):
        raise TypeError(f"Expected a concrete class, got {expected_type!r}.")

    _LOG.debug(
        "is_subclass_type called.",
        extra={"python_type": python_type, "expected_type": expected_type},
    )
    origin = get_origin(python_type)
    if is_any_type(python_type) or origin in (Annotated, Union, UnionType):
        return False

    # dict[str, int] is an annotation; dict is the class we can compare to Mapping.
    python_class = origin or python_type
    return _safe_issubclass(python_class, expected_type)


def is_type_var_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is a typing.TypeVar.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is a typing.TypeVar; otherwise False.

    Examples:
        >>> from typing import TypeVar
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_type_var_type(TypeVar('T'))
        True

        >>> is_python_type.is_type_var_type(str)
        False

        >>> is_python_type.is_type_var_type(list[str])
        False
    """
    _LOG.debug("is_type_var_type called.", extra={"python_type": python_type})
    return isinstance(python_type, TypeVar)


def is_typed_dict_type(python_type: TypeForm[object]) -> bool:
    """Return True for an unwrapped typing or typing_extensions TypedDict class.

    Args:
        python_type: An already-unwrapped type expression.

    Returns:
        bool: True for TypedDict classes, including inherited classes; False for dicts and wrapped hints.

    Examples:
        >>> from typing import Annotated
        >>> from typing_extensions import TypedDict
        >>> from typing_slop import is_python_type

        >>> class User(TypedDict):
        ...     name: str

        >>> is_python_type.is_typed_dict_type(User)
        True

        >>> is_python_type.is_typed_dict_type(Annotated[User, 'user'])
        False

        >>> is_python_type.is_typed_dict_type(dict[str, str])
        False
    """
    result = is_typeddict(python_type)
    _LOG.debug(
        "is_typed_dict_type called.",
        extra={"python_type": python_type, "result": result},
    )
    return result


def is_union_type(python_type: TypeForm[object]) -> bool:
    """Return True when the type expression is a union.

    Args:
        python_type: An already-unwrapped annotation.

    Returns:
        bool: True for unions, including optional unions; otherwise False.

    Examples:
        >>> from typing_slop import is_python_type
        >>> is_python_type.is_union_type(int | str)
        True
        >>> is_python_type.is_union_type(list[int | str])
        False
    """
    _LOG.debug("is_union_type called.", extra={"python_type": python_type})
    return get_origin(python_type) in (Union, UnionType)


def is_url_type(python_type: TypeForm[object]) -> bool:
    """Return True when python_type is a Pydantic URL/DSN class.

    Covers AnyUrl subclasses (AmqpDsn, KafkaDsn, ...) and multi-host DSNs like
    MongoDsn that inherit _BaseMultiHostUrl instead of AnyUrl.

    Args:
        python_type: An already-unwrapped type expression, such as float or list[str], rather than an instance.

    Returns:
        bool: True when python_type is a Pydantic URL/DSN class; otherwise False.

    See Also:
        - [`is_path_type`][typing_slop.is_python_type.is_path_type]
        - [`is_serialized_str_type`][typing_slop.is_python_type.is_serialized_str_type]

    Examples:
        >>> from pydantic import AmqpDsn, AnyUrl, MongoDsn
        >>> from typing_slop import is_python_type

        >>> is_python_type.is_url_type(AnyUrl)
        True

        >>> is_python_type.is_url_type(AmqpDsn)
        True

        >>> is_python_type.is_url_type(MongoDsn)
        True

        >>> is_python_type.is_url_type(str)
        False

        >>> is_python_type.is_url_type(AnyUrl | None)  # still wrapped
        False
    """
    _LOG.debug("is_url_type called.", extra={"python_type": python_type})

    # _BaseMultiHostUrl is private but is the only shared base for MongoDsn-style DSNs.
    return _safe_issubclass(python_type, AnyUrl) or _safe_issubclass(
        python_type, _BaseMultiHostUrl
    )
