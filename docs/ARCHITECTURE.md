# How the update is generated

The entry point is `build.ps1`; `install.ps1` sets up the tools.
`builder.py` provides the `setup`, `check`, and `build` commands.

1. **Inputs:** headers, content ID, profile hashes, asset structure, and packager
   are checked. The builder opens the original files for reading.
2. **Dependencies:** the plugin, LibOrbisPkg, and OpenOrbis headers are pinned by
   commit. The OpenOrbis v0.5.4 sysroot is verified by SHA256. The local LibOrbisPkg
   patch is applied to a copy, and the resulting text is verified.
3. **Isolated workspace:** `.work/<UTC>-<identifier>/` receives a copy of the code,
   headers, and selected assets. It does not reuse staging data from another build.
4. **Executable:** the SELF is extracted from the update, its hash is checked,
   and an ELF view is reconstructed for inspection. The adapter generates a
   derivative of the plugin without modifying the original checkout.
5. **Compilation:** Clang/LLD 18 generate freestanding x86-64 code. Two builds
   must produce the same executable and match the static reference. The SELF
   size and headers are preserved. The code occupies previously empty space;
   19 entry points and a sorting gate are connected through jumps, with
   trampolines for displaced instructions.
6. **State and files:** the bridge preserves registers and stack alignment,
   validates imports, initializes once, and reserves its own writable state.
   `/app0/RB4DX/` contains assets; `/data/RB4DX/` contains changes and preferences.
   The customization index has two copies with checksums and recovery.
7. **Original content:** LibOrbisPkg extracts and verifies the original files.
   Its PFSC reader fills each decompressed block: a partial DeflateStream read
   is not treated as a complete block. The packager extracts the original
   metadata from `Sc0`; metadata that the SDK must regenerate is removed.
8. **PKG:** an update project is created, linked to the US 01.00 base game and
   retaining its 29 chunks. The external tool builds the container. The original
   `npbind.dat` is restored if the packager generated an empty one, and hashes
   and the fake signature of the affected metadata are recalculated.
9. **Verification:** container integrity and the hashes of original files,
   assets, and the executable inside the PKG are checked; SFO, trophies,
   NPTITLE, and NPBIND must match the game. The known format-reader exception
   for encrypted TROPCONF.SFM is accepted only if it also occurs with the
   original update; container integrity must pass separately.
10. **Output:** `dist/<identifier>/` receives only the verified PKG and its
    reports. The builder does not perform installation operations on the console.

Verified byte-for-byte reproducibility applies to the **executable**. An identical
complete PKG across dates, machines, or tool versions is not guaranteed: the
container may include variable metadata. Each output records its own SHA256 and
the tools used.

## Organization

```text
core/          static bridge, adapter, compilation, and verifiers
rb4builder/    dependency setup, inputs, and orchestration
patches/       local LibOrbisPkg changes and .NET 8 project
profiles/      profile for the specific game build and console environment
docs/          compatibility, validation, and publishing
tests/         input bundle handling checks
tools/         source code ZIP export
.cache/        downloaded dependencies; ignored by Git
.work/         local builds and logs; ignored by Git
dist/          generated PKGs and reports; ignored by Git
```
