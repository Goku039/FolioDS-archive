const $ = selector => document.querySelector(selector);
const demos = [
  ['Cartridge picker', 'library', 'cart', 7500],
  ['Play Time', 'sorted', 'log', 6450],
  ['Year in Review', 'review', 'stats', 6200]
];
let current = 0, timer, playback = 0;
const display = $('#topdisplay'), touch = $('#touchdisplay');
function show(index) {
  clearTimeout(timer);
  timer = undefined;
  playback++;
  current = (index + demos.length) % demos.length;
  const [name, screen] = demos[current];
  display.src = touch.src = 'screens/' + screen + '.png';
  display.alt = name + ' dual-screen capture';
  $('#demo').textContent = name;
  $('#label').textContent = 'Play demo';
  $('#play').classList.remove('playing');
}
$('#play').hidden = $('.selector').hidden = false;
$('#prev').onclick = () => show(current - 1);
$('#next').onclick = () => show(current + 1);
$('#play').onclick = () => {
  if (timer !== undefined) return show(current);
  const [name, , file, duration] = demos[current];
  const turn = ++playback;
  const gif = new Image();
  $('#label').textContent = 'Stop demo';
  $('#play').classList.add('playing');
  $('.exhibit').scrollIntoView({block: 'nearest'});
  timer = setTimeout(() => show(current), 30000);
  gif.onload = () => {
    if (turn !== playback) return;
    display.src = touch.src = gif.src;
    display.alt = name + ' recorded demo';
    clearTimeout(timer);
    timer = setTimeout(() => show(current), duration);
  };
  gif.onerror = () => {
    if (turn !== playback) return;
    show(current);
    $('#demo').textContent = 'Demo unavailable';
  };
  gif.src = 'screens/' + file + '.gif';
};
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
