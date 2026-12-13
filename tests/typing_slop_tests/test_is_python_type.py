"""Tests for typing_slop.is_python_type."""

from __future__ import annotations

import sys
import typing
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
from datetime import date, datetime
from decimal import Decimal
from fractions import Fraction
from inspect import getmembers, isfunction
from pathlib import Path
from typing import Annotated, Any, Literal, Optional, Union, cast, get_type_hints

import pytest
from freezegun import freeze_time
from pydantic import (
    AmqpDsn,
    AnyHttpUrl,
    AnyUrl,
    AwareDatetime,
    BaseModel,
    ByteSize,
    FutureDate,
    FutureDatetime,
    MongoDsn,
    NaiveDatetime,
    PastDate,
    PastDatetime,
    RootModel,
)

if sys.version_info >= (3, 15):
    from typing import TypeForm
else:
    from typing_extensions import TypeForm

from typing_slop import is_python_type, is_type_hint
from typing_slop_fixtures import (
    SUPPORTED_DATACLASS_TYPE_CASES,
    SUPPORTED_TYPE_CASES,
    SupportedExampleEnum,
    SupportedExampleStrEnum,
    SupportedExampleTypedDict,
    SupportedNestedModel,
    SupportedPydanticDataclass,
    SupportedStdDataclass,
    SupportedTypeCase,
)


class _CustomDate(date):
    """Date subclass for narrow date classification."""


class _CustomDatetime(datetime):
    """Datetime subclass for narrow datetime classification."""


class _CustomDecimal(Decimal):
    """Decimal subclass excluded by the exact predicate."""


class _CustomDict(dict[str, int]):
    """Dict subclass included only by broad collection predicates."""


class _CustomFraction(Fraction):
    """Fraction subclasses retain fraction classification."""


class _CustomFrozenset(frozenset[int]):
    """Frozenset subclass included only by broad collection predicates."""


class _CustomList(list[int]):
    """List subclass included only by broad collection predicates."""


class _CustomSet(set[int]):
    """Set subclass included only by broad collection predicates."""


class _HintNestedModel(BaseModel):
    """Nested model for is_python_type tests."""

    flag: bool


# python_type, expected predicate name -> bool for concrete is_*_type checks
_CONCRETE_CASES: tuple[tuple[TypeForm[object], str, bool], ...] = (
    # Negatives that must not match the named predicate
    (AmqpDsn, "url", True),
    (Any, "any", True),
    (AnyHttpUrl, "url", True),
    (AnyUrl, "url", True),
    (AwareDatetime, "datetime", True),
    (BaseModel, "model", True),
    (ByteSize, "int", True),
    # Bare Callable is a typing special form; TypeForm(...) + ignore to intentionally cover
    (TypeForm(Callable), "callable", True),  # type: ignore[type-arg]
    (Callable[[int], str], "callable", True),
    (Counter, "dict", True),
    (Counter[str], "dict", True),
    (Decimal, "decimal", True),
    (Fraction, "decimal", True),
    (FutureDate, "date", True),
    (FutureDatetime, "datetime", True),
    (Iterable[str], "list", True),
    (TypeForm(Literal["a", "b"]), "literal", True),
    (Mapping[str, float], "dict", True),
    (Mapping[str, float], "list", False),
    (MongoDsn, "url", True),
    (MutableSequence[str], "list", True),
    (Sequence[str], "list", True),
    (Path, "path", True),
    (PastDate, "date", True),
    (PastDatetime, "datetime", True),
    (NaiveDatetime, "datetime", True),
    (SupportedExampleEnum, "enum", True),
    (SupportedExampleEnum, "str", True),
    (SupportedExampleStrEnum, "enum", True),
    (SupportedExampleStrEnum, "str", True),
    (SupportedNestedModel, "model", True),
    (SupportedPydanticDataclass, "dataclass", True),
    (SupportedStdDataclass, "dataclass", True),
    (SupportedStdDataclass, "model", False),
    (_HintNestedModel, "model", True),
    (bool, "bool", True),
    (bool, "int", False),
    (bytes, "bytes", True),
    (complex, "complex", True),
    (date, "date", True),
    (date, "datetime", False),
    (datetime, "date", False),
    (datetime, "datetime", True),
    # Bare generics are intentional: callers may pass set/list/dict alone.
    (deque, "list", True),
    (deque[str], "list", True),
    (dict, "dict", True),
    (dict[str, int], "dict", True),
    (float, "float", True),
    (frozenset, "set", True),
    (frozenset[str], "set", True),
    (int, "int", True),
    (int, "model", False),
    (list, "list", True),
    (list[str], "list", True),
    (list[str], "set", False),
    (set, "set", True),
    (set[int], "list", False),
    (set[int], "set", True),
    (str, "enum", False),
    (str, "literal", False),
    (str, "path", False),
    (str, "str", True),
    (str, "url", False),
)

