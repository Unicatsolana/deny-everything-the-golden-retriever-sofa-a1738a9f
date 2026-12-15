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
