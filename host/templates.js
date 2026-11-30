/* Ready-made project templates: students pick a kind of film, never a frame rate or codec. */
window.FC_TEMPLATES = [
  {
    id: 'school',
    title: 'School project',
    blurb: 'Widescreen HD film (1920×1080, 25 fps). Use this for most coursework.',
    sequence: {name: 'My film', width: 1920, height: 1080, fps: 25},
    markers: [],
    visibleSeconds: 60,
  },
  {
    id: 'advert',
    title: '30-second advert',
    blurb: 'Widescreen HD with markers for the four parts of an advert.',
    sequence: {name: 'My advert', width: 1920, height: 1080, fps: 25},
    markers: [
      {seconds: 0, name: 'Hook (0–5 s): grab attention', color: 'Rose'},
      {seconds: 5, name: 'Product or message (5–20 s)', color: 'Iris'},
      {seconds: 20, name: 'Call to action (20–28 s)', color: 'Forest'},
      {seconds: 28, name: 'Logo / end card (28–30 s)', color: 'Mango'},
      {seconds: 30, name: 'END: stop here (30 s)', color: 'Rose'},
    ],
    visibleSeconds: 34,
  },
  {
    id: 'social',
    title: 'Social media clip (9:16)',
    blurb: 'Tall video for phones (1080×1920, 30 fps), up to 60 seconds.',
    sequence: {name: 'My social clip', width: 1080, height: 1920, fps: 30},
    markers: [
      {seconds: 0, name: 'Hook: first 3 seconds', color: 'Rose'},
      {seconds: 60, name: 'END: keep it under 60 s', color: 'Rose'},
    ],
    visibleSeconds: 64,
  },
];

/* Starts a new film from a template: a new project with one sequence and its markers. */
window.FC_startTemplate = async (template) => {
  const {exec} = window.FC;
  const project = await exec('project.inspect');
  if (project.dirty || (project.root && project.root.children && project.root.children.length)) {
    await exec('file.closeAllProjects', {force: true});
  }
  document.querySelectorAll('#toasts .toast').forEach(t => t.remove());
  await exec('file.newProject', {name: template.sequence.name});
  const s = template.sequence;
  await exec('file.newSequence', {name: s.name, width: s.width, height: s.height, fps: s.fps, sampleRate: 48000, video: 3, audio: 3});
  const ticksPerSecond = 254016000000;
  for (const m of template.markers) {
    await exec('markers.add', {target: 'program', time: Math.round(m.seconds * ticksPerSecond), name: m.name, color: m.color});
  }
  // An empty timeline opens zoomed in to a second or two: show the whole planned length instead.
  try {
    const panel = (await window.FC.request('ui.elements', {prefix: 'panel.Timeline'})).find(e => e.id === 'panel.Timeline');
    const header = (await window.FC.request('ui.inspect')).ui.timeline.header_w || 200;
    const width = Math.max(300, panel.rect[2] - header - 20);
    await window.FC.request('ui.set', {timeline: {pps: width / template.visibleSeconds, scroll: 0}});
  } catch { /* keep FilmCraft's own zoom */ }
};
