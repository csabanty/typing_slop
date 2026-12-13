"""Utilities to get type hints from collections, Pydantic models, and complex annotations."""

from __future__ import annotations

import sys
from collections import Counter
from collections.abc import Mapping
from logging import getLogger
from types import MappingProxyType, UnionType
from typing import (
    Annotated,
    Any,
    Literal,
    NewType,
    Union,
    cast,
    get_args,
    get_origin,
    get_type_hints,
)

from pydantic import BaseModel
from typing_extensions import NotRequired, Required, Self, TypeAliasType

from typing_slop import is_python_type, types

if sys.version_info >= (3, 15):
    from typing import (
        TypeForm,  # pragma: no cover - skip version-dependent import coverage so other versions aren't penalized
    )
else:
    from typing_extensions import (
        TypeForm,  # pragma: no cover - skip version-dependent import coverage so other versions aren't penalized
    )

_LOG = getLogger(__name__)


def get_list_like_type_hint(
    list_like_type_hint: TypeForm[object],
) -> TypeForm[object]:
    """Get the item hint, e.g. `list[str]` becomes `str`.

    Callers must already know list_like_type_hint is list-like.
    Covers list, deque, Iterable, MutableSequence, and Sequence. Bare forms with
    no args default to Any.

    Args:
        list_like_type_hint: A list, deque, Iterable, MutableSequence, or Sequence hint, e.g. list[str].

    Returns:
        TypeForm[object]: The element type, or typing.Any when args are missing.

    Raises:
        TypeError: If list_like_type_hint has the wrong annotation shape or argument count.

    See Also:
        - [`get_list_like_model_type`][typing_slop.get_python_type.get_list_like_model_type]
        - [`get_list_like_pydantic_model_type`][typing_slop.get_python_type.get_list_like_pydantic_model_type]
        - [`get_set_type_hint`][typing_slop.get_type_hint.get_set_type_hint]

    Examples:
        >>> from collections import deque
        >>> from collections.abc import Iterable, MutableSequence, Sequence
        >>> from typing_slop import get_type_hint

        >>> get_type_hint.get_list_like_type_hint(list[str])
        <class 'str'>

        >>> get_type_hint.get_list_like_type_hint(deque[int | None])
        int | None

        >>> get_type_hint.get_list_like_type_hint(Iterable[str])
        <class 'str'>

        >>> get_type_hint.get_list_like_type_hint(MutableSequence[bool])
        <class 'bool'>

        >>> get_type_hint.get_list_like_type_hint(Sequence[str])
        <class 'str'>

        >>> get_type_hint.get_list_like_type_hint(list)
        typing.Any
    """
    _LOG.debug(
        "get_list_like_type_hint called.",
        extra={"list_like_type_hint": list_like_type_hint},
    )
    args = get_args(list_like_type_hint)
    list_like_origin = get_origin(list_like_type_hint) or list_like_type_hint
    if (
        not isinstance(list_like_origin, type)
        or not is_python_type.is_list_like_type(list_like_origin)
        or len(args) > 1
    ):
        raise TypeError(
            f"Expected an unwrapped list-like type hint with zero or one argument, got {list_like_type_hint!r}."
        )

    return cast(TypeForm[object], args[0]) if args else Any


def get_mapping_key_type_hint(mapping_type_hint: TypeForm[object]) -> TypeForm[object]:
    """Get the key hint, e.g. `dict[str, int]` becomes `str`.

    Callers must already know mapping_type_hint is dict-like.
    Missing args default to str.

    Args:
        mapping_type_hint: A dict, Mapping, or mapping subclass hint, e.g. dict[str, int] or Counter[str].

    Returns:
        TypeForm[object]: The key type, or str when args are missing.

    Raises:
        TypeError: If mapping_type_hint has the wrong annotation shape or argument count.

    See Also:
        - [`get_mapping_value_type_hint`][typing_slop.get_type_hint.get_mapping_value_type_hint]

    Examples:
        >>> from collections.abc import Mapping
        >>> from typing_slop import get_type_hint

        >>> get_type_hint.get_mapping_key_type_hint(dict[str, int])
        <class 'str'>

        >>> get_type_hint.get_mapping_key_type_hint(Mapping[int, float])
        <class 'int'>

        >>> get_type_hint.get_mapping_key_type_hint(dict)
        <class 'str'>
    """
    _LOG.debug(
        "get_mapping_key_type_hint called.",
        extra={"mapping_type_hint": mapping_type_hint},
    )
    args = _get_mapping_type_hint_args(mapping_type_hint)
    return cast(TypeForm[object], args[0]) if args else str


