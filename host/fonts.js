/* School fonts (the same library as PhotoCraft and VectorCraft, in school-fonts/).
   Every family is listed in FilmCraft's font menus from the start; a font's file is downloaded
   only when a title first uses it. Needs the custom build's patch 8 (scripts/patch_filmcraft_source.py):
     filmcraft.schoolFontsRegister(rows)  rows: [family, style, weight, italic, file]
     filmcraft.schoolFontsWanted()        files a title asked for since the last call
     filmcraft.schoolFontProvide(file, bytes)
     command fonts.schoolLoaded           redraws cached frames */
window.FCFonts = (() => {
  const {ready, exec} = window.FC;
  const BASE = './school-fonts/';
  let library = null;          // school-fonts.json
  let byFamily = new Map();    // lower-case family -> family entry
  const loaded = new Set();    // files handed to FilmCraft
  const loading = new Map();   // file -> promise
  let registeredFor = null;    // the window.filmcraft object we registered with

  async function catalog() {
    if (!library) {
      const r = await fetch(BASE + 'school-fonts.json');
      if (!r.ok) throw new Error('school-fonts.json: HTTP ' + r.status);
      library = await r.json();
      byFamily = new Map(library.families.map(f => [f.family.toLowerCase(), f]));
    }
    return library;
  }

  /* Hand one font file to FilmCraft (once). */
  function load(api, file) {
    if (loaded.has(file)) return Promise.resolve(true);
    if (loading.has(file)) return loading.get(file);
    const p = (async () => {
      try {
        const r = await fetch(BASE + file);
        if (!r.ok) throw new Error('HTTP ' + r.status);
        const bytes = new Uint8Array(await r.arrayBuffer());
        // The array must belong to the editor's frame for the app's type check.
        const FrameU8 = window.FC.frame.contentWindow.Uint8Array;
        const ok = api.schoolFontProvide(file, new FrameU8(bytes));
        if (ok) loaded.add(file);
        return ok;
      } catch (e) {
        console.warn('school font', file, e);
        return false;
      } finally {
        loading.delete(file);
      }
    })();
    loading.set(file, p);
    return p;
  }

  let refresh = null;
  function redrawSoon() {
    clearTimeout(refresh);
    refresh = setTimeout(() => exec('fonts.schoolLoaded').catch(() => {}), 60);
  }

  async function serveWanted(api) {
    let wanted = [];
    try { wanted = api.schoolFontsWanted() || []; } catch { return; }
    if (!wanted.length) return;
    const results = await Promise.all(Array.from(wanted, f => load(api, f)));
    if (results.some(Boolean)) redrawSoon();
  }

  /* Download every school font the open film uses (before an export, after opening a project). */
  async function preloadUsed() {
    const api = await ready();
    if (!api.schoolFontsRegister) return 0;
    await catalog();
    let used = [];
    try { used = await exec('graphics.fonts.used'); } catch { return 0; }
    const files = [];
    for (const u of used || []) {
      const fam = byFamily.get(String(u.family || '').toLowerCase());
      if (fam) fam.faces.forEach(f => files.push(f.file));
    }
    await serveWanted(api);
    const results = await Promise.all(files.map(f => load(api, f)));
    await Promise.all(Array.from(loading.values()));
    if (results.some(Boolean)) {
      await exec('fonts.schoolLoaded').catch(() => {});
    }
    return files.length;
  }

  async function start() {
    const api = await ready();
    if (!api.schoolFontsRegister || registeredFor === api) return;
    registeredFor = api;
    loaded.clear();
    const lib = await catalog();
    const rows = [];
    for (const fam of lib.families) {
      for (const f of fam.faces) rows.push([fam.family, f.style, f.weight, !!f.italic, f.file]);
    }
    const n = api.schoolFontsRegister(rows);
    console.info(`School fonts: ${lib.families.length} families listed (${n} new faces), loaded when used.`);
    const timer = setInterval(() => {
      if (window.FC.api() !== api) { clearInterval(timer); return; }
      serveWanted(api);
    }, 250);
    preloadUsed().catch(() => {});
  }

  document.addEventListener('fc-ready', () => start().catch(e => console.warn('school fonts', e)));
  ready().then(() => start()).catch(() => {});

  return {catalog, preloadUsed, loaded};
})();
