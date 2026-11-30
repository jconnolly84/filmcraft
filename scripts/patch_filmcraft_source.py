"""Apply the school patches to the FilmCraft source and the craft-libs source it compiles.

Usage:  python scripts/patch_filmcraft_source.py <filmcraft source dir> <craft-libs checkout dir>

The build workflow runs `cargo fetch --locked` in the official FilmCraft v0.21.0 source first, then
calls this with that source and cargo's git checkout of storytold/craft-libs at the revision
FilmCraft v0.21.0 pins (a4db799563c9…), so nothing about the dependency tree changes.

Every change except patch 1 is wrapped in `cfg!(target_arch = "wasm32")`: the desktop builds are
unchanged; only the browser build is affected.

Patch 1 — H.264 / MP4 export in the browser (craft-libs; upstream issue storytold/filmcraft#4635,
fix in PR storytold/filmcraft#4636):
  In v0.21.0 every H.264 export in the web build fails with "cannot build the 1-thread pool:
  operation not supported on this platform", because the encoder builds a rayon thread pool even
  on wasm32, where there are no threads. The change is the one in upstream PR #4636: build no pool
  on wasm32, so the work runs on the calling thread. Drop it once a release includes the fix.

Patches 2–6 — only offer what works in a browser (James, 30 Nov 2026: "only make available
options that will run in a browser"). Each item was tested in the web build first; see
FILMCRAFT-REPORT.md for the results.
  2. Export formats (export crate, `available`): in the browser only H.264 MP4, animated GIF, WAV,
     AAC and MP3 count as available. This removes them from the Export screen's Format list (3)
     and the presets list (4), and the export command refuses the others. Removed: H.265 and AV1
     (no encoder at all), ProRes, DNxHR, APV, MXF and Motion-JPEG (about 90 MB for 4 seconds, too
     big and slow for students), image sequences (one browser download per frame), AIFF and FLAC
     (work, but WAV/MP3 cover them).
  3. Export screen: the Format list shows only available formats, and the "Hardware Encoding"
     option is hidden (the browser build has no hardware encoder).
  4. Export presets: only presets whose format is available, without 4K (2160p) and 10-bit H.264
     ("High 10") presets, which are too heavy in a browser.
  5. Menus: commands that fail or cannot work in the browser are left out of the menu bar and
     refused if a shortcut asks for them (list WEB_HIDDEN below, each one tested).
  6. Timeline: the microphone (voice-over record) button on audio tracks is hidden; the browser
     build has only a "Synthetic Input" device and records nothing. Text to Speech still works.
  7. Export screen: the Location (folder) row is hidden; in the browser every export is a
     download, and the folder button does nothing.

Each patch replaces an exact block of text and fails loudly if the source has changed, so a future
upgrade cannot silently skip it. Running it twice is harmless.
"""
from pathlib import Path
import sys

if len(sys.argv) != 3:
    raise SystemExit(__doc__)
roots = {'filmcraft': Path(sys.argv[1]), 'craft-libs': Path(sys.argv[2])}

# 1 ------------------------------------------------------------------------------------------------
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

# 2 ------------------------------------------------------------------------------------------------
AVAILABLE_OLD = """pub fn available(format: Format) -> bool {
    if !Format::ALL.contains(&format) {
        return false;
    }"""
AVAILABLE_NEW = """pub fn available(format: Format) -> bool {
    if !Format::ALL.contains(&format) {
        return false;
    }
    // School patch: in the browser only the formats tested to work well there are offered.
    if cfg!(target_arch = "wasm32") && !matches!(format, Format::H264 | Format::Gif | Format::Wav | Format::Aac | Format::Mp3) {
        return false;
    }"""

# 3 ------------------------------------------------------------------------------------------------
FORMAT_OLD = """                let labels: Vec<(String, Option<&str>)> = Format::ALL.iter().map(|f| (f.label().to_string(), unavailable_why(*f))).collect();
                if let Some(i) = combo_why(ui, &mut reg, "export.format", ex.settings.format.label(), &labels, ui.available_width() - 4.0) {
                    let f = Format::ALL[i];"""
