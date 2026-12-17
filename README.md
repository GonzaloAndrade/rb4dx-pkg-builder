![Rock Band 4 Deluxe on PS5 with a concert stage, rhythm highway, and PlayStation 5 console](docs/assets/rb4dx-ps5-banner.png)

# RB4DX Static PKG Builder

Turn **your Rock Band 4 files and Deluxe assets** into a PS4 update with the
plugin integrated into the executable. The result is intended to run on a
modified PS5, without loading an RB4DX PRX when starting the game.

**Status: experimental, with a successful reference hardware test.** The user
confirmed that the game launches, displays the Deluxe logo and options menu,
and completes a full song through the results screen without issues.
See [what has been tested](docs/VALIDATION.md).

## Before you start

This first release supports one specific profile:

| Component | Supported |
| --- | --- |
| Game | Rock Band 4 **US, CUSA02084** |
| Base game | **01.00**, PKG matching the profile |
| Input update | **Original 02.21**, without this patch |
| Plugin code | [`93a2962eaccb81a524b1b9f93c5d5172286d099e`](https://github.com/LlysiX/RB4DX-Plugin/tree/93a2962eaccb81a524b1b9f93c5d5172286d099e) |
| Deluxe assets | Folder or ZIP containing `RB4DX/ps4/`; tested reference: **Nightly 1a46f53** |
| Reference console | PS5 **13.60**, kstuff-ng **1.04** |
| Also tested with | ShadowMount **1.7beta12** |

**The 01.00 base game is also required.** The packager uses it to associate the
new update with the installed game. Providing only the update and a PRX is not enough.

You can select a different set of Deluxe assets: the builder includes the selected
files and records their hashes. **The plugin code remains pinned to the commit
in the table.** If the ZIP includes a different `RB4DX-Plugin.prx`, the builder
stops: integrating code from another revision requires adapting and reviewing
the patch. If you provide only assets, their compatibility with that code cannot
be determined automatically. [Compatibility details](docs/COMPATIBILITY.md).

This repository contains code and documentation. You supply the PKGs, Deluxe
assets, game executables, and packaging tools; they are not included in the
project download.

## 1. Set up Windows once

You need:

- 64-bit Windows 10/11 with **Ubuntu 24.04 on WSL 2** already initialized.
- [Python 3.11 or later](https://www.python.org/downloads/windows/) and [Git for Windows](https://git-scm.com/downloads/win).
- Internet access to set up the public dependencies.
- An NTFS drive with **80 GiB of free space recommended**; the builder requires at
  least 60 GiB in addition to the input files.
- Your **validated 3.87** packager folder, containing `orbis-pub-cmd.exe` and its
  dependencies. The project does not distribute or download it. Its exact hash
  is listed in [compatibility](docs/COMPATIBILITY.md).

If you do not have WSL yet, the [Microsoft guide](https://learn.microsoft.com/windows/wsl/install)
explains how to install it. From PowerShell as administrator:

```powershell
wsl --install -d Ubuntu-24.04
```

Restart if Windows asks, open Ubuntu, and create your username and password.
This system setup step may require a restart; the project command does not
perform it for you. Check the installed name with `wsl -l -v`: use that name
with `-Distro`.

Extract or clone this project into a simple path, such as
`C:\RB4DX-Builder`. Avoid brackets in the **project** path when using Windows
PowerShell 5.1; your input paths can contain spaces and brackets.
Open PowerShell in the project folder.

## 2. Select your files

You can keep them in their current locations. The command accepts full paths
and different filenames; it does not modify the originals.

If you prefer the simple layout, prepare:

```text
inputs/
  base.pkg       <- US 01.00 base game
  update.pkg     <- original US 02.21 update
  Deluxe.zip     <- complete Deluxe ZIP containing an RB4DX folder
```

You can also use `inputs/RB4DX/` instead of `Deluxe.zip`. Do not use just the
`.prx` file: the menus, configuration files, and visual resources would be missing.

**PKGs are checked by SHA256 before use.** A package with a different hash is
rejected by this first profile, even if its name or version matches. Do not
disable this check to try another region or a different repack.

## 3. Build the PKG with one command

With the files in `inputs/`, run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Distro Ubuntu-24.04 -Packager "C:\My tools\Fake PKG Tools 3.87"
```

The first run creates a local Python environment, fetches the pinned revisions
of public source code, and installs Clang 18, LLD 18, and .NET 8 inside Ubuntu.
`sudo` may ask for your Ubuntu user password. `ExecutionPolicy Bypass` applies
only to that PowerShell process.

If your distribution is named `Ubuntu`, use `-Distro Ubuntu` or omit that argument.
If the Linux tools are already installed, add `-SkipSystemPackages` to skip `apt`.

To use files in other folders:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Base "D:\RB4\base-US.pkg" -Update "D:\RB4\update-02.21.pkg" -Deluxe "D:\Mods\Deluxe.zip" -Packager "C:\Tools\Fake PKG Tools 3.87" -Distro Ubuntu-24.04
```

The program displays eight stages. Packaging and verification may take several
minutes; details are saved in `.work/<build>/logs/`.

Each run uses a new working folder and generates:

```text
dist/<build>/
  UP8802-CUSA02084_00-ROCKBAND4PS40000-A0221-V0100.pkg
  build-report.json
  SHA256SUMS.txt
  INSTALL.txt
```

**This is a complete update, not a differential patch of a few kilobytes.** The
reference output is about 11.28 GB. It does not include additional DLC.

## 4. Install and check on the console

The command above generates the file on your PC; **it does not connect to your PS5**.

1. Close Rock Band 4 and disable RB4DX PRX autoload entries. The plugin is already
   integrated into this update.
2. Back up your save data and the entire `/data/RB4DX/` folder. Keep your working
   update so you can reinstall it.
3. Check the PKG's SHA256 against `SHA256SUMS.txt`.
4. Use the PKG installer already on your console and install it as an update for
   **CUSA02084**. This method does not require uninstalling the base game, DLC,
   or save data.
5. Launch the game, check the Deluxe logo and `Deluxe Options`, and play a full
   song through the results screen.

Bundled assets are read from `/app0/RB4DX/`. Preferences and customizations are
stored under `/data/RB4DX/`. Existing customizations may override files included
in the PKG; changing the input ZIP does not guarantee those customizations
will disappear.

## Other useful commands

Check the files without setting up dependencies or generating a PKG:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -CheckOnly -Packager "C:\Tools\Fake PKG Tools 3.87"
```

Set up dependencies only:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Distro Ubuntu-24.04
```

Add `-CompileOnly` to the build command to compile and audit the executable
without extracting all game files or generating a PKG.

## Troubleshooting

| Message or situation | What to check |
| --- | --- |
| Unsupported base/update hash | Check the supported hashes; the filename does not prove it is the same build. |
| Missing `RB4DX` | Select the complete ZIP or the folder containing `ps4/config` and `ps4/dx`. |
| Different `RB4DX-Plugin.prx` | That revision needs an adapter; replacing the PRX does not change the compiled code. |
| Ubuntu is not found | Run `wsl -l -v` and pass its name with `-Distro`. |
| .NET 8 or Clang 18 is unavailable | Use Ubuntu 24.04 and rerun `install.ps1`; do not use `-SkipSystemPackages` if tools are missing. |
| The executable differs from the reference | The builder stops before packaging; keep the logs and tool versions. |
| Error opening a script in a path with brackets | Move the project to a simple path such as `C:\RB4DX-Builder`. |
| The PKG was built but the game does not launch | Keep `build-report.json`, check the installation, and return to the working update; do not delete save data or the base game as a first step. |

To understand the process and its checks, see
[architecture](docs/ARCHITECTURE.md). To upload this project to a repository,
see [publishing](docs/PUBLISHING.md).

Independent, unofficial project. Credits to
[LlysiX/RB4DX-Plugin](https://github.com/LlysiX/RB4DX-Plugin),
[MiloHax / Rock Band 4 Deluxe](https://rb4dx.milohax.org/),
[LibOrbisPkg](https://github.com/maxton/LibOrbisPkg), and
[OpenOrbis](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain).
See [licenses and third parties](THIRD_PARTY.md).
