"""Tests for typing_slop.get_type_hint."""

from __future__ import annotations

import sys
import typing
from collections import Counter, deque
from collections.abc import (
    Callable,
    Iterable,
    Mapping,
    MutableSequence,
    Sequence,
)
from collections.abc import (
    Set as AbstractSet,
)
from dataclasses import fields as dataclass_fields
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, ForwardRef, Literal, Optional, Union, cast

import pytest
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field
from pydantic.fields import FieldInfo
from typing_extensions import NotRequired, Required, Self, TypeAliasType

if sys.version_info >= (3, 15):
    from typing import TypeForm
else:
    from typing_extensions import TypeForm

from typing_slop import get_type_hint, is_type_hint, types
from typing_slop_fixtures import (
    SUPPORTED_ARBITRARY_TYPE_CASES,
    SUPPORTED_DATACLASS_TYPE_CASES,
    SUPPORTED_STANDARD_TYPE_CASES,
    SUPPORTED_TYPE_CASES,
    AdvancedAnnotatedAlias,
    AdvancedChainedAlias,
    AdvancedComputedModel,
    AdvancedComputedSubclass,
    AdvancedMappingAlias,
    AdvancedOptionalAlias,
    AdvancedSelfDataclass,
    AdvancedSelfModel,
    AdvancedSelfSubclass,
    AdvancedUnionAlias,
    SupportedExampleEnum,
    SupportedExampleTypedDict,
    SupportedInheritedTypedDict,
    SupportedNewType,
    SupportedStdDataclass,
    SupportedStructuredDataclass,
    SupportedTypeCase,
    SupportedTypesDataclass,
    SupportedTypesModel,
    SupportedTypesModelArbitrary,
    require_unique_supported_type_field_names,
    supported_types_model_for_case,
)

_AnnotatedDateLike = Annotated[date, BeforeValidator(lambda v: v)]
_AnnotatedDateLikeNullable = Annotated[
    None | _AnnotatedDateLike,  # noqa: RUF036 - intentionally testing None-first unions
    BeforeValidator(lambda v: v),
]
_AnnotatedDatetimeLike = Annotated[datetime, BeforeValidator(lambda v: v)]
_AnnotatedDecimalLike = Annotated[
    Decimal, BeforeValidator(lambda v: Decimal(str(v))), Field(max_digits=18)
]
_AnnotatedIntLike = Annotated[int, BeforeValidator(int), Field(ge=0)]
_AnnotatedIntLikeNullable = Annotated[
    None | _AnnotatedIntLike,  # noqa: RUF036 - intentionally testing None-first unions
    BeforeValidator(lambda v: v),
]


class _HintBaseModel(BaseModel):
    """Inherited base fields used to exercise get_model_field_type_hints MRO merging."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    base_label: Annotated[str, "base-meta"]


class _HintDeepOptionalModel(BaseModel):
    """Model covering nested optional annotated aliases."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    amount: _AnnotatedDecimalLike | None = None
    founded: _AnnotatedDateLikeNullable = None
    values: list[int] | None = None


class _HintExampleModel(_HintBaseModel):
    """Model covering optional, annotated, nested, and collection annotations."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    count: int | None = None
    labeled: Annotated[str, "label"]
    nested: _HintNestedModel
    tags: list[str]


class _HintNestedModel(BaseModel):
    """Nested model for type-hint helper tests."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    flag: bool


@pytest.mark.parametrize(
    ("type_hint", "expected"),
    [
        (Iterable[str], str),
        (MutableSequence[bool], bool),
        (Sequence[list[int]], list[int]),
        (deque[int], int),
        (list, Any),
        (list[int | None], int | None),
        (list[str], str),
    ],
)
def test_get_list_like_type_hint(
    type_hint: TypeForm[object], expected: TypeForm[object]
) -> None:
    """get_list_like_type_hint should read args from an already-resolved list type."""
    assert get_type_hint.get_list_like_type_hint(type_hint) == expected


@pytest.mark.parametrize(
    "bad_input",
    (
        1,
        Annotated[list[int], "wrapped"],
        Any,
        None,
        [],
        cast(Any, list)[int, str],
        dict[str, int],
        int,
        list[int] | None,
        set[int],
        tuple[int, ...],
    ),
)
def test_get_list_like_type_hint_invalid(bad_input: Any) -> None:
    """Reject inputs that do not match the getter's documented annotation shape."""
    with pytest.raises(TypeError) as exc_info:
        get_type_hint.get_list_like_type_hint(bad_input)

    assert (
        str(exc_info.value)
        == f"Expected an unwrapped list-like type hint with zero or one argument, got {bad_input!r}."
    )


@pytest.mark.parametrize(
    ("type_hint", "expected_key", "expected_value"),
    [
        (Counter, str, Any),
        # Counter[T] only parameterizes the key; value defaults to Any like bare Mapping.
        (Counter[str], str, Any),
        (Mapping[str, float], str, float),
        (dict, str, Any),
        (dict[str, int], str, int),
    ],
)
def test_get_mapping_key_and_value_type_hints(
    type_hint: TypeForm[object],
    expected_key: TypeForm[object],
    expected_value: TypeForm[object],
) -> None:
    """get_mapping_key/value_type should read args from already-resolved mapping types."""
    assert get_type_hint.get_mapping_key_type_hint(type_hint) == expected_key
    assert get_type_hint.get_mapping_value_type_hint(type_hint) == expected_value