_PREDICATES: dict[str, Callable[[TypeForm[object]], bool]] = {
    "any": is_python_type.is_any_type,
    "bool": is_python_type.is_bool_type,
    "bytes": is_python_type.is_bytes_type,
    "callable": is_python_type.is_callable_type,
    "complex": is_python_type.is_complex_type,
    "dataclass": is_python_type.is_dataclass_type,
    "date": is_python_type.is_date_type,
    "datetime": is_python_type.is_datetime_type,
    "decimal": is_python_type.is_decimal_like_type,
    "dict": is_python_type.is_mapping_type,
    "enum": is_python_type.is_enum_type,
    "float": is_python_type.is_float_type,
    "int": is_python_type.is_int_type,
    "list": is_python_type.is_list_like_type,
    "literal": is_python_type.is_literal_type,
    "model": is_python_type.is_pydantic_model_type,
    "path": is_python_type.is_path_type,
    "set": is_python_type.is_set_like_type,
    "str": is_python_type.is_str_type,
    "url": is_python_type.is_url_type,
}

_HINT_PREDICATES: dict[str, Callable[[TypeForm[object]], bool]] = {
    "any": is_type_hint.is_any_type_hint,
    "bool": is_type_hint.is_bool_type_hint,
    "bytes": is_type_hint.is_bytes_type_hint,
    "callable": is_type_hint.is_callable_type_hint,
    "complex": is_type_hint.is_complex_type_hint,
    "date": is_type_hint.is_date_type_hint,
    "datetime": is_type_hint.is_datetime_type_hint,
    "decimal": is_type_hint.is_decimal_like_type_hint,
    "dict": is_type_hint.is_mapping_type_hint,
    "float": is_type_hint.is_float_type_hint,
    "int": is_type_hint.is_int_type_hint,
    "list": is_type_hint.is_list_like_type_hint,
    "model": is_type_hint.is_pydantic_model_type_hint,
    "set": is_type_hint.is_set_like_type_hint,
    "str": is_type_hint.is_str_type_hint,
    "url": is_type_hint.is_url_type_hint,
}


@pytest.mark.parametrize(
    ("type_hint", "expected"),
    [
        (Annotated[date, "x"], True),
        (Annotated[datetime, "x"], False),
        (AwareDatetime, False),
        (FutureDate, True),
        (FutureDatetime, False),
        (NaiveDatetime, False),
        (PastDate, True),
        (PastDatetime, False),
        (date, True),
        (date | None, True),
        (datetime, False),
    ],
)
def test_is_date_type_hint(type_hint: TypeForm[object], expected: bool) -> None:
    """is_date_type_hint should match date/FutureDate/PastDate and reject datetime markers."""
    assert is_type_hint.is_date_type_hint(type_hint) is expected


def test_is_float_type_rejects_values() -> None:
    """A float value stays invalid statically and returns False at runtime."""
    # Unused-ignore checking makes this fail if the API starts accepting float values.
    assert is_python_type.is_float_type(3.14) is False  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("python_type", "expected"),
    (
        (Annotated[Fraction, "wrapped"], False),
        (Any, False),
        (Decimal, False),
        (Fraction, True),
        (Fraction | None, False),
        (None, False),
        (_CustomFraction, True),
        (float, False),
        (int, False),
        (list[Fraction], False),
    ),
)
def test_is_fraction_type(python_type: TypeForm[object], *, expected: bool) -> None:
    """Fractions include subclasses while wrappers and unrelated numbers are excluded."""
    assert is_python_type.is_fraction_type(python_type) is expected
    if python_type is _CustomFraction:
        assert (
            is_type_hint.is_fraction_type_hint(
                Annotated[_CustomFraction | None, "fraction"]
            )
            is True
        )


