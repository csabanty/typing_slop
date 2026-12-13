"""Utilities to get values for enums and Literal choices."""

from __future__ import annotations

import sys
from enum import Enum
from logging import getLogger
from typing import get_args

from typing_slop import is_python_type

if sys.version_info >= (3, 15):
    from typing import (
        TypeForm,  # pragma: no cover - skip version-dependent import coverage so other versions aren't penalized
    )
else:
    from typing_extensions import (
        TypeForm,  # pragma: no cover - skip version-dependent import coverage so other versions aren't penalized
    )

_LOG = getLogger(__name__)


def get_enum_member_scalar_value(enum_member: Enum) -> str | bool | int | float:
    """Get a scalar value for one Enum member, e.g. Status.ACTIVE -> 'active'.

    Uses member.value when it is already a str, bool, int, or float. Object-valued
    members may expose a str display_name (e.g. a labeled value object).

    Args:
        enum_member: One Enum member instance.

    Returns:
        The scalar value used for constants or literals.

    Raises:
        TypeError: If enum_member is not an Enum member, or the value is not a
            supported scalar and has no display_name string.

    See Also:
        - [`get_enum_member_type_values`][typing_slop.get_type_value.get_enum_member_type_values]
        - [`get_enum_value_type`][typing_slop.get_python_type.get_enum_value_type]

    Examples:
        >>> from enum import Enum, IntEnum
        >>> from typing_slop import get_type_value

        >>> class Color(str, Enum):
        ...     RED = 'red'
        ...     BLUE = 'blue'

        >>> get_type_value.get_enum_member_scalar_value(Color.RED)
        'red'

        >>> class Priority(IntEnum):
        ...     LOW = 1
        ...     HIGH = 2

        >>> get_type_value.get_enum_member_scalar_value(Priority.HIGH)
        2

        >>> class Flag(Enum):
        ...     ON = True
        ...     OFF = False

        >>> get_type_value.get_enum_member_scalar_value(Flag.ON)
        True

        >>> class Label:
        ...     display_name = 'draft'

        >>> class DocumentState(Enum):
        ...     DRAFT = Label()

        >>> get_type_value.get_enum_member_scalar_value(DocumentState.DRAFT)
        'draft'

        >>> get_type_value.get_enum_member_scalar_value('draft')
        Traceback (most recent call last):
            ...
        TypeError: Expected an Enum member, got 'draft'.
    """
    _LOG.debug(
        "get_enum_member_scalar_value called.",
        extra={"enum_member": enum_member},
    )
    if not isinstance(enum_member, Enum):
        raise TypeError(f"Expected an Enum member, got {enum_member!r}.")

    value = enum_member.value
    if isinstance(value, str):
        return value

    if isinstance(value, bool):
        return value

    if isinstance(value, (int, float)):
        return value

    display_name = getattr(value, "display_name", None)
    if isinstance(display_name, str):
        return display_name

    raise TypeError(
        f"Enum member {enum_member!r} value {value!r} is not a str, bool, int, or float "
        "and has no display_name string."
    )


def get_enum_member_type_values(enum_type: type[Enum]) -> tuple[object, ...]:
    """Get enum values, e.g. a string enum with RED and BLUE becomes `('red', 'blue')`.

    Callers must already know enum_type is an unwrapped Enum class. Aliases are omitted, matching Enum iteration.

    Args:
        enum_type: The enum class.

    Returns:
        tuple[object, ...]: The Enum member values in definition order.

    Raises:
        TypeError: If enum_type is not an unwrapped Enum class.

    See Also:
        - [`get_enum_member_scalar_value`][typing_slop.get_type_value.get_enum_member_scalar_value]
        - [`get_enum_value_type`][typing_slop.get_python_type.get_enum_value_type]

    Examples:
        >>> from enum import Enum, IntEnum
        >>> from typing_slop import get_type_value

        >>> class Color(str, Enum):
        ...     RED = 'red'
        ...     BLUE = 'blue'

        >>> get_type_value.get_enum_member_type_values(Color)
        ('red', 'blue')

        >>> class Priority(IntEnum):
        ...     LOW = 1
        ...     HIGH = 2

        >>> get_type_value.get_enum_member_type_values(Priority)
        (1, 2)
    """
    _LOG.debug("get_enum_member_type_values called.", extra={"enum_type": enum_type})
    if not is_python_type.is_enum_type(enum_type):
        raise TypeError(f"Expected an unwrapped Enum class, got {enum_type!r}.")

    return tuple(member.value for member in enum_type)


def get_literal_type_values(literal_type_hint: TypeForm[object]) -> tuple[object, ...]:
    """Get the fixed choices, e.g. `Literal['draft', 'published']` becomes `('draft', 'published')`.

    Callers must already know literal_type_hint is an unwrapped Literal annotation.

    Args:
        literal_type_hint: A hint such as Literal['draft', 'published'].

    Returns:
        tuple[object, ...]: The Literal's fixed values in definition order.

    Raises:
        TypeError: If literal_type_hint is not an unwrapped Literal annotation.

    See Also:
        - [`get_literal_value_type`][typing_slop.get_python_type.get_literal_value_type]

    Examples:
        >>> from typing import Literal
        >>> from typing_slop import get_type_value

        >>> get_type_value.get_literal_type_values(Literal['a', 'b'])
        ('a', 'b')

        >>> get_type_value.get_literal_type_values(Literal[1, 2])
        (1, 2)
    """
    _LOG.debug(
        "get_literal_type_values called.",
        extra={"literal_type_hint": literal_type_hint},
    )
    if not is_python_type.is_literal_type(literal_type_hint):
        raise TypeError(
            f"Expected an unwrapped Literal type hint, got {literal_type_hint!r}."
        )

    return get_args(literal_type_hint)