@pytest.mark.parametrize(
    "bad_input",
    (
        1,
        Annotated[dict[str, int], "wrapped"],
        Any,
        None,
        [],
        dict[str, int] | None,
        int,
        list[int],
    ),
)
def test_get_mapping_key_type_hint_invalid(bad_input: Any) -> None:
    """Reject inputs that do not match the getter's documented annotation shape."""
    with pytest.raises(TypeError) as exc_info:
        get_type_hint.get_mapping_key_type_hint(bad_input)

    assert (
        str(exc_info.value)
        == f"Expected an unwrapped mapping type hint, got {bad_input!r}."
    )


@pytest.mark.parametrize(
    ("bad_input", "parameter_count"),
    (
        (cast(Any, Counter)[str, int], 1),
        (cast(Any, dict)[str, int, bool], 2),
        (cast(Any, dict)[str], 2),
    ),
)
def test_get_mapping_key_type_hint_invalid_argument_count(
    bad_input: Any, parameter_count: int
) -> None:
    """Counter expects one key argument; other mappings expect key and value arguments."""
    with pytest.raises(TypeError) as exc_info:
        get_type_hint.get_mapping_key_type_hint(bad_input)

    assert (
        str(exc_info.value)
        == f"Expected a mapping type hint with zero or {parameter_count} arguments, got {bad_input!r}."
    )


@pytest.mark.parametrize(
    "bad_input",
    (
        1,
        Annotated[dict[str, int], "wrapped"],
        Any,
        None,
        [],
        dict[str, int] | None,
        int,
        list[int],
    ),
)
def test_get_mapping_value_type_hint_invalid(bad_input: Any) -> None:
    """Reject inputs that do not match the getter's documented annotation shape."""
    with pytest.raises(TypeError) as exc_info:
        get_type_hint.get_mapping_value_type_hint(bad_input)

    assert (
        str(exc_info.value)
        == f"Expected an unwrapped mapping type hint, got {bad_input!r}."
    )


@pytest.mark.parametrize(
    ("bad_input", "parameter_count"),
    (
        (cast(Any, Counter)[str, int], 1),
        (cast(Any, dict)[str, int, bool], 2),
        (cast(Any, dict)[str], 2),
    ),
)
def test_get_mapping_value_type_hint_invalid_argument_count(
    bad_input: Any, parameter_count: int
) -> None:
    """Counter expects one key argument; other mappings expect key and value arguments."""
    with pytest.raises(TypeError) as exc_info:
        get_type_hint.get_mapping_value_type_hint(bad_input)

    assert (
        str(exc_info.value)
        == f"Expected a mapping type hint with zero or {parameter_count} arguments, got {bad_input!r}."
    )


def test_get_model_field_type_hints() -> None:
    """get_model_field_type_hints should expose resolved inherited and annotated field hints."""
    field_type_hints_dict = get_type_hint.get_model_field_type_hints(_HintExampleModel)

    assert set(field_type_hints_dict) == {
        "base_label",
        "count",
        "labeled",
        "nested",
        "tags",
    }
    assert get_type_hint.unwrap_type_hint(field_type_hints_dict["base_label"]) is str
    assert get_type_hint.unwrap_type_hint(field_type_hints_dict["count"]) is int
    assert get_type_hint.unwrap_type_hint(field_type_hints_dict["labeled"]) is str
    assert (
        get_type_hint.unwrap_type_hint(field_type_hints_dict["nested"])
        is _HintNestedModel
    )
    assert get_type_hint.unwrap_type_hint(field_type_hints_dict["tags"]) == list[str]


def test_get_model_field_type_hints_base_model_only() -> None:
    """get_model_field_type_hints on a leaf nested model should only include its fields."""
    field_type_hints_dict = get_type_hint.get_model_field_type_hints(_HintNestedModel)

    assert set(field_type_hints_dict) == {"flag"}
    assert get_type_hint.unwrap_type_hint(field_type_hints_dict["flag"]) is bool


@pytest.mark.parametrize(
    "model_class", (AdvancedComputedModel, AdvancedComputedSubclass)
)
def test_get_model_field_type_hints_computed(model_class: type[BaseModel]) -> None:
    """Computed property names retain return types while ordinary properties are excluded."""
    expected = {
        "cached_name": str,
        "first": str,
        "full_name": str,
        "has_name": bool,
        "last": str,
        "name_length": int,
        "name_lengths": list[int],
        "short_name_length": int | None,
    }
    if model_class is AdvancedComputedSubclass:
        expected["middle"] = str

    assert dict(get_type_hint.get_model_field_type_hints(model_class)) == expected


def test_get_model_field_type_hints_dataclass() -> None:
    """get_model_field_type_hints should resolve dataclass field hints."""
    field_type_hints_dict = get_type_hint.get_model_field_type_hints(
        SupportedStdDataclass
    )

    assert dict(field_type_hints_dict) == {}


