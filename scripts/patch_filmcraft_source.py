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

Patch 8 — the school font library (James, 30 Nov 2026: "add the school fonts (same fonts we use
in PhotoCraft and VectorCraft) to FilmCraft"). Only the web build uses it; desktop is unchanged.
  The 148 families of font-library/ (270 faces, 62 MB) are listed in every font menu without being
  downloaded. The host page (host/fonts.js) registers each face by name (family, style, weight,
  italic, file) through `filmcraft.schoolFontsRegister(rows)`; a face's file is fetched only when
  a title first uses it: the text crate reports it in `filmcraft.schoolFontsWanted()`, the host
  page fetches the file and hands it over with `filmcraft.schoolFontProvide(file, bytes)`, then
  runs the query command `fonts.schoolLoaded`, which bumps the view revision so cached preview
  frames are redrawn (the graphic raster cache also keys on a font "epoch"). Until the bytes
  arrive a title draws in the fallback font. Projects store only family + style names, so saved
  projects reopen with the same fonts.
    a. crates/text/src/fonts.rs: a face whose file is `school:<path>` gets its bytes from the
       host-provided store, and is not cached as missing while it waits.
    b. crates/text/src/fonts.rs (appended): the store, register / provide / wanted / epoch.
    c. crates/render/src/graphic_clip.rs: the raster cache key includes the font epoch.
    d. crates/render/src/lib.rs: re-export filmcraft_text (the web crate reaches it through the
       engine, so no Cargo.toml / Cargo.lock change).
    e. crates/engine/src/graphics.rs: query command `fonts.schoolLoaded`.
    f. apps/filmcraft-web/src/api.rs: the three `window.filmcraft` functions above.
    g. crates/text/src/layout.rs: the text layout cache key includes the font epoch (otherwise a
       title laid out before its font arrived kept the fallback font and lost its spaces).
    h. crates/text/src/render.rs: a glyph outline is not cached as empty while its face's file
       is still on its way.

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

# 8 ------------------------------------------------------------------------------------------------
FONT_BYTES_OLD = """impl Face {
    fn bytes(&self) -> Option<&[u8]> {
        self.bytes
            .get_or_init(|| match &self.info.data {"""
FONT_BYTES_NEW = """impl Face {
    fn bytes(&self) -> Option<&[u8]> {
        // School patch 8: a school-library face (`school:<file>`) gets its bytes from the host page
        // on first use; while they are on their way it reads as missing, without caching that.
        if let FaceData::File(p) = &self.info.data
            && self.bytes.get().is_none()
            && let Some(file) = p.to_str().and_then(|s| s.strip_prefix(SCHOOL_PREFIX))
        {
            let data = school_bytes(file)?;
            let _ = self.bytes.set(Some(FaceBytes::Shared(data)));
        }
        self.bytes
            .get_or_init(|| match &self.info.data {"""

FONT_LIBRARY = """
// ---- School font library (jconnolly84/filmcraft scripts/patch_filmcraft_source.py, patch 8) ----
// The host page registers the library's faces by name, fetches a face's file when a title first
// uses it (`school_wanted`) and hands the bytes over (`school_provide`).

/// Path prefix of a school-library face: `FaceData::File("school:fonts/lobster/Lobster-Regular.ttf")`.
pub const SCHOOL_PREFIX: &str = "school:";

#[derive(Default)]
struct SchoolStore {
    bytes: std::collections::HashMap<String, Arc<Vec<u8>>>,
    wanted: std::collections::BTreeSet<String>,
}

fn school_store() -> &'static std::sync::Mutex<SchoolStore> {
    static S: OnceLock<std::sync::Mutex<SchoolStore>> = OnceLock::new();
    S.get_or_init(Default::default)
}

static SCHOOL_EPOCH: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);

/// The bytes of a school face, or None (and the file is noted as wanted) when not here yet.
fn school_bytes(file: &str) -> Option<Arc<Vec<u8>>> {
    let mut s = school_store().lock().unwrap_or_else(PoisonError::into_inner);
    match s.bytes.get(file) {
        Some(b) => Some(b.clone()),
        None => {
            s.wanted.insert(file.to_string());
            None
        }
    }
}

/// Register school faces by name: (family, style, weight, italic, file). Pairs of family + style
/// already present (bundled fonts) are skipped. Returns how many were added.
pub fn school_register(rows: Vec<(String, String, u16, bool, String)>) -> usize {
    let mut d = db().write().unwrap_or_else(PoisonError::into_inner);
    let mut n = 0;
    for (family, style, weight, italic, file) in rows {
        if family.is_empty() || file.is_empty() {
            continue;
        }
        if d.faces.iter().any(|g| g.info.family.eq_ignore_ascii_case(&family) && g.info.style.eq_ignore_ascii_case(&style)) {
            continue;
        }
        let data = FaceData::File(PathBuf::from(format!("{SCHOOL_PREFIX}{file}")));
        push(&mut d, FaceInfo { family, style, weight, italic, index: 0, data, origin: "school" });
        n += 1;
    }
    n
}

/// The bytes of a school face's file arrived. False when they are not a font.
pub fn school_provide(file: &str, data: Vec<u8>) -> bool {
    if FontRef::from_index(&data, 0).is_err() {
        return false;
    }
    let mut s = school_store().lock().unwrap_or_else(PoisonError::into_inner);
    s.wanted.remove(file);
    s.bytes.insert(file.to_string(), Arc::new(data));
    SCHOOL_EPOCH.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
    true
}

/// Files a title asked for since the last call (the host page fetches them).
pub fn school_wanted() -> Vec<String> {
    let mut s = school_store().lock().unwrap_or_else(PoisonError::into_inner);
    std::mem::take(&mut s.wanted).into_iter().collect()
}

/// Bumped whenever a school face's bytes arrive (cache keys of drawn text include it).
pub fn school_epoch() -> u64 {
    SCHOOL_EPOCH.load(std::sync::atomic::Ordering::Relaxed)
}
"""

