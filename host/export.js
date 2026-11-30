/* Export (only choices tested to work in the browser) and Save project.
   FilmCraft offers each finished file as a browser download. */
(() => {
  const {ready, exec, toast} = window.FC;
  const status = document.getElementById('export-status');
  const buttons = document.querySelectorAll('[data-export]');
  // Built-in FilmCraft presets; every one was exported and checked in the browser build.
  const CHOICES = {
    mp4: {preset: 'Match Source – Adaptive High Bitrate', format: 'h264', ext: 'mp4', what: 'MP4 video'},
    small: {preset: 'Match Source – Adaptive Low Bitrate', format: 'h264', ext: 'mp4', what: 'smaller MP4 video'},
    gif: {preset: 'Animated GIF 640×360', format: 'gif', ext: 'gif', what: 'animated GIF'},
    mp3: {preset: 'MP3 48 kHz 320 kbps', format: 'mp3', ext: 'mp3', what: 'MP3 sound file'},
  };
  let running = null;

  const safeName = (name) => (name || 'my-film').replace(/[^\w\- ]+/g, '').trim().replace(/\s+/g, '-') || 'my-film';
  const setBusy = (busy) => buttons.forEach(b => { b.disabled = busy; });

  async function poll(job, what) {
    const jobs = await exec('jobs.list');
    const j = jobs.find(x => x.id === job);
    if (!j) return true;
    if (!j.finished) {
      const eta = j.etaSeconds ? `, about ${Math.max(1, Math.round(j.etaSeconds / 60))} min left` : '';
      status.textContent = `Exporting ${Math.round((j.progress || 0) * 100)}%${eta}. Keep this tab open.`;
      return false;
    }
    if (j.result && j.result.path) {
      status.textContent = 'Export finished: check your Downloads.';
      toast(`Your ${what} is ready (${(j.result.bytes / 1048576).toFixed(1)} MB, ${Math.round(j.result.seconds)} s to make). It is in your Downloads folder.`, {ms: 15000});
    } else {
      status.textContent = 'Export stopped.';
      toast('The export stopped: ' + (j.status || 'unknown error'), {kind: 'warn', ms: 0});
    }
    return true;
  }

  async function start(choice) {
    if (running) { toast('An export is already running. Wait for it to finish.'); return; }
    const c = CHOICES[choice];
    try {
      await ready();
      const seq = await exec('sequence.inspect').catch(() => null);
      if (!seq || !seq.durationFrames) { toast('There is nothing on the timeline to export yet. Drag some clips onto it first.', {kind: 'warn'}); return; }
      setBusy(true);
      document.getElementById('export-more').open = false;
      status.textContent = 'Getting your fonts ready…';
      // Every school font the film uses must be downloaded before the frames are made.
      if (window.FCFonts) await window.FCFonts.preloadUsed().catch(() => {});
      status.textContent = 'Starting export…';
      const result = await exec('file.exportMedia', {preset: c.preset, format: c.format, path: `/exports/${safeName(seq.name)}.${c.ext}`, range: 'entire'});
      running = result.job;
      const timer = setInterval(async () => {
        try { if (await poll(running, c.what)) { clearInterval(timer); running = null; setBusy(false); } }
        catch { /* keep polling */ }
      }, 1500);
    } catch (error) {
      setBusy(false); running = null;
      status.textContent = '';
      toast('Export could not start: ' + error.message, {kind: 'warn', ms: 0});
    }
  }
  buttons.forEach(b => b.addEventListener('click', () => start(b.dataset.export)));

  document.getElementById('save-project').addEventListener('click', async () => {
    try {
      const p = await exec('project.inspect');
      await exec('file.saveAs', {path: `/projects/${safeName(p.name === 'Untitled' ? 'my-film' : p.name)}.fcproj`});
      toast('Project saved to your Downloads (.fcproj). Keep it in the same folder as your clips.', {ms: 12000});
    } catch (error) { toast('Could not save: ' + error.message, {kind: 'warn', ms: 0}); }
  });
})();