def test_get_model_field_type_hints_dataclass_self() -> None:
    """Callable arguments and tuples bind Self without rewriting metadata or literal values."""
    field_hints = get_type_hint.get_model_field_type_hints(AdvancedSelfDataclass)

    assert dict(field_hints) == {
        "callback": TypeForm(Callable[[AdvancedSelfDataclass], AdvancedSelfDataclass]),
        "literal": Literal["Self"],
        "metadata": Annotated[AdvancedSelfDataclass, Self],
        "siblings": tuple[AdvancedSelfDataclass, ...],
    }


def test_get_model_field_type_hints_deep_optional_aliases() -> None:
    """get_model_field_type_hints should preserve alias wrappers used by fields."""
    field_type_hints_dict = get_type_hint.get_model_field_type_hints(
        _HintDeepOptionalModel
    )

    assert get_type_hint.unwrap_type_hint(field_type_hints_dict["amount"]) is Decimal
    assert get_type_hint.unwrap_type_hint(field_type_hints_dict["founded"]) is date
    assert get_type_hint.unwrap_type_hint(field_type_hints_dict["values"]) == list[int]


def test_get_model_field_type_hints_inherited_field_keeps_base_meta() -> None:
    """Inherited Annotated fields should resolve with the parent metadata intact."""
    field_type_hints_dict = get_type_hint.get_model_field_type_hints(_HintExampleModel)

    assert field_type_hints_dict["base_label"] == TypeForm(Annotated[str, "base-meta"])
    assert get_type_hint.unwrap_type_hint(field_type_hints_dict["base_label"]) is str


@pytest.mark.parametrize(
    "bad_input",
    (
        1,
        Annotated[_HintExampleModel, "wrapped"],
        Any,
        None,
        [],
        _HintExampleModel | None,
        SupportedExampleEnum,
        SupportedExampleTypedDict | None,
        types.DataclassShape,
        types.TypedDictShape,
        int,
        list[int],
    ),
)
def test_get_model_field_type_hints_invalid(bad_input: Any) -> None:
    """Reject inputs that do not match the getter's documented annotation shape."""
    with pytest.raises(TypeError) as exc_info:
        get_type_hint.get_model_field_type_hints(bad_input)

    assert (
        str(exc_info.value)
        == f"Expected a Pydantic model, dataclass, or TypedDict class, got {bad_input!r}."
    )


@pytest.mark.parametrize(
    "model_class",
    (
        _HintExampleModel,
        SupportedExampleTypedDict,
        SupportedInheritedTypedDict,
        SupportedStructuredDataclass,
    ),
)
def test_get_model_field_type_hints_is_immutable(model_class: type) -> None:
    """Cached type hints dict must not be mutable by callers."""
    field_type_hints_dict = get_type_hint.get_model_field_type_hints(model_class)

    with pytest.raises(TypeError):
        field_type_hints_dict["count"] = int  # type: ignore[index]


def test_get_model_field_type_hints_preserves_annotated_metadata() -> None:
    """Resolved annotations should keep Annotated wrappers (include_extras=True)."""
    field_type_hints_dict = get_type_hint.get_model_field_type_hints(_HintExampleModel)

    labeled = field_type_hints_dict["labeled"]
    assert labeled == TypeForm(Annotated[str, "label"])
    assert get_type_hint.unwrap_type_hint(labeled) is str


@pytest.mark.parametrize("model_class", (AdvancedSelfModel, AdvancedSelfSubclass))
def test_get_model_field_type_hints_self(model_class: type[BaseModel]) -> None:
    """Self binds recursively to the owning model, including inherited and computed fields."""
    expected: dict[str, Any] = {
        "annotated_parent": Annotated[model_class | None, "parent-metadata"],
        "children": cast(Any, list)[model_class],
        "computed_parent": model_class | None,
        "legacy_children": cast(Any, typing.List)[model_class],  # noqa: UP006
        "lookup": cast(Any, dict)[str, cast(Any, list)[model_class]],
        "parent": model_class | None,
        "value": int,
    }
    if model_class is AdvancedSelfSubclass:
        expected["label"] = str

    assert dict(get_type_hint.get_model_field_type_hints(model_class)) == expected


def test_get_model_field_type_hints_skips_missing_mro_modules() -> None:
    """MRO entries whose __module__ is absent from sys.modules should be skipped."""

    class _OrphanBase:
        """Base living in a synthetic module name that is never imported."""

        __module__ = "_typing_slop_missing_module_for_coverage_"

    class _OrphanModel(_OrphanBase, BaseModel):
        """Model that inherits from an orphan base to exercise the missing-module branch."""

        model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

        value: int

    field_type_hints_dict = get_type_hint.get_model_field_type_hints(_OrphanModel)

    assert get_type_hint.unwrap_type_hint(field_type_hints_dict["value"]) is int


@pytest.mark.parametrize(
    "case",
    SUPPORTED_DATACLASS_TYPE_CASES,
    ids=[case.field_name for case in SUPPORTED_DATACLASS_TYPE_CASES],
)
def test_get_model_field_type_hints_supported_types_dataclass(
    case: SupportedTypeCase,
) -> None:
    """get_model_field_type_hints should expose each SupportedTypesDataclass field."""
    field_type_hints_dict = get_type_hint.get_model_field_type_hints(
        SupportedTypesDataclass
    )

    assert case.field_name in field_type_hints_dict
    assert (
        get_type_hint.unwrap_type_hint(field_type_hints_dict[case.field_name])
        == case.unwrapped_type
    )


