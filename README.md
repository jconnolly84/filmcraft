# FilmCraft for iMedia

Online FilmCraft for iMedia students (trial): https://jconnolly84.github.io/filmcraft/

- **Editor:** the official [storytold/filmcraft](https://github.com/storytold/filmcraft) **v0.21.0**
  web release by the [ArtCraft](https://getartcraft.com/apps/filmcraft) team, unchanged. It runs
  entirely in the browser (Rust compiled to WebAssembly): clips are never uploaded.
- **Host page** (`host/`): a student layer around the unchanged editor, driven through FilmCraft's
  documented `window.filmcraft` API (the same commands as its menus):
  - **Welcome screen:** Start a new film, Carry on with my last film (FilmCraft's own crash copy),
    Open my project (.fcproj), 1-minute quick tour.
  - **Templates** (`host/templates.js`): School project (1920×1080, 25 fps), 30-second advert
    (same, with markers for hook / message / call to action / end card), Social media clip
    (1080×1920, 30 fps, 60 s marker). Students never choose frame sizes, rates or codecs.
  - **Simple tools by default:** Program, Properties + Essential Graphics, Project + Effects, Tools,
    Timeline and meters. **More tools** restores FilmCraft's full Editing workspace (Source
    monitor, Effect Controls, mixers, History…). Uses `window.closePanel`; nothing is patched.
  - **Export MP4** (H.264 + AAC, "Match Source – Adaptive High Bitrate", browser download) with
    progress, **Save project** (.fcproj download), **Help** (seven short how-tos), **Recovery**
    notes, warnings for 4K / HEVC / very long clips, a save reminder every 10 minutes, Full
    screen and Hide tools.

## Credits and licence

FilmCraft is © the ArtCraft team and contributors, licensed under MIT OR Apache-2.0. The release's
`LICENSE-APACHE`, `LICENSE-MIT`, `NOTICE` and font licences are served unchanged with the app at
[`filmcraft/NOTICE`](https://jconnolly84.github.io/filmcraft/filmcraft/NOTICE). The ArtCraft name
and logos are trademarks of the ArtCraft team. This site is an independent school deployment and
is not made or endorsed by them.

## How it is built

1. **Vendor the release:** download `filmcraft-web-<ver>.zip` and `SHA256SUMS.txt` from the
   official [release page](https://github.com/storytold/filmcraft/releases) (e.g.
   `gh release download v0.21.0 -R storytold/filmcraft -p 'filmcraft-web-*.zip' -p SHA256SUMS.txt`),
   then `python scripts/vendor_release.py filmcraft-web-<ver>.zip SHA256SUMS.txt v<ver>`. The
   script refuses a zip whose SHA-256 differs from `SHA256SUMS.txt`, extracts it to
   `vendor/filmcraft/web/` and records every file's hash in `vendor/filmcraft/RELEASE.json`.
2. **Pages workflow** (`.github/workflows/filmcraft-pages.yml`, on push): `scripts/prepare_filmcraft.py`
   checks every app file against its manifest, stages the app at `/filmcraft/` and the host page
   (`host/`) at `/`.
3. **Custom build (only if ever needed):** if `custom-build/BUILD.json` exists, the Pages workflow
   serves `custom-build/web/` instead of the official release. See `custom-build/README.md`.

## Upgrading

Vendor the new release as in step 1, test it, and commit `vendor/`.