FORMAT_NEW = """                // School patch: in the browser list only the formats that work there.
                let formats: Vec<Format> =
                    Format::ALL.iter().copied().filter(|f| !cfg!(target_arch = "wasm32") || filmcraft_engine::export::available(*f)).collect();
                let labels: Vec<(String, Option<&str>)> = formats.iter().map(|f| (f.label().to_string(), unavailable_why(*f))).collect();
                if let Some(i) = combo_why(ui, &mut reg, "export.format", ex.settings.format.label(), &labels, ui.available_width() - 4.0) {
                    let f = formats[i];"""
HW_OLD = """            if !hevc {
                row(ui, t, "Hardware Encoding", |ui| {"""
HW_NEW = """            // School patch: no hardware encoder in the browser, so no option for it.
            if !hevc && !cfg!(target_arch = "wasm32") {
                row(ui, t, "Hardware Encoding", |ui| {"""

# 4 ------------------------------------------------------------------------------------------------
PRESETS_OLD = """/// Every built-in preset, in browser order.
pub fn builtin_presets() -> Vec<ExportPreset> {"""
PRESETS_NEW = """/// Every built-in preset, in browser order.
pub fn builtin_presets() -> Vec<ExportPreset> {
    let mut v = builtin_presets_all();
    // School patch: in the browser keep only presets that work well there (no 4K, no 10-bit).
    if cfg!(target_arch = "wasm32") {
        v.retain(|p| crate::available(p.settings.format) && !p.name.contains("2160p") && !p.name.contains("High 10"));
    }
    v
}

fn builtin_presets_all() -> Vec<ExportPreset> {"""

# 5 ------------------------------------------------------------------------------------------------
WEB_HIDDEN = [
    # render previews: "render previews are not available here (no preview folder)"
    'sequence.renderEffectsInToOut', 'sequence.renderInToOut', 'sequence.renderSelection', 'sequence.renderAudio',
    'sequence.deleteRenderFiles', 'sequence.deleteRenderFilesInToOut',
    # proxies: "operation not supported on this platform"
    'media.createProxies', 'media.attachProxies', 'media.detachProxies', 'media.reconnectFullRes', 'media.toggleProxies',
    'project.ingestSettings',
    # need real folders on disk
    'file.projectManager', 'file.projectSettings.scratchDisks', 'help.revealLogFiles', 'file.importFromMediaBrowser',
    'window.panel.MediaBrowser', 'file.importImageSequence', 'file.saveAsTemplate',
    # speech-to-text is not built into the web build ("built without the `whisper` feature")
    'sequence.transcribe', 'transcript.generate', 'transcript.delete', 'transcript.removePauses',
    'transcript.removeFillers', 'transcript.createCaptions', 'app.settings.mediaAnalysis',
    # fail in the browser: decode errors ("WebCodecs: decoding", "resampled audio window overflows")
    'clip.sceneEditDetection', 'clip.remix.enable', 'clip.remix.properties', 'clip.remix.revert',
    'file.exportAaf', 'file.exportOmf',
    # graphics template packages (file installs; not usable in a browser session)
    'graphics.template.install', 'graphics.template.export', 'file.exportGraphicsTemplate',
    # desktop-only settings and actions
    'app.checkForUpdates', 'app.settings.mediaCache', 'app.settings.plugins', 'app.settings.audioHardware',
]
HIDDEN_RUST = ',\n'.join(f'    "{i}"' for i in WEB_HIDDEN)
MENU_OLD = """            enabled: true,
            checked: None,
        });
    }
    out
}

/// Shortcut text for menus in this OS's notation"""
MENU_NEW = """            enabled: true,
            checked: None,
        });
    }
    // School patch: in the browser leave out what does not work there (tested 30 Nov 2026).
    if cfg!(target_arch = "wasm32") {
        out.retain(|it| !WEB_HIDDEN.contains(&it.id.as_str()));
    }
    out
}

/// School patch: menu commands that fail or cannot work in the browser build (see
/// scripts/patch_filmcraft_source.py in jconnolly84/filmcraft for why each one is here).
pub const WEB_HIDDEN: &[&str] = &[
""" + HIDDEN_RUST + """,
];

/// Shortcut text for menus in this OS's notation"""
INVOKE_OLD = """pub fn invoke(app: &mut FilmcraftApp, ctx: &egui::Context, id: &str, params: Value) -> Result<Value, String> {
    if text_field_window(ctx).is_some() && edits_text(id) {"""
