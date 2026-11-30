/* Low-memory settings for computers that report 4 GB of RAM or less (most school Chromebooks), or
   when the page is opened with ?lowmem. Measured with three 1080p clips: about 1.07 GB instead of
   1.47 GB for the browser, with the same playback. Uses FilmCraft preferences, nothing patched. */
(() => {
  const {exec, request} = window.FC;
  const params = new URLSearchParams(window.location.search);
  const low = params.has('lowmem') || (navigator.deviceMemory && navigator.deviceMemory <= 4);
  if (!low) return;
  document.addEventListener('fc-ready', async () => {
    try {
      await exec('prefs.set', {values: {'memory.frameCacheMb': 256, 'playback.draftDecode': true}});
      await request('ui.set', {program: {res: 'Quarter'}});
      document.getElementById('toolbar-info').insertAdjacentHTML('beforeend', ' &middot; <span title="Smaller preview cache and quarter-size preview to save memory">low-memory mode</span>');
    } catch { /* keep FilmCraft's defaults */ }
  });
})();
