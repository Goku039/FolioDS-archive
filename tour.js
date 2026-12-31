const $ = selector => document.querySelector(selector);
const demos = [
  ['Cartridge', 'library'],
  ['Play Time', 'sorted', 'log', 6450],
  ['Year in Review', 'review', 'stats', 6200]
];
const states = ['library', 'open', 'chip', 'u1', 'options'];
const hints = [
  'No screwdriver needed.',
  'That’s SuperDrastic. Press Right for BananaDS or Down for game options.',
  'That’s BananaDS. Press Left for SuperDrastic or Down for game options.',
  'That’s the big chip. Press A for game options.',
  'Here’s a peek at the settings. Press B to go back.'
];
const display = $('#topdisplay'), touch = $('#touchdisplay'), anim = $('#anim');
const motion = matchMedia('(prefers-reduced-motion: reduce)');
let current = 0, timer, playback = 0, state = 0;
function stop() {
  clearTimeout(timer);
  timer = undefined;
  playback++;
  anim.hidden = true;
  anim.removeAttribute('src');
}
function button(key, label) {
  $('#play span').textContent = key;
  $('#label').textContent = label;
}
function show(index, chip = 0) {
  stop();
  current = (index + demos.length) % demos.length;
  state = chip;
  const [name, still] = demos[current];
  const screen = current ? still : states[state];
  display.src = touch.src = 'screens/' + screen + '.png';
  display.alt = name + ' dual-screen capture';
  $('#demo').textContent = name;
  $('#hint').textContent = current ? 'A short recording from the desktop launcher.' : hints[state];
  if (current) button('A', 'Play demo');
  else if (state) button('B', 'Close the cartridge');
  else button('X', 'Open the cartridge');
}
function toggle() {
  const closing = state !== 0;
  const oldScreen = display.src;
  const fromOtherDemo = current !== 0;
  show(0, closing ? 0 : 1);
  if (motion.matches || fromOtherDemo) return;
  // Keep the previous lid position until the recording has decoded.
  const finalScreen = display.src;
  display.src = oldScreen;
  const settle = () => {
    if (turn !== playback) return;
    clearTimeout(timer);
    display.src = finalScreen;
    anim.hidden = true;
    timer = undefined;
  };
  const turn = playback;
  timer = setTimeout(settle, 2000);
  anim.onerror = settle;
  anim.onload = () => {
    if (turn !== playback || timer === undefined) return;
    clearTimeout(timer);
    anim.hidden = false;
    display.src = finalScreen;
    timer = setTimeout(settle, closing ? 500 : 700);
  };
  anim.src = closing ? 'screens/shut.gif' : 'screens/lift.gif';
}
function play() {
  if (!current) return toggle();
  if (timer !== undefined) return show(current);
  const [, , file, duration] = demos[current];
  const turn = ++playback;
  const gif = new Image();
  button('B', 'Stop demo');
  timer = setTimeout(() => show(current), 30000);
  gif.onload = () => {
    if (turn !== playback) return;
    display.src = touch.src = gif.src;
    clearTimeout(timer);
    timer = setTimeout(() => show(current), duration);
  };
  gif.onerror = () => {
    if (turn !== playback) return;
    show(current);
    $('#demo').textContent = 'Demo unavailable';
  };
  gif.src = 'screens/' + file + '.gif';
}
function input(key) {
  if (key === 'x') return toggle();
  if (key === 'b') return state === 4 ? show(0, 3) : state ? toggle() : show(current);
  if (key === 'y') return show(current + 1);
  if (key === 'a') {
    if (!state) return play();
    if (state === 3) return show(0, 4);
    $('#hint').textContent = state === 4 ? 'Just window shopping here! You can change these on the handheld.' :
      (state === 1 ? 'SuperDrastic' : 'BananaDS') + ' selected in this preview. Press B to close.';
    return;
  }
  if (!state) return show(current + (key === 'ArrowLeft' || key === 'ArrowUp' ? -1 : 1));
  if (key === 'ArrowUp' || key === 'ArrowLeft') show(0, 1);
  if (key === 'ArrowRight') show(0, 2);
  if (key === 'ArrowDown') show(0, 3);
}
$('#play').hidden = $('.selector').hidden = false;
$('#prev').onclick = () => show(current - 1);
$('#next').onclick = () => show(current + 1);
$('#play').onclick = () => {
  play();
  $('.exhibit').scrollIntoView({block: 'nearest'});
};
document.querySelectorAll('[data-key]').forEach(el => el.onclick = () => input(el.dataset.key));
document.addEventListener('keydown', e => {
  if (modal.open || e.ctrlKey || e.altKey || e.metaKey || e.repeat) return;
  const rect = $('.machine').getBoundingClientRect();
  if (rect.bottom < 100 || rect.top > innerHeight) return;
  const key = e.key.length === 1 ? e.key.toLowerCase() : e.key;
  if (!['x','a','b','y','ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(key)) return;
  if (!state && (key === 'ArrowUp' || key === 'ArrowDown')) return;
  e.preventDefault();
  input(key);
});
show(0);
const tiles = [...document.querySelectorAll('.tile')], modal = $('dialog');
let active;
function select(index) {
  active = (index + tiles.length) % tiles.length;
  const tile = tiles[active];
  $('#large').src = tile.href;
  $('#large').alt = tile.textContent + ' dual-screen capture';
  $('#title').textContent = tile.textContent;
  $('#copy').textContent = tile.dataset.description;
  $('#number').textContent = 'Screen ' + (active + 1) + ' / ' + tiles.length;
}
if (modal.showModal) tiles.forEach((tile, i) => {
  tile.onclick = event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    show(current);
    select(i);
    modal.showModal();
  };
});
$('.close').onclick = () => modal.close();
modal.onclick = event => { if (event.target === modal) modal.close(); };
$('.pager button').onclick = () => select(active - 1);
$('.pager button:last-child').onclick = () => select(active + 1);
modal.onkeydown = event => {
  if (event.key === 'ArrowLeft') select(active - 1);
  if (event.key === 'ArrowRight') select(active + 1);
};
