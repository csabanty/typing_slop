# Examples

## Example Use Cases

- Power automated schema generation from all fields in a Pydantic model (like `pydantic_to`).
- Collect nested Pydantic model fields and paths such as `company.address.city` to generated field-name constants.
- Identify numeric fields on a Pydantic model that are eligible for percentile statistics.

## Basic Types

```python
from typing_slop import get_type_hint, is_type_hint

assert is_type_hint.is_int_type_hint(int) is True
assert is_type_hint.is_list_type_hint(list[str]) is True
assert get_type_hint.unwrap_type_hint(int | None) is int
```

## Deeply Wrapped Types

```python
from typing import Annotated, NewType

import pydantic
from typing_slop import get_type_hint, is_type_hint

assert is_type_hint.is_list_type_hint(
    Annotated[list[Annotated[dict[str, list[pydantic.PositiveInt | None]], "nested"]] | None, "outer"]
) is True

assert is_type_hint.is_int_type_hint(
    Annotated[Annotated[pydantic.PositiveInt | None, "inner"], "outer"]
) is True

assert get_type_hint.unwrap_type_hint(
    get_type_hint.get_mapping_value_type_hint(
        get_type_hint.get_list_like_type_hint(
            list[dict[str, Annotated[pydantic.PositiveInt | None, "count"]]]
        )
    )
) is int

UserId = NewType("UserId", int)
assert get_type_hint.unwrap_type_hint(Annotated[UserId | None, "nullable ID"]) is int
assert is_type_hint.is_optional_type_hint(Annotated[list[dict[str, list[int | None]]] | None, "outer"]) is True
```

## Nested Pydantic Models

```python
from typing import Annotated

import pydantic
from typing_slop import get_python_type

class Company(pydantic.BaseModel):
    employee_count: int
    name: str

assert get_python_type.get_list_like_pydantic_model_type(
    Annotated[list[Annotated[Company | None, "element"]] | None, "container"]
) is Company
```

## Debugging Type Hints

Collect a hint's origin, arguments, and class identity when diagnosing unexpected behavior:

```python
from typing_slop import debug_type_hint

info = debug_type_hint.collect_type_debug_info(int | None)
print(info)
```
