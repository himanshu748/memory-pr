import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';

const read = path => readFileSync(new URL(`../../${path}`, import.meta.url), 'utf8');

test('the judge walkthrough starts with the merge challenge and reports all three archived rounds', () => {
  const page = read('site/index.html');
  const walkthrough = page.indexOf('id="walkthrough"');
  const challenge = page.indexOf('id="history-challenge"');
  const evidence = page.indexOf('id="held-out-eval"');
  assert.ok(walkthrough < challenge && challenge < evidence && evidence < page.indexOf('class="guide-steps"'));
  for (const [round, file] of [[1, 'held-out-results.json'], [2, 'held-out-round-2-results.json'], [3, 'held-out-round-3-results.json']]) {
    const row = page.match(new RegExp(`<div data-round="${round}">([\\s\\S]+?)</div>`))?.[1];
    assert.ok(row);
    assert.ok(row.includes(`/demo/ab/${file}`));
    const {totals} = JSON.parse(read(`demo/ab/${file}`));
    for (const metric of ['exact_citation', 'direct_source_reads']) {
      const displayed = `${totals['historical | all'][metric]} → ${totals['reviewed | all'][metric]}`;
      assert.ok(row.includes(`<span data-score="${metric}">${displayed}</span>`));
    }
  }
});