def get_mapping_value_type_hint(
    mapping_type_hint: TypeForm[object],
) -> TypeForm[object]:
    """Get the value hint, e.g. `dict[str, int]` becomes `int`.

    Callers must already know mapping_type_hint is dict-like.
    Missing args default to Any.

    Args:
        mapping_type_hint: A dict, Mapping, or mapping subclass hint, e.g. dict[str, int] or Counter[str].

    Returns:
        TypeForm[object]: The value type, or typing.Any when args are missing.

    Raises:
        TypeError: If mapping_type_hint has the wrong annotation shape or argument count.

    See Also:
        - [`get_mapping_key_type_hint`][typing_slop.get_type_hint.get_mapping_key_type_hint]

    Examples:
        >>> from collections.abc import Mapping
        >>> from typing_slop import get_type_hint

        >>> get_type_hint.get_mapping_value_type_hint(dict[str, int])
        <class 'int'>

        >>> get_type_hint.get_mapping_value_type_hint(Mapping[str, float])
        <class 'float'>

        >>> get_type_hint.get_mapping_value_type_hint(dict)
        typing.Any
    """
    _LOG.debug(
        "get_mapping_value_type_hint called.",
        extra={"mapping_type_hint": mapping_type_hint},
    )
    args = _get_mapping_type_hint_args(mapping_type_hint)
    return cast(TypeForm[object], args[1]) if len(args) > 1 else Any


