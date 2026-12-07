"""Utilities to get Python types for enum values, list items, and Literal choices."""

from __future__ import annotations

import sys
from enum import Enum
from logging import getLogger
from typing import cast

from pydantic import BaseModel

from typing_slop import get_type_hint, get_type_value, is_python_type, types

if sys.version_info >= (3, 15):
    from typing import (
        TypeForm,  # pragma: no cover - skip version-dependent import coverage so other versions aren't penalized
    )
else:
    from typing_extensions import (
        TypeForm,  # pragma: no cover - skip version-dependent import coverage so other versions aren't penalized
    )

_LOG = getLogger(__name__)


def get_collection_model_types(
    type_hint: TypeForm[object],
) -> tuple[types.TypingSlopModel, ...]:
    """Get Pydantic model, dataclass, or TypedDict classes inside list/set wrappers.

    Args:
        type_hint: A Pydantic model, dataclass, or TypedDict hint, optionally inside list/set-like collections.

    Returns:
        tuple[types.TypingSlopModel, ...]: All structured choices in declaration order, or () when any choice is not structured.

    Examples:
        >>> from typing_extensions import TypedDict
        >>> from typing_slop import get_python_type

        >>> class User(TypedDict):
        ...     name: str

        >>> get_python_type.get_collection_model_types(list[list[User]]) == (User,)
        True

        >>> get_python_type.get_collection_model_types(set[User]) == (User,)
        True

        >>> get_python_type.get_collection_model_types(list[int])
        ()
    """
    _LOG.debug("get_collection_model_types called.", extra={"type_hint": type_hint})
    unwrapped = get_type_hint.unwrap_type_hint(type_hint)
    if is_python_type.is_list_like_type(unwrapped):
        return get_collection_model_types(
            get_type_hint.get_list_like_type_hint(unwrapped)
        )

    if is_python_type.is_set_like_type(unwrapped):
        return get_collection_model_types(get_type_hint.get_set_type_hint(unwrapped))

    return get_model_types(unwrapped)


def get_enum_value_type(enum_type: type[Enum]) -> type[int] | type[str]:
    """Get the enum value type, e.g. an `IntEnum` with values `1` and `2` returns `int`.

    Callers must already know enum_type is an unwrapped Enum class.
    All-int enums map to int; everything else maps to str.

    Args:
        enum_type: The enum class.

    Returns:
        type[int] | type[str]: int for nonempty enums with only integer values (excluding bool); otherwise str.

    Raises:
        TypeError: If enum_type is not an unwrapped Enum class.

    See Also:
        - [`get_enum_member_type_values`][typing_slop.get_type_value.get_enum_member_type_values]

    Examples:
        >>> from enum import Enum, IntEnum
        >>> from typing_slop import get_python_type

        >>> class Priority(IntEnum):
        ...     LOW = 1
        ...     HIGH = 2

        >>> get_python_type.get_enum_value_type(Priority)
        <class 'int'>

        >>> class Color(str, Enum):
        ...     RED = 'red'
        ...     BLUE = 'blue'

        >>> get_python_type.get_enum_value_type(Color)
        <class 'str'>
    """
    _LOG.debug("get_enum_value_type called.", extra={"enum_type": enum_type})
    values = get_type_value.get_enum_member_type_values(enum_type)
    if values and all(
        isinstance(value, int) and not isinstance(value, bool) for value in values
    ):
        return int
    return str


