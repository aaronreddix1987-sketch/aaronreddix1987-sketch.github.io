const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const source = fs.readFileSync(path.join(__dirname, '../../assets/tti-count.js'), 'utf8');
function storage() {
  const values = new Map();
  return {getItem: k => values.get(k), setItem: (k, v) => values.set(k, v), removeItem: k => values.delete(k)};
}
function init({search = '?utm_source=youtube&utm_content=yt11', webdriver = false} = {}) {
  const hits = [];
  let listener;
  vm.runInNewContext(source, {
    URL, URLSearchParams,
    localStorage: storage(), sessionStorage: storage(), navigator: {webdriver},
    location: {pathname: '/start-here.html', search, hash: ''},
    fetch: async url => { hits.push(url.split('/').at(-1)); },
    document: {addEventListener: (event, fn) => { if (event === 'click') listener = fn; }}
  });
  return {hits, click: href => listener?.({target: {closest: () => ({getAttribute: () => href})}})};
}

const site = init();
site.click('https://example.com/?next=https://buy.stripe.com/8x2bJ17JPeGZbyTdAYgEg2Q');
assert.equal(site.hits.includes('b-start-here'), false);
site.click('https://buy.stripe.com/8x2bJ17JPeGZbyTdAYgEg2Q?utm_source=youtube');
site.click('https://buy.stripe.com/8x2bJ17JPeGZbyTdAYgEg2Q');
site.click('https://buy.stripe.com/9B63cv7JPbuN6ez7cAgEg0a');
site.click('https://buy.stripe.com/dRmeVdc057exbyTaoMgEg2r');
assert.deepEqual(site.hits.filter(k => k.startsWith('b-') || k.startsWith('bs-')), [
  'b-start-here', 'b-core-tracker', 'bs-youtube', 'b-core-pilot', 'b-free-checklist'
]);
assert.ok(site.hits.includes('sc-youtube-yt11'));
for (const opts of [{webdriver: true}, {search: '?tti_nocount=1'}]) {
  const skipped = init(opts);
  skipped.click('https://buy.stripe.com/8x2bJ17JPeGZbyTdAYgEg2Q');
  assert.deepEqual(skipped.hits, []);
}
console.log('Checkout event separation, session deduplication and test exclusion passed.');