def get_model_field_type_hints(
    model_class: types.TypingSlopModel,
) -> Mapping[str, TypeForm[object]]:
    """Get declared Pydantic model, dataclass, or TypedDict field hints.

    Args:
        model_class: A Pydantic BaseModel subclass, dataclass class, or TypedDict class.

    Returns:
        Mapping[str, TypeForm[object]]: Field name to resolved annotation.

    Raises:
        TypeError: If model_class is not a Pydantic model, dataclass, or TypedDict class.
        NameError: If a field annotation contains an unresolved forward reference.

    Examples:
        >>> from dataclasses import dataclass
        >>> from pprint import pprint
        >>> from typing import Annotated
        >>> from pydantic import BaseModel
        >>> from typing_extensions import NotRequired, TypedDict
        >>> from typing_slop import get_type_hint

        >>> class Example(BaseModel):
        ...     count: int | None = None
        ...     labeled: Annotated[str, 'label']
        ...     tags: list[str]

        >>> pprint(dict(get_type_hint.get_model_field_type_hints(Example)))
        {'count': int | None,
         'labeled': typing.Annotated[str, 'label'],
         'tags': list[str]}

        >>> @dataclass(frozen=True, kw_only=True, slots=True)
        ... class ExampleDataclass:
        ...     value: str

        >>> pprint(dict(get_type_hint.get_model_field_type_hints(ExampleDataclass)))
        {'value': <class 'str'>}

        >>> class User(TypedDict):
        ...     age: NotRequired[int]
        ...     name: str

        >>> get_type_hint.get_model_field_type_hints(User)['name'] is str
        True

        >>> get_type_hint.get_model_field_type_hints(User)['age'] == NotRequired[int]
        True
    """
    _LOG.debug(
        "get_model_field_type_hints called.",
        extra={"model_class": model_class},
    )
    if not (
        isinstance(model_class, type)
        and get_origin(model_class) is None
        and (
            issubclass(model_class, BaseModel)
            or is_python_type.is_dataclass_type(model_class)
            or is_python_type.is_typed_dict_type(model_class)
        )
    ):
        raise TypeError(
            f"Expected a Pydantic model, dataclass, or TypedDict class, got {model_class!r}."
        )

    module_globals: dict[str, Any] = {}

    # Walk every class in the inheritance chain and collect that class's module globals.
    #
    # Why: a subclass often lives in a different file than its parent. If the parent
    # annotates a field with a name defined only in the parent's module (e.g. a local
    # type alias), resolving the child's hints needs the parent's module dict too.
    #
    # e.g. parent.py defines MyAlias = Annotated[str, 'x'] and class Parent with label: MyAlias.
    # child.py does class Child(Parent).
    # Without merging parent.py's globals, get_type_hints(Child) can fail to resolve MyAlias.
    #
    # Example walk for User:
    # INFO     ... get_model_field_type_hints called. | data={"model_class": "<class '...User'>"}
    # INFO     ... model_class visiting cls. | data={..., "module_class_mro_cls": "<class '...User'>"}
    # INFO     ... model_class visiting cls. | data={..., "module_class_mro_cls": "<class '...PersonBase'>"}
    # INFO     ... model_class visiting cls. | data={..., "module_class_mro_cls": "<class 'pydantic.main.BaseModel'>"}
    # INFO     ... model_class visiting cls. | data={..., "module_class_mro_cls": "<class 'abc.ABC'>"}
    # INFO     ... model_class visiting cls. | data={..., "module_class_mro_cls": "<class 'object'>"}
    # INFO     ... module_globals assembled. | data={..., "module_globals": REDACTED_TOO_MUCH_DATA }
    for cls in model_class.mro():
        _LOG.debug(
            "model_class visiting cls.",
            extra={"model_class": model_class, "module_class_mro_cls": cls},
        )
        mod = sys.modules.get(cls.__module__)
        # Skip MRO entries whose __module__ is absent from sys.modules (dynamically built classes).
        if mod is not None:
            module_globals.update(vars(mod))

    _LOG.debug(
        "module_globals assembled.",
        extra={"model_class": model_class, "module_globals": module_globals},
    )

    # Pass the same merged dict as both globalns and localns so names from parent
    # modules and string forward refs (e.g. "User") resolve consistently.
    field_type_hints_dict = get_type_hints(
        model_class,
        globalns=module_globals,
        localns=module_globals,
        # keep include_extras=True so Annotated metadata like BeforeValidator(...) and Field(...)
        # are preserved for downstream inspection.
        include_extras=True,
    )

    _LOG.debug(
        "field_type_hints_dict assembled.",
        extra={
            "model_class": model_class,
            "field_type_hints_dict": field_type_hints_dict,
        },
    )

    if issubclass(model_class, BaseModel):
        # Computed properties have no class annotation, e.g. User.full_name's str return lives in model_computed_fields.
        field_type_hints_dict.update(
            (name, field.return_type)
            for name, field in model_class.model_computed_fields.items()
        )

    return MappingProxyType(
        {
            name: _resolve_self_type_hint(hint, model_class)
            for name, hint in field_type_hints_dict.items()
        }
    )


def get_set_type_hint(set_like_type_hint: TypeForm[object]) -> TypeForm[object]:
    """Get the item hint, e.g. `set[int]` becomes `int`.

    Callers must already know set_like_type_hint is a set, frozenset, or collections.abc.Set.
    Bare set-like annotations with no args default to Any.

    Args:
        set_like_type_hint: A set, frozenset, or collections.abc.Set hint, e.g. set[int].

    Returns:
        TypeForm[object]: The element type, or typing.Any when args are missing.

    Raises:
        TypeError: If set_like_type_hint has the wrong annotation shape or argument count.

    See Also:
        - [`get_list_like_model_type`][typing_slop.get_python_type.get_list_like_model_type]
        - [`get_list_like_pydantic_model_type`][typing_slop.get_python_type.get_list_like_pydantic_model_type]
        - [`get_list_like_type_hint`][typing_slop.get_type_hint.get_list_like_type_hint]

    Examples:
        >>> from typing_slop import get_type_hint

        >>> get_type_hint.get_set_type_hint(set[int])
        <class 'int'>

        >>> get_type_hint.get_set_type_hint(frozenset[str])
        <class 'str'>

        >>> get_type_hint.get_set_type_hint(set)
        typing.Any
    """
    _LOG.debug(
        "get_set_type_hint called.",
        extra={"set_like_type_hint": set_like_type_hint},
    )
    args = get_args(set_like_type_hint)
    if not is_python_type.is_set_like_type(set_like_type_hint) or len(args) > 1:
        raise TypeError(
            f"Expected an unwrapped set-like type hint with zero or one argument, got {set_like_type_hint!r}."
        )

    return cast(TypeForm[object], args[0]) if args else Any