@pytest.mark.parametrize(
    "case",
    SUPPORTED_TYPE_CASES,
    ids=[case.field_name for case in SUPPORTED_TYPE_CASES],
)
def test_get_model_field_type_hints_supported_types_model(
    case: SupportedTypeCase,
) -> None:
    """get_model_field_type_hints should expose each SupportedTypes* field."""
    owner_model = supported_types_model_for_case(case)
    field_type_hints_dict = get_type_hint.get_model_field_type_hints(owner_model)

    assert case.field_name in field_type_hints_dict

    unwrapped_type_hint = get_type_hint.unwrap_type_hint(
        field_type_hints_dict[case.field_name]
    )
    # get_type_hints rewrites collections.abc.Callable[...] to typing.Callable[...], and those
    # compare unequal with == even though they are the same callable shape.
    if case.field_name == "callable_value":
        assert str(unwrapped_type_hint) == "typing.Callable[[int], str]"
        return

    assert unwrapped_type_hint == case.unwrapped_type


def test_get_model_field_type_hints_typed_dict() -> None:
    """Resolve inherited postponed TypedDict annotations while preserving presence and metadata wrappers."""
    assert dict(
        get_type_hint.get_model_field_type_hints(SupportedInheritedTypedDict)
    ) == {
        "age": NotRequired[int],
        "annotated_optional": Annotated[NotRequired[int], "optional-key"],
        "annotated_required": Annotated[Required[str], "required-key"],
        "inherited_optional": int,
        "name": Required[str | None],
        "nullable": str | None,
    }


@pytest.mark.parametrize(
    ("type_hint", "expected"),
    [
        (AbstractSet[str], str),
        (frozenset, Any),
        (frozenset[str], str),
        (set, Any),
        (set[int], int),
    ],
)
def test_get_set_type_hint(
    type_hint: TypeForm[object], expected: TypeForm[object]
) -> None:
    """get_set_type_hint should read args from an already-resolved set type."""
    assert get_type_hint.get_set_type_hint(type_hint) == expected


@pytest.mark.parametrize(
    "bad_input",
    (
        1,
        Annotated[set[int], "wrapped"],
        Any,
        None,
        [],
        cast(Any, set)[int, str],
        dict[str, int],
        int,
        list[int],
        set[int] | None,
    ),
)
def test_get_set_type_hint_invalid(bad_input: Any) -> None:
    """Reject inputs that do not match the getter's documented annotation shape."""
    with pytest.raises(TypeError) as exc_info:
        get_type_hint.get_set_type_hint(bad_input)

    assert (
        str(exc_info.value)
        == f"Expected an unwrapped set-like type hint with zero or one argument, got {bad_input!r}."
    )


@pytest.mark.parametrize(
    ("type_hint", "expected_shallow", "expected_recursive"),
    (
        (Annotated[int, "first", "second"], ("first", "second"), ("first", "second")),
        (
            Annotated[list[Annotated[int, "inner"]], "outer"],
            ("outer",),
            ("outer", "inner"),
        ),
        (
            Annotated[list[Annotated[dict[str, int], "mapping"]] | None, "outer"],
            ("outer",),
            ("outer", "mapping"),
        ),
        (
            Annotated[int, "left"] | Annotated[str, "right"] | None,
            ("left", "right"),
            ("left", "right"),
        ),
        (Required[Annotated[str, "required"]], ("required",), ("required",)),
        (
            Annotated[NotRequired[Annotated[str, "inner"]], "outer"],
            ("outer", "inner"),
            ("outer", "inner"),
        ),
        (
            dict[Annotated[str, "key"], list[Annotated[int, "value"]]],
            (),
            ("key", "value"),
        ),
        (SupportedNewType, (), ()),
        (Literal["literal"], (), ()),
        (int, (), ()),
    ),
)
def test_get_type_hint_metadata(
    type_hint: TypeForm[object],
    expected_shallow: tuple[object, ...],
    expected_recursive: tuple[object, ...],
) -> None:
    """Metadata keeps declaration order and crosses collections only when requested."""
    assert get_type_hint.get_type_hint_metadata(type_hint) == expected_shallow
    assert (
        get_type_hint.get_type_hint_metadata(type_hint, recursive=False)
        == expected_shallow
    )
    assert (
        get_type_hint.get_type_hint_metadata(type_hint, recursive=True)
        == expected_recursive
    )


@pytest.mark.parametrize(
    ("type_hint", "expected_shallow", "expected_recursive"),
    (
        (AdvancedAnnotatedAlias, ("alias-metadata",), ("alias-metadata",)),
        (AdvancedChainedAlias, ("alias-metadata",), ("alias-metadata",)),
        (
            Annotated[AdvancedChainedAlias, "outer"],
            ("outer", "alias-metadata"),
            ("outer", "alias-metadata"),
        ),
        (list[AdvancedAnnotatedAlias], (), ("alias-metadata",)),
        (AdvancedMappingAlias, (), ()),
    ),
)
def test_get_type_hint_metadata_type_alias(
    type_hint: TypeForm[object],
    expected_shallow: tuple[object, ...],
    expected_recursive: tuple[object, ...],
) -> None:
    """Named aliases expose metadata through alias chains and nested collections."""
    assert get_type_hint.get_type_hint_metadata(type_hint) == expected_shallow
    assert (
        get_type_hint.get_type_hint_metadata(type_hint, recursive=True)
        == expected_recursive
    )


