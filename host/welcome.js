/* Welcome screen: new film from a template, carry on, open a project, quick tour. */
(() => {
  const {ready, exec, toast, focusEditor} = window.FC;
  const $ = (id) => document.getElementById(id);
  const box = $('welcome');
  const views = ['welcome-main', 'welcome-templates', 'welcome-tour'];
  const show = (id) => views.forEach(v => { $(v).hidden = v !== id; });
  let hasWork = false;

  async function projectState() {
    try {
      const p = await exec('project.inspect');
      return {items: (p.root && p.root.children || []).length, dirty: p.dirty, name: p.name};
    } catch { return {items: 0, dirty: false}; }
  }

  async function open() {
    box.hidden = false;
    $('welcome-error').hidden = true;
    try {
      await ready();
      const state = await projectState();
      hasWork = state.items > 0;
      $('w-resume').hidden = !hasWork;
      if (hasWork) $('w-resume').textContent = `Carry on with my last film (${state.name})`;
      $('welcome-loading').hidden = true;
      show('welcome-main');
      ($('w-resume').hidden ? $('w-new') : $('w-resume')).focus();
    } catch (error) {
      $('welcome-loading').hidden = true;
      $('welcome-error').hidden = false;
      $('welcome-error').textContent = 'FilmCraft could not start in this browser. Use an up-to-date Chrome or Edge, or ask your teacher. (' + error.message + ')';
    }
  }
  function close() { box.hidden = true; focusEditor(); }

  const list = $('template-list');
  for (const t of window.FC_TEMPLATES) {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'big template';
    b.innerHTML = `<strong></strong><span></span>`;
    b.querySelector('strong').textContent = t.title;
    b.querySelector('span').textContent = t.blurb;
    b.addEventListener('click', async () => {
      b.disabled = true;
      try {
        await window.FC_startTemplate(t);
        close();
        toast(`New film ready: ${t.title}. Drag your clips onto the editor to bring them in.`, {ms: 8000});
      } catch (error) {
        $('welcome-error').hidden = false;
        $('welcome-error').textContent = 'Could not start the film: ' + error.message;
      } finally { b.disabled = false; }
    });
    list.append(b);
  }

  $('w-new').addEventListener('click', () => { $('w-replace-warning').hidden = !hasWork; show('welcome-templates'); list.querySelector('button').focus(); });
  $('w-back').addEventListener('click', () => show('welcome-main'));
  $('w-resume').addEventListener('click', close);
  $('w-tour').addEventListener('click', () => show('welcome-tour'));
  $('w-tour-back').addEventListener('click', () => show('welcome-main'));
  $('w-open').addEventListener('click', () => $('w-open-file').click());
  $('w-open-file').addEventListener('change', async (event) => {
    const file = event.target.files[0];
    event.target.value = '';
    if (!file) return;
    try {
      const app = await ready();
      // The app checks `instanceof File` in its own frame, so hand it that frame's File type.
      const FrameFile = window.FC.frame.contentWindow.File;
      await app.openProject(new FrameFile([file], file.name, {type: file.type, lastModified: file.lastModified}));
      close();
      if (window.FCFonts) window.FCFonts.preloadUsed().catch(() => {});
      toast('Project opened. If a clip shows as missing, drag that clip file onto the editor.', {ms: 10000});
    } catch (error) {
      $('welcome-error').hidden = false;
      $('welcome-error').textContent = 'Could not open that project: ' + error.message;
    }
  });
  $('open-welcome').addEventListener('click', open);
  box.addEventListener('keydown', (event) => { if (event.key === 'Escape' && !$('welcome-main').hidden && hasWork) close(); });

  open();
})();
