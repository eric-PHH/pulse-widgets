# Contributing

Thanks for taking a look. Issues and pull requests are welcome.

## Development setup

```bash
git clone https://github.com/eric-PHH/pulse-widgets
cd pulse-widgets
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"          # Windows
# source .venv/bin/activate && pip install -e ".[dev]"   # macOS / Linux
```

Run the checks before pushing:

```bash
python -m pytest -q            # ~80 tests, all offscreen, a few seconds
python -m pytest -q -m slow    # performance guards
python -m ruff check src tests
```

The test suite never opens a window: `tests/conftest.py` forces
`QT_QPA_PLATFORM=offscreen` and puts `src/` on the path, so `pytest` works headless in CI.

## What makes a good change

- **Stay inside the layering.** `data` must not import Qt, `core` and `theme` must not
  import `QtWidgets`, `widgets` must not import the gallery. A test enforces this.
- **No new runtime dependencies.** PySide6-Essentials is the only one, and it stays that
  way. No numpy — the data layer is pure stdlib on purpose.
- **No assets.** Widgets draw their chrome with QPainter. No PNG, SVG, ICO, QSS file or
  icon font goes into `src/`.
- **Zero idle cost.** New animation must stop its timer when nothing is moving, and column
  changes must go through `request_repaint()`.
- **Keep painting in `paint_content`.** Expensive setup belongs in setters or in a cache
  keyed by size/DPR/theme, not in the paint path.

## Adding a widget

1. `src/pulsewidgets/widgets/your_widget.py`, subclass `ChartWidget`.
2. Export it from `widgets/__init__.py` and `pulsewidgets/__init__.py`.
3. Add a page in `src/pulsewidgets/gallery/pages.py` with a snippet.
4. Tests: construction, a public behaviour, offscreen paint coverage in both themes, and —
   if it animates — that hiding it stops the timer.
5. Docs: a section in `docs/widgets.md`; update the table in `README.md`.

## Performance changes

If you touch the paint path, run:

```bash
python -m pytest -q -m slow -s
```

The dense-series test renders 4 × 5 000 points at 900 × 420 and asserts a median under
12 ms. Report the before/after numbers in the PR description; on unfamiliar hardware say so.

## Commit messages

Conventional-commit style prefixes are appreciated because the changelog is written from
them:

```
feat: add heatmap widget
fix: keep gauge needle inside the track at 0 %
docs: clarify accent colour behaviour
test: cover out-of-order timestamps in the ring buffer
```

## Reporting bugs

Please include:

- OS, Python, PySide6 version (`python -c "import PySide6; print(PySide6.__version__)"`)
- widget and whether the theme was light or dark, at what scale factor
- a minimal script that reproduces it, ideally with `render_to_image()` output attached

For "it looks wrong" reports a screenshot is worth more than a paragraph.

## License

By contributing you agree that your contribution is licensed under the MIT license of this
repository.