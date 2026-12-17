# Publishing the project

Publish the source code in this folder. Do not publish the original working
directory, downloaded dependencies, or files produced during a build.

`.gitignore` excludes inputs, `.cache`, `.work`, `.venv`, `dist`, packages,
executables, binary assets, and local configuration.

To create a source distribution without relying on Git state:

```powershell
python .\tools\make_release.py
```

The ZIP is created alongside the project folder as
`rb4dx-pkg-builder-0.1.0-source.zip`. It uses an allowlist of folders and files,
rejects game/tool binaries, and adds `SOURCE-SHA256SUMS.txt`. It contains the
code and LibOrbisPkg changes; it does not include downloaded plugin source code
or Deluxe files.

To initialize a repository from a fresh copy:

```powershell
git init
git add .
git status --short
git diff --cached --stat
```

Review the staged files, create your commit, and configure your remote repository.
If you received this folder with Git already initialized and files staged, start
with `git status --short`. Local setup does not create a remote repository or
publish files on its own.

The earlier patch with Nightly 1a46f53 completed a full song through the results
screen without issues. The current Nightly 8a7dbef assets still need a hardware
test; see [validation](VALIDATION.md). For each release,
record the tested environment and build hashes, and repeat hardware testing
when the integration or inputs change. A successful reference test does not
establish compatibility with every PS5 or every version of Deluxe.
