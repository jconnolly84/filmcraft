"""Apply the school patch to the craft-libs source a FilmCraft build compiles.

Usage:  python scripts/patch_filmcraft_source.py <craft-libs checkout dir>

The build workflow runs `cargo fetch --locked` in the official FilmCraft source first, then calls
this on cargo's git checkout of storytold/craft-libs at the revision FilmCraft v0.21.0 pins
(a4db799563c9…), so nothing else about the dependency tree changes.

The patch — H.264 / MP4 export in the browser (upstream issue storytold/filmcraft#4635, fix in
PR storytold/filmcraft#4636):
  In v0.21.0 every H.264 export in the web build fails with "cannot build the 1-thread pool:
  operation not supported on this platform", because the encoder builds a rayon thread pool even
  on wasm32, where there are no threads. The change is the one in upstream PR #4636 (written
  for the encoder before it moved from FilmCraft into craft-libs' crates/video): build no pool on
  wasm32, so the work runs on the calling thread; native builds are unchanged.
  Drop this patch once a FilmCraft release includes the fix.

The patch replaces an exact block of text and fails loudly if the source has changed, so a
future upgrade cannot silently skip it. Running it twice is harmless.
"""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit(__doc__)
src = Path(sys.argv[1])

H264_OLD = """            pool: Some(
                rayon::ThreadPoolBuilder::new()
                    .num_threads(threads)
                    .build()
                    .map_err(|e| Error::InvalidConfig(format!("cannot build the {threads}-thread pool: {e}")))?,
            ),"""
H264_NEW = """            // School patch (= upstream PR storytold/filmcraft#4636): no thread pool on wasm32.
            pool: if cfg!(target_arch = "wasm32") {
                None
            } else {
                Some(
                    rayon::ThreadPoolBuilder::new()
                        .num_threads(threads)
                        .build()
                        .map_err(|e| Error::InvalidConfig(format!("cannot build the {threads}-thread pool: {e}")))?,
                )
            },"""

PATCHES = [
    ('crates/video/src/h264/encode/mod.rs', H264_OLD, H264_NEW),
]

for relative, old, new in PATCHES:
    path = src / relative
    text = path.read_bytes().decode('utf-8')
    if text.count(new) == 1 and text.count(old) == 0:
        print(f'already patched {relative}')
        continue
    if text.count(old) != 1:
        raise SystemExit(f'{relative}: expected exactly one match for the patch context, found {text.count(old)}')
    path.write_bytes(text.replace(old, new).encode('utf-8'))
    print(f'patched {relative}')
