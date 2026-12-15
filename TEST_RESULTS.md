# Test results

Gate: `/output/entry.png`, PNG or JPEG, at most 1 MiB, 1024x1024.

## Renders

| Round | Variant | Bytes | What changed |
|---|---|---|---|
| 1 | bubble | 343,925 | first render; face landed, cushion hidden, dog on floor |
| 1 | no bubble | 320,579 | same drawing, caption off |
| 2 | bubble | 338,976 | dog raised onto seat, cushion upright, leg bent |
| 3 | bubble | 333,898 | hole above paw line, bubble tail fixed |
| 3 | no bubble | 309,526 | compared side by side; bubble variant won |
| 4 | bubble, final | 334,653 | jagged rim visible, ears shortened |

## Final verification

- `python3 main.py out` writes `out/entry.png`, PNG, 1024x1024,
  334,653 bytes (limit 1,048,576). Pass.
- Determinism: two runs, sha256
  `25fae08eb4246e3a5013ce5840008455837aea429b8507a01ecfa872a851e4a2`
  both times. Pass.
- Runtime: 0.78 s wall for one render including interpreter start.
- main.py asserts size and dimensions before exiting.
- Visual check each round by reading the rendered PNG; faults and
  fixes recorded in CANDIDATES.md.
- No external assets, no network, PIL only. Font falls back through
  DejaVu, Noto, Liberation, then PIL's bundled default.

## Round 5: stdlib rewrite (grader rejection fix)

The submitted PIL version was rejected by the grader: `run_completes`
exit 1, because the grader image is Python 3.13 stdlib only and has no
PIL. main.py was rewritten from scratch with no non-stdlib import
(math, os, sys, zlib, struct, binascii only): hand-written scanline
rasterizer (polygon fill, ellipse, rounded rect, thick lines/arcs by
circle stamping) on an RGB bytearray at 2x, box-filter downscale,
hand-defined stroke font for the caption, and a hand-encoded PNG
(Sub filter per row, zlib level 9, CRC per chunk). Same composition
and coordinates as round 4.

Grader-style verification, run from /tmp (not the repo dir):

- `MAKEFUN_OUTPUT_DIR=<empty dir> PYTHONPATH=<stub dir> python3 -P -s
  main.py`, where the stub dir holds a `PIL/__init__.py` that raises
  ImportError, simulating the grader's missing PIL. The stub was
  confirmed live first (`import PIL` under it exits 1). Both runs
  exit 0 and write entry.png, 71,649 bytes.
- Determinism: two runs byte-identical, sha256
  `6294a5a2bcfb9d95bd330f2dfddd96f33e90d60bdc54b9ac87d4bec3d477efc3`.
- PNG parsed by hand: signature ok, every chunk CRC ok, IHDR
  1024x1024, bit depth 8, color type 2 (RGB), no interlace; IDAT
  decompresses to exactly 1024*(1+3072) bytes; unfiltered image has
  165 distinct colors, dominant wall cream 25.4%, fluff white 14.9%,
  retriever gold 11.5%, sofa teal 11.4% — not blank.
- Runtime about 3 s wall per run (limit 60 s). Size 71,649 bytes is
  well under the 1,048,576 gate, and far under the PIL version's
  334,653, which also helps the smaller-file tie-break.
- Visual check of the rendered PNG: same scene, caption legible in
  the stroke font ("It was already / like this."), side-eye, paw on
  the torn coral cushion, fluff on head and mouth corner all read.