@pytest.mark.parametrize(
    ("python_type", "expected"),
    [
        (Annotated[int, "x"], False),
        (ByteSize, True),
        (bool, False),
        (float, False),
        (int, True),
    ],
)
def test_is_int_type_excludes_bool(
    python_type: TypeForm[object], expected: bool
) -> None:
    """is_int_type should include int subclasses but never bool."""
    assert is_python_type.is_int_type(python_type) is expected


@pytest.mark.parametrize(
    ("python_type", "expected"),
    (
        (Annotated[type(None), "wrapped"], False),
        (Any, False),
        (None, False),
        (int | None, False),
        (object, False),
        (type(None), True),
    ),
)
def test_is_none_type(python_type: TypeForm[object], *, expected: bool) -> None:
    """Only the NoneType class matches the concrete None predicate."""
    assert is_python_type.is_none_type(python_type) is expected


@pytest.mark.parametrize(
    ("python_type", "expected"),
    [
        ("not a type", (False, False, False, False, False, False, False)),
        (123, (False, False, False, False, False, False, False)),
        (Collection, (True, True, False, False, False, False, False)),
        (Collection[int], (True, True, False, False, False, False, False)),
        (Iterable, (False, True, True, False, False, False, False)),
        (Iterable[int], (False, True, True, False, False, False, False)),
        (Mapping, (True, True, False, True, False, False, False)),
        (Mapping[str, int], (True, True, False, True, False, False, False)),
        (None, (False, False, False, False, False, False, False)),
        (Sequence, (True, True, True, False, True, False, False)),
        (Sequence[int], (True, True, True, False, True, False, False)),
        (AbstractSet, (True, True, False, False, False, True, False)),
        (AbstractSet[int], (True, True, False, False, False, True, False)),
        (_CustomDict, (True, True, False, True, False, False, False)),
        (_CustomFrozenset, (True, True, False, False, False, True, False)),
        (_CustomList, (True, True, False, False, True, False, False)),
        (_CustomSet, (True, True, False, False, False, True, False)),
        (dict[str, int] | list[int], (False, False, False, False, False, False, False)),
        (typing.AbstractSet, (True, True, False, False, False, True, False)),
        (typing.AbstractSet[int], (True, True, False, False, False, True, False)),
        (typing.Collection, (True, True, False, False, False, False, False)),
        (typing.Collection[int], (True, True, False, False, False, False, False)),
        (typing.Iterable, (False, True, True, False, False, False, False)),
        (typing.Iterable[int], (False, True, True, False, False, False, False)),
        (typing.Mapping, (True, True, False, True, False, False, False)),
        (typing.Mapping[str, int], (True, True, False, True, False, False, False)),
        (typing.Sequence, (True, True, True, False, True, False, False)),
        (typing.Sequence[int], (True, True, True, False, True, False, False)),
    ],
)
def test_is_python_type_collection_families(
    python_type: Any, expected: tuple[bool, ...]
) -> None:
    """Collection ABCs, aliases, and subclasses retain their distinct memberships."""
    assert (
        is_python_type.is_collection_type(python_type),
        is_python_type.is_iterable_type(python_type),
        is_python_type.is_list_like_type(python_type),
        is_python_type.is_mapping_type(python_type),
        is_python_type.is_sequence_type(python_type),
        is_python_type.is_set_like_type(python_type),
        is_python_type.is_set_type(python_type),
    ) == expected
    hints: tuple[Any, ...] = (python_type,)
    if any(expected):
        hints += (Annotated[python_type | None, "collection"],)

    for hint in hints:
        assert (
            is_type_hint.is_collection_type_hint(hint),
            is_type_hint.is_iterable_type_hint(hint),
            is_type_hint.is_list_like_type_hint(hint),
            is_type_hint.is_mapping_type_hint(hint),
            is_type_hint.is_sequence_type_hint(hint),
            is_type_hint.is_set_like_type_hint(hint),
            is_type_hint.is_set_type_hint(hint),
        ) == expected


