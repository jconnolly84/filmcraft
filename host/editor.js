/* Load the editor in the frame, keeping renderer flags (?webgl, ?cpu, …) and any fragment. */
(() => {
  const frame = document.getElementById('editor');
  if (!frame.src) frame.src = './filmcraft/' + window.location.search + window.location.hash;
})();
