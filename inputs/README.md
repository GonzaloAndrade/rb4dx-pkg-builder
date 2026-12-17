# Place your files here

Place these files here to use the default paths:

- `base.pkg`: US 01.00 base game supported by the profile.
- `update.pkg`: original US 02.21 update supported by the profile.
- `Deluxe.zip`: the packaged ZIP from the official
  [Deluxe downloads page](https://rb4dx.milohax.org/downloads.html), using the
  **PlayStation 4/ShadPS4 (Rivals/2.21)** download. Rename the ZIP to `Deluxe.zip`.
  The tested asset revision is **Nightly 1a46f53**; the latest download may differ.

Alternatively, extract the ZIP and copy its complete `RB4DX` folder here, with
`RB4DX/ps4/config/rb_config.dta_dta_ps4` and `RB4DX/ps4/dx/` intact. The builder
uses this folder automatically if `Deluxe.zip` is absent. To select it when a
ZIP is also present, add `-Deluxe ".\inputs\RB4DX"` to the build command.

**Do not put plugin source code here.** Dependency setup downloads the pinned
source automatically into `.cache/plugin/`. A separate `.prx` is not required.
If a ZIP contains a different `RB4DX-Plugin.prx`, it is rejected; using only an
asset folder does not establish its compatibility with the pinned plugin.

Specify the packager with `-Packager`; it can stay in another folder.
All these input files are excluded from Git. Do not upload them to the repository.

See [the main README](../README.md#2-download-deluxe-and-select-your-files) for
the complete setup and build commands.