@pytest.mark.parametrize(
    ("python_type", "predicate_name", "expected"),
    [
        (Decimal, "decimal", True),
        (Decimal, "decimal_like", True),
        (Fraction, "decimal", False),
        (Fraction, "decimal_like", True),
        (_CustomDecimal, "decimal", False),
        (_CustomDecimal, "decimal_like", False),
        (_CustomDict, "dict", False),
        (_CustomFrozenset, "frozenset", False),
        (_CustomList, "list", False),
        (_CustomSet, "set", False),
        (dict, "dict", True),
        (dict[str, int], "dict", True),
        (frozenset, "frozenset", True),
        (frozenset[int], "frozenset", True),
        (list, "list", True),
        (list[int], "list", True),
        (set, "set", True),
        (set[int], "set", True),
    ],
)
def test_is_python_type_exact_predicates(
    python_type: TypeForm[object], predicate_name: str, expected: bool
) -> None:
    """Exact predicates exclude subclasses and unwrap only through hint helpers."""
    concrete_predicate = getattr(is_python_type, f"is_{predicate_name}_type")
    hint_predicate = getattr(is_type_hint, f"is_{predicate_name}_type_hint")

    assert concrete_predicate(python_type) is expected
    assert concrete_predicate(Annotated[python_type, "exact"]) is False
    assert concrete_predicate(python_type | None) is False
    assert hint_predicate(Annotated[python_type | None, "exact"]) is expected
    assert hint_predicate(python_type | str) is False
    assert hint_predicate(python_type | str | None) is False
    assert hint_predicate(str | python_type) is False
    assert hint_predicate(str | python_type | None) is False


def test_is_python_type_generic_alias_defensive_false() -> None:
    """Generic aliases must not match scalar/ABC predicates via _safe_issubclass."""
    alias: TypeForm[object] = list[int]

    assert is_python_type._safe_issubclass(alias, int) is False
    assert is_python_type._safe_issubclass(int, int) is True

    assert is_python_type.is_date_like_type(alias) is False
    assert is_python_type.is_date_type(alias) is False
    assert is_python_type.is_datetime_type(alias) is False
    assert is_python_type.is_enum_type(alias) is False
    assert is_python_type.is_int_type(alias) is False
    assert is_python_type.is_mapping_type(alias) is False
    assert is_python_type.is_numeric_type(alias) is False
    assert is_python_type.is_path_type(alias) is False
    assert is_python_type.is_pydantic_model_type(alias) is False
    assert is_python_type.is_str_type(alias) is False
    assert is_python_type.is_url_type(alias) is False


