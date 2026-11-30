/* Simple tools (default) vs More tools. Simple closes the panels students rarely need; More tools
   restores FilmCraft's own Editing workspace with every panel. Uses FilmCraft's documented
   window.closePanel and workspace commands, so the app itself is unchanged. */
(() => {
  const {ready, menu, toast} = window.FC;
  const button = document.getElementById('toggle-tools');
  const key = 'filmcraft.moreTools';
  const HIDDEN_IN_SIMPLE = ['Source', 'EffectControls', 'AudioClipMixer', 'Metadata', 'MediaBrowser',
    'Libraries', 'Info', 'Markers', 'History', 'Text'];
  let more = false;
  try { more = localStorage.getItem(key) === 'true'; } catch { /* default */ }

  async function apply() {
    await ready();
    await menu('window.workspace.editing');
    await menu('window.workspace.reset').catch(() => {});
    // The Media Browser shows the browser's own file list, not this computer's folders: never shown.
    await menu('window.closePanel', {panel: 'MediaBrowser'}).catch(() => {});
    if (!more) {
      for (const panel of HIDDEN_IN_SIMPLE) await menu('window.closePanel', {panel}).catch(() => {});
    }
    button.textContent = more ? 'Simple tools' : 'More tools';
    button.setAttribute('aria-pressed', String(more));
    button.title = more ? 'Hide the advanced panels again' : 'Show every panel (effect controls, source monitor, audio mixer, history…)';
  }

  button.addEventListener('click', async () => {
    more = !more;
    try { localStorage.setItem(key, String(more)); } catch { /* session only */ }
    try { await apply(); } catch (error) { toast('Could not change the layout: ' + error.message, {kind: 'warn'}); }
  });
  document.addEventListener('fc-ready', () => apply().catch(() => {}));
})();
