"""Tests for values extracted from enum and literal definitions."""

from __future__ import annotations

import sys
from enum import Enum
from typing import Annotated, Any, Literal

import pytest

from typing_slop import get_type_value
from typing_slop_fixtures import (
    SupportedAliasedEnum,
    SupportedBoolEnum,
    SupportedEmptyEnum,
    SupportedExampleEnum,
    SupportedExampleIntEnum,
    SupportedMixedEnum,
)
from typing_slop_fixtures.fixture_types import SupportedScalarValueEnum

if sys.version_info >= (3, 15):
    from typing import TypeForm
else:
    from typing_extensions import TypeForm


@pytest.mark.parametrize(
    ("member_name", "expected"),
    (
        ("BOOL", True),
        ("DISPLAY", "display"),
        ("EMPTY_DISPLAY", ""),
        ("FLOAT", 1.25),
        ("INT", 2),
        ("STR", "text"),
    ),
)
def test_get_enum_member_scalar_value(member_name: str, expected: object) -> None:
    """Preserve scalar values and their exact types, including bool before int."""
    member = SupportedScalarValueEnum[member_name]

    value = get_type_value.get_enum_member_scalar_value(member)

    assert value == expected
    assert type(value) is type(expected)


@pytest.mark.parametrize(
    "bad_input", (1, "value", None, [], Enum, SupportedExampleEnum)
)
def test_get_enum_member_scalar_value_invalid(bad_input: Any) -> None:
    """Scalar extraction requires a member rather than an enum class or raw value."""
    with pytest.raises(TypeError) as exc_info:
        get_type_value.get_enum_member_scalar_value(bad_input)

    assert str(exc_info.value) == f"Expected an Enum member, got {bad_input!r}."


@pytest.mark.parametrize("member_name", ("BYTES", "INVALID_DISPLAY", "NONE", "TUPLE"))
def test_get_enum_member_scalar_value_unsupported(member_name: str) -> None:
    """Unsupported values fail explicitly rather than being coerced to strings."""
    member = SupportedScalarValueEnum[member_name]

    with pytest.raises(TypeError) as exc_info:
        get_type_value.get_enum_member_scalar_value(member)

    assert str(exc_info.value) == (
        f"Enum member {member!r} value {member.value!r} is not a str, bool, int, or float "
        "and has no display_name string."
    )


@pytest.mark.parametrize(
    ("python_type", "expected"),
    (
        (SupportedAliasedEnum, ("first", "second")),
        (SupportedBoolEnum, (False, True)),
        (SupportedEmptyEnum, ()),
        (SupportedExampleEnum, ("active", "closed")),
        (SupportedExampleIntEnum, (1, 2)),
        (SupportedMixedEnum, (1, "two")),
    ),
)
def test_get_enum_member_type_values(
    python_type: type[Enum], expected: tuple[object, ...]
) -> None:
    """Return each enum member's value in definition order, excluding aliases."""
    assert get_type_value.get_enum_member_type_values(python_type) == expected


@pytest.mark.parametrize(
    "bad_input",
    (
        1,
        Annotated[SupportedExampleEnum, "wrapped"],
        Any,
        Literal[1],
        None,
        SupportedExampleEnum | None,
        [],
        int,
        list[str],
    ),
)
def test_get_enum_member_type_values_invalid(bad_input: Any) -> None:
    """Reject values, unrelated types, and wrappers around the required annotation shape."""
    with pytest.raises(TypeError) as exc_info:
        get_type_value.get_enum_member_type_values(bad_input)

    assert (
        str(exc_info.value) == f"Expected an unwrapped Enum class, got {bad_input!r}."
    )


@pytest.mark.parametrize(
    ("type_hint", "expected"),
    (
        (Literal["a", "a", "b"], ("a", "b")),  # noqa: PYI062 - intentionally testing duplicate Literal members
        (Literal["b", "a"], ("b", "a")),
        (Literal[()], ()),
        (
            Literal[1, "two", None],  # noqa: PYI061 - intentionally testing Literal[..., None]
            (1, "two", None),
        ),
        (Literal[1, 2], (1, 2)),
        (Literal[1], (1,)),
        (Literal[False, True], (False, True)),
    ),
)
def test_get_literal_type_values(
    type_hint: TypeForm[object], expected: tuple[object, ...]
) -> None:
    """Return the literal's arguments with the order and deduplication supplied by typing."""
    assert get_type_value.get_literal_type_values(type_hint) == expected


@pytest.mark.parametrize(
    "bad_input",
    (
        1,
        Annotated[Literal[1], "wrapped"],
        Any,
        Literal,
        Literal[1] | None,
        None,
        SupportedExampleEnum,
        [],
        int,
        list[str],
    ),
)
def test_get_literal_type_values_invalid(bad_input: Any) -> None:
    """Reject values, unrelated types, and wrappers around the required annotation shape."""
    with pytest.raises(TypeError) as exc_info:
        get_type_value.get_literal_type_values(bad_input)

    assert (
        str(exc_info.value)
        == f"Expected an unwrapped Literal type hint, got {bad_input!r}."
    )