def get_list_like_model_type(
    list_like_type_hint: TypeForm[object],
) -> types.TypingSlopModel | None:
    """Get a Pydantic model, dataclass, or TypedDict from a list-like hint.

    Args:
        list_like_type_hint: A list, deque, Iterable, MutableSequence, or Sequence hint; Annotated, NewType, and optional forms are accepted.

    Returns:
        types.TypingSlopModel | None: The item's Pydantic model, dataclass, or TypedDict class; None for other items, including RootModel and unions of structured classes.

    Raises:
        TypeError: If list_like_type_hint has the wrong annotation shape or argument count.

    See Also:
        - [`get_list_like_pydantic_model_type`][typing_slop.get_python_type.get_list_like_pydantic_model_type]
        - [`get_list_like_type_hint`][typing_slop.get_type_hint.get_list_like_type_hint]
        - [`get_set_type_hint`][typing_slop.get_type_hint.get_set_type_hint]

    Examples:
        >>> from collections import deque
        >>> from dataclasses import dataclass
        >>> from pydantic import BaseModel
        >>> from typing_extensions import TypedDict
        >>> from typing_slop import get_python_type

        >>> class SomeModel(BaseModel):
        ...     value: str

        >>> @dataclass(frozen=True, kw_only=True, slots=True)
        ... class SomeDataclass:
        ...     value: str

        >>> get_python_type.get_list_like_model_type(list[SomeModel]) is SomeModel
        True

        >>> get_python_type.get_list_like_model_type(list[SomeDataclass]) is SomeDataclass
        True

        >>> class SomeTypedDict(TypedDict):
        ...     value: str

        >>> get_python_type.get_list_like_model_type(list[SomeTypedDict]) is SomeTypedDict
        True

        >>> get_python_type.get_list_like_model_type(deque[SomeModel] | None) is SomeModel
        True

        >>> get_python_type.get_list_like_model_type(list[str]) is None
        True

        >>> get_python_type.get_list_like_model_type(list[int]) is None
        True

        >>> get_python_type.get_list_like_model_type(list) is None
        True
    """
    _LOG.debug(
        "get_list_like_model_type called.",
        extra={"list_like_type_hint": list_like_type_hint},
    )

    unwrapped_type_hint = get_type_hint.unwrap_type_hint(list_like_type_hint)
    element_type_hint = get_type_hint.unwrap_type_hint(
        get_type_hint.get_list_like_type_hint(unwrapped_type_hint)
    )

    if is_python_type.is_model_type(element_type_hint):
        _LOG.debug(
            "get_list_like_model_type returned element model.",
            extra={
                "list_like_type_hint": list_like_type_hint,
                "result": element_type_hint,
            },
        )
        return cast(types.TypingSlopModel, element_type_hint)

    _LOG.debug(
        "get_list_like_model_type returned None (element not expandable).",
        extra={
            "list_like_type_hint": list_like_type_hint,
            "element_type_hint": element_type_hint,
        },
    )
    return None


def get_list_like_pydantic_model_type(
    list_like_type_hint: TypeForm[object],
) -> type[BaseModel] | None:
    """Get a Pydantic model from a list-like hint, e.g. `list[User]` becomes `User`.

    Args:
        list_like_type_hint: A list, deque, Iterable, MutableSequence, or Sequence hint; Annotated, NewType, and optional forms are accepted.

    Returns:
        type[BaseModel] | None: The item's BaseModel class, including RootModel; None for other items, including dataclasses.

    Raises:
        TypeError: If list_like_type_hint has the wrong annotation shape or argument count.

    See Also:
        - [`get_list_like_model_type`][typing_slop.get_python_type.get_list_like_model_type]
        - [`get_list_like_type_hint`][typing_slop.get_type_hint.get_list_like_type_hint]
        - [`get_set_type_hint`][typing_slop.get_type_hint.get_set_type_hint]

    Examples:
        >>> from collections import deque
        >>> from collections.abc import Iterable
        >>> from typing import Annotated
        >>> from pydantic import BaseModel
        >>> from typing_slop import get_python_type

        >>> class SomeModel(BaseModel):
        ...     value: str

        >>> get_python_type.get_list_like_pydantic_model_type(list[SomeModel]) is SomeModel
        True

        >>> get_python_type.get_list_like_pydantic_model_type(deque[SomeModel] | None) is SomeModel
        True

        >>> get_python_type.get_list_like_pydantic_model_type(Iterable[SomeModel]) is SomeModel
        True

        >>> get_python_type.get_list_like_pydantic_model_type(
        ...     Annotated[list[SomeModel], 'x']
        ... ) is SomeModel
        True

        >>> get_python_type.get_list_like_pydantic_model_type(
        ...     list[Annotated[SomeModel, 'x']]
        ... ) is SomeModel
        True

        >>> get_python_type.get_list_like_pydantic_model_type(list[SomeModel | None]) is SomeModel
        True

        >>> get_python_type.get_list_like_pydantic_model_type(list[str]) is None
        True

        >>> get_python_type.get_list_like_pydantic_model_type(list[int]) is None
        True

        >>> get_python_type.get_list_like_pydantic_model_type(list[dict[str, SomeModel]]) is None
        True

        >>> get_python_type.get_list_like_pydantic_model_type(list) is None
        True
    """
    _LOG.debug(
        "get_list_like_pydantic_model_type called.",
        extra={"list_like_type_hint": list_like_type_hint},
    )

    unwrapped_type_hint = get_type_hint.unwrap_type_hint(list_like_type_hint)
    element_type_hint = get_type_hint.unwrap_type_hint(
        get_type_hint.get_list_like_type_hint(unwrapped_type_hint)
    )

    # Keep the historical BaseModel subclass check (including RootModel) rather than
    # is_pydantic_model_type, which excludes RootModel for nested-object expansion.
    # Catch TypeError for non-classes (GenericAlias/unions) instead of gating on isinstance.
    try:
        is_base_model = issubclass(element_type_hint, BaseModel)  # type: ignore[arg-type]
    except TypeError:
        is_base_model = False

    if not is_base_model:
        _LOG.debug(
            "get_list_like_pydantic_model_type returned None (element is not a BaseModel).",
            extra={
                "list_like_type_hint": list_like_type_hint,
                "element_type_hint": element_type_hint,
            },
        )
        return None

    _LOG.debug(
        "get_list_like_pydantic_model_type returned element model.",
        extra={"list_like_type_hint": list_like_type_hint, "result": element_type_hint},
    )
    return cast(type[BaseModel], element_type_hint)


