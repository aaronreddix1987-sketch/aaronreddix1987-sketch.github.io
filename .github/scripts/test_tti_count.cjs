const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const source = fs.readFileSync(path.join(__dirname, '../../assets/tti-count.js'), 'utf8');
function storage() {
  const values = new Map();
  return {getItem: k => values.get(k), setItem: (k, v) => values.set(k, v), removeItem: k => values.delete(k)};
}
function init({search = '?utm_source=youtube&utm_content=yt11', webdriver = false, anchors = [], session = storage()} = {}) {
  const hits = [];
  let listener;
  vm.runInNewContext(source, {
    URL, URLSearchParams,
    localStorage: storage(), sessionStorage: session, navigator: {webdriver},
    location: {pathname: '/start-here.html', search, hash: ''},
    fetch: async url => { hits.push(url.split('/').at(-1)); },
    document: {querySelectorAll: () => anchors, addEventListener: (event, fn) => { if (event === 'click') listener = fn; }}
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
const trackerUrl = 'https://buy.stripe.com/8x2bJ17JPeGZbyTdAYgEg2Q';
const campaign = '?utm_source=facebook&utm_medium=social&utm_campaign=tti_missed_call_review&utm_content=f901';
const makeAnchor = (href, tracker = true) => ({href, hasAttribute: k => tracker && k === 'data-tti-tracker-campaign'});
const tracker = makeAnchor(trackerUrl + '?client_reference_id=tti_ebooks_first_sale');
const untaggedTracker = makeAnchor(tracker.href);
const otherReference = makeAnchor(trackerUrl + '?client_reference_id=another_existing_value');
const otherOffer = makeAnchor('https://buy.stripe.com/other_offer?client_reference_id=tti_ebooks_first_sale');
const ordinary = makeAnchor(tracker.href, false);
const session = storage();
init({search: campaign, session});
init({search: '?tti_from=start-here', session, anchors: [tracker, otherReference, otherOffer, ordinary]});
assert.equal(new URL(tracker.href).searchParams.get('client_reference_id'), 'tti_missed_call_review-facebook');
assert.equal(new URL(otherReference.href).searchParams.get('client_reference_id'), 'another_existing_value');
assert.equal(new URL(otherOffer.href).searchParams.get('client_reference_id'), 'tti_ebooks_first_sale');
assert.equal(new URL(ordinary.href).searchParams.get('client_reference_id'), 'tti_ebooks_first_sale');
init({search: '?tti_from=start-here', anchors: [untaggedTracker]});
assert.equal(new URL(untaggedTracker.href).searchParams.get('client_reference_id'), 'tti_ebooks_first_sale');
const noCountTracker = makeAnchor(untaggedTracker.href);
init({search: campaign + '&tti_nocount=1', anchors: [noCountTracker]});
assert.equal(new URL(noCountTracker.href).searchParams.get('client_reference_id'), 'tti_ebooks_first_sale');
console.log('Checkout event separation, session deduplication and test exclusion passed.');
