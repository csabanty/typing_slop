<!-- markdownlint-disable-file MD024 -->

<!-- disable MD024 (duplicate headers are ok here) -->

# Changelog

All notable changes follow Keep a Changelog and Semantic Versioning.

## [Unreleased]

## [1.1.0] - 2026-12-13

### Added

- `get_type_hint.unwrap_type_hint_wrappers` to peel outer aliases, metadata, and key-presence wrappers while preserving
    nullable unions, with optional metadata preservation.
- `get_type_value.get_enum_member_scalar_value` to extract scalar enum values or a value object's string `display_name`.
- `is_python_type.is_fraction_type` and `is_type_hint.is_fraction_type_hint` for Fraction classes and wrapped hints.
- `is_python_type.is_none_type` and `is_type_hint.is_none_type_hint` for NoneType classification.
- `is_type_hint.is_nullable_type_hint` to detect outer nullable values, including Any, literals, enums, and wrapped
    unions.

### Changed

- Improved documentation, agent rules, and pre-commit configuration.

## [1.0.1] - 2026-12-09

### Changed

- Improved documentation, agent rules, and pre-commit configuration.
- No changes to package functionality.

## [1.0.0] - 2026-12-08

### Added

- First public release of `typing_slop`.
- Installable Python package with tests, docs, linting, and GitHub Actions CI/release.
