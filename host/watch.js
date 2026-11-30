/* Warnings for heavy clips (4K, HEVC, very long) and reminders to save. */
(() => {
  const {ready, exec, toast} = window.FC;
  const checked = new Set();
  let lastSaveReminder = Date.now();
  const SAVE_EVERY_MS = 10 * 60 * 1000;

  function field(meta, name) {
    const f = (meta.fields || []).find(x => x.name === name);
    return f ? String(f.value) : '';
  }
  function seconds(timecode) {
    const m = /^(\d+):(\d+):(\d+)/.exec(timecode || '');
    return m ? (+m[1]) * 3600 + (+m[2]) * 60 + (+m[3]) : 0;
  }

  async function checkClips() {
    const p = await exec('project.inspect');
    const items = [];
    const walk = (node) => (node.children || []).forEach(c => { if (c.children) walk(c); else items.push(c); });
    walk(p.root || {});
    for (const item of items) {
      if (item.type !== 'Movie' || checked.has(item.item)) continue;
      checked.add(item.item);
      const meta = await exec('metadata.get', {item: item.item}).catch(() => null);
      if (!meta) continue;
      const size = /(\d+)\s*x\s*(\d+)/.exec(field(meta, 'Video Info'));
      const width = size ? Math.max(+size[1], +size[2]) : 0;
      const codec = field(meta, 'Video Codec');
      const long = seconds(field(meta, 'Media Duration')) > 180;
      const reasons = [];
      if (width > 1920) reasons.push('it is 4K');
      if (/hevc|h\.?265/i.test(codec)) reasons.push('it uses HEVC (iPhone "High Efficiency")');
      if (long) reasons.push('it is longer than 3 minutes');
      if (reasons.length) {
        toast(`"${item.name}" may make FilmCraft slow or run out of memory on school computers because ${reasons.join(' and ')}. ` +
          'If it struggles: use 1080p clips (on iPhone: Settings ▸ Camera ▸ Formats ▸ Most Compatible, and Record Video ▸ 1080p), or cut long clips into shorter ones first.',
        {kind: 'warn', ms: 0});
      }
    }
    if (p.dirty && Date.now() - lastSaveReminder > SAVE_EVERY_MS) {
      lastSaveReminder = Date.now();
      toast('Reminder: click Save project now and then to keep a copy of your film.', {ms: 12000});
    }
  }

  document.addEventListener('fc-ready', () => {
    checked.clear();
    lastSaveReminder = Date.now();
  });
  ready().then(() => setInterval(() => checkClips().catch(() => {}), 4000)).catch(() => {});
})();
