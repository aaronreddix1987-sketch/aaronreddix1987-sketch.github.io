(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const cards = Array.from(document.querySelectorAll("#products .product"));
  const filters = Array.from(document.querySelectorAll("#tools [data-filter]"));
  const search = byId("search"), clear = byId("clear"), count = byId("count"), more = byId("more");
  if (!cards.length || !filters.length || !search) return;
  const fold = text => text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g," ").trim();
  const index = cards.map(el => ({el, category: el.dataset.category, text: fold(el.textContent)}));
  let topic = "", limit = 12;
  function render() {
    const words = fold(search.value).split(/\s+/).filter(Boolean);
    const matches = index.filter(r => (!topic || r.category === topic) && words.every(w => r.text.includes(w)));
    const visible = new Set(matches.slice(0, limit).map(r => r.el));
    cards.forEach(el => { el.hidden = !visible.has(el); });
    filters.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.filter === topic)));
    count.textContent = matches.length ? `Showing ${visible.size} of ${matches.length} ${matches.length === 1 ? "product" : "products"}${topic ? " in " + topic : ""}` : "0 products";
    byId("noresults").hidden = matches.length !== 0;
    more.hidden = limit >= matches.length;
    clear.hidden = !search.value;
    if (!more.hidden) more.textContent = `Show ${Math.min(12, matches.length - limit)} more tools`;
  }
  search.addEventListener("input", () => { limit=12; render(); });
  filters.forEach(b => b.addEventListener("click", () => { topic = b.dataset.filter; limit=12; render(); }));
  clear.addEventListener("click", () => { search.value=""; limit=12; render(); search.focus(); });
  byId("reset").addEventListener("click", () => { topic=""; search.value=""; limit=12; render(); search.focus(); });
  more.addEventListener("click", () => {
    const previous = new Set(cards.filter(el => !el.hidden)); limit+=12; render();
    const firstNew = cards.find(el => !el.hidden && !previous.has(el));
    if (firstNew) firstNew.querySelector("a").focus({preventScroll:true});
  });
  render();
  byId("tools").hidden = false;
})();