@pytest.mark.parametrize(
    ("type_hint", "predicate_name", "expected"),
    [
        (AmqpDsn | None, "url", True),
        (Annotated[AwareDatetime, "x"], "datetime", True),
        (Annotated[Optional[bool], "x"], "bool", True),  # noqa: UP045 (intentionally cover legacy optionals)
        (Annotated[Optional[list[str]], "x"], "list", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (Annotated[Optional[str], "x"], "str", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (Annotated[Union[list[str], None], "x"], "list", True),  # noqa: UP007 (intentionally cover legacy unions)
        (Annotated[Union[str, None], "x"], "str", True),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (Annotated[bool | None, "x"], "bool", True),
        (Annotated[bytes, "x"] | None, "bytes", True),
        (Annotated[complex, "x"], "complex", True),
        (Annotated[date, "x"], "date", True),
        (Annotated[dict[str, int], "x"], "dict", True),
        (Annotated[int, "x"], "int", True),
        (Annotated[list[str] | None, "x"], "list", True),
        (Annotated[set[int], "x"], "set", True),
        (Annotated[str | None, "x"], "str", True),
        (Callable[[int], str] | None, "callable", True),
        (Counter[str] | None, "dict", True),
        (Decimal | None, "decimal", True),
        (Fraction | None, "decimal", True),
        (Optional[AmqpDsn], "url", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (Optional[Callable[[int], str]], "callable", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (Optional[Counter[str]], "dict", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (Optional[Decimal], "decimal", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (Optional[Fraction], "decimal", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (Optional[SupportedNestedModel], "model", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (Optional[date], "date", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (Optional[datetime], "datetime", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (Optional[float], "float", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (Optional[frozenset[str]], "set", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (Optional[int], "int", True),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        # Still-wrapped inputs must be False for concrete is_*_type (no unwrap).
        (Optional[int], "int_concrete_false", False),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        (SupportedNestedModel | None, "model", True),
        (Union[AmqpDsn, None], "url", True),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (Union[Callable[[int], str], None], "callable", True),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (Union[Counter[str], None], "dict", True),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (Union[Decimal, None], "decimal", True),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (Union[Fraction, None], "decimal", True),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (Union[SupportedNestedModel, None], "model", True),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (Union[date, None], "date", True),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (Union[datetime, None], "datetime", True),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (Union[float, None], "float", True),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (Union[frozenset[str], None], "set", True),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (Union[int, None], "int", True),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (Union[int, None], "int_concrete_false", False),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        (date | None, "date", True),
        (datetime | None, "datetime", True),
        (float | None, "float", True),
        (frozenset[str] | None, "set", True),
        (int | None, "int", True),
        (int | None, "int_concrete_false", False),
    ],
)
def test_is_python_type_hint_predicates(
    type_hint: TypeForm[object],
    predicate_name: str,
    expected: bool,
) -> None:
    """is_*_type_hint predicates should unwrap Optional/Annotated before classifying."""
    if predicate_name == "int_concrete_false":
        assert is_python_type.is_int_type(type_hint) is False
        return

    assert _HINT_PREDICATES[predicate_name](type_hint) is expected


def test_is_python_type_mapping_type_rejects_type_metaclass() -> None:
    """The bare type metaclass is not a Mapping subclass."""
    assert is_python_type.is_mapping_type(type) is False


def test_is_python_type_predicate_annotations() -> None:
    """Every predicate requires a type expression instead of an arbitrary value."""
    for module, parameter_name in (
        (is_python_type, "python_type"),
        (is_type_hint, "type_hint"),
    ):
        predicates = {
            name: predicate
            for name, predicate in getmembers(module, isfunction)
            if name.startswith("is_") and predicate.__module__ == module.__name__
        }

        assert {
            name: get_type_hints(predicate)[parameter_name]
            for name, predicate in predicates.items()
        } == dict.fromkeys(predicates, TypeForm[object])


def test_is_python_type_predicate_parity() -> None:
    """Scalar predicates expose both direct-type and unwrapping hint helpers."""
    base_names = {
        name.removesuffix("_type")
        for name, predicate in getmembers(is_python_type, isfunction)
        if name.startswith("is_") and predicate.__module__ == is_python_type.__name__
    }
    hint_names = {
        name.removesuffix("_type_hint")
        for name, predicate in getmembers(is_type_hint, isfunction)
        if name.startswith("is_") and predicate.__module__ == is_type_hint.__name__
    }

    assert (
        hint_names - {"is_nullable", "is_optional", "is_type_hint_with_marker"}
        == base_names
    )


@pytest.mark.parametrize(
    ("python_type", "predicate_name", "expected"),
    _CONCRETE_CASES,
    ids=[
        f"{predicate_name}-{expected}-{python_type!r}"
        for python_type, predicate_name, expected in _CONCRETE_CASES
    ],
)
def test_is_python_type_predicates(
    python_type: TypeForm[object],
    predicate_name: str,
    expected: bool,
) -> None:
    """is_*_type predicates should classify concrete Python/Pydantic types."""
    assert _PREDICATES[predicate_name](python_type) is expected


def test_is_python_type_safe_issubclass_rejects_instances_and_unions() -> None:
    """Instances, unions, and strings are not classes; issubclass must not raise."""
    assert is_python_type._safe_issubclass(3, int) is False
    assert is_python_type._safe_issubclass("int", int) is False
    assert is_python_type._safe_issubclass(int | str, object) is False
    assert is_python_type._safe_issubclass(bool, int) is True


@pytest.mark.parametrize(
    ("python_type", "expected"),
    (
        (Annotated[SupportedExampleTypedDict, "wrapped"], (False, False)),
        (Any, (False, False)),
        (RootModel[int], (False, False)),
        (SupportedExampleTypedDict, (True, True)),
        (SupportedExampleTypedDict | None, (False, False)),
        (SupportedNestedModel, (False, True)),
        (SupportedStdDataclass, (False, True)),
        (dict[str, int], (False, False)),
        (int, (False, False)),
    ),
)
def test_is_python_type_structured_models(
    python_type: TypeForm[object], expected: tuple[bool, bool]
) -> None:
    """Raw predicates identify structured classes and reject type-hint wrappers and root scalars."""
    assert (
        is_python_type.is_typed_dict_type(python_type),
        is_python_type.is_model_type(python_type),
    ) == expected


@pytest.mark.parametrize(
    "case",
    tuple(
        pytest.param(case, id=f"{registry_name}-{case.field_name}")
        for registry_name, cases in (
            ("dataclass", SUPPORTED_DATACLASS_TYPE_CASES),
            ("model", SUPPORTED_TYPE_CASES),
        )
        for case in cases
    ),
)
def test_is_python_type_supported_registry_unwrapped(case: SupportedTypeCase) -> None:
    """Concrete is_*_type checks should match each SupportedTypeCase.unwrapped_type."""
    unwrapped = case.unwrapped_type

    assert is_python_type.is_any_type(unwrapped) is case.is_any
    assert is_python_type.is_bool_type(unwrapped) is case.is_bool
    assert is_python_type.is_bytes_type(unwrapped) is case.is_bytes
    assert is_python_type.is_callable_type(unwrapped) is case.is_callable
    assert is_python_type.is_collection_type(unwrapped) is case.is_collection
    assert is_python_type.is_complex_type(unwrapped) is case.is_complex
    assert is_python_type.is_dataclass_type(unwrapped) is case.is_dataclass
    assert is_python_type.is_date_like_type(unwrapped) is case.is_date_like
    assert is_python_type.is_date_type(unwrapped) is case.is_date
    assert is_python_type.is_datetime_type(unwrapped) is case.is_datetime
    assert is_python_type.is_decimal_like_type(unwrapped) is case.is_decimal_like
    assert is_python_type.is_decimal_type(unwrapped) is case.is_decimal
    assert is_python_type.is_dict_type(unwrapped) is case.is_dict
    assert is_python_type.is_enum_type(unwrapped) is case.is_enum
    assert is_python_type.is_float_type(unwrapped) is case.is_float
    assert is_python_type.is_fraction_type(unwrapped) is case.is_fraction
    assert is_python_type.is_frozenset_type(unwrapped) is case.is_frozenset
    assert is_python_type.is_int_type(unwrapped) is case.is_int
    assert is_python_type.is_ip_address_type(unwrapped) is case.is_ip_address
    assert is_python_type.is_ip_interface_type(unwrapped) is case.is_ip_interface
    assert is_python_type.is_ip_network_type(unwrapped) is case.is_ip_network
    assert is_python_type.is_iterable_type(unwrapped) is case.is_iterable
    assert is_python_type.is_list_like_type(unwrapped) is case.is_list_like
    assert is_python_type.is_list_type(unwrapped) is case.is_list
    assert is_python_type.is_literal_type(unwrapped) is case.is_literal
    assert is_python_type.is_mapping_type(unwrapped) is case.is_mapping
    assert is_python_type.is_model_type(unwrapped) is case.is_typing_slop_model
    assert is_python_type.is_none_type(unwrapped) is case.is_none
    assert is_python_type.is_numeric_type(unwrapped) is case.is_numeric
    assert is_python_type.is_path_type(unwrapped) is case.is_path
    assert is_python_type.is_pydantic_model_type(unwrapped) is case.is_pydantic
    assert is_python_type.is_secret_type(unwrapped) is case.is_secret
    assert is_python_type.is_sequence_type(unwrapped) is case.is_sequence
    assert is_python_type.is_serialized_str_type(unwrapped) is case.is_serialized_str
    assert is_python_type.is_set_like_type(unwrapped) is case.is_set_like
    assert is_python_type.is_set_type(unwrapped) is case.is_set
    assert is_python_type.is_str_type(unwrapped) is case.is_str
    assert is_python_type.is_type_var_type(unwrapped) is case.is_type_var
    assert is_python_type.is_typed_dict_type(unwrapped) is case.is_typed_dict
    assert is_python_type.is_union_type(unwrapped) is case.is_union
    assert is_python_type.is_url_type(unwrapped) is case.is_url


@pytest.mark.parametrize(
    ("python_type", "expected"),
    [
        (_CustomDate, (True, True, False)),
        (_CustomDatetime, (True, False, True)),
        (date, (True, True, False)),
        (datetime, (True, False, True)),
        (int, (False, False, False)),
    ],
)
@freeze_time("2020-01-01")
def test_is_python_type_temporal_families(
    python_type: TypeForm[object], expected: tuple[bool, bool, bool]
) -> None:
    """Frozen date and datetime classes preserve narrow and broad classifications."""
    assert is_python_type.is_date_type(date) is True
    assert is_python_type.is_date_type(datetime) is False
    assert is_python_type.is_datetime_type(date) is False
    assert is_python_type.is_datetime_type(datetime) is True

    assert (
        is_python_type.is_date_like_type(python_type),
        is_python_type.is_date_type(python_type),
        is_python_type.is_datetime_type(python_type),
    ) == expected
    assert (
        is_type_hint.is_date_like_type_hint(
            cast(TypeForm[object], Annotated[python_type | None, "date"])
        ),
        is_type_hint.is_date_type_hint(
            cast(TypeForm[object], Annotated[python_type | None, "date"])
        ),
        is_type_hint.is_datetime_type_hint(
            cast(TypeForm[object], Annotated[python_type | None, "date"])
        ),
    ) == expected


@pytest.mark.parametrize(
    ("python_type", "expected_type", "expected"),
    (
        (Annotated[str, "wrapped"], object, False),
        (Any, object, False),
        (Literal["a"], str, False),
        (None, object, False),
        (SupportedExampleEnum, str, True),
        (bool, int, True),
        (datetime, date, True),
        (dict[str, int], Mapping, True),
        (int | None, object, False),
        (int | str, object, False),
        (list[str], list, True),
        (list[str], str, False),
        (str, str, True),
    ),
)
def test_is_subclass_type(
    python_type: TypeForm[object], expected_type: type, *, expected: bool
) -> None:
    """Compare unwrapped classes and container origins without accepting wrappers or unions."""
    assert is_python_type.is_subclass_type(python_type, expected_type) is expected


@pytest.mark.parametrize(
    "expected_type",
    (
        Any,
        None,
        [],
        int | str,
        list[str],
    ),
)
def test_is_subclass_type_invalid_expected_type(expected_type: Any) -> None:
    """Required types must be actual classes so subclass checks cannot accept an alias by mistake."""
    with pytest.raises(TypeError) as exc_info:
        is_python_type.is_subclass_type(str, expected_type)

    assert str(exc_info.value) == f"Expected a concrete class, got {expected_type!r}."


@pytest.mark.parametrize(
    ("python_type", "expected"),
    (
        (Annotated[int | str, "wrapped"], False),
        (Any, False),
        (Literal[1, 2], False),
        (int, False),
        (int | None, True),
        (int | str, True),
        (list[int | str], False),
    ),
)
def test_is_union_type(python_type: TypeForm[object], *, expected: bool) -> None:
    """Recognize outer unions without unwrapping annotations or inspecting element types."""
    assert is_python_type.is_union_type(python_type) is expected
