---
name: illustration-review
description: Review existing illustrations or recurring character series for brief fidelity, character continuity, readability, transparent backgrounds and editable SVG structure.
---

# Illustration Review

Use the actual files, brief and supplied references or project recipe. Review one illustration independently or compare the entire set in story order. If a reference or render is unavailable, say which finding cannot be verified.

- **Scene:** Inspect at the intended display size. Check whether the main action reads, hands and props meet correctly, the silhouette is clear, and key elements stay within the frame. Check requested text and marks against supplied evidence.
- **Series:** Check recurring faces, age, proportions, wardrobe and distinguishing features against the primary reference. Check that the illustrations cover the source beats in order and that gestures and props make each beat distinct.
- **Background:** For a cutout, composite the actual PNG on light and dark backgrounds. Inspect empty areas, gaps between objects and edges. Check the alpha channel if the preview is ambiguous. An image can have transparent corners and still contain a backdrop behind the subject.
- **Vector:** Render and inspect the SVG and, when installed, run the sibling `illustration-studio/scripts/studio_svg.py` against an editable SVG. Report its static subset separately from visual quality. A feature outside that subset is not necessarily invalid. Claim editor edit-and-save behavior only if tested in that editor.

Report only observed issues with the affected file or beat, why the issue matters, and the smallest useful correction. Separate confirmed checks from anything unverified. Review alone does not change files. When the request also authorizes changes, recheck the affected point after the repair.
