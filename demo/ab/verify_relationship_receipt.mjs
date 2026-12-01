import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { relationshipObservations, relationshipReceipt } from '../../site/relationship-control.js';
import { importGraph, run } from '../../site/relate-runtime.js';
import { initSync, RelateDb } from '../../site/vendor/relate/relate.js';

const read = (relative) => readFileSync(new URL(relative, import.meta.url));

export function verifyReceipt(receipt) {
  initSync({ module: read('../../site/vendor/relate/relate_bg.wasm') });
  const { memory: graph, rules } = JSON.parse(read('../../site/data/demo.json'));
  const common = { graph, rules, run, loadDb: (fixture) => importGraph(RelateDb, fixture) };
  const expected = relationshipReceipt(common, relationshipObservations(common));
  assert.deepEqual(receipt, expected, 'Receipt differs from the verified fixture and observations.');
  return expected.fixture.rels.length;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    if (process.argv.length !== 3) throw new Error('Usage: node demo/ab/verify_relationship_receipt.mjs <receipt.json>');
    const count = verifyReceipt(JSON.parse(readFileSync(process.argv[2], 'utf8')));
    console.log(`Verified all three observations using a reduced fixture with ${count} relationships.`);
  } catch (error) {
    console.error(`Verification failed: ${error.message.split('\n')[0]}`);
    process.exitCode = 1;
  }
}
