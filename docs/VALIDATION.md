# Validation

**Nightly 8a7dbef passed testing on PS5 Pro**, including game startup, the Deluxe
logo and options menu, and a full song through the results screen without issues.

## Tested setup

| Component | Version |
| --- | --- |
| Console | PS5 Pro, firmware 13.60 |
| Runtime | kstuff-ng 1.04, ShadowMount 1.7beta12 |
| Game | US CUSA02084, base 01.00, update 02.21 |
| Deluxe | Nightly 8a7dbef |
| Plugin source | `93a2962eaccb81a524b1b9f93c5d5172286d099e` |

## Build checks

- Complete build from a clean source ZIP: passed.
- Twelve input tests, including ZIP/folder layouts and default filenames: passed.
- `-CheckOnly` with `inputs/RB4DX-PS4.zip` and `inputs/tools/`: passed without
  path overrides or dependency setup.
- Two executable builds were byte-for-byte identical; binary and file system
  audits passed.
- Container integrity and hashes of **701 files** verified: **631 Deluxe assets**,
  **69 original files**, and **1 modified executable**.
- Original NPBIND, NPTITLE, and trophy data preserved. The format reader's
  encrypted TROPCONF.SFM access error also occurs with the original update;
  the separate container integrity check passed.

## Reference package

- Build: `20261217T131010Z-87e8307a`.
- Size: **11,736,580,096 bytes**.
- PKG SHA256: `fd04f9f99a411d94a07f101b5b2d5083910fdf0e4ab8cac0acdf4c0cf1aa94c6`.
- Executable SHA256: `f30830bd609cad82f3a2854be95552d008ba4bb031c63a8bf69273c9b9c8ee06`.

Dependency revisions and download hashes are recorded in `dependencies.lock.json`.
Each build saves its own report and checksum in `dist/`.

These results apply to the setup above. Other game builds, firmware versions,
and Deluxe revisions require separate testing. Installing WSL from scratch on
an otherwise clean Windows machine was not part of this test.
