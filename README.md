<!-- markdownlint-disable MD033 -->

<!-- Disable to use HTML. -->

<h1>
<img
  alt="Sloppy the Bucket"
  src="https://raw.githubusercontent.com/csabanty/typing_slop/main/docs/_img/sloppy_the_bucket.png"
  height="42"
  align="absmiddle"
> &nbsp;Python Typing Slop
</h1>

<table>
<tr>
<td>Package</td>
<td>
<a href="https://pypi.org/project/typing_slop/"><img alt="PyPI" src="https://img.shields.io/pypi/v/typing_slop.svg"></a>
<a href="https://pypi.org/project/typing_slop/"><img alt="Python Versions" src="https://img.shields.io/pypi/pyversions/typing_slop.svg"></a>
<a href="https://opensource.org/licenses/MIT"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-yellow.svg"></a>
</td>
</tr>
<tr>
<td>Quality</td>
<td>
<a href="https://github.com/csabanty/typing_slop/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/csabanty/typing_slop/actions/workflows/ci.yml/badge.svg"></a>
<a href="https://github.com/csabanty/typing_slop/actions/workflows/ci.yml"><img alt="Coverage" src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fcsabanty/typing_slop%2Fcoverage%2Fcoverage.json&amp;query=%24.totals.percent_covered_display&amp;label=Test+Coverage&amp;suffix=%25&amp;color=3BE15E"></a>
</td>
</tr>
<tr>
<td>Docs</td>
<td>
<a href="https://github.com/csabanty/typing_slop/actions/workflows/docs.yml"><img alt="Docs" src="https://github.com/csabanty/typing_slop/actions/workflows/docs.yml/badge.svg"></a>
</td>
</tr>
<tr>
<td>Security</td>
<td>
<a href="https://github.com/csabanty/typing_slop/actions/workflows/codeql.yml"><img alt="CodeQL" src="https://github.com/csabanty/typing_slop/actions/workflows/codeql.yml/badge.svg"></a>
<a href="https://github.com/csabanty/typing_slop/actions/workflows/gitleaks.yml"><img alt="Gitleaks" src="https://github.com/csabanty/typing_slop/actions/workflows/gitleaks.yml/badge.svg"></a>
<a href="https://github.com/csabanty/typing_slop/actions/workflows/scorecard.yml"><img alt="OpenSSF Scorecard" src="https://github.com/csabanty/typing_slop/actions/workflows/scorecard.yml/badge.svg"></a>
<a href="https://github.com/csabanty/typing_slop/actions/workflows/zizmor.yml"><img alt="zizmor" src="https://github.com/csabanty/typing_slop/actions/workflows/zizmor.yml/badge.svg"></a>
</td>
</tr>
</table>
<!-- markdownlint-enable MD033 -->

Pydantic-centric Python utilities to extract, classify, and unwrap type hints.

This provides utilities for tasks like:

- Identify `Annotated[Annotated[pydantic.PositiveInt | None, "inner"], "outer"]` as a numeric type hint.
- Extract `("draft", "published")` from `Literal["draft", "published"]`.
- Extract `Company` from `Annotated[list[Annotated[Company | None, "item"]] | None, "companies"]`.
- Extract `list[int]` from `dict[str, list[int]]`.
- Get all field names and type hints from a Pydantic model, dataclass, or `TypedDict`.

[~150 base types](https://github.com/csabanty/typing_slop/blob/main/docs/supported_types.md) are tested and supported.

## Table of Contents

- [Installation Requirements](#installation-requirements)
- [Installation](#installation)
- [Docs](#docs)
- [Example Use Cases](#example-use-cases)
- [Examples](#examples)
- [Development](#development)
- [Contributing](https://github.com/csabanty/typing_slop/blob/main/CONTRIBUTING.md)
- [License](#license)

## Installation Requirements

- Pydantic 2.12+ (2.14+ on Python 3.14+)
- Python >=3.10

## Installation

### pip

```bash
pip install typing_slop
```

### uv

```bash
uv add typing_slop
```

## Docs

[https://typing-slop.readthedocs.io/en/latest/](https://typing-slop.readthedocs.io/en/latest/)

## Example Use Cases

- Power automated schema generation from all fields in a Pydantic model (like `pydantic_to`).
- Collect nested Pydantic model fields and paths such as `company.address.city` to generated field-name constants.
- Identify numeric fields on a Pydantic model that are eligible for percentile statistics.

## Examples

### Basic Types

```python
from typing_slop import get_type_hint, is_type_hint

assert is_type_hint.is_int_type_hint(int) is True
assert is_type_hint.is_list_type_hint(list[str]) is True
assert get_type_hint.unwrap_type_hint(int | None) is int
```

### Deeply Wrapped Types

```python
from typing import Annotated, NewType

import pydantic
from typing_slop import get_type_hint, is_type_hint

assert is_type_hint.is_list_type_hint(
    Annotated[
        list[Annotated[dict[str, list[pydantic.PositiveInt | None]], "nested"]] | None,
        "outer",
    ]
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
assert is_type_hint.is_optional_type_hint(
    Annotated[list[dict[str, list[int | None]]] | None, "outer"]
) is True
```

### Nested Pydantic Models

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

## Development

### Development: Setup Environment

Install [uv](https://github.com/astral-sh/uv) if needed.

```bash
uv sync --locked
uv run pre-commit install
```

### Development: Run Pre-Commit

```bash
uv run pre-commit run --all-files
```

### Development: Run Linting, Tests, Doc Generation, Build, Auditing, etc.

```bash
uv run nox
```

### Development: Run Tests

```bash
uv run nox -s tests
```

### Development: Generate API Docs

```bash
uv run nox -s docs
```

### Development: Generate "Supported Types" Docs

```bash
PYTHONPATH=tests uv run python -m typing_slop_fixtures.generate_supported_types_docs \
    --output docs/supported_types.md \
    --readme README.md
```

### Development: Run Docs Server

```bash
uv run zensical serve
```

## License

MIT