def test_require_unique_supported_type_field_names_rejects_duplicates() -> None:
    """require_unique_supported_type_field_names should raise on duplicate field names."""
    with pytest.raises(
        ValueError,
        match=r"SUPPORTED_TYPE_CASES has duplicate field_name values: \('any_url',\)",
    ):
        require_unique_supported_type_field_names(
            ("any_url", "amqp_dsn", "any_url"),
            registry_name="SUPPORTED_TYPE_CASES",
        )


def test_supported_types_dataclass_fields_match_registry() -> None:
    """SupportedTypesDataclass fields should stay in lockstep with dataclass cases."""
    field_names = tuple(case.field_name for case in SUPPORTED_DATACLASS_TYPE_CASES)

    assert tuple(field.name for field in dataclass_fields(SupportedTypesDataclass)) == (
        field_names
    )
    assert len(field_names) == len(set(field_names))


def test_supported_types_model_arbitrary_fields_match_registry() -> None:
    """SupportedTypesModelArbitrary fields should stay in lockstep with arbitrary cases."""
    field_names = tuple(case.field_name for case in SUPPORTED_ARBITRARY_TYPE_CASES)

    assert tuple(SupportedTypesModelArbitrary.model_fields) == field_names
    assert len(field_names) == len(set(field_names))


def test_supported_types_model_fields_match_registry() -> None:
    """SupportedTypesModel fields should stay in lockstep with standard cases."""
    field_names = tuple(case.field_name for case in SUPPORTED_STANDARD_TYPE_CASES)

    assert tuple(SupportedTypesModel.model_fields) == tuple(
        sorted(SupportedTypesModel.model_fields)
    )
    assert tuple(SupportedTypesModel.model_computed_fields) == tuple(
        sorted(SupportedTypesModel.model_computed_fields)
    )
    assert (
        tuple(
            sorted(
                (
                    *SupportedTypesModel.model_fields,
                    *SupportedTypesModel.model_computed_fields,
                )
            )
        )
        == field_names
    )
    assert len(field_names) == len(set(field_names))


