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
| Current bundle PRX, if included in the ZIP | `f7fc4901dfb3cdcc0ee43d94185b0d5d8aa6c997f69510564fe7aa2edfd2b582` |

The reference PKGs are local packages with a passcode of 32 zeros. Encrypted
retail inputs, other regions, and other repacks are not supported in this release.
An edition with the same ID and version may have a different hash and fail the
profile check; that does not mean it is corrupt.

Supporting another package requires reviewing its executable, metadata, and
association with the base game. Changing a hash in the JSON does not constitute
that review. The 19 functions, available space boundaries, imports, and 29 PlayGo
chunks are specific to the reviewed build.

## Packager download and layout

Use **Fake PKG Tools 3.87, CyB1K v7**:
[download ZIP](https://github.com/CyB1K/PS4-Fake-PKG-Tools-3.87/archive/refs/tags/v7.zip)
or [release page](https://github.com/CyB1K/PS4-Fake-PKG-Tools-3.87/releases/tag/v7).
The linked ZIP was downloaded and checked on December 17, 2026; its
`orbis-pub-cmd.exe` matches the supported hash above.

Copy the complete extracted tool package contents into `inputs/tools/`, with
`orbis-pub-cmd.exe` directly inside that folder. Keep its DLLs, `ext/`, and other
files together. This is the default location; `-Packager` is only needed to
select a different folder or executable. The download provenance is recorded
in `dependencies.lock.json`.

## What changes when you select another Deluxe bundle

Get the packaged PS4 assets from the official
[Deluxe downloads page](https://rb4dx.milohax.org/downloads.html). The current
download was checked on December 17, 2026: the latest successful build is
**Nightly 8a7dbef**, commit `8a7dbef88971be7a8dcf4d9e54dbb922aa7ce0c0`.
The plugin's latest source commit remains
`93a2962eaccb81a524b1b9f93c5d5172286d099e`. The bundle's download URL, workflow
run, artifact ID, and ZIP SHA256 are recorded in `dependencies.lock.json`. See the
[download and folder instructions](../README.md#2-fill-the-inputs-folder)
for supported input layouts.

Assets come from the ZIP or folder you select. The manifest is recreated on
each run and verified against the final PKG's
contents. Each build uses an empty folder, so it does not retain leftover assets
from a previous ZIP.

Dependency setup downloads the pinned plugin source into `.cache/plugin/`
automatically; no manual plugin download or placement is required. The plugin
is compiled from that source. The builder does not extract or convert code from
an arbitrary PRX. A different PRX inside the bundle is rejected;
updating that code requires adapting the bridge and reviewing its hooks and
signatures.

If you provide only the asset folder, the report notes this: the folder cannot
prove which plugin revision it requires. The current Nightly 8a7dbef assets
are awaiting a PS5 gameplay test, even when all their copies and hashes verify
successfully. The completed hardware test applies to the earlier Nightly 1a46f53
assets. Build reports keep these validation records separate.

## Firmware and test limitations

The profile's library offsets correspond to the reference environment:
PS5 Pro, firmware 13.60 / kstuff-ng 1.04 / ShadowMount 1.7beta12. Only names and
numeric offsets are distributed; console libraries are not included. Startup checks four resolved
imports before linking their calls. This check reduces linking errors but does
not certify other firmware versions.

Hardware testing with the earlier Nightly 1a46f53 assets covered game startup,
the Deluxe logo and menu, and one full song through the results screen without issues.

This builder does not include a 120 FPS mode or a lyric scrolling patch.
