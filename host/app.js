/* Talks to FilmCraft in the same-origin frame through its documented window.filmcraft API
   (docs/web.md upstream): the same commands as its menus, so nothing in the app is patched. */
window.FC = (() => {
  const frame = document.getElementById('editor');
  if (!frame.src) {
    // Pass renderer flags (?webgl, ?cpu, ?nowebcodecs) on to the app; host-only flags stay here.
    const flags = new URLSearchParams(window.location.search);
    flags.delete('lowmem');
    const extra = flags.toString().replace(/=(&|$)/g, '$1');
    frame.src = './filmcraft/?empty' + (extra ? '&' + extra : '') + window.location.hash;
  }
  let readyPromise = null;

  function api() { try { return frame.contentWindow && frame.contentWindow.filmcraft; } catch { return null; } }

  /* Resolves with window.filmcraft once the app has started; rejects if it failed to start. */
  function ready() {
    if (readyPromise) return readyPromise;
    readyPromise = new Promise((resolve, reject) => {
      const check = () => {
        let load = null;
        try { load = frame.contentWindow && frame.contentWindow.filmcraftLoad; } catch { /* not yet */ }
        if (load && load.readyMs && api()) return resolve(api());
        if (load && load.error) return reject(new Error(load.error));
        setTimeout(check, 250);
      };
      check();
    });
    return readyPromise;
  }
  frame.addEventListener('load', () => { readyPromise = null; ready().then(() => document.dispatchEvent(new CustomEvent('fc-ready'))).catch(() => {}); });

  const exec = async (command, params = {}) => (await ready()).execute(command, params);
  const menu = async (command, params) => (await ready()).request('ui.menu.invoke', params ? {command, params} : {command});
  const request = async (method, params = {}) => (await ready()).request(method, params);

  /* Small message at the bottom of the page. */
  const toastBox = document.getElementById('toasts');
  function toast(text, {kind = 'info', ms = 9000, html = false} = {}) {
    const item = document.createElement('div');
    item.className = 'toast ' + kind;
    item.setAttribute('role', kind === 'warn' ? 'alert' : 'status');
    const body = document.createElement('div');
    if (html) body.innerHTML = text; else body.textContent = text;
    const close = document.createElement('button');
    close.type = 'button'; close.textContent = 'OK'; close.addEventListener('click', () => item.remove());
    item.append(body, close);
    toastBox.append(item);
    if (ms) setTimeout(() => item.remove(), ms);
    return item;
  }

  function focusEditor() { frame.focus(); }

  return {frame, api, ready, exec, menu, request, toast, focusEditor};
})();
