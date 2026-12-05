'use strict';

const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');
const { chromium } = require('playwright');

const workspace = path.resolve(__dirname, '../..');
const port = Number(process.env.DWB_BACKUP_E2E_PORT || 4199);
const baseURL = process.env.DWB_BACKUP_E2E_BASE_URL || 'http://127.0.0.1:' + port;
const python = process.env.PYTHON || 'python';
let server;
let sourceId = '';
let restoredId = '';
let backupName = '';

async function waitForServer(child) {
  const deadline = Date.now() + 45000;
  while (Date.now() < deadline) {
    if (child.exitCode !== null) throw new Error('Application server exited with code ' + child.exitCode);
    try {
      const response = await fetch(baseURL + '/api/diagnostics');
      if (response.ok) return;
    } catch (_) { /* wait for startup */ }
    await new Promise(resolve => setTimeout(resolve, 250));
  }
  throw new Error('Application server did not become ready');
}

async function waitForBoard(page) {
  await page.waitForFunction(() => {
    const board = document.querySelector('#boardMain');
    const canvas = document.querySelector('#canvas[role="region"]');
    if (!board || !canvas || document.body.classList.contains('at-home')) return false;
    const boardRect = board.getBoundingClientRect();
    const canvasRect = canvas.getBoundingClientRect();
    return getComputedStyle(board).display !== 'none'
      && getComputedStyle(canvas).display !== 'none'
      && boardRect.width > 0 && boardRect.height > 0
      && canvasRect.width > 0 && canvasRect.height > 0;
  }, null, { timeout: 20000 });
  await page.locator('.home-link').waitFor({ state: 'visible', timeout: 10000 });
}

async function readProject(page, id) {
  return page.evaluate(async (projectId) => {
    const url = '/api/boards/' + projectId.split('/').map(encodeURIComponent).join('/');
    const response = await fetch(url);
    if (!response.ok) throw new Error('Project read failed: ' + response.status);
    return response.json();
  }, id);
}

(async () => {
  if (!process.env.DWB_BACKUP_E2E_BASE_URL) {
    server = spawn(python, ['app.py', '--workspace', workspace, '--port', String(port)], {
      cwd: workspace,
      stdio: ['ignore', 'ignore', 'inherit'],
      env: { ...process.env, PYTHONUNBUFFERED: '1' },
    });
    await waitForServer(server);
  }

  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('console', message => {
    if (message.type() === 'error') errors.push(message.text());
  });
  page.on('requestfailed', request => errors.push('Request failed: ' + request.method() + ' ' + request.url() + ' · ' + request.failure()?.errorText));
  page.on('response', response => { if (response.status() >= 400) errors.push('HTTP ' + response.status() + ' ' + response.request().method() + ' ' + response.url()); });

  try {
    await page.goto(baseURL, { waitUntil: 'networkidle' });
    await page.locator('#createProject').click();
    await page.locator('#f-title').fill('Backup Restore E2E Temporary');
    await page.locator('#f-script').fill('A verified local backup must preserve this screenplay and its revision history.');
    await page.locator('#formActions button[type=submit]').click();
    try {
      await page.waitForFunction(() => location.hash.startsWith('#projects/'), null, { timeout: 10000 });
    } catch (cause) {
      const state = await page.evaluate(() => ({
        hash: location.hash,
        editorOpen: document.querySelector('#editor')?.open,
        dialogTitle: document.querySelector('#dialogTitle')?.textContent,
        error: document.querySelector('#error')?.textContent,
        catalogMessage: document.querySelector('#catalogMessage')?.textContent,
        formValid: document.querySelector('#form')?.checkValidity(),
        formActionText: document.querySelector('#formActions')?.innerText,
        titleValue: document.querySelector('#f-title')?.value,
        scriptLength: document.querySelector('#f-script')?.value?.length,
      }));
      throw new Error('Project creation did not navigate: ' + JSON.stringify({ state, browserErrors: errors, cause: cause.message }));
    }
    sourceId = decodeURIComponent(new URL(page.url()).hash.slice(1));
    const source = await readProject(page, sourceId);
    if (!source.script.includes('verified local backup')) throw new Error('Source project was not saved');
    await waitForBoard(page);

    await page.locator('.home-link').click();
    await page.locator('#dashboard').waitFor({ state: 'visible' });
    await page.locator('#manageBackups').click();
    await page.locator('#backupProject').selectOption(sourceId);
    await page.locator('#backupForm button[type=submit]').click();
    await page.waitForFunction(() => /สำรองสำเร็จ|Backup completed/.test(
      document.querySelector('#backupMessage')?.textContent || ''
    ));
    const row = page.locator('#backupList [data-backup]').first();
    await row.waitFor({ state: 'visible' });
    backupName = await row.getAttribute('data-backup');

    await row.locator('[data-verify]').click();
    await page.waitForFunction(() => /SHA-256/.test(
      document.querySelector('.backup-verify')?.textContent || ''
    ));

    page.once('dialog', dialog => dialog.accept());
    await row.locator('[data-restore]').click();
    await page.locator('.backup-restored-link').waitFor({ state: 'visible' });
    const restoredHref = await page.locator('.backup-restored-link').getAttribute('href');
    restoredId = decodeURIComponent(restoredHref.slice(1));
    if (!restoredId.startsWith('projects/restored-')) {
      throw new Error('Restore did not create a new isolated project: ' + restoredId);
    }

    await page.locator('.backup-restored-link').click();
    await page.waitForFunction(() => location.hash.startsWith('#projects/restored-'));
    const restored = await readProject(page, restoredId);
    if (restored.script !== source.script) throw new Error('Restored screenplay differs from source');
    if (JSON.stringify(restored.plan) !== JSON.stringify(source.plan)) {
      throw new Error('Restored project plan differs from source');
    }
    const originalAfterRestore = await readProject(page, sourceId);
    if (originalAfterRestore.script !== source.script) {
      throw new Error('Original source project was modified by restore');
    }
    if (errors.length) throw new Error(errors.join('\n'));

    console.log(JSON.stringify({
      result: 'PASS',
      sourceId,
      restoredId,
      backupName,
      checks: [
        'create a real project through the browser UI',
        'create local versioned ZIP backup through the UI',
        'verify archive structure and SHA-256 through the UI',
        'restore as a new isolated project',
        'compare restored plan and screenplay with source',
        'confirm original project remains unchanged',
      ],
      browserErrors: errors,
    }, null, 2));
  } finally {
    await browser.close();
    for (const id of [sourceId, restoredId]) {
      if (id) {
        const [group, slug] = id.split('/');
        if (group === 'projects' && /^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$/.test(slug)) {
          fs.rmSync(path.join(workspace, group, slug), { recursive: true, force: true });
        }
      }
    }
    if (backupName) fs.rmSync(path.join(workspace, 'backups', backupName), { force: true });
    if (server && server.exitCode === null) {
      server.kill('SIGTERM');
      await new Promise(resolve => {
        const timer = setTimeout(resolve, 3000);
        server.once('exit', () => { clearTimeout(timer); resolve(); });
      });
    }
  }
})().catch(error => {
  console.error(error.stack || error);
  process.exit(1);
});
