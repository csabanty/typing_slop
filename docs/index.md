# typing_slop

Assorted excessively-tested, Pydantic-centric Python utilities to extract, classify, and unwrap type hints.

This provides utilities for tasks like:

- Identify `Annotated[Annotated[pydantic.PositiveInt | None, "inner"], "outer"]` as a numeric type hint.
- Extract `("draft", "published")` from `Literal["draft", "published"]`.
- Extract `Company` from `Annotated[list[Annotated[Company | None, "item"]] | None, "companies"]`.
- Extract `list[int]` from `dict[str, list[int]]`.
- Get all field names and type hints from a Pydantic model, dataclass, or `TypedDict`.

[~150 base types](supported_types.md) are tested and supported.

## Table of Contents

- [API Reference](api.md)
- [Contributing](contributing.md)
- [Development](development.md)
- [Examples](examples.md)
- [Installation](installation.md)
- [Supported Types](supported_types.md)
