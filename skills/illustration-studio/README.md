# Illustration Studio suite

Install `illustration-studio`, `illustration-style`, and `illustration-review` as sibling directories in your agent's skills folder. Use Studio to create a series, Style to extract a reusable visual recipe, or Review to check existing artwork. Style and Review work independently; Review's automated SVG checker comes with Studio.

Raster generation uses the host's available image tool. Keep project images, recipes, client marks and destination links in the authorized project workspace.

The optional SVG checker requires Python 3.10 or later. From this directory:

```text
python scripts/studio_svg.py examples/field-notes.svg
python -m unittest discover -s scripts -v
```

The checker covers a narrow static shape and group subset. It is not an SVG sanitizer or general validator. Figma and Illustrator edit-and-save compatibility needs its own check.
