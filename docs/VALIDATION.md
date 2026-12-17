# Validation status

## Reference patch on hardware

- PS5 13.60, kstuff-ng 1.04.
- Also tested with ShadowMount 1.7beta12, as confirmed by the user.
- CUSA02084, update 02.21, Nightly 1a46f53 assets.
- Confirmed by the user: the game launches, the Deluxe logo appears,
  Deluxe Options is available, and a full song completes through the results
  screen without issues.
- Reference static SELF: SHA256
  `f30830bd609cad82f3a2854be95552d008ba4bb031c63a8bf69273c9b9c8ee06`.

## Builder prepared for publication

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
