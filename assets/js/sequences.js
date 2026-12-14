/*
 * Animated examples: each <figure data-sequence> ships in its final state.
 * The script only replays a fixed timeline over it. No input, no computation:
 * every value shown is written in the HTML.
 *
 * Timeline attributes on animated elements (times in seconds):
 *   data-anim="fade|grow|move"  data-at="start,end"
 *   data-until="t"   (fade only) fades out again at t
 *   data-dx="px"     (move only) horizontal offset the element starts from
 * States on the figure: idle | playing | paused | done.
 */
(() => {
  const figures = [...document.querySelectorAll('[data-sequence]:not([hidden])')];
  const sequences = new Map();
  const noop = () => {};

  window.Sequences = { play: noop, pause: noop, replay: noop };

  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  if (reducedMotion.matches || figures.length === 0 || !('animate' in Element.prototype)) return;

  const clamp01 = (value) => Math.min(1, Math.max(0, value));

  function keyframes(el, total) {
    const [start, end] = el.dataset.at.split(',').map(Number);
    const at = (t) => clamp01(t / total);

    if (el.dataset.anim === 'grow') {
      return [
        { transform: 'scaleX(0)', offset: 0 },
        { transform: 'scaleX(0)', offset: at(start) },
        { transform: 'scaleX(1)', offset: at(end) },
        { transform: 'scaleX(1)', offset: 1 },
      ];
    }

    if (el.dataset.anim === 'move') {
      const from = `translateX(${Number(el.dataset.dx)}px)`;
      return [
        { opacity: 0, transform: from, offset: 0 },
        { opacity: 0, transform: from, offset: at(start) },
        { opacity: 1, transform: from, offset: at(Math.min(start + 0.4, end)) },
        { opacity: 1, transform: 'translateX(0)', offset: at(end) },
        { opacity: 1, transform: 'translateX(0)', offset: 1 },
      ];
    }

    const frames = [
      { opacity: 0, offset: 0 },
      { opacity: 0, offset: at(start) },
      { opacity: 1, offset: at(end) },
    ];
    if (el.dataset.until) {
      const until = Number(el.dataset.until);
      frames.push({ opacity: 1, offset: at(until - 0.3) }, { opacity: 0, offset: at(until) }, { opacity: 0, offset: 1 });
    } else {
      frames.push({ opacity: 1, offset: 1 });
    }
    return frames;
  }

  function setState(seq, state) {
    seq.state = state;
    seq.figure.dataset.state = state;
    seq.pauseLabel.textContent = state === 'paused' ? 'Reprendre' : 'Pause';
    seq.pauseButton.setAttribute('aria-disabled', String(state !== 'playing' && state !== 'paused'));
  }

  function stop(seq) {
    seq.run += 1;
    seq.animations.forEach((animation) => animation.cancel());
    seq.animations = [];
  }

  function start(seq) {
    stop(seq);
    const run = seq.run;
    const total = Number(seq.figure.dataset.duration);
    seq.animations = [...seq.figure.querySelectorAll('[data-anim]')].map((el) =>
      el.animate(keyframes(el, total), { duration: total * 1000, fill: 'both' })
    );
    Promise.all(seq.animations.map((animation) => animation.finished))
      .then(() => {
        if (seq.run !== run) return;
        stop(seq);
        setState(seq, 'done');
      })
      .catch(noop);
  }

  // A sequence interrupted by another one ends in its final state rather than staying half-drawn.
  function finishOthers(current) {
    sequences.forEach((seq) => {
      if (seq !== current && (seq.state === 'playing' || seq.state === 'paused')) {
        stop(seq);
        setState(seq, 'done');
      }
    });
  }

  function play(id) {
    const seq = sequences.get(id);
    if (!seq || seq.state === 'playing' || reducedMotion.matches) return;
    finishOthers(seq);
    if (seq.state === 'paused') {
      seq.animations.forEach((animation) => animation.play());
    } else {
      start(seq);
    }
    setState(seq, 'playing');
  }

  function pause(id) {
    const seq = sequences.get(id);
    if (!seq || seq.state !== 'playing') return;
    seq.animations.forEach((animation) => animation.pause());
    setState(seq, 'paused');
  }

  function replay(id) {
    const seq = sequences.get(id);
    if (!seq || reducedMotion.matches) return;
    finishOthers(seq);
    start(seq);
    setState(seq, 'playing');
  }

  figures.forEach((figure) => {
    const seq = {
      id: figure.dataset.sequence,
      figure,
      pauseButton: figure.querySelector('[data-seq-pause]'),
      pauseLabel: figure.querySelector('[data-seq-pause] [data-seq-label]'),
      animations: [],
      run: 0,
      state: 'idle',
    };
    sequences.set(seq.id, seq);
    setState(seq, 'idle');

    seq.pauseButton.addEventListener('click', () => {
      if (seq.state === 'paused') play(seq.id);
      else if (seq.state === 'playing') pause(seq.id);
    });
    figure.querySelector('[data-seq-replay]').addEventListener('click', () => replay(seq.id));
  });

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        const seq = sequences.get(entry.target.closest('[data-sequence]').dataset.sequence);
        observer.unobserve(entry.target);
        if (seq.state === 'idle') play(seq.id);
      });
    },
    { threshold: 0.5 }
  );
  figures.forEach((figure) => observer.observe(figure.querySelector('.seq-chart')));

  // Switching to reduced motion mid-visit: show every example in its final state, stop autoplay.
  reducedMotion.addEventListener('change', (event) => {
    if (!event.matches) return;
    observer.disconnect();
    sequences.forEach((seq) => {
      stop(seq);
      setState(seq, 'done');
    });
  });

  document.documentElement.classList.add('sequences-ready');
  window.Sequences = { play, pause, replay };
})();
