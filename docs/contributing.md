# Contributing

Contributions are welcome — bug reports, fixes, documentation improvements,
and well-scoped feature suggestions. The project is MIT licensed; by
contributing you agree your contributions are licensed under the MIT license
as well.

## Local setup

Requirements: **Python 3.12** and Git. On Windows for GUI and packaging work;
tests run anywhere Python does.

```console
git clone <repository-url>
cd TimeTray
pip install -r requirements.txt -r requirements-dev.txt
```

## Run the tests

The test suite runs with `pytest`:

```console
pytest
```

Please add or update tests for anything you change. Bug fixes should come with
a test that fails without the fix.

## Run the app from source

```console
cd src
python -m time_app.main
```

The app starts in the system tray (left-click the icon to open the window).

## Build locally

The executable is produced with PyInstaller:

```console
pyinstaller Time.spec
```

The result is `dist/Time.exe`. A pull request that changes application code
should build cleanly with the same spec used by CI.

## Documentation

This site is built with **MkDocs Material**. Preview it locally with:

```console
pip install mkdocs-material
mkdocs serve
```

Then open `http://127.0.0.1:8000` in your browser; edits to files under
`docs/` (or `mkdocs.yml`) hot-reload.

## CI policy: everything is manual, on purpose

The repository has two GitHub Actions workflows, and both are triggered
**manually** (`workflow_dispatch`) — by design:

- **Build Windows Executable** — runs the test suite and PyInstaller on a
  Windows runner, then uploads the `Time-Windows-x64` artifact.
- **Deploy Documentation** — builds this MkDocs site and publishes it to
  GitHub Pages.

!!! warning "Do not add push triggers"

    Please don't "helpfully" convert these workflows to run automatically on
    push. Manual triggering is an intentional project decision, and pull
    requests that add push triggers will not be merged.

## Pull request guidelines

1. **Keep it small and focused** — one issue or feature per PR.
2. **Run the checks first**: `pytest` must pass, and the app should still start
   from source.
3. **Update the docs** if your change affects user-visible behavior
   (`docs/` pages in this site).
4. **Describe the why** — link the issue you're fixing and explain the
   approach in a few sentences.
5. Don't introduce new network calls, telemetry, or admin-rights requirements —
   the app is offline and unprivileged by design (see [Privacy](privacy.md)).

## Reporting issues

When filing a bug report, please include:

- Windows version (10 or 11),
- how you run Time (`Time.exe` artifact, local build, or from source),
- the scheduling mode and action involved,
- what you expected vs. what happened — including any notification text.

## License

The project is released under the **MIT License** — free to use, modify, and
redistribute. See the repository's `LICENSE` file for the full text.
