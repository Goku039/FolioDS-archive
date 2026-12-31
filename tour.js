const $ = selector => document.querySelector(selector);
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
