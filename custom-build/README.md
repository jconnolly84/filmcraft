# Custom build

`web/` is FilmCraft **v0.21.0** built from the official source (storytold/filmcraft at
1d72183d, the v0.21.0 tag) by `.github/workflows/build-custom-filmcraft.yml` (run 46401246089), with
the patches in `scripts/patch_filmcraft_source.py` (diff in `source.patch`):

- **H.264 / MP4 export in the browser.** The official v0.21.0 web build fails every H.264 export with
  "cannot build the 1-thread pool" (storytold/filmcraft#4635). The patch is the change in the open
  upstream fix, PR storytold/filmcraft#4636, applied to the encoder in storytold/craft-libs at the
  revision v0.21.0 pins: no thread pool on wasm32. Native builds are unaffected.
- **Only options that work in a browser** (patches 2–7, browser build only): see the script's
  docstring for every hidden format, preset, menu command and button, and why.

`BUILD.json` lists every file's SHA-256; `scripts/prepare_filmcraft.py` checks them before each deploy.

**When a FilmCraft release contains the export fix:** drop patch 1 from the script, point the build
workflow at the new tag and rebuild (patches 2–7 keep the browser build to working options). Only if
those are no longer wanted, vendor the release with `scripts/vendor_release.py` and delete
`custom-build/BUILD.json` and `custom-build/web/` (the Pages workflow then serves `vendor/`).

**Rebuild** (e.g. after changing the patch): run the workflow, then
`gh run download <run> -R jconnolly84/filmcraft -n filmcraft-custom-web -D <dir>` and
`python scripts/import_custom_build.py <dir>`, and commit `custom-build/`.
