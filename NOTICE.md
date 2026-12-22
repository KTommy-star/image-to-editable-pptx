# Notices and licenses

## Brand assets

- **Tomphie brand assets** — the name "Tomphie", any Tomphie signature wordmark,
  monogram/icon, and the Tomphie character are the author's brand assets. All
  rights reserved. They are **not** licensed under the MIT License, and may not
  be reused as a logo, mark, or identity without the author's prior written
  permission.

## Original work

Original scripts, documentation, and illustrations in this repository are
released under the MIT License (see `LICENSE`), unless noted below.

## Runtime dependencies (not bundled)

The skills install and call the following third-party packages. They are not
vendored in this repository, and their own licenses apply:

| Dependency | Used for | License |
| --- | --- | --- |
| python-pptx | reading/writing PPTX XML | MIT |
| PyMuPDF | PDF rendering and ink bounding boxes | GNU AGPL v3.0 (or commercial license from Artifex) |
| OpenCV (`opencv-python-headless`) | image analysis | Apache-2.0 |
| Pillow | image I/O and text measurement | HPND |
| LibreOffice | headless PPTX → PNG rendering | MPL-2.0 (external program, invoked via CLI) |

**Note on PyMuPDF**: PyMuPDF is AGPL-3.0. If you redistribute or run this
skill as a network service, you are responsible for complying with AGPL-3.0
(or obtaining a commercial PyMuPDF license). This repository does not
relicense PyMuPDF.

## Fonts and examples

No font binaries are redistributed. Examples use synthetic content and local
system fonts; check the license of any font you install or embed.
