"""Tests for concrete Python class extraction."""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from enum import Enum
from typing import Annotated, Any, Literal, Optional, cast

import pytest
from pydantic import BaseModel, RootModel

from typing_slop import get_python_type, get_type_hint, types
from typing_slop_fixtures import (
    SupportedAliasedEnum,
    SupportedBoolEnum,
    SupportedCatVariant,
    SupportedDogVariant,
    SupportedEmptyEnum,
    SupportedExampleEnum,
    SupportedExampleIntEnum,
    SupportedExampleTypedDict,
    SupportedMixedEnum,
    SupportedPydanticDataclass,
    SupportedStdDataclass,
    SupportedTypesModel,
)

if sys.version_info >= (3, 15):
    from typing import TypeForm
else:
    from typing_extensions import TypeForm


@pytest.mark.parametrize(
    ("python_type", "expected"),
    (
        (SupportedAliasedEnum, str),
        (SupportedBoolEnum, str),
        (SupportedEmptyEnum, str),
        (SupportedExampleEnum, str),
        (SupportedExampleIntEnum, int),
        (SupportedMixedEnum, str),
    ),
)
def test_get_enum_value_type(
    python_type: type[Enum], expected: type[int | str]
) -> None:
    """Only nonempty enums containing exclusively non-bool integers use int."""
    assert get_python_type.get_enum_value_type(python_type) is expected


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
def test_get_enum_value_type_invalid(bad_input: Any) -> None:
    """Reject values, unrelated types, and wrappers around the required annotation shape."""
    with pytest.raises(TypeError) as exc_info:
        get_python_type.get_enum_value_type(bad_input)

    assert (
        str(exc_info.value) == f"Expected an unwrapped Enum class, got {bad_input!r}."
    )


@pytest.mark.parametrize(
    ("type_hint", "expected"),
    (
        (
            Annotated[list[set[SupportedExampleTypedDict | None]], "outer"],
            (SupportedExampleTypedDict,),
        ),
        (
            list[list[SupportedCatVariant | SupportedDogVariant]],
            (SupportedCatVariant, SupportedDogVariant),
        ),
        (list[SupportedExampleTypedDict] | None, (SupportedExampleTypedDict,)),
        (frozenset[SupportedStdDataclass], (SupportedStdDataclass,)),
        (Sequence[SupportedPydanticDataclass], (SupportedPydanticDataclass,)),
        (SupportedExampleTypedDict, (SupportedExampleTypedDict,)),
        (dict[str, SupportedExampleTypedDict], ()),
        (list, ()),
        (list[SupportedExampleTypedDict | int], ()),
        (list[RootModel[int]], ()),
        (list[str], ()),
        (list[types.DataclassShape], ()),
        (list[types.TypedDictShape], ()),
    ),
)
def test_get_collection_model_types(
    type_hint: TypeForm[object], expected: tuple[type, ...]
) -> None:
    """Find structured choices through nested list and set wrappers without accepting scalar choices."""
    assert get_python_type.get_collection_model_types(type_hint) == expected


@pytest.mark.parametrize(
    ("type_hint", "expected"),
    [
        pytest.param(list, None, id="bare-list"),
        pytest.param(list[types.DataclassShape], None, id="list-dataclass-shape"),
        pytest.param(list[types.TypedDictShape], None, id="list-typed-dict-shape"),
        pytest.param(list[RootModel[int]], None, id="list-root-model"),
        pytest.param(
            list[SupportedPydanticDataclass],
            SupportedPydanticDataclass,
            id="list-pydantic-dataclass",
        ),
        pytest.param(
            list[SupportedStdDataclass],
            SupportedStdDataclass,
            id="list-std-dataclass",
        ),
        pytest.param(
            list[SupportedStdDataclass] | None,
            SupportedStdDataclass,
            id="optional-list-dataclass",
        ),
        pytest.param(
            list[SupportedTypesModel | str | None], None, id="list-mixed-optional-model"
        ),
        pytest.param(
            list[SupportedTypesModel],
            SupportedTypesModel,
            id="list-model",
        ),
        pytest.param(list[list[SupportedStdDataclass]], None, id="list-of-list"),
        pytest.param(list[str], None, id="list-str"),
        pytest.param(
            list[SupportedExampleTypedDict],
            SupportedExampleTypedDict,
            id="list-typed-dict",
        ),
    ],
)
def test_get_list_like_model_type(
    type_hint: TypeForm[object], expected: type | None
) -> None:
    """get_list_like_model_type should return BaseModel, dataclass, or TypedDict elements."""
    assert get_python_type.get_list_like_model_type(type_hint) is expected


