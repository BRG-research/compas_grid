# Contributing

Branch from `main`. Use Python 3.12 or newer for the full check suite, including NURBS and Brep tests. Follow the [COMPAS contribution guidelines](https://compas.dev/compas/latest/background/code.html) for Python and API documentation.

```bash
uv sync --group docs --extra geometry
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
uv run mkdocs build --strict
```

Add a changelog entry under `Unreleased` for user-facing changes and open a pull request against `main`.

Run **Prepare release** from `main` to open a version bump pull request and prepare the changelog. The repository must allow GitHub Actions to create pull requests. Merging the release pull request starts the publishing workflow. Publishing uses the `pypi` GitHub environment and a PyPI Trusted Publisher for `release.yml`. Versioned docs use Mike and GitHub Pages serves the root of `gh-pages`.