@pytest.mark.parametrize(
    ("type_hint", "expected"),
    [
        pytest.param(
            Annotated[Annotated[datetime, "inner"] | None, "outer"],
            datetime,
            id="double-annotated-pep604-datetime",
        ),
        pytest.param(
            Annotated[Annotated[int | None, "inner"], "outer"],
            int,
            id="double-annotated-optional",
        ),
        pytest.param(
            Annotated[Annotated[int, "inner"], "outer"],
            int,
            id="double-annotated",
        ),
        pytest.param(
            Annotated[
                None | Annotated[date, "inner"],  # noqa: RUF036 - intentionally testing None-first unions
                "outer",
            ],
            date,
            id="annotated-none-first-inner-annotated-date",
        ),
        pytest.param(
            Annotated[Optional[Annotated[datetime, "inner"]], "outer"],  # noqa: UP045 (intentionally cover legacy optionals)
            datetime,
            id="double-annotated-optional-datetime",
        ),
        pytest.param(
            Annotated[Optional[int], "x"],  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
            int,
            id="annotated-optional-typing",
        ),
        pytest.param(
            Annotated[Union[Annotated[datetime, "inner"], None], "outer"],  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
            datetime,
            id="double-annotated-typing-union-datetime",
        ),
        pytest.param(
            Annotated[Union[int, None], "x"],  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
            int,
            id="annotated-typing-union-int-none",
        ),
        pytest.param(
            Annotated[Union[int, str], "x"],  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
            Union[int, str],  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
            id="annotated-union-without-none-kept",
        ),
        pytest.param(
            Annotated[_AnnotatedDateLikeNullable, "meta"],
            date,
            id="annotated-over-nullable-date-alias",
        ),
        pytest.param(
            Annotated[_AnnotatedIntLike, "meta"], int, id="annotated-over-alias"
        ),
        pytest.param(
            Annotated[_HintNestedModel | None, "x"],
            _HintNestedModel,
            id="annotated-optional-pydantic-model",
        ),
        pytest.param(Annotated[int | None, "x"], int, id="annotated-optional-pep604"),
        pytest.param(
            Annotated[int | str | None, "outer"],
            int | str,
            id="annotated-optional-union",
        ),
        pytest.param(
            Annotated[int, "inner"] | str | None,
            Annotated[int, "inner"] | str,
            id="optional-union-preserves-member-metadata",
        ),
        pytest.param(Annotated[int, "x"], int, id="annotated-int"),
        pytest.param(
            Annotated[int, type(None)], int, id="none-type-metadata-is-not-union"
        ),
        pytest.param(
            Annotated[list[int], "x"] | None, list[int], id="optional-annotated-list"
        ),
        pytest.param(
            Annotated[list[str] | None, "x"], list[str], id="annotated-optional-list"
        ),
        pytest.param(Annotated[str, "x"], str, id="annotated-str"),
        pytest.param(Any, Any, id="any"),
        pytest.param(Decimal, Decimal, id="decimal"),
        pytest.param(Literal["a", "b"], Literal["a", "b"], id="literal"),
        pytest.param(
            Literal[None],  # noqa: PYI061 - intentionally testing Literal[None]
            Literal[None],  # noqa: PYI061 - intentionally testing Literal[None]
            id="literal-none-preserved",
        ),
        pytest.param(Mapping[str, float], Mapping[str, float], id="mapping"),
        pytest.param(None, None, id="none"),
        pytest.param(
            None | Annotated[list[str] | None, "x"],
            list[str],
            id="none-first-annotated-optional-list",
        ),
        pytest.param(None | int, int, id="none-first-int"),
        pytest.param(None | str | None, str, id="none-str-none"),
        pytest.param(
            Optional[Annotated[_AnnotatedIntLike, "meta"]],  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
            int,
            id="optional-annotated-over-alias",
        ),
        pytest.param(
            Optional[Annotated[str, "x"]],  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
            str,
            id="optional-wrapping-annotated",
        ),
        pytest.param(
            Optional[_HintExampleModel],  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
            _HintExampleModel,
            id="optional-model",
        ),
        pytest.param(Optional[date], date, id="optional-date-typing"),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        pytest.param(Optional[int], int, id="optional-int-typing"),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        pytest.param(Optional[str], str, id="optional-str-typing"),  # noqa: UP045 - Keep legacy Optional syntax alongside modern unions in tests.
        pytest.param(Sequence[str], Sequence[str], id="sequence"),
        pytest.param(Union[None, date], date, id="union-none-date"),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        pytest.param(
            Union[None, int, str],  # noqa: UP007 - Cover legacy unions.
            int | str,
            id="typing-union-none-first-preserves-members",
        ),
        pytest.param(
            Union[_HintExampleModel, None],  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
            _HintExampleModel,
            id="union-model-none",
        ),
        pytest.param(Union[date, None], date, id="union-date-none"),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        pytest.param(Union[int, None], int, id="union-int-none"),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        pytest.param(Union[int, str], Union[int, str], id="union-int-str-no-none"),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        pytest.param(Union[str, None], str, id="union-str-none"),  # noqa: UP007 - Keep legacy Union syntax alongside modern unions in tests.
        pytest.param(_AnnotatedDateLike, date, id="alias-date-like"),
        pytest.param(_AnnotatedDateLikeNullable, date, id="alias-date-like-nullable"),
        pytest.param(_AnnotatedDatetimeLike, datetime, id="alias-datetime-like"),
        pytest.param(_AnnotatedDecimalLike, Decimal, id="alias-decimal-like"),
        pytest.param(_AnnotatedIntLike, int, id="alias-int-like"),
        pytest.param(_AnnotatedIntLikeNullable, int, id="alias-int-like-nullable"),
        pytest.param(_HintExampleModel, _HintExampleModel, id="pydantic-model"),
        pytest.param(
            _HintExampleModel | None, _HintExampleModel, id="optional-pydantic-model"
        ),
        pytest.param(_HintNestedModel, _HintNestedModel, id="pydantic-nested-model"),
        pytest.param(bool, bool, id="bool"),
        pytest.param(bytes, bytes, id="bytes"),
        pytest.param(complex, complex, id="complex"),
        pytest.param(date, date, id="date"),
        pytest.param(datetime, datetime, id="datetime"),
        pytest.param(
            dict[str, _HintNestedModel] | None,
            dict[str, _HintNestedModel],
            id="optional-dict-of-model",
        ),
        pytest.param(dict[str, int], dict[str, int], id="dict-str-int"),
        pytest.param(
            dict[str, str | None], dict[str, str | None], id="dict-optional-val"
        ),
        pytest.param(float, float, id="float"),
        pytest.param(frozenset[int], frozenset[int], id="frozenset"),
        pytest.param(int, int, id="int"),
        pytest.param(int | None, int, id="optional-int-pep604"),
        pytest.param(
            int | str | None, int | str, id="union-int-str-none-preserves-members"
        ),
        pytest.param(list[None], list[None], id="container-none-type-preserved"),
        pytest.param(
            list[_HintNestedModel],
            list[_HintNestedModel],
            id="list-of-pydantic-model",
        ),
        pytest.param(
            list[_HintNestedModel] | None,
            list[_HintNestedModel],
            id="optional-list-of-pydantic-model",
        ),
        pytest.param(list[int], list[int], id="list-int"),
        pytest.param(list[str], list[str], id="list-str"),
        pytest.param(list[str] | None, list[str], id="optional-list-str"),
        pytest.param(object, object, id="object"),
        pytest.param(set[str], set[str], id="set"),
        pytest.param(str, str, id="str"),
        pytest.param(str | None, str, id="optional-str-pep604"),
        pytest.param(
            str | int | None, str | int, id="union-str-int-none-preserves-members"
        ),
        pytest.param(tuple[int, ...], tuple[int, ...], id="tuple-variadic"),
        pytest.param(tuple[str, int], tuple[str, int], id="tuple-fixed"),
    ],
)
def test_unwrap_type_hint(
    type_hint: TypeForm[object], expected: TypeForm[object]
) -> None:
    """unwrap_type_hint should unwrap Optional/Annotated to the base type."""
    assert get_type_hint.unwrap_type_hint(type_hint) == expected


