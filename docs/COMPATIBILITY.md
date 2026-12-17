# Compatibility of the first profile

This builder targets a specific build. It is not a universal converter for PS4
games or plugin revisions.

## Supported hashes

These are verified before extracting or modifying copies of the files:

| Input | SHA256 |
| --- | --- |
| US CUSA02084 01.00 base game | `8a83b9d00581c353f8498f129ed3ceeaaab4b78b0926e390f432859f90193327` |
| Original US CUSA02084 02.21 update | `28d04f9c48417ce3ea4d7c2269058356a29ee688edd76e2c702fcc478bf20a4d` |
| Original update SELF | `5aa24d05aff60f87dbf6f4275bfab6ed97ce9de050c684dc1b09d5bc7336672f` |
| Validated `orbis-pub-cmd.exe` 3.87 | `9d136a27a0739555329e46b61208b7105d4c5aea5644cbf8052bfed4250d0e1b` |
| Reference PRX, if included in the ZIP | `329d20e73aa0a294d5c940e4080b52e2a0c8bdfa854620a8edfc549f6e87dd0d` |

The reference PKGs are local packages with a passcode of 32 zeros. Encrypted
retail inputs, other regions, and other repacks are not supported in this release.
An edition with the same ID and version may have a different hash and fail the
profile check; that does not mean it is corrupt.

Supporting another package requires reviewing its executable, metadata, and
association with the base game. Changing a hash in the JSON does not constitute
that review. The 19 functions, available space boundaries, imports, and 29 PlayGo
chunks are specific to the reviewed build.

## What changes when you select another Deluxe bundle

Get the packaged PS4 assets from the official
[Deluxe downloads page](https://rb4dx.milohax.org/downloads.html). The current
download may differ from the tested Nightly 1a46f53 bundle. See the
[download and folder instructions](../README.md#2-download-deluxe-and-select-your-files)
for supported input layouts.

Assets come from the ZIP or folder you select. Their count is not fixed at 692:
the manifest is recreated on each run and verified against the final PKG's
contents. Each build uses an empty folder, so it does not retain leftover assets
from a previous ZIP.

Dependency setup downloads the pinned plugin source into `.cache/plugin/`
automatically; no manual plugin download or placement is required. The plugin
is compiled from that source. The builder does not extract or convert code from
an arbitrary PRX. A different PRX inside the bundle is rejected;
updating that code requires adapting the bridge and reviewing its hooks and
signatures.

If you provide only the asset folder, the report notes this: the folder cannot
prove which plugin revision it requires. Assets other than Nightly 1a46f53 are
recorded as untested on the console, even if all their copies and hashes verify
successfully.

## Firmware and test limitations

The profile's library offsets correspond to the reference environment:
PS5 13.60 / kstuff-ng 1.04. Only names and numeric offsets are
distributed; console libraries are not included. Startup checks four resolved
imports before linking their calls. This check reduces linking errors but does
not certify other firmware versions.

Hardware testing in the reference environment covered game startup, the Deluxe
logo and menu, and one full song through the results screen without issues.
Testing also covered ShadowMount 1.7beta12.

This builder does not include a 120 FPS mode or a lyric scrolling patch.
