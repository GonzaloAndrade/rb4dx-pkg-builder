# Validation status

## Current dependency snapshot

- Checked against upstream on December 17, 2026.
- Plugin: `93a2962eaccb81a524b1b9f93c5d5172286d099e`, still the latest source commit.
- Deluxe: **Nightly 8a7dbef**, commit
  `8a7dbef88971be7a8dcf4d9e54dbb922aa7ce0c0`.
- Official build: [workflow run 45105335015](https://github.com/hmxmilohax/Rock-Band-4-Deluxe/actions/runs/45105335015).
- Downloaded ZIP SHA256 matches the published artifact digest:
  `7eeeeeaf110c16662b1a9b8432ce8380809dbe2f163fdb86bd688ecb8573db7e`.
- Asset layout: `GoldHEN/RB4DX/`, **631 files**. The separate `hen` folder
  contains loader configuration and is not included in the PKG's assets.
- Twelve input tests passed, covering bundle layouts, path validation, the
  original `RB4DX-PS4.zip` download name, legacy defaults, and explicit paths.
- PS5 installation and full-song test for this asset revision: **pending**.

## Clean source distribution test

The current snapshot passed a complete build from a freshly extracted source
ZIP on December 17, 2026, using the documented Windows/Ubuntu WSL workflow:

- Started without `.venv`, `.cache`, `.work`, or `dist` in the extracted project.
- Used `inputs/base.pkg`, `inputs/update.pkg`, and the complete official ZIP
  renamed to `inputs/Deluxe.zip`, including both `GoldHEN` and `hen`.
- Ran `install.ps1 -Distro Ubuntu -SkipSystemPackages`. Ubuntu, Clang/LLD 18,
  and .NET 8 were already installed; Python packages and project dependencies
  were prepared in the fresh project.
- The eight bundle ingestion tests also passed from the extracted copy.
- The complete ZIP and the extracted `GoldHEN/RB4DX` folder produced the same
  631-file asset manifest:
  `cd632834278dcd4015fcc7cab4dd66789bad3f22173cb04591d319e9a1bf483a`.
- Two executable builds were byte-for-byte identical and matched the reference
  SELF. The trampoline audit and file system checks passed.
- Full workflow through `build.ps1 -Distro Ubuntu -SkipSystemPackages`, with
  the validated packager supplied through `-Packager`: **completed**.
- All 71 original game files recovered and verified. The final container and
  hashes of **701 packaged files** passed verification: **631 assets**,
  **69 original files**, and **1 modified executable**.
- NPBIND restored with a valid original SHA1 footer; NPTITLE and trophy archive
  preserved. The format reader's encrypted TROPCONF.SFM access error was
  reproduced in the original update; the separate container integrity check passed.
- PKG: **11,736,580,096 bytes**, SHA256
  `fd04f9f99a411d94a07f101b5b2d5083910fdf0e4ab8cac0acdf4c0cf1aa94c6`.
- Build ID: `20261217T131010Z-87e8307a`.
- Follow-up default-path check: downloaded the CyB1K v7 tool ZIP linked in the
  README and confirmed its executable matches the validated SHA256. Copied the
  complete tool package to `inputs/tools/`; `build.ps1 -CheckOnly` passed with
  no `-Packager` argument and no `RB4DX_PACKAGER` environment override.
- Original download-name check: a separate clean source copy passed
  `build.ps1 -CheckOnly` with `inputs/RB4DX-PS4.zip` and `inputs/tools/`, without
  path overrides. It did not create `.venv`, `.cache`, or `.work`. The earlier
  complete PKG build above used the still-supported `Deluxe.zip` filename.
- PS5 installation and gameplay remain pending for this generated package.

## Previous reference patch on hardware

- PS5 Pro, firmware 13.60, kstuff-ng 1.04, ShadowMount 1.7beta12.
- CUSA02084, update 02.21, Nightly 1a46f53 assets.
- Game startup, Deluxe logo, and Deluxe Options menu: passed.
- One full song through the results screen: completed without issues.
- Reference static SELF: SHA256
  `f30830bd609cad82f3a2854be95552d008ba4bb031c63a8bf69273c9b9c8ee06`.

## Previous complete build validation

Validation performed on December 16, 2026, on Windows 11 with Ubuntu 24.04
WSL, Python 3.14, Clang/LLD 18.1.3, and .NET SDK 8.0.134:

- Setup through `install.ps1`: public dependencies fetched at their pinned
  commits, local LibOrbisPkg patch applied, and .NET build successful.
  `-SkipSystemPackages` was used because the Linux tools were already installed.
- Full workflow through `build.ps1`, using external input files with spaces
  and brackets in their paths: **completed**.
- Two compiled executables were byte-for-byte identical and matched the
  reference SELF; trampoline and static state audits passed.
- File system verification with simulated write failures: passed.
- Container integrity and hashes of **762 files** checked: **692 assets**,
  **69 original files**, and **1 modified executable**.
- Original NPBIND with a valid SHA1 footer; NPTITLE and trophy archive preserved.
- PKG: **11,277,172,736 bytes**, SHA256
  `9e3bbb1f9d18a79ae3bdfaec13907a80f57bfd507e8a9dc81386b89a8f20ba92`.
  This run reproduced the hash of the reference package that displayed Deluxe
  on the console. It does not guarantee container reproducibility in every environment.
- Six bundle ingestion tests: passed; they cover asset selection, path traversal,
  name collisions, a different plugin, mixed versions, and ambiguous roots.
- Installing WSL from scratch and interacting with `sudo` under a new account
  were not tested on a clean Windows machine. These are initial environment
  requirements.

- Input through `inputs/base.pkg`, `inputs/update.pkg`, and `inputs/Deluxe.zip`
  with `-CompileOnly`: completed; assets match the reference, and the executable
  retains the SHA256 shown above.
- Source distribution: SHA256 manifest and exclusion of binaries and inputs
  checked; the six tests also pass from the extracted copy.
- `build.ps1 -CheckOnly` from the extracted copy, without `.venv`: completed with
  the reference inputs; it did not create `.venv`, `.cache`, or `.work`, or set
  up tools.

Reports from each run are stored in `.work` and `dist`, outside the repository.
Console logs and private paths from the test environment are not included.
