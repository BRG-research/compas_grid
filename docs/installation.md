# Installation

COMPAS Grid requires COMPAS 3 and Python 3.9.7 or newer.

Install a release with `python -m pip install compas-grid`. From a checkout, use `python -m pip install .`. The package dependencies are declared in `pyproject.toml`.

## COMPAS Desktop examples

Use Python 3.12 or newer for the optional extras. `viz` installs COMPAS Desktop. `geometry` installs the OCCT plugin used by the NURBS surface and Brep example.

To install both extras for a released version, use `python -m pip install "compas-grid[viz,geometry]"`. To run both examples, clone the repository and install it with the same extras.

```bash
git clone https://github.com/BRG-research/compas_grid.git
cd compas_grid
python -m pip install ".[viz,geometry]"
python docs/examples/cartesian.py
python docs/examples/surface.py
```

Use `python -m pip install ".[viz]"` to run the Cartesian example in Desktop. For numerical output, pass `--headless` after the script name. The headless Cartesian example uses the base install, and the headless surface example uses `.[geometry]`.