def get_type_hint_metadata(
    type_hint: TypeForm[object], *, recursive: bool = False
) -> tuple[object, ...]:
    """Get Annotated metadata without confusing a container's metadata with its elements' metadata.

    Args:
        type_hint: The annotation to inspect.
        recursive: Include metadata inside collection arguments when True. Otherwise,
            inspect only Annotated, optional/union, NewType, TypeAliasType, and Required/NotRequired wrappers.

    Returns:
        tuple[object, ...]: Metadata in outer-to-inner annotation order.

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import get_type_hint

        >>> hint = Annotated[list[Annotated[str, 'element']], 'field']

        >>> get_type_hint.get_type_hint_metadata(hint)
        ('field',)

        >>> get_type_hint.get_type_hint_metadata(hint, recursive=True)
        ('field', 'element')

        >>> get_type_hint.get_type_hint_metadata(Annotated[str, 'field'] | None)
        ('field',)
    """
    _LOG.debug(
        "get_type_hint_metadata called.",
        extra={"type_hint": type_hint, "recursive": recursive},
    )
    if isinstance(cast(object, type_hint), NewType):
        return get_type_hint_metadata(
            cast(TypeForm[object], cast(NewType, type_hint).__supertype__),
            recursive=recursive,
        )

    if isinstance(cast(object, type_hint), types.TYPING_SLOP_TYPE_ALIAS_TYPES):
        return get_type_hint_metadata(
            cast(TypeAliasType, type_hint).__value__, recursive=recursive
        )

    origin = get_origin(type_hint)
    args = get_args(type_hint)
    if origin is Annotated:
        return (*args[1:], *get_type_hint_metadata(args[0], recursive=recursive))

    if recursive or origin in (NotRequired, Required, Union, UnionType):
        return tuple(
            metadata
            for arg in args
            for metadata in get_type_hint_metadata(arg, recursive=recursive)
        )

    return ()


def unwrap_type_hint(type_hint: TypeForm[object]) -> TypeForm[object]:
    """Remove metadata, key-presence, alias, and nullable wrappers from a type hint.

    Args:
        type_hint: The type hint to unwrap.

    Returns:
        TypeForm[object]: The annotation after peeling Annotated, Required, NotRequired, NewType, and TypeAliasType wrappers and removing None from unions.
            All remaining union members are preserved. Containers and non-optional unions are returned intact.

    See Also:
        - [`unwrap_type_hint_wrappers`][typing_slop.get_type_hint.unwrap_type_hint_wrappers]
        - [`unwrap_type_hints`][typing_slop.get_type_hint.unwrap_type_hints]

    Examples:
        >>> from typing import Annotated, Union
        >>> from typing_extensions import NotRequired, Required
        >>> from typing_slop import get_type_hint

        >>> get_type_hint.unwrap_type_hint(int)
        <class 'int'>

        >>> get_type_hint.unwrap_type_hint(int | None)
        <class 'int'>

        >>> get_type_hint.unwrap_type_hint(None | str)
        <class 'str'>

        >>> get_type_hint.unwrap_type_hint(int | str | None) == int | str
        True

        >>> get_type_hint.unwrap_type_hint(Annotated[str, 'x'])
        <class 'str'>

        >>> get_type_hint.unwrap_type_hint(Annotated[int | None, 'x'])
        <class 'int'>

        >>> get_type_hint.unwrap_type_hint(Annotated[list[str] | None, 'x'])
        list[str]

        >>> get_type_hint.unwrap_type_hint(list[str] | None)
        list[str]

        >>> get_type_hint.unwrap_type_hint(list[str])
        list[str]

        >>> get_type_hint.unwrap_type_hint(dict[str, int])
        dict[str, int]

        >>> get_type_hint.unwrap_type_hint(Union[int, str])  # no None; leave intact
        typing.Union[int, str]

        >>> get_type_hint.unwrap_type_hint(NotRequired[Annotated[str | None, 'name']]) is str
        True

        >>> get_type_hint.unwrap_type_hint(Required[int]) is int
        True
    """
    _LOG.debug("unwrap_type_hint called.", extra={"type_hint": type_hint})

    unwrapped_type_hint: TypeForm[object] = type_hint
    seen_aliases: set[TypeAliasType] = set()
    while True:
        # PEP 695 aliases are runtime objects, e.g. type UserId = str stores str in UserId.__value__.
        # Cast to object because type checkers distinguish these objects from the type expressions they describe.
        if isinstance(
            cast(object, unwrapped_type_hint), types.TYPING_SLOP_TYPE_ALIAS_TYPES
        ):
            alias = cast(TypeAliasType, unwrapped_type_hint)
            if alias in seen_aliases:
                raise TypeError(f"Cannot unwrap recursive type alias {alias!r}.")

            seen_aliases.add(alias)
            unwrapped_type_hint = alias.__value__
            _LOG.debug(
                "unwrap_type_hint set a new unwrapped_type_hint (TypeAliasType case).",
                extra={
                    "type_hint": type_hint,
                    "unwrapped_type_hint": unwrapped_type_hint,
                },
            )
            continue

        origin = get_origin(unwrapped_type_hint)
        _LOG.debug(
            "unwrap_type_hint called get_origin.",
            extra={"type_hint": type_hint, "origin": origin},
        )
        if origin is None:
            # NewType('UserId', int) is a named alias; peel to the underlying type.
            # e.g. UserId -> int
            # Type checkers distinguish NewType's runtime wrapper from the type expression it represents.
            new_type_maybe = cast(object, unwrapped_type_hint)
            if isinstance(new_type_maybe, NewType):
                # NewType.__supertype__ is typed as type | NewType; peel keeps a TypeForm.
                unwrapped_type_hint = cast(
                    TypeForm[object], new_type_maybe.__supertype__
                )
                _LOG.debug(
                    "unwrap_type_hint set a new unwrapped_type_hint (NewType case).",
                    extra={
                        "type_hint": type_hint,
                        "unwrapped_type_hint": unwrapped_type_hint,
                    },
                )
                continue

            # Nothing left to unwrap — a plain class or type.
            # e.g. int, date, or class User(BaseModel): ...
            _LOG.debug(
                "unwrap_type_hint returned unwrapped_type_hint (NoneType origin case).",
                extra={
                    "type_hint": type_hint,
                    "unwrapped_type_hint": unwrapped_type_hint,
                },
            )
            return unwrapped_type_hint

        args = list(get_args(unwrapped_type_hint))
        _LOG.debug(
            "unwrap_type_hint unwrapped args.",
            extra={"type_hint": type_hint, "call_args": args},
        )

        # Drop None from optional unions, then keep unwrapping whatever remains.
        # e.g. int | None -> int
        # e.g. Annotated[str, 'x'] | None -> Annotated[str, 'x'] (next loop peels Annotated)
        # e.g. int | str | None -> int | str
        if origin in (Union, UnionType) and any(arg is type(None) for arg in args):
            non_none = tuple(arg for arg in args if arg is not type(None))
            # Build Union dynamically to preserve annotated members and forward references.
            unwrapped_type_hint = (
                non_none[0] if len(non_none) == 1 else cast(Any, Union)[non_none]
            )
            _LOG.debug(
                "unwrap_type_hint set a new unwrapped_type_hint (NoneType case).",
                extra={
                    "type_hint": type_hint,
                    "unwrapped_type_hint": unwrapped_type_hint,
                },
            )
            continue

        # Peel metadata and TypedDict key-presence wrappers down to their value type.
        # e.g. Annotated[int, BeforeValidator(...), Field(ge=0)] -> int
        if origin in (Annotated, NotRequired, Required):
            unwrapped_type_hint = args[0] if args else unwrapped_type_hint
            _LOG.debug(
                "unwrap_type_hint set a new unwrapped_type_hint (Annotated case).",
                extra={
                    "type_hint": type_hint,
                    "unwrapped_type_hint": unwrapped_type_hint,
                },
            )
            continue

        # Stop for containers and non-optional unions — return them as-is.
        # e.g. list[str] -> list[str]; dict[str, int] -> dict[str, int]
        # e.g. Union[int, str] -> Union[int, str] (no None to drop)
        _LOG.debug(
            "unwrap_type_hint returned unwrapped_type_hint (end case).",
            extra={"type_hint": type_hint, "unwrapped_type_hint": unwrapped_type_hint},
        )
        return unwrapped_type_hint


def unwrap_type_hint_wrappers(
    type_hint: TypeForm[object], *, preserve_annotations: bool = False
) -> TypeForm[object]:
    """Peel aliases, requiredness, and metadata without removing nullable union members.

    Unlike unwrap_type_hint, this helper keeps None in unions so callers can inspect value nullability before converting a type.
    Container element hints and union member hints are returned unchanged.

    Args:
        type_hint: The type hint to unwrap.
        preserve_annotations: Stop at Annotated so callers can inspect its metadata.

    Returns:
        TypeForm[object]: The value hint after removing outer wrappers. An Annotated
            hint is returned intact when preserve_annotations is True, including
            any wrappers inside that Annotated hint. Union members and container
            arguments are never traversed. Unrecognized hints are returned unchanged.

    Raises:
        TypeError: If outer aliases form a recursive cycle.
        NameError: If a native type alias contains an unresolved name.

    See Also:
        - [`unwrap_type_hint`][typing_slop.get_type_hint.unwrap_type_hint]
        - [`unwrap_type_hints`][typing_slop.get_type_hint.unwrap_type_hints]

    Examples:
        >>> from typing import Annotated, NewType
        >>> from typing_extensions import NotRequired
        >>> from typing_slop.get_type_hint import unwrap_type_hint_wrappers

        >>> unwrap_type_hint_wrappers(NotRequired[int | None]) == int | None
        True

        >>> unwrap_type_hint_wrappers(NewType("UserId", int)) is int
        True

        >>> unwrap_type_hint_wrappers(Annotated[str, 'label']) is str
        True

        >>> unwrap_type_hint_wrappers(
        ...     NotRequired[Annotated[str, 'label']], preserve_annotations=True
        ... ) == Annotated[str, 'label']
        True
    """
    _LOG.debug(
        "unwrap_type_hint_wrappers called.",
        extra={"type_hint": type_hint, "preserve_annotations": preserve_annotations},
    )
    seen_aliases: set[TypeAliasType] = set()
    while True:
        if isinstance(cast(object, type_hint), NewType):
            # NewType exposes its value hint through __supertype__, rather than get_args.
            type_hint = cast(TypeForm[object], cast(NewType, type_hint).__supertype__)

        elif isinstance(cast(object, type_hint), types.TYPING_SLOP_TYPE_ALIAS_TYPES):
            alias = cast(TypeAliasType, type_hint)
            if alias in seen_aliases:
                raise TypeError(f"Cannot unwrap recursive type alias {alias!r}.")

            seen_aliases.add(alias)
            type_hint = alias.__value__

        elif get_origin(type_hint) in (Required, NotRequired) or (
            get_origin(type_hint) is Annotated and not preserve_annotations
        ):
            type_hint = get_args(type_hint)[0]

        else:
            return type_hint


def unwrap_type_hints(type_hint: TypeForm[object]) -> tuple[TypeForm[object], ...]:
    """Get the unwrapped choices, e.g. `int | str | None` becomes `(int, str)`.

    Args:
        type_hint: The annotation to unwrap.

    Returns:
        tuple[TypeForm[object], ...]: The possible types in their original order.

    See Also:
        - [`unwrap_type_hint_wrappers`][typing_slop.get_type_hint.unwrap_type_hint_wrappers]
        - [`unwrap_type_hint`][typing_slop.get_type_hint.unwrap_type_hint]

    Examples:
        >>> from typing import Annotated
        >>> from typing_slop import get_type_hint
        >>> get_type_hint.unwrap_type_hints(int)
        (<class 'int'>,)
        >>> get_type_hint.unwrap_type_hints(Annotated[int | str | None, 'label'])
        (<class 'int'>, <class 'str'>)
        >>> get_type_hint.unwrap_type_hints(list[int | str])
        (list[int | str],)
    """
    # unwrap outer annotations
    # e.g. Annotated[int | str, 'label'] -> int | str
    unwrapped_type_hint = unwrap_type_hint(type_hint)
    if get_origin(unwrapped_type_hint) not in (Union, UnionType):
        # no union to split
        # e.g. int -> (int,); list[int | str] -> (list[int | str],)
        return (unwrapped_type_hint,)

    unique_member_type_hints: list[TypeForm[object]] = []
    for member in get_args(unwrapped_type_hint):
        # unwrap each choice; it may contain another union
        # e.g. int | Annotated[str | float, 'label'] -> int, str, float
        for member_type_hint in unwrap_type_hints(member):
            if member_type_hint is type(None):
                # skip None when other choices exist
                # e.g. int | Annotated[None, 'optional'] -> int
                continue

            # keep each type once
            # e.g. Annotated[int, 'first'] | Annotated[int, 'second'] -> int
            if member_type_hint not in unique_member_type_hints:
                unique_member_type_hints.append(member_type_hint)

    # If every choice was None, keep NoneType as the only type.
    return (
        tuple(unique_member_type_hints) if unique_member_type_hints else (type(None),)
    )


