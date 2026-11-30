/* One-click MP4 export (H.264 + AAC at the sequence's own size and frame rate) and Save project.
   FilmCraft offers the finished file as a browser download. */
(() => {
  const {ready, exec, toast} = window.FC;
  const button = document.getElementById('export-mp4');
  const status = document.getElementById('export-status');
  const PRESET = 'Match Source – Adaptive High Bitrate';
  let running = null;

  const safeName = (name) => (name || 'my-film').replace(/[^\w\- ]+/g, '').trim().replace(/\s+/g, '-') || 'my-film';

  async function poll(job) {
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
      toast(`Your MP4 is ready (${(j.result.bytes / 1048576).toFixed(1)} MB, ${Math.round(j.result.seconds)} s to make). It is in your Downloads folder.`, {ms: 15000});
    } else {
      status.textContent = 'Export stopped.';
      toast('The export stopped: ' + (j.status || 'unknown error'), {kind: 'warn', ms: 0});
    }
    return true;
  }

  button.addEventListener('click', async () => {
    if (running) { toast('An export is already running. Wait for it to finish.'); return; }
    try {
      await ready();
      const seq = await exec('sequence.inspect').catch(() => null);
      if (!seq || !seq.durationFrames) { toast('There is nothing on the timeline to export yet. Drag some clips onto it first.', {kind: 'warn'}); return; }
      button.disabled = true;
      status.textContent = 'Starting export…';
      const result = await exec('file.exportMedia', {preset: PRESET, format: 'h264', path: `/exports/${safeName(seq.name)}.mp4`, range: 'entire'});
      running = result.job;
      const timer = setInterval(async () => {
        try { if (await poll(running)) { clearInterval(timer); running = null; button.disabled = false; } }
        catch { /* keep polling */ }
      }, 1500);
    } catch (error) {
      button.disabled = false; running = null;
      status.textContent = '';
      toast('Export could not start: ' + error.message, {kind: 'warn', ms: 0});
    }
  });

  document.getElementById('save-project').addEventListener('click', async () => {
    try {
      const p = await exec('project.inspect');
      await exec('file.saveAs', {path: `/projects/${safeName(p.name === 'Untitled' ? 'my-film' : p.name)}.fcproj`});
      toast('Project saved to your Downloads (.fcproj). Keep it in the same folder as your clips.', {ms: 12000});
    } catch (error) { toast('Could not save: ' + error.message, {kind: 'warn', ms: 0}); }
  });
})();