INVOKE_NEW = """pub fn invoke(app: &mut FilmcraftApp, ctx: &egui::Context, id: &str, params: Value) -> Result<Value, String> {
    // School patch: a shortcut for a command hidden in the browser does nothing but say so.
    if cfg!(target_arch = "wasm32") && WEB_HIDDEN.contains(&id) {
        return Err(format!("{id} is not available in the browser version"));
    }
    if text_field_window(ctx).is_some() && edits_text(id) {"""

# 6 ------------------------------------------------------------------------------------------------
VO_OLD = """        if let Some(a) = crate::panels::voiceover::header_button(app, ui, r.track, vr, visible, label, t) {
            *vo_action = Some(a);
        }"""
VO_NEW = """        // School patch: no microphone in the browser build, so no voice-over record button.
        if !cfg!(target_arch = "wasm32")
            && let Some(a) = crate::panels::voiceover::header_button(app, ui, r.track, vr, visible, label, t)
        {
            *vo_action = Some(a);
        }"""

# 7 ------------------------------------------------------------------------------------------------
LOCATION_OLD = """            row(ui, &t, tl!("Location"), |ui| {
                let r = ui.small_button("…");
                reg.add("export.location.browse", r.rect, "Choose folder");
                pick_folder = r.clicked();
                if let Some(v) = draft_text(ui, &mut reg, "export.location", &ex.location, tl!("Folder")) {
                    ex.location = v;
                }
            });"""
LOCATION_NEW = """            // School patch: in the browser every export goes to the Downloads folder; the folder
            // chooser does nothing there, so the Location row is hidden.
            if !cfg!(target_arch = "wasm32") {
                row(ui, &t, tl!("Location"), |ui| {
                    let r = ui.small_button("…");
                    reg.add("export.location.browse", r.rect, "Choose folder");
                    pick_folder = r.clicked();
                    if let Some(v) = draft_text(ui, &mut reg, "export.location", &ex.location, tl!("Folder")) {
                        ex.location = v;
                    }
                });
            }"""

PATCHES = [
    ('craft-libs', 'crates/video/src/h264/encode/mod.rs', H264_OLD, H264_NEW),
    ('filmcraft', 'crates/export/src/registry.rs', AVAILABLE_OLD, AVAILABLE_NEW),
    ('filmcraft', 'crates/ui-egui/src/panels/export_mode/settings.rs', FORMAT_OLD, FORMAT_NEW),
    ('filmcraft', 'crates/ui-egui/src/panels/export_mode/settings.rs', HW_OLD, HW_NEW),
    ('filmcraft', 'crates/export/src/presets.rs', PRESETS_OLD, PRESETS_NEW),
    ('filmcraft', 'crates/ui-egui/src/menus.rs', MENU_OLD, MENU_NEW),
    ('filmcraft', 'crates/ui-egui/src/menus.rs', INVOKE_OLD, INVOKE_NEW),
    ('filmcraft', 'crates/ui-egui/src/panels/timeline/headers.rs', VO_OLD, VO_NEW),
    ('filmcraft', 'crates/ui-egui/src/panels/export_mode/settings.rs', LOCATION_OLD, LOCATION_NEW),
]

for root, relative, old, new in PATCHES:
    path = roots[root] / relative
    text = path.read_bytes().decode('utf-8')
    if new in text:  # checked first: some replacements contain their original text
        print(f'already patched {root}:{relative}')
        continue
    if text.count(old) != 1:
        raise SystemExit(f'{root}:{relative}: expected exactly one match for the patch context, found {text.count(old)}')
    path.write_bytes(text.replace(old, new).encode('utf-8'))
    print(f'patched {root}:{relative}')