def _get_mapping_type_hint_args(
    mapping_type_hint: TypeForm[object],
) -> tuple[object, ...]:
    """Validate mapping arguments, allowing Counter's single key parameter."""
    if not is_python_type.is_mapping_type(mapping_type_hint):
        raise TypeError(
            f"Expected an unwrapped mapping type hint, got {mapping_type_hint!r}."
        )

    args = get_args(mapping_type_hint)
    mapping_origin = get_origin(mapping_type_hint) or mapping_type_hint
    parameter_count = (
        1
        if isinstance(mapping_origin, type) and issubclass(mapping_origin, Counter)
        else 2
    )
    if len(args) not in (0, parameter_count):
        raise TypeError(
            f"Expected a mapping type hint with zero or {parameter_count} arguments, got {mapping_type_hint!r}."
        )

    return args


def _resolve_self_type_hint(  # noqa: PLR0911 - one return per typing construct keeps Self resolution readable
    type_hint: TypeForm[object], model_class: types.TypingSlopModel
) -> TypeForm[object]:
    """Bind Self to its containing class, e.g. list[Self] becomes list[Node].

    Annotated metadata and Literal values are data rather than type arguments.
    Keep them unchanged when rebuilding an annotation containing Self.
    """
    if cast(object, type_hint) is Self:
        # Bind the reference to the class being inspected, e.g. Node.parent: Self becomes Node.
        return cast(TypeForm[object], model_class)

    origin = get_origin(type_hint)
    args = get_args(type_hint)
    if not args or origin is Literal:
        # Plain types and literal values need no substitution, e.g. int and Literal["Self"] stay unchanged.
        return type_hint

    if origin is Annotated:
        # Only the first argument is a type, e.g. Annotated[Self, "parent"] becomes Annotated[Node, "parent"].
        # Concatenate instead of star-unpacking inside the subscript so mypy accepts this on Python 3.10.
        resolved = _resolve_self_type_hint(args[0], model_class)
        return cast(
            TypeForm[object],
            Annotated[(resolved,) + args[1:]],  # noqa: RUF005 - concatenate for mypy on Python 3.10
        )

    # Resolve nested arguments, e.g. list[Self] becomes list[Node] and dict[str, list[Self]] becomes dict[str, list[Node]].
    # Callable arguments arrive as a list, e.g. Callable[[Self], Self] has arguments ([Self], Self).
    resolved_args = tuple(
        [_resolve_self_type_hint(item, model_class) for item in arg]
        if isinstance(arg, list)
        else _resolve_self_type_hint(arg, model_class)
        for arg in args
    )
    if resolved_args == args:
        # Preserve the original annotation when nothing changed, e.g. list[int] remains the same object.
        return type_hint

    if origin in (Union, UnionType):
        # Rebuild nullable and multi-choice references, e.g. Self | None becomes Node | None.
        return cast(TypeForm[object], cast(Any, Union)[resolved_args])

    if hasattr(type_hint, "copy_with"):
        # Preserve typing aliases such as typing.List[Self] when replacing their arguments with Node.
        return cast(TypeForm[object], cast(Any, type_hint).copy_with(resolved_args))

    # Built-in collections use their origin, e.g. list[Self] is rebuilt by subscribing list with Node.
    return cast(TypeForm[object], cast(Any, origin)[resolved_args])