@pytest.mark.parametrize(
    "bad_input",
    (
        "list",
        Annotated[SupportedTypesModel, "model"],
        Any,
        Mapping[str, SupportedTypesModel],
        None,
        SupportedTypesModel,
        SupportedTypesModel | None,
        [],
        cast(Any, list)[int, str],
        dict[str, SupportedTypesModel],
        frozenset[SupportedTypesModel],
        int,
        list[SupportedTypesModel] | str,
        set[SupportedTypesModel],
        tuple[SupportedTypesModel, ...],
    ),
)
def test_get_list_like_model_type_invalid(bad_input: Any) -> None:
    """Reject non-list inputs and malformed aliases instead of treating them as missing models."""
    with pytest.raises(TypeError) as exc_info:
        get_python_type.get_list_like_model_type(bad_input)

    unwrapped_type_hint = get_type_hint.unwrap_type_hint(bad_input)
    assert (
        str(exc_info.value)
        == f"Expected an unwrapped list-like type hint with zero or one argument, got {unwrapped_type_hint!r}."
    )


@pytest.mark.parametrize(
    ("type_hint", "expected"),
    [
        pytest.param(
            Annotated[list[Annotated[SupportedTypesModel, "inner"]], "outer"],
            SupportedTypesModel,
            id="double-annotated-list-model",
        ),
        pytest.param(
            Annotated[list[SupportedTypesModel] | None, "x"],
            SupportedTypesModel,
            id="annotated-optional-list-model",
        ),
        pytest.param(
            Annotated[list[SupportedTypesModel], "x"],
            SupportedTypesModel,
            id="annotated-list-model",
        ),
        pytest.param(
            Annotated[list[SupportedTypesModel], "x"] | None,
            SupportedTypesModel,
            id="optional-annotated-list-model",
        ),
        pytest.param(
            None | list[SupportedTypesModel],
            SupportedTypesModel,
            id="none-first-list-model",
        ),
        pytest.param(
            Optional[list[SupportedTypesModel]],  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
            SupportedTypesModel,
            id="optional-typing-list-model",
        ),
        pytest.param(
            Sequence[SupportedTypesModel],
            SupportedTypesModel,
            id="sequence-of-model",
        ),
        pytest.param(list, None, id="bare-list"),
        pytest.param(
            list[Annotated[SupportedTypesModel | None, "x"]],
            SupportedTypesModel,
            id="list-annotated-optional-model-element",
        ),
        pytest.param(
            list[Annotated[SupportedTypesModel, "x"]],
            SupportedTypesModel,
            id="list-annotated-model",
        ),
        pytest.param(list[Any], None, id="list-any"),
        pytest.param(list[SupportedExampleTypedDict], None, id="list-typed-dict"),
        pytest.param(
            list[SupportedTypesModel | None],
            SupportedTypesModel,
            id="list-optional-model-element",
        ),
        pytest.param(
            list[SupportedTypesModel | str | None],
            None,
            id="list-optional-union-model-str",
        ),
        pytest.param(list[SupportedTypesModel | str], None, id="list-union-model-str"),
        pytest.param(
            list[SupportedTypesModel],
            SupportedTypesModel,
            id="list-example-model",
        ),
        pytest.param(list[SupportedTypesModel], SupportedTypesModel, id="list-model"),
        pytest.param(
            list[SupportedTypesModel] | None,
            SupportedTypesModel,
            id="optional-list-model",
        ),
        pytest.param(list[int | None], None, id="list-optional-int"),
        pytest.param(list[int], None, id="list-int"),
        pytest.param(list[list[SupportedTypesModel]], None, id="list-of-list-model"),
        pytest.param(list[str], None, id="list-str"),
        pytest.param(list[str] | None, None, id="optional-list-str"),
    ],
)
def test_get_list_like_pydantic_model_type(
    type_hint: TypeForm[object], expected: type[BaseModel] | None
) -> None:
    """get_list_like_pydantic_model_type should return BaseModel list elements only."""
    assert get_python_type.get_list_like_pydantic_model_type(type_hint) is expected


