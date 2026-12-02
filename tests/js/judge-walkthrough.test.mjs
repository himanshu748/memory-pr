import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {groupReceipts, receiptOutcome, replayCommand} from '../../site/flask-case-receipts.js';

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

test('browser Flask receipts match both recorded arms for all twelve locked questions', () => {
  const rows = JSON.parse(read('site/data/flask-case-receipts.json'));
  const {outcomes} = JSON.parse(read('demo/ab/held-out-round-3-results.json'));
  const cases = groupReceipts(rows);
  assert.equal(cases.size, 12);
  assert.equal(rows.length, outcomes.length);
  for (const source of outcomes) {
    const {arms, ...item} = cases.get(source.question);
    const row = arms[source.arm];
    for (const key of ['question', 'field', 'historical', 'target', 'direct_available', 'reviewed_update'])
      assert.equal(item[key], source[key]);
    for (const key of ['action', 'answer', 'citation', 'exact_citation']) assert.equal(row[key], source[key]);
    assert.equal(row.reads, source.source_reads.length);
    assert.deepEqual(row.recalledSources, [...new Set(source.recall.flatMap(fact => fact.source_urls))]);
    assert.ok(replayCommand(item.question).includes(`--case ${source.question} --output ${source.question}.json`));
  }
  assert.equal(receiptOutcome(cases.get('werkzeug-2-3-3-3-0-0')), 'recovered');
  assert.equal(receiptOutcome(cases.get('click-3-0-0-3-1-0')), 'saved-read');
  assert.equal(receiptOutcome(cases.get('click-2-3-3-3-0-0')), 'both-defer');
  assert.equal(receiptOutcome(cases.get('jinja2-2-3-3-3-0-0')), 'other');
});

test('the separate OpenAI Flask summary agrees with the raw model run', () => {
  const section = read('site/index.html').match(/<div id="flask-openai-trial">([\s\S]+?)<\/div>/)?.[1];
  assert.ok(section?.includes('/demo/ab/openai-flask-trial-results.json'));
  const {observations} = JSON.parse(read('demo/ab/openai-flask-trial-results.json'));
  for (const arm of ['historical', 'reviewed']) {
    const rows = observations.filter(row => row.arm === arm);
    assert.equal(rows.length, 12);
    assert.ok(rows.every(row => row.status === 'completed'));
    assert.ok(section.includes(`<span data-arm="${arm}">${rows.filter(row => row.exact).length}/${rows.length}</span>`));
    assert.ok(section.includes(`<span data-trial-reads>${rows.reduce((sum, row) => sum + row.reads, 0)}</span>`));
  }
});
