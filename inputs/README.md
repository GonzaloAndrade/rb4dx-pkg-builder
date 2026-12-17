# Place your inputs here

Use this layout for the default build command:

```text
inputs/
  base.pkg                 <- US CUSA02084 01.00
  update.pkg               <- original US CUSA02084 02.21
  RB4DX-PS4.zip             <- complete Deluxe download, original filename
  tools/
    orbis-pub-cmd.exe
    orbis-pub-prx.dll
    ext/
    ...                    <- all remaining packager files
```

- **Deluxe:** [download Nightly 8a7dbef](https://nightly.link/hmxmilohax/rock-band-4-deluxe/actions/runs/45105335015/RB4DX-PS4.zip)
  or visit the [download page](https://rb4dx.milohax.org/downloads.html).
  Keep the ZIP intact with its original name, `RB4DX-PS4.zip`.
- **Fake PKG Tools 3.87, CyB1K v7:** [download ZIP](https://github.com/CyB1K/PS4-Fake-PKG-Tools-3.87/archive/refs/tags/v7.zip).
  Open its extracted `PS4-Fake-PKG-Tools-3.87-7` folder and copy all its contents
  into `tools/`. Keep the DLLs and `ext/` folder beside `orbis-pub-cmd.exe`.
- **Game PKGs:** supply your own files matching the
  [supported hashes](../docs/COMPATIBILITY.md#supported-hashes).

For extracted Deluxe assets, copy **`GoldHEN/RB4DX` to `inputs/RB4DX`** so that
`inputs/RB4DX/ps4/config` and `inputs/RB4DX/ps4/dx` exist. The separate `hen`
folder contains loader configuration, not assets. Automatic selection checks
`RB4DX-PS4.zip`, then the older `Deluxe.zip` name, then `RB4DX/`. Add
`-Deluxe ".\inputs\RB4DX"` to select the folder explicitly when a ZIP is present.

Plugin source is downloaded automatically into `.cache/plugin/`. You do not
need to put plugin code or a separate PRX here. The current Deluxe assets still
need a PS5 gameplay test; see [validation](../docs/VALIDATION.md).

All input files and tools are excluded from Git. See the
[main README](../README.md#2-fill-the-inputs-folder) for the build command and
options for using files in other locations.
