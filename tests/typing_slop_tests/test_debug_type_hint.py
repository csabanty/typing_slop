"""Tests for typing_slop.debug_type_hint."""

from __future__ import annotations

import sys
from datetime import date, datetime
from typing import Annotated

import pytest

if sys.version_info >= (3, 15):
    from typing import TypeForm
else:
    from typing_extensions import TypeForm

from typing_slop import debug_type_hint
from typing_slop_fixtures import SUPPORTED_TYPE_CASES, SupportedTypeCase


def test_collect_type_debug_info_for_annotated_union() -> None:
    """collect_type_debug_info should capture origin/args for Annotated unions."""
    type_hint: TypeForm[object] = Annotated[int | None, "x"]
    info = debug_type_hint.collect_type_debug_info(type_hint)

    assert info["isinstance_type"] is False
    assert info["compare_types"] == {}
    assert "Annotated" in info["typing_origin_repr"]
    # Python 3.10 may normalize Annotated[int | None, ...] args to typing.Optional[int].
    assert info["typing_args_repr"][0] in (repr(int | None), "typing.Optional[int]")
    assert info["typing_args_repr"][1] == repr("x")
    assert info["value_type_name"] == "typing._AnnotatedAlias"


def test_collect_type_debug_info_includes_compare_types() -> None:
    """collect_type_debug_info should report identity and subclass checks vs compare_types."""
    info = debug_type_hint.collect_type_debug_info(date, compare_types=(date, datetime))

    assert info["isinstance_type"] is True
    assert info["value_id"] == id(date)
    assert info["typing_origin_repr"] == repr(None)
    assert info["typing_args_repr"] == []

    assert info["compare_types"]["datetime.date"] == {
        "compare_id": id(date),
        "eq": True,
        "is": True,
        "isinstance": False,
        "issubclass": True,
    }
    assert info["compare_types"]["datetime.datetime"]["is"] is False
    assert info["compare_types"]["datetime.datetime"]["issubclass"] is False
    assert info["compare_types"]["issubclass_any"] is True


def test_collect_type_debug_info_sketchy_non_class_value() -> None:
    """Non-class values should not blow up issubclass compares; labels stay readable."""
    info = debug_type_hint.collect_type_debug_info(int | None, compare_types=(date,))

    assert info["isinstance_type"] is False
    assert info["compare_types"]["datetime.date"] == {
        "compare_id": id(date),
        "eq": False,
        "is": False,
        "isinstance": False,
        "issubclass": False,
    }
    # Python 3.15+ may report typing.Union instead of types.UnionType for int | None.
    assert info["value_type_name"] in ("types.UnionType", "typing.Union")


@pytest.mark.parametrize(
    "case", SUPPORTED_TYPE_CASES, ids=[case.field_name for case in SUPPORTED_TYPE_CASES]
)
def test_collect_type_debug_info_supported_registry(case: SupportedTypeCase) -> None:
    """Every supported annotation should be inspectable without constructing a value."""
    hint = case.python_type
    info = debug_type_hint.collect_type_debug_info(hint)

    assert {
        key: info[key]
        for key in ("value_id", "value_repr", "value_str", "compare_types")
    } == {
        "value_id": id(hint),
        "value_repr": repr(hint),
        "value_str": str(hint),
        "compare_types": {},
    }


def test_type_name_falls_back_to_repr_without_qualname() -> None:
    """Debug naming should survive objects that lack __module__/__qualname__."""
    nameless = object()
    assert debug_type_hint._type_name(nameless) == repr(nameless)
