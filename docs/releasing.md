# Releasing

## Before the first release

1. Confirm the repository URL in `pyproject.toml` (`[project.urls]`), `README.md` and
   `README.zh-CN.md`. All three currently point at
   `https://github.com/eric-PHH/pulse-widgets`.
2. Make sure the PyPI project name `pulse-widgets` is still free:
   <https://pypi.org/project/pulse-widgets/> should 404.
3. Check the author line in `LICENSE` and `[project.authors]`.

## Version bump

The version lives in exactly one place — `src/pulsewidgets/__init__.py`:

```python
__version__ = "0.1.0"
```

Hatchling reads it through `[tool.hatch.version]`. Update `CHANGELOG.md` in the same
commit, then tag `vX.Y.Z`.

## Build and verify locally

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
python -m pytest -q -m slow
python -m ruff check src tests
python -m build                     # dist/*.whl + dist/*.tar.gz
python -m twine check dist/*
```

Install the built wheel into a throwaway environment and smoke-test it, because a wheel can
import fine from `src/` and still miss a file:

```bash
python -m venv /tmp/pw-verify
/tmp/pw-verify/bin/python -m pip install dist/*.whl
/tmp/pw-verify/bin/python -c "import pulsewidgets; print(pulsewidgets.__version__)"
/tmp/pw-verify/bin/pulse-widgets        # opens the gallery
```

## Publish

### From your machine

```bash
python -m twine upload dist/*
```

Use an API token (`__token__` as username). Test first on TestPyPI:

```bash
python -m twine upload --repository testpypi dist/*
```

### From GitHub Actions (trusted publishing, no secrets)

`.github/workflows/release.yml` builds and publishes on a `v*` tag using PyPI OpenID
Connect. One-time setup on PyPI: *Your projects → pulse-widgets → Publishing* and add
a trusted publisher with

| Field | Value |
|---|---|
| Owner | `eric-PHH` |
| Repository | `pulse-widgets` |
| Workflow name | `release.yml` |
| Environment | `pypi` |

Then:

```bash
git tag v0.1.0
git push origin v0.1.0
```

## Checklist

- [ ] `__version__` bumped, `CHANGELOG.md` entry added
- [ ] `pytest` and `pytest -m slow` green, `ruff check` clean
- [ ] Screenshots regenerated (`python tools/render_screenshots.py`)
- [ ] `twine check dist/*` passes
- [ ] Wheel installed in a clean venv, gallery opens
- [ ] Tag pushed, GitHub release notes pasted from `CHANGELOG.md`

## After publishing

- Verify the rendered README on PyPI: images use absolute
  `raw.githubusercontent.com` URLs, so they need the tag/branch to be pushable.
- Check `pip install pulse-widgets` in a clean venv and that `pulse-widgets` starts.
- Bump `Development Status` classifier from Beta to Production/Stable once the API has
  survived a couple of minor releases.