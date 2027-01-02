const field = document.querySelector('#field');
const scoreLabel = document.querySelector('#score');
const bestLabel = document.querySelector('#best');
const timeLabel = document.querySelector('#time');
const hint = document.querySelector('#hint');
const pause = document.querySelector('#pause');
const dialog = document.querySelector('dialog');
const again = document.querySelector('#again');
const bar = document.querySelector('#bar');
const duration = 20000;
const recordKey = '0xLaileb.bug-hunt.best';
const digits = value => String(value).padStart(2, '0');
let phase = 'ready';
let score = 0, best = 0, remaining = duration, deadline, nextMove, frame;

try {
  best = Number(localStorage.getItem(recordKey)) || 0;
} catch { /* Storage is optional. */ }
bestLabel.textContent = digits(best);

function position(node, cell) {
  node.style.left = (cell % 3 + .5) * 100 / 3 + '%';
  node.style.top = (Math.floor(cell / 3) + .5) * 100 / 3 + '%';
}

function place(bug, cell, gold) {
  bug.cell = cell;
  bug.points = gold ? 3 : 1;
  bug.button.setAttribute('aria-label', (gold ? 'Golden bug' : 'Bug') + ', key ' + (cell + 1));
  bug.button.querySelector('kbd').textContent = cell + 1;
  drawBug(bug.canvas, gold);
  position(bug.button, cell);
}

function createBug(cell, gold) {
  const button = document.createElement('button');
  button.className = 'bug';
  const canvas = document.createElement('canvas');
  canvas.className = 'sprite';
  canvas.width = 20;
  canvas.height = 16;
  canvas.style.animationDelay = -cell / 4 + 's';
  button.append(canvas, document.createElement('kbd'));
  field.append(button);
  const bug = { button, canvas };
  place(bug, cell, gold);
  return bug;
}

const bugs = [createBug(0, false), createBug(5, true), createBug(7, false)];

function move(bug) {
  const free = [];
  for (let i = 0; i < 9; i++) {
    if (!bugs.some(other => other.cell === i)) free.push(i);
  }
  const gold = !bugs.some(other => other !== bug && other.points === 3) && Math.random() < .24;
  place(bug, free[Math.floor(Math.random() * free.length)], gold);
}

function updateClock() {
  timeLabel.textContent = digits(Math.ceil(remaining / 1000)) + 's';
  bar.style.transform = 'scaleX(' + remaining / duration + ')';
  bar.parentElement.classList.toggle('urgent', remaining <= 5000);
}

function stop(paused) {
  cancelAnimationFrame(frame);
  phase = paused ? 'paused' : 'over';
  pause.disabled = true;
  const record = score > best;
  if (!paused && record) {
    best = score;
    bestLabel.textContent = digits(best);
    try { localStorage.setItem(recordKey, String(best)); } catch { /* Session best only. */ }
  }
  document.querySelector('#message').textContent = paused ? 'Paused' : record ? 'New best!' : 'Time’s up!';
  document.querySelector('#summary').textContent = 'Score ' + score + '  ·  ' +
    (paused ? Math.ceil(remaining / 1000) + 's left' : 'Best ' + best);
  again.textContent = paused ? 'Resume' : 'Play again';
  dialog.showModal();
}

function checkTime() {
  remaining = Math.max(0, deadline - performance.now());
  updateClock();
  if (remaining === 0) stop(false);
  return remaining > 0;
}

function tick() {
  if (!checkTime()) return;
  if (remaining <= nextMove) {
    move(bugs[Math.floor(Math.random() * bugs.length)]);
    nextMove = remaining - (520 + remaining * .055);
  }
  frame = requestAnimationFrame(tick);
}

function start() {
  if (phase !== 'paused') {
    remaining = duration;
    nextMove = duration - 1700;
    score = 0;
    scoreLabel.textContent = '00';
  }
  phase = 'playing';
  hint.textContent = 'Catch the golden bugs for +3';
  pause.disabled = false;
  deadline = performance.now() + remaining;
  tick();
}

function hit(bug, x, y) {
  if (phase === 'ready' && bug) start();
  if (phase !== 'playing' || !checkTime()) return;
  const points = bug ? bug.points : -1;
  const label = document.createElement('span');
  label.className = 'hit';
  label.setAttribute('aria-hidden', 'true');
  if (bug) {
    // Keep keyboard focus from following the same beetle after it moves.
    field.focus({ preventScroll: true });
    position(label, bug.cell);
    label.textContent = '+' + points;
    if (points === 3) label.style.color = 'var(--gold)';
    move(bug);
  } else {
    if (score === 0) return;
    label.style.left = Math.max(24, Math.min(field.clientWidth - 24, x)) + 'px';
    label.style.top = y + 'px';
    label.style.color = 'var(--rose)';
    label.textContent = '−1';
  }
  field.append(label);
  setTimeout(() => label.remove(), 480);
  score = Math.max(0, score + points);
  scoreLabel.textContent = digits(score);
}

field.addEventListener('click', event => {
  const button = event.target.closest('button');
  const box = field.getBoundingClientRect();
  hit(bugs.find(b => b.button === button), event.clientX - box.left, event.clientY - box.top);
});

function pauseGame() {
  if (phase === 'playing' && checkTime()) stop(true);
}
pause.addEventListener('click', pauseGame);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) pauseGame();
});
again.addEventListener('click', () => {
  dialog.close();
  start();
});
function reset() {
  dialog.close();
  phase = 'ready';
  hint.textContent = 'Tap a bug to start';
  remaining = duration;
  score = 0;
  scoreLabel.textContent = '00';
  updateClock();
  place(bugs[0], 0, false);
  place(bugs[1], 5, true);
  place(bugs[2], 7, false);
  field.focus({ preventScroll: true });
}
document.querySelector('#done').addEventListener('click', reset);
dialog.addEventListener('cancel', event => {
  event.preventDefault();
  if (phase === 'paused') again.click();
  else reset();
});
document.addEventListener('keydown', event => {
  if (event.repeat && (event.key === 'Enter' || event.key === ' ') && event.target.matches('button')) {
    event.preventDefault();
  }
  if (event.repeat || event.ctrlKey || event.altKey || event.metaKey || dialog.open) return;
  if (event.key === 'Escape' && phase === 'playing') {
    event.preventDefault();
    pauseGame();
  }
  if (/^[1-9]$/.test(event.key)) {
    const cell = Number(event.key) - 1;
    hit(bugs.find(b => b.cell === cell),
      (cell % 3 + .5) * field.clientWidth / 3, (Math.floor(cell / 3) + .5) * field.clientHeight / 3);
  }
});