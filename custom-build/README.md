# Custom build

`web/` is FilmCraft **v0.21.0** built from the official source (storytold/filmcraft at
1d72183d, the v0.21.0 tag) by `.github/workflows/build-custom-filmcraft.yml` (run 46392961684), with
one patch, shown in `source.patch`:

- **H.264 / MP4 export in the browser.** The official v0.21.0 web build fails every H.264 export with
  "cannot build the 1-thread pool" (storytold/filmcraft#4635). The patch is the change in the open
  upstream fix, PR storytold/filmcraft#4636, applied to the encoder in storytold/craft-libs at the
  revision v0.21.0 pins: no thread pool on wasm32. Native builds are unaffected.

`BUILD.json` lists every file's SHA-256; `scripts/prepare_filmcraft.py` checks them before each deploy.

**Remove the patch** once a FilmCraft release contains the fix: vendor that release with
`scripts/vendor_release.py` and delete `custom-build/BUILD.json` and `custom-build/web/` (the Pages
workflow then serves `vendor/filmcraft/web/`).

**Rebuild** (e.g. after changing the patch): run the workflow, then
`gh run download <run> -R jconnolly84/filmcraft -n filmcraft-custom-web -D <dir>` and
`python scripts/import_custom_build.py <dir>`, and commit `custom-build/`.
