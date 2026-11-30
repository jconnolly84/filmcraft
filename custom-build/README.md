# Custom build

Empty on purpose: the site serves the official FilmCraft release from `vendor/filmcraft/` unchanged.

If a source patch is ever needed (as jconnolly84/vectorcraft does), a workflow would build the
official tag with the patch applied, and its output would be imported here as `web/` plus
`BUILD.json` (`{"workflow_run": …, "files": {path: sha256}}`). `scripts/prepare_filmcraft.py`
then serves this build instead of the vendored release.
