import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { resolve, sep } from 'node:path';
import { pathToFileURL } from 'node:url';
import { chromium } from 'playwright';

const site = process.env.MEMPR_SITE_ROOT
  ? pathToFileURL(`${resolve(process.env.MEMPR_SITE_ROOT)}${sep}`)
  : new URL('../../site/', import.meta.url);
const types = { css: 'text/css', html: 'text/html', js: 'text/javascript', json: 'application/json',
  svg: 'image/svg+xml', wasm: 'application/wasm', woff2: 'font/woff2' };
const server = createServer(async (request, response) => {
  try {
    const { pathname } = new URL(request.url, 'http://127.0.0.1');
    if (!/^\/[a-z\d/._-]*$/i.test(pathname) || pathname.includes('..')) throw new Error('Invalid path');
    const file = pathname === '/' ? 'index.html' : pathname.slice(1);
    const data = await readFile(new URL(file, site));
    response.writeHead(200, { 'Content-Type': types[file.split('.').at(-1)] }).end(data);
  } catch {
    response.writeHead(404).end();
  }
});

await new Promise((resolveListen) => server.listen(0, '127.0.0.1', resolveListen));
try {
  const browser = await chromium.launch({ executablePath: process.env.MEMPR_CHROMIUM });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    await page.goto(`http://127.0.0.1:${server.address().port}/#pr=auditor-stale-clone`);
    await page.waitForFunction(() => {
      const run = document.querySelector('#run');
      return run && !run.disabled;
    });
    assert.match(await page.locator('#target').innerText(), /auditor-stale-clone/i);

    await page.getByRole('button', { name: 'Record that checkout-web calls ledger-worker' }).click();
    await page.getByRole('button', { name: 'Merge into memory' }).click();
    const search = async () => {
      await page.getByRole('textbox', { name: 'Search' }).fill('ledger-worker');
      await page.getByRole('button', { name: 'Search' }).click();
    };

    await search();
    await page.waitForFunction(() => document.querySelector('#timing')?.textContent.startsWith('5 matches'));
    assert.match(await page.locator('#target').innerText(), /shared memory on main/i);
    assert.match(await page.locator('#target').innerText(), /run and reset this graph.*auditor-stale-clone/i);
    assert.match(await page.locator('#result').innerText(), /checkout-web\s+calls\s*=\s*ledger-worker/);

    await page.getByRole('button', { name: 'Reset memory' }).click();
    await search();
    await page.waitForFunction(() => document.querySelector('#timing')?.textContent.startsWith('4 matches'));
    assert.match(await page.locator('#target').innerText(), /shared memory on main/i);
    assert.match(await page.locator('#target').innerText(), /run and reset this graph.*auditor-stale-clone/i);
    assert.doesNotMatch(await page.locator('#result').innerText(), /checkout-web\s+calls\s*=\s*ledger-worker/);

    await page.locator('#run').click();
    await page.waitForFunction(() => document.querySelector('#timing')?.textContent.startsWith('6 rows'));
    assert.match(await page.locator('#target').innerText(), /auditor-stale-clone/i);
    console.log('PASS: merged and reset search captions use shared memory; Cypher retains the selected graph');
  } finally {
    await browser.close();
  }
} finally {
  await new Promise((resolveClose) => server.close(resolveClose));
}
