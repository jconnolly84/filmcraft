/* Only one top-bar panel open at a time; closing one returns keyboard focus to the editor. */
(() => {
  const panels = document.querySelectorAll('#host-toolbar > details');
  for (const panel of panels) {
    panel.addEventListener('toggle', () => {
      if (panel.open) panels.forEach(other => { if (other !== panel) other.open = false; });
      else window.FC.focusEditor();
    });
  }
})();