RASTER_OLD = """    (cw, ch).hash(&mut hs);
    let key = hs.finish();"""
RASTER_NEW = """    (cw, ch).hash(&mut hs);
    filmcraft_text::fonts::school_epoch().hash(&mut hs); // School patch 8: redraw when a font arrives
    let key = hs.finish();"""

RENDER_LIB_OLD = """pub mod audio;
pub mod audio_fx;"""
RENDER_LIB_NEW = """/// School patch 8: lets the web crate reach the font database through the engine.
pub use filmcraft_text as text;
pub mod audio;
pub mod audio_fx;"""

FONTS_CMD_OLD = """            Ok(json!(filmcraft_text::families().into_iter().map(|(f, st)| json!({"family": f, "styles": st})).collect::<Vec<_>>()))
        }),
    ];"""
FONTS_CMD_NEW = """            Ok(json!(filmcraft_text::families().into_iter().map(|(f, st)| json!({"family": f, "styles": st})).collect::<Vec<_>>()))
        }),
        // School patch 8: a school font's file arrived; redraw cached frames (not an edit).
        query("fonts.schoolLoaded", "School Fonts Loaded", "{}", |s, _| {
            s.bump_view();
            Ok(json!({"epoch": filmcraft_text::fonts::school_epoch()}))
        }),
    ];"""

API_OLD = """                crate::import::open_project_file(file).await.map(|v| to_js(&v)).map_err(|e| JsValue::from(js_sys::Error::new(&e)))
            }))
        })
        .into_js_value(),
    )?;
    Ok(())
}"""
API_NEW = """                crate::import::open_project_file(file).await.map(|v| to_js(&v)).map_err(|e| JsValue::from(js_sys::Error::new(&e)))
            }))
        })
        .into_js_value(),
    )?;
    // School patch 8: the school font library (the host page fetches the files; host/fonts.js).
    set_fn(
        &obj,
        "schoolFontsRegister",
        Closure::<dyn Fn(JsValue) -> JsValue>::new(|rows: JsValue| {
            let rows = from_js(&rows)
                .as_array()
                .map(|a| {
                    a.iter()
                        .filter_map(|r| {
                            let r = r.as_array()?;
                            Some((
                                r.first()?.as_str()?.to_string(),
                                r.get(1)?.as_str()?.to_string(),
                                r.get(2)?.as_u64()?.min(1000) as u16,
                                r.get(3)?.as_bool()?,
                                r.get(4)?.as_str()?.to_string(),
                            ))
                        })
                        .collect::<Vec<_>>()
                })
                .unwrap_or_default();
            let n = filmcraft_engine::render::text::fonts::school_register(rows);
            crate::repaint();
            JsValue::from(n as u32)
        })
        .into_js_value(),
    )?;
    set_fn(
        &obj,
        "schoolFontsWanted",
        Closure::<dyn Fn() -> JsValue>::new(|| to_js(&json!(filmcraft_engine::render::text::fonts::school_wanted()))).into_js_value(),
    )?;
    set_fn(
        &obj,
        "schoolFontProvide",
        Closure::<dyn Fn(String, JsValue) -> JsValue>::new(|file: String, data: JsValue| {
            let ok = data.dyn_ref::<js_sys::Uint8Array>().is_some_and(|d| filmcraft_engine::render::text::fonts::school_provide(&file, d.to_vec()));
            crate::repaint();
            JsValue::from(ok)
        })
        .into_js_value(),
    )?;
    Ok(())
}"""

LAYOUT_OLD = """    runs.hash(&mut h);
    let key = h.finish();"""
LAYOUT_NEW = """    runs.hash(&mut h);
    crate::fonts::school_epoch().hash(&mut h); // School patch 8: lay out again when a font arrives
    let key = h.finish();"""

OUTLINE_OLD = """    let f = fonts::face(face);
    let v = f.font().and_then(|font| {"""
OUTLINE_NEW = """    let f = fonts::face(face);
    f.font()?; // School patch 8: not cached as empty while the face's file is on its way
    let v = f.font().and_then(|font| {"""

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
    ('filmcraft', 'crates/text/src/fonts.rs', FONT_BYTES_OLD, FONT_BYTES_NEW),
    ('filmcraft', 'crates/render/src/graphic_clip.rs', RASTER_OLD, RASTER_NEW),
    ('filmcraft', 'crates/render/src/lib.rs', RENDER_LIB_OLD, RENDER_LIB_NEW),
    ('filmcraft', 'crates/engine/src/graphics.rs', FONTS_CMD_OLD, FONTS_CMD_NEW),
    ('filmcraft', 'apps/filmcraft-web/src/api.rs', API_OLD, API_NEW),
    ('filmcraft', 'crates/text/src/layout.rs', LAYOUT_OLD, LAYOUT_NEW),
    ('filmcraft', 'crates/text/src/render.rs', OUTLINE_OLD, OUTLINE_NEW),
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

# 8b: append the school font store to the text crate's font database (once).
fonts_rs = roots['filmcraft'] / 'crates/text/src/fonts.rs'
text = fonts_rs.read_bytes().decode('utf-8')
if 'fn school_register' in text:
    print('already patched filmcraft:crates/text/src/fonts.rs (school font store)')
else:
    fonts_rs.write_bytes((text.rstrip('\n') + '\n' + FONT_LIBRARY).encode('utf-8'))
    print('patched filmcraft:crates/text/src/fonts.rs (school font store)')
