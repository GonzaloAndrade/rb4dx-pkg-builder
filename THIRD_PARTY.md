# Licenses and credits

The original code in this builder is distributed under **LGPL-3.0-or-later**.
`LICENSE` contains LGPL 3.0, and `LICENSE-GPL-3.0.txt` contains the GPL text it
references. Dependencies retain their own notices and licenses.

- **RB4DX-Plugin — LlysiX and contributors.** Commit
  `93a2962eaccb81a524b1b9f93c5d5172286d099e` is downloaded from
  <https://github.com/LlysiX/RB4DX-Plugin>. Its source files specify LGPL 2.1 or later.
  A local derivative is compiled using the adapters in `core/`; the checkout
  remains unchanged. This project is not a PR or an official release of that
  repository.
- **Rock Band 4 Deluxe / MiloHax.** Each user supplies the assets with their
  original notices. They are not included in the repository or the source ZIP.
  <https://rb4dx.milohax.org/>
- **LibOrbisPkg — maxton and contributors.** Commit
  `643477263b2644e0803e0f58b8726ea4e3f3b7d4`, LGPL 3.0. Local changes are
  distributed as `patches/liborbispkg.patch`; the base source tree and its license
  are obtained from <https://github.com/maxton/LibOrbisPkg>.
- **OpenOrbis PS4 Toolchain.** Headers pinned to commit
  `0a1aaf9dd4a92695538bdeb09fb056d06dd11725`; sysroot from release v0.5.4.
  Downloads retain their original notices.
  <https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain>
- **Capstone, pyelftools, LLVM/Clang/LLD, Python, and .NET.** Installed or used as
  external tools under their respective licenses; their binaries are not included
  in the source distribution.

`orbis-pub-cmd.exe`, Rock Band 4 files, PS5 libraries, user keys, save data, DLC,
and compiled assets are not distributed with this project.

The builder and this documentation were developed with assistance from OpenAI
Codex. Static validation and observed tests are described in
`docs/VALIDATION.md`; they do not constitute a complete human review of the code.
