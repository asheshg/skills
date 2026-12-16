---
name: illustration-studio
description: Route an illustration request to style extraction or artwork review, or run a one-off illustration or recurring character series from brief through delivery.
---

# Illustration Studio

| Request | Action |
| --- | --- |
| Identify a style, document characters or start a visual recipe | Read and run the sibling `illustration-style/SKILL.md`. |
| Check an existing illustration or set | Read and run the sibling `illustration-review/SKILL.md`. |
| Create or revise illustrations | Run the production workflow below. |

Resolve sibling skills next to this skill's directory. If one is missing, report which and continue the parts the installed package supports. Do the work with the available tools rather than handing the user a prompt.

1. **Load the brief.** Read the latest requested scenes in source order and inspect the actual reference images. Follow an existing project recipe if one is present. If the task depends on reference matching or recurring characters and no recipe exists, run Illustration Style first. For a simple one-off with a sufficient brief, use the supplied direction directly. If a new style is undecided and later scenes depend on it, use one representative draft to settle it before building the set.
2. **Make the assets.** For PNG, use the available raster image tool and supply the canonical character reference for each character actually present, with a separate scene reference only when useful. For editable SVG, draw native vector shapes with meaningful groups and unique IDs. Keep the requested format. Make one asset per requested story beat, unless the brief calls for a different mapping. Choose framing and props that convey its action at the intended size. A request for no background means an actual transparent cutout of the characters and necessary props, including the gaps between them.
3. **Review and deliver.** Run Illustration Review on the result and address concrete issues. After two targeted repairs per asset, report remaining defects. Save named files and, for a series, keep the recipe and asset-to-beat map with the project. When attachment to a project source is authorized, place each asset beside its corresponding item and verify the saved order. Stay within the requested destination.

See [package setup and SVG checks](README.md).