@pytest.mark.parametrize(
    "case",
    SUPPORTED_TYPE_CASES,
    ids=[case.field_name for case in SUPPORTED_TYPE_CASES],
)
def test_unwrap_type_hint_supported_registry(case: SupportedTypeCase) -> None:
    """unwrap_type_hint should match each SupportedTypeCase.unwrapped_type."""
    assert get_type_hint.unwrap_type_hint(case.python_type) == case.unwrapped_type


@pytest.mark.parametrize(
    ("type_hint", "expected"),
    (
        (AdvancedAnnotatedAlias, str),
        (AdvancedChainedAlias, str),
        (AdvancedMappingAlias, dict[str, float]),
        (AdvancedOptionalAlias, int),
        (AdvancedUnionAlias, int | str),
        (Annotated[AdvancedAnnotatedAlias | None, "outer"], str),
        (list[AdvancedAnnotatedAlias], list[AdvancedAnnotatedAlias]),
    ),
)
def test_unwrap_type_hint_type_alias(
    type_hint: TypeForm[object], expected: TypeForm[object]
) -> None:
    """Unwrap named aliases and nullable wrappers without descending into collections."""
    assert get_type_hint.unwrap_type_hint(type_hint) == expected


@pytest.mark.skipif(sys.version_info < (3, 12), reason="PEP 695 requires Python 3.12.")
def test_unwrap_type_hint_type_alias_pep695() -> None:
    """Native type statements retain constraints and mapping arguments through alias chains."""
    namespace: dict[str, Any] = {"Annotated": Annotated, "Field": Field}
    # Compile native syntax only on supported interpreters to retain the library's Python 3.10 tests.
    exec(  # noqa: S102 - trusted inline fixture source for PEP 695 aliases
        "type UserId = Annotated[str, Field(min_length=1)]\n"
        "type ScoreMap = dict[str, float]\n"
        "type OptionalUserId = UserId | None\n",
        namespace,
    )

    assert get_type_hint.unwrap_type_hint(namespace["UserId"]) is str
    assert get_type_hint.unwrap_type_hint(namespace["ScoreMap"]) == dict[str, float]
    assert get_type_hint.unwrap_type_hint(namespace["OptionalUserId"]) is str
    metadata = get_type_hint.get_type_hint_metadata(namespace["OptionalUserId"])
    assert len(metadata) == 1
    assert isinstance(metadata[0], FieldInfo)
    assert metadata[0].metadata == Field(min_length=1).metadata


def test_unwrap_type_hint_type_alias_recursive() -> None:
    """An alias pointing back to itself raises an explicit error instead of looping."""
    if sys.version_info >= (3, 12):
        namespace: dict[str, Any] = {}
        # Native type statements can form a direct cycle; typing.TypeAliasType is not dict-mutable on 3.15+.
        exec(  # noqa: S102 - trusted inline fixture source for recursive PEP 695 alias
            "type RecursiveAlias = RecursiveAlias",
            namespace,
        )
        RecursiveAlias = namespace["RecursiveAlias"]  # noqa: N806 - mirrors the type alias name under test
    else:
        RecursiveAlias = TypeAliasType("RecursiveAlias", int)  # noqa: N806 - mirrors the type alias name under test
        # typing_extensions.TypeAliasType rejects setattr; wire the cycle through the instance dict.
        RecursiveAlias.__dict__["__value__"] = RecursiveAlias

    with pytest.raises(
        TypeError, match=r"^Cannot unwrap recursive type alias RecursiveAlias\.$"
    ):
        get_type_hint.unwrap_type_hint(cast(TypeForm[object], RecursiveAlias))


@pytest.mark.parametrize("preserve_annotations", (False, True))
@pytest.mark.parametrize(
    ("type_hint", "expected"),
    (
        ("UnresolvedType", "UnresolvedType"),
        (ForwardRef("UnresolvedType"), ForwardRef("UnresolvedType")),
        (AdvancedChainedAlias, Annotated[str, "alias-metadata"]),
        (AdvancedMappingAlias, dict[str, float]),
        (AdvancedOptionalAlias, int | None),
        (AdvancedUnionAlias, int | str | None),
        (Annotated[int | None, "outer"], Annotated[int | None, "outer"]),
        (Any, Any),
        (Literal[1, 2], Literal[1, 2]),
        (None, None),
        (NotRequired[Annotated[str, "label"]], Annotated[str, "label"]),
        (NotRequired[int | None], int | None),
        (Required[int | None], int | None),
        (SupportedNewType, int),
        (int, int),
        (int | None, int | None),
        (list[AdvancedOptionalAlias], list[AdvancedOptionalAlias]),
        (list[Annotated[int | None, "inner"]], list[Annotated[int | None, "inner"]]),
    ),
)
def test_unwrap_type_hint_wrappers(
    type_hint: TypeForm[object],
    expected: TypeForm[object],
    *,
    preserve_annotations: bool,
) -> None:
    """Peel only outer wrappers and retain null branches, containers, and their metadata."""
    if not preserve_annotations and typing.get_origin(expected) is Annotated:
        expected = typing.get_args(expected)[0]

    assert (
        get_type_hint.unwrap_type_hint_wrappers(
            type_hint, preserve_annotations=preserve_annotations
        )
        == expected
    )


@pytest.mark.skipif(sys.version_info < (3, 12), reason="PEP 695 requires Python 3.12.")
def test_unwrap_type_hint_wrappers_pep695() -> None:
    """Native aliases peel through chains while nullable union members remain intact."""
    namespace: dict[str, Any] = {"Annotated": Annotated}
    exec(  # noqa: S102 - trusted inline fixture source for PEP 695 aliases
        "type Nullable = int | None\n"
        "type Labeled = Annotated[Nullable, 'label']\n"
        "type Chained = Labeled\n",
        namespace,
    )

    assert get_type_hint.unwrap_type_hint_wrappers(namespace["Nullable"]) == int | None
    assert get_type_hint.unwrap_type_hint_wrappers(namespace["Chained"]) == int | None
    preserved = get_type_hint.unwrap_type_hint_wrappers(
        namespace["Chained"], preserve_annotations=True
    )
    assert typing.get_origin(preserved) is Annotated
    assert typing.get_args(preserved) == (namespace["Nullable"], "label")
    assert is_type_hint.is_nullable_type_hint(namespace["Chained"]) is True


@pytest.mark.parametrize("preserve_annotations", (False, True))
def test_unwrap_type_hint_wrappers_preserves_union_members(
    *, preserve_annotations: bool
) -> None:
    """Union members retain annotations and aliases even when outer wrappers are removed."""
    union_hint = Annotated[str, "member"] | AdvancedOptionalAlias | None

    assert (
        get_type_hint.unwrap_type_hint_wrappers(
            cast(TypeForm[object], Required[union_hint]),
            preserve_annotations=preserve_annotations,
        )
        == union_hint
    )


@pytest.mark.parametrize("preserve_annotations", (False, True))
def test_unwrap_type_hint_wrappers_recursive(*, preserve_annotations: bool) -> None:
    """Direct alias cycles fail explicitly for both metadata preservation modes."""
    if sys.version_info >= (3, 12):
        namespace: dict[str, Any] = {}
        exec(  # noqa: S102 - trusted inline fixture source for recursive PEP 695 alias
            "type RecursiveAlias = RecursiveAlias", namespace
        )
        RecursiveAlias = namespace["RecursiveAlias"]  # noqa: N806 - mirrors the type alias name under test
    else:
        RecursiveAlias = TypeAliasType("RecursiveAlias", int)  # noqa: N806 - mirrors the type alias name under test
        RecursiveAlias.__dict__["__value__"] = RecursiveAlias

    with pytest.raises(
        TypeError, match=r"^Cannot unwrap recursive type alias RecursiveAlias\.$"
    ):
        get_type_hint.unwrap_type_hint_wrappers(
            cast(TypeForm[object], RecursiveAlias),
            preserve_annotations=preserve_annotations,
        )


@pytest.mark.parametrize(
    ("type_hint", "expected"),
    (
        (Annotated[Annotated[int | str | None, "inner"], "outer"], (int, str)),
        (Annotated[int | str, "nested"] | float | None, (int, str, float)),
        (Annotated[int, "first"] | Annotated[int, "second"], (int,)),
        (
            Annotated[type(None), "first"] | Annotated[type(None), "second"],
            (type(None),),
        ),
        (Annotated[type(None), "none"] | int, (int,)),
        (Any, (Any,)),
        (
            Literal[None, "a"],  # noqa: PYI061 - intentionally testing Literal[None, ...]
            (Literal[None, "a"],),  # noqa: PYI061 - intentionally testing Literal[None, ...]
        ),
        (None, (None,)),
        (SupportedNewType, (int,)),
        (SupportedNewType | int | str, (int, str)),
        (Union[None, int, str], (int, str)),  # noqa: UP007 - Cover legacy unions.
        (dict[str, int | None], (dict[str, int | None],)),
        (int, (int,)),
        (int | None, (int,)),
        (int | str, (int, str)),
        (int | str | None, (int, str)),
        (list[int | str], (list[int | str],)),
        (str | int | None, (str, int)),
        (tuple[int, str], (tuple[int, str],)),
        (type(None), (type(None),)),
    ),
)
def test_unwrap_type_hints(
    type_hint: TypeForm[object], expected: tuple[TypeForm[object], ...]
) -> None:
    """Unwrap and deduplicate union members in order without traversing container arguments."""
    assert get_type_hint.unwrap_type_hints(type_hint) == expected


@pytest.mark.parametrize(
    "case",
    SUPPORTED_DATACLASS_TYPE_CASES,
    ids=[case.field_name for case in SUPPORTED_DATACLASS_TYPE_CASES],
)
def test_unwrap_type_hints_supported_dataclass_registry(
    case: SupportedTypeCase,
) -> None:
    """Dataclass annotations use the same explicit possible-type expectations."""
    assert get_type_hint.unwrap_type_hints(case.python_type) == case.unwrapped_types


@pytest.mark.parametrize(
    "case",
    SUPPORTED_TYPE_CASES,
    ids=[case.field_name for case in SUPPORTED_TYPE_CASES],
)
def test_unwrap_type_hints_supported_registry(case: SupportedTypeCase) -> None:
    """Compare every supported annotation with its explicit tuple expectation."""
    assert get_type_hint.unwrap_type_hints(case.python_type) == case.unwrapped_types
