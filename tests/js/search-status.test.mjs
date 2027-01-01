import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { runInNewContext } from 'node:vm';
import { LEXICAL, NEIGHBORHOOD } from '../../site/search.js';

const read = (file) => readFileSync(new URL(`../../site/${file}`, import.meta.url), 'utf8');

test('the search status is persistent and separate from the shared result panel', () => {
  const page = read('index.html');
  const status = page.match(/<p id="search-status"[^>]*><\/p>/)?.[0] || '';
  assert.match(status, /role="status"/);
  assert.match(status, /aria-live="polite"/);
  assert.match(status, /aria-atomic="true"/);
  assert.doesNotMatch(page.match(/<div id="result"[^>]*>/)[0], /aria-live|role="status"/);
});

test('search announces only counts or short messages, even on repeat submissions', () => {
  // Exercise the page handler without starting Cytoscape or loading the whole demo.
  const code = read('app.js').match(/^function runSearch\([\s\S]*?^}/m)[0];
  const status = { textContent: '' };
  const elements = { 'search-status': status, timing: {}, result: {}, console: { scrollIntoView() {} } };
  const memory = {};
  const row = { fact: 'private-fact', value: 'private-value' };
  const context = {
    $: (id) => elements[id], views: [memory], openView() {}, renderTarget() {}, engine: 'starting',
    LEXICAL, NEIGHBORHOOD, esc: String, plural: (n, one, many) => `${n} ${n === 1 ? one : many}`,
    cy: { nodes: () => ({ removeClass() {} }), getElementById: () => [] }, calm: { matches: true },
    run: (_, query) => ({ rows: query === LEXICAL ? [row] : [row, row] }),
  };
  const search = runInNewContext(`(${code})`, context);
  search('private-query');
  assert.match(status.textContent, /loading/);
  context.engine = 'off';
  search('private-query');
  assert.match(status.textContent, /unavailable/);
  context.engine = 'ready';
  memory.db = {};
  search(' x ');
  assert.equal(status.textContent, 'Type at least two characters.');
  search('private-query');
  const first = status.textContent;
  assert.equal(first, '1 match, 2 connected facts.');
  search('another-query');
  assert.notEqual(status.textContent, first);
  assert.equal(status.textContent, `Search update. ${first}`);
  context.run = () => ({ rows: [] });
  search('unmatched');
  assert.equal(status.textContent, 'Nothing matches. Try another word.');
  context.run = () => { throw new Error('private-query and private-value'); };
  search('private-query');
  assert.equal(status.textContent, 'Search failed. Try again.');
  assert.equal(elements.timing.textContent, '');
});
