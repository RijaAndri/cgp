/*
 * Example tabs. Without JavaScript the three examples stay stacked; this script
 * turns them into tabs (one example shown at a time). Selecting a tab replays
 * its example through window.Sequences when that script is available.
 */
(() => {
  const tablist = document.querySelector('.seq-tabs');
  if (!tablist) return;

  const tabs = [...tablist.querySelectorAll('[role="tab"]')];
  const panels = tabs.map((tab) => document.getElementById(tab.getAttribute('aria-controls')));
  if (tabs.length === 0 || panels.some((panel) => !panel)) return;

  panels.forEach((panel, i) => {
    panel.setAttribute('role', 'tabpanel');
    panel.setAttribute('aria-labelledby', tabs[i].id);
    panel.removeAttribute('aria-describedby');
  });

  function select(index, { focus = false, replay = true } = {}) {
    tabs.forEach((tab, i) => {
      const selected = i === index;
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
      panels[i].hidden = !selected;
    });
    if (focus) tabs[index].focus();
    const id = panels[index].dataset.sequence;
    if (replay && window.Sequences && typeof window.Sequences.replay === 'function') {
      window.Sequences.replay(id);
    }
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener('click', () => {
      if (tab.getAttribute('aria-selected') !== 'true') select(i);
    });
  });

  tablist.addEventListener('keydown', (event) => {
    const current = tabs.indexOf(document.activeElement);
    if (current === -1) return;
    const last = tabs.length - 1;
    const next = {
      ArrowRight: current === last ? 0 : current + 1,
      ArrowLeft: current === 0 ? last : current - 1,
      Home: 0,
      End: last,
    }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    select(next, { focus: true });
  });

  tablist.hidden = false;
  document.documentElement.classList.add('tabs-ready');
  select(0, { replay: false });
})();