def get_literal_value_type(
    literal_type_hint: TypeForm[object],
) -> type[int] | type[str]:
    """Get the value type of a Literal hint, e.g. `Literal[1, 2]` becomes `int`.

    Callers must already know literal_type_hint is an unwrapped Literal annotation.
    All-int literals map to int; everything else maps to str.

    Args:
        literal_type_hint: A hint such as Literal[1, 2].

    Returns:
        type[int] | type[str]: int for nonempty literals with only integer values (excluding bool); otherwise str.

    Raises:
        TypeError: If literal_type_hint is not an unwrapped Literal annotation.

    See Also:
        - [`get_literal_type_values`][typing_slop.get_type_value.get_literal_type_values]

    Examples:
        >>> from typing import Literal
        >>> from typing_slop import get_python_type

        >>> get_python_type.get_literal_value_type(Literal[1, 2])
        <class 'int'>

        >>> get_python_type.get_literal_value_type(Literal['a', 'b'])
        <class 'str'>
    """
    _LOG.debug(
        "get_literal_value_type called.", extra={"literal_type_hint": literal_type_hint}
    )
    values = get_type_value.get_literal_type_values(literal_type_hint)
    if values and all(
        isinstance(value, int) and not isinstance(value, bool) for value in values
    ):
        return int
    return str


def get_model_types(type_hint: TypeForm[object]) -> tuple[types.TypingSlopModel, ...]:
    """Get Pydantic model, dataclass, or TypedDict classes from a wrapped hint or union.

    Args:
        type_hint: A Pydantic model, dataclass, TypedDict, or union of these types.

    Returns:
        tuple[types.TypingSlopModel, ...]: Unique choices in declaration order; () if any choice is not a Pydantic model, dataclass, or TypedDict.

    Examples:
        >>> from dataclasses import dataclass
        >>> from typing import Annotated
        >>> from pydantic import BaseModel
        >>> from typing_extensions import TypedDict
        >>> from typing_slop import get_python_type

        >>> class Cat(TypedDict):
        ...     meows: bool

        >>> class Dog(BaseModel):
        ...     barks: bool

        >>> @dataclass(frozen=True, kw_only=True, slots=True)
        ... class Bird:
        ...     sings: bool

        >>> get_python_type.get_model_types(Cat | Dog) == (Cat, Dog)
        True

        >>> get_python_type.get_model_types(Annotated[Bird | None, 'pet']) == (Bird,)
        True

        >>> get_python_type.get_model_types(Cat | str)
        ()

        >>> get_python_type.get_model_types(list[Cat])
        ()
    """
    _LOG.debug("get_model_types called.", extra={"type_hint": type_hint})
    members = get_type_hint.unwrap_type_hints(type_hint)
    if all(is_python_type.is_model_type(member) for member in members):
        return cast(tuple[types.TypingSlopModel, ...], members)

    return ()
