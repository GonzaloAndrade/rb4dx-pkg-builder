![Rock Band 4 Deluxe on PS5 with a concert stage, rhythm highway, and PlayStation 5 console](docs/assets/rb4dx-ps5-banner.png)

# RB4DX Static PKG Builder

Build a Rock Band 4 Deluxe update for a modified PS5 from your own game files.
The plugin is integrated into the executable, so you do not need to load an
RB4DX PRX separately.

**Status: experimental.** The current Nightly 8a7dbef build passed local PKG
verification and is awaiting a PS5 gameplay test. The earlier Nightly 1a46f53
build completed a full song without issues. See [validation](docs/VALIDATION.md).

| Component | Supported profile |
| --- | --- |
| Game | Rock Band 4 **US, CUSA02084**, base **01.00** and original update **02.21** |
| Deluxe assets | **Nightly 8a7dbef** |
| Plugin source | [`93a2962`](https://github.com/LlysiX/RB4DX-Plugin/tree/93a2962eaccb81a524b1b9f93c5d5172286d099e), downloaded and compiled automatically |
| Reference console | **PS5 Pro**, firmware **13.60**, kstuff-ng **1.04**, ShadowMount **1.7beta12** |

The plugin and Deluxe revisions were checked against upstream on December 17,
2026. Exact revisions and hashes are recorded in `dependencies.lock.json` and
[compatibility](docs/COMPATIBILITY.md).

## 1. Prepare Windows

You need:

- 64-bit Windows 10/11 with **Ubuntu 24.04 on WSL 2**, initialized with a user account.
- [Python 3.11 or later](https://www.python.org/downloads/windows/) and [Git for Windows](https://git-scm.com/downloads/win).
- Internet access and an NTFS drive with **80 GiB free recommended**; at least
  60 GiB must remain available after placing your input files.

If WSL is not installed, run this in PowerShell as administrator, restart if
requested, then open Ubuntu and create your username and password:

```powershell
wsl --install -d Ubuntu-24.04
```

See [Microsoft's WSL guide](https://learn.microsoft.com/windows/wsl/install) for
details. Check your distribution name with `wsl -l -v`; use that name with `-Distro`.

Extract or clone this project into a simple path such as `C:\RB4DX-Builder`,
then open PowerShell there. Avoid brackets in the project path when using
Windows PowerShell 5.1; input paths can contain spaces and brackets.

## 2. Fill the inputs folder

Prepare these four inputs:

| Input | Where to get it | Where to put it |
| --- | --- | --- |
| Base game **US 01.00** | Your own Rock Band 4 base PKG matching the supported profile | `inputs/base.pkg` |
| Original update **US 02.21** | Your own unmodified update PKG matching the supported profile | `inputs/update.pkg` |
| Deluxe **Nightly 8a7dbef** | [Download ZIP](https://nightly.link/hmxmilohax/rock-band-4-deluxe/actions/runs/45105335015/RB4DX-PS4.zip) · [Deluxe download page](https://rb4dx.milohax.org/downloads.html) | Save directly as `inputs/RB4DX-PS4.zip` |
| Fake PKG Tools **3.87, CyB1K v7** | [Download ZIP](https://github.com/CyB1K/PS4-Fake-PKG-Tools-3.87/archive/refs/tags/v7.zip) · [Release page](https://github.com/CyB1K/PS4-Fake-PKG-Tools-3.87/releases/tag/v7) | Extract the tool package contents into `inputs/tools/` |

**Both game PKGs are required.** The base associates the generated update with
the installed game. The builder checks their SHA256 hashes before use; see
[supported hashes](docs/COMPATIBILITY.md#supported-hashes).

For Fake PKG Tools, open the extracted `PS4-Fake-PKG-Tools-3.87-7` folder and
copy **all its contents** into `inputs/tools/`, including its DLLs and `ext/`
folder. The executable must be directly at `inputs/tools/orbis-pub-cmd.exe`.
Keep the files together; the builder invokes the command-line tool for you.

```text
inputs/
  base.pkg
  update.pkg
  RB4DX-PS4.zip
  tools/
    orbis-pub-cmd.exe
    orbis-pub-prx.dll
    ext/
    ...                    <- keep the rest of the tool package here too
```

The linked tool download was checked against the validated executable hash.
Game files, Deluxe assets, and packaging tools are not included in this
repository; everything you place in `inputs/` is ignored by Git.

### Deluxe: ZIP or extracted folder?

**Using the complete ZIP is recommended.** On the Deluxe website, choose
**PlayStation 4/ShadPS4 (Rivals/2.21)**, including when building for PS5. The
website tracks the latest build; the ZIP link in the table selects Nightly
8a7dbef while that artifact remains available.

If you prefer an extracted folder, the download contains:

```text
GoldHEN/
  RB4DX/                   <- copy this folder to inputs/RB4DX/
    ps4/
      config/
      dx/
      ...
  plugins/
  plugins.ini
hen/
  plugins.ini
```

Copy **`GoldHEN/RB4DX` to `inputs/RB4DX`**, keeping all its contents. The final
path must be `inputs/RB4DX/ps4/`. The separate `hen` folder contains loader
configuration, not assets.

Keep the download's original filename: **`RB4DX-PS4.zip`**. The builder checks
`inputs/RB4DX-PS4.zip` first, then the older `inputs/Deluxe.zip` name, then
`inputs/RB4DX/`. To select the extracted folder when a ZIP is also present, use
`-Deluxe ".\inputs\RB4DX"`.

**No manual plugin download is needed.** Dependency setup fetches its source
into `.cache/plugin/`. A `.prx` alone does not contain the assets, and changing
the bundled PRX does not change the compiled source. A ZIP with a different
PRX hash is rejected; see [compatibility](docs/COMPATIBILITY.md).

## 3. Build the PKG

With the layout above, run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Distro Ubuntu-24.04
```

The first run creates a local Python environment, downloads the pinned public
dependencies, and installs Clang 18, LLD 18, and .NET 8 in Ubuntu. `sudo` may
ask for your Ubuntu password. `ExecutionPolicy Bypass` applies only to this process.

Use `-Distro Ubuntu` if that is your installed distribution's name. Add
`-SkipSystemPackages` if the required Linux tools are already installed.

The eight-stage workflow can take tens of minutes. Logs are saved in
`.work/<build>/logs/`; packaging progress is in
`.work/<build>/staging/img-create.log`.

Each run produces:

```text
dist/<build>/
  UP8802-CUSA02084_00-ROCKBAND4PS40000-A0221-V0100.pkg
  build-report.json
  SHA256SUMS.txt
  INSTALL.txt
```

The PKG is a **complete update**, about **11.74 GB** for the current snapshot.
It does not include additional DLC. The builder operates locally on your PC.

## 4. Install and test on PS5

1. Close Rock Band 4 and disable RB4DX PRX autoload entries.
2. Back up your save data and `/data/RB4DX/`. Keep your working update for rollback.
3. Check the generated PKG against `SHA256SUMS.txt`.
4. Install it as an update for **CUSA02084** using your console's PKG installer.
   Keep the base game, DLC, and save data installed.
5. Check the Deluxe logo, `Deluxe Options`, and version **RB4DX Nightly 8a7dbef**.
   Play a full song through the results screen.

Bundled assets are read from `/app0/RB4DX/`. Preferences and customizations are
stored in `/data/RB4DX/` and may override bundled files.

## Other commands

Check your inputs without preparing dependencies or building a PKG:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -CheckOnly
```

Prepare dependencies separately:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Distro Ubuntu-24.04
```

Add `-CompileOnly` to compile and audit the executable without building a PKG.
To keep inputs elsewhere, use explicit paths:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Base "D:\RB4\base.pkg" -Update "D:\RB4\update.pkg" -Deluxe "D:\Mods\RB4DX-PS4.zip" -Packager "C:\Tools\Fake PKG Tools 3.87" -Distro Ubuntu-24.04
```

## Troubleshooting

| Problem | Check |
| --- | --- |
| Missing or unsupported packager | Put the complete linked v7 tool package in `inputs/tools/`, with `orbis-pub-cmd.exe` directly inside it. A different executable hash is rejected. |
| Unsupported base/update hash | Compare with the [supported hashes](docs/COMPATIBILITY.md#supported-hashes); the filename alone does not identify the build. |
| Missing `RB4DX` | Use the complete Deluxe ZIP or `GoldHEN/RB4DX`, keeping `ps4/config` and `ps4/dx`. |
| Different `RB4DX-Plugin.prx` | Use the linked Deluxe snapshot. Another PRX hash needs a compatibility review. |
| Ubuntu or compiler tools not found | Check `wsl -l -v`, pass the correct `-Distro`, and rerun `install.ps1`. Omit `-SkipSystemPackages` when tools are missing. |
| Executable differs from the reference | Keep the logs and tool versions; the builder stops before packaging. |
| Script path error with brackets | Move the project to a simple path such as `C:\RB4DX-Builder`. |
| Built PKG does not launch | Keep `build-report.json`, check the installation, and return to your working update. |

See [architecture](docs/ARCHITECTURE.md), [validation](docs/VALIDATION.md),
[publishing](docs/PUBLISHING.md), and [licenses and credits](THIRD_PARTY.md)
for technical details.

Independent, unofficial project. Credits to
[LlysiX/RB4DX-Plugin](https://github.com/LlysiX/RB4DX-Plugin),
[MiloHax / Rock Band 4 Deluxe](https://rb4dx.milohax.org/),
[LibOrbisPkg](https://github.com/maxton/LibOrbisPkg), and
[OpenOrbis](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain).
