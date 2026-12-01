import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { witnessColumns } from '../../site/witness.js';

test('each actual exported challenge row exposes all five Cypher columns', () => {
  const data = JSON.parse(readFileSync(new URL('../../site/data/demo.json', import.meta.url), 'utf8'));
  const findings = data.pulls.find(({ id }) => id === data.challenge.proposal).review.findings;
  assert.ok(findings.length > 0);
  for (const { row } of findings) {
    assert.deepEqual(Object.fromEntries(witnessColumns(row)), {
      Fact: row.fact, Root: row.root, 'Hop count': String(row.hops), Reason: row.reason, Path: row.path,
    });
  }
});
