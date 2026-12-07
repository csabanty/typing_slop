"""Readable names for the Pydantic model, dataclass, and TypedDict classes supported by typing_slop."""

from __future__ import annotations

import sys
from typing import Final, Protocol, TypeAlias

from pydantic import BaseModel
from typing_extensions import TypeAliasType

# Backported and native alias instances can coexist on Python 3.12+, so recognize both runtime classes.
if (
    sys.version_info >= (3, 12)
):  # pragma: no cover - skip version-dependent branch coverage so other versions aren't penalized
    from typing import TypeAliasType as _NativeTypeAliasType

    TYPING_SLOP_TYPE_ALIAS_TYPES: Final[tuple[type, ...]] = (
        TypeAliasType,
        _NativeTypeAliasType,
    )
else:  # pragma: no cover - skip version-dependent branch coverage so other versions aren't penalized
    TYPING_SLOP_TYPE_ALIAS_TYPES: Final[tuple[type, ...]] = (TypeAliasType,)


class DataclassShape(Protocol):
    """Documentation-only (to avoid copying dataclass internals) shape for standard and Pydantic dataclasses.

    Dataclasses do not need to inherit this class. Inspection helpers validate them at runtime.
    """


class TypedDictShape(Protocol):
    """Documentation-only (to avoid copying TypedDict internals) shape for TypedDict classes.

    TypedDicts do not need to inherit this class. Inspection helpers validate them at runtime.
    """


# Keep TypeAlias for Python 3.10+ library support.
TypingSlopModel: TypeAlias = (
    type[BaseModel] | type[DataclassShape] | type[TypedDictShape]
)
