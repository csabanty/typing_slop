# Contributing

Thanks for your interest in the project. All contributions are welcome. Forking is permitted under the
[MIT License](https://github.com/csabanty/typing_slop/blob/main/LICENSE) and encouraged, as timely responses to requests
cannot be guaranteed.

<!-- markdownlint-disable MD033 -->

<!-- Disable to use HTML. -->

## How to Report a Bug

- Open a new <a href="https://github.com/csabanty/typing_slop/issues/new?template=bug_report.yml">Bug Report</a> issue.

## How to Suggest Improvements

- Open a new <a href="https://github.com/csabanty/typing_slop/issues/new?template=feature_request.yml">Feature
    Request</a> issue.

## How to Contribute Code

- Opening a bug report or issue is preferred but not required.
- Development setup is documented in the
    [README](https://github.com/csabanty/typing_slop/blob/main/README.md#development). Make sure to install the
    pre-commit hooks.
- Coding style and standards are documented in [AGENTS.md](https://github.com/csabanty/typing_slop/blob/main/AGENTS.md).
    Automated checks are configured in
    [.pre-commit-config.yaml](https://github.com/csabanty/typing_slop/blob/main/.pre-commit-config.yaml).
- Key points include:
    - Test extensively.
    - Be consistent.
    - Document thoroughly.
- Before opening a pull request, ensure:
    - Tests are added or updated for changed behavior.
    - `uv run pre-commit run --all-files` and `uv run nox` complete successfully.
    - [docs](https://github.com/csabanty/typing_slop/tree/main/docs/) and
        [CHANGELOG.md](https://github.com/csabanty/typing_slop/blob/main/CHANGELOG.md) are updated, if relevant.
- Open a new <a href="https://github.com/csabanty/typing_slop/compare">Pull Request</a>.

<!-- markdownlint-enable MD033 -->