@pytest.mark.parametrize(
    "bad_input",
    (
        "list",
        Annotated[SupportedTypesModel, "model"],
        Any,
        Mapping[str, SupportedTypesModel],
        None,
        SupportedTypesModel,
        SupportedTypesModel | None,
        [],
        cast(Any, list)[int, str],
        dict[str, SupportedTypesModel],
        frozenset[SupportedTypesModel],
        int,
        list[SupportedTypesModel] | str,
        set[SupportedTypesModel],
        tuple[SupportedTypesModel, ...],
    ),
)
def test_get_list_like_pydantic_model_type_invalid(bad_input: Any) -> None:
    """Reject non-list inputs and malformed aliases instead of treating them as missing models."""
    with pytest.raises(TypeError) as exc_info:
        get_python_type.get_list_like_pydantic_model_type(bad_input)

    unwrapped_type_hint = get_type_hint.unwrap_type_hint(bad_input)
    assert (
        str(exc_info.value)
        == f"Expected an unwrapped list-like type hint with zero or one argument, got {unwrapped_type_hint!r}."
    )


@pytest.mark.parametrize(
    ("type_hint", "expected"),
    (
        (Literal["a", "b"], str),
        (Literal[()], str),
        (Literal[1, "two"], str),
        (Literal[1, 2], int),
        (Literal[1, True], str),
        (Literal[1], int),
        (Literal[False], str),
        (Literal[None], str),  # noqa: PYI061 - intentionally testing Literal[None]
        (Literal[True], str),
    ),
)
def test_get_literal_value_type(
    type_hint: TypeForm[object], expected: type[int | str]
) -> None:
    """Only nonempty literals containing exclusively non-bool integers use int."""
    assert get_python_type.get_literal_value_type(type_hint) is expected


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
def test_get_literal_value_type_invalid(bad_input: Any) -> None:
    """Reject values, unrelated types, and wrappers around the required annotation shape."""
    with pytest.raises(TypeError) as exc_info:
        get_python_type.get_literal_value_type(bad_input)

    assert (
        str(exc_info.value)
        == f"Expected an unwrapped Literal type hint, got {bad_input!r}."
    )


@pytest.mark.parametrize(
    ("type_hint", "expected"),
    (
        (
            Annotated[SupportedExampleTypedDict | None, "outer"],
            (SupportedExampleTypedDict,),
        ),
        (
            SupportedCatVariant | SupportedDogVariant | None,
            (SupportedCatVariant, SupportedDogVariant),
        ),
        (
            SupportedExampleTypedDict | SupportedStdDataclass,
            (SupportedExampleTypedDict, SupportedStdDataclass),
        ),
        (
            Annotated[SupportedExampleTypedDict, "first"]
            | Annotated[SupportedExampleTypedDict, "second"],
            (SupportedExampleTypedDict,),
        ),
        (SupportedExampleTypedDict | int, ()),
        (RootModel[int], ()),
        (Any, ()),
        (types.DataclassShape, ()),
        (types.TypedDictShape, ()),
        (list[SupportedExampleTypedDict], ()),
        (int, ()),
    ),
)
def test_get_model_types(
    type_hint: TypeForm[object], expected: tuple[type, ...]
) -> None:
    """Return all outer structured alternatives only when every possible type is structured."""
    assert get_python_type.get_model_types(type_hint) == expected
