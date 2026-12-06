'use strict';

const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const workspace = path.resolve(__dirname, '../..');
const port = Number(process.env.DWB_E2E_PORT || 4198);
const baseURL = process.env.DWB_E2E_BASE_URL || 'http://127.0.0.1:' + port;
const python = process.env.PYTHON || 'python';
const violations = [];
let server;
let serverOutput = '';
let temporaryProjectDir = null;

async function waitForServer(child) {
  const deadline = Date.now() + 45000;
  while (Date.now() < deadline) {
    if (child.exitCode !== null) throw new Error('Application server exited with code ' + child.exitCode);
    try {
      const response = await fetch(baseURL + '/api/diagnostics');
      if (response.ok) return;
    } catch (_) { /* server is still starting */ }
    await new Promise(resolve => setTimeout(resolve, 250));
  }
  throw new Error('Application server did not become ready at ' + baseURL);
}

async function auditUntranslatedThai(page, label, strict = true) {
  const rows = await page.evaluate(() => {
    const userContent = '#projectGrid,#world,#title,#sequence,#liveBody,#liveSubtitle,#dialogTake,#cutList,#cutAudioList,#cutAudioLibrary,.story-overview,.bible-row,.frame-copy,.proposal-row,.asset-browser-info,.continuity-finding,.fountain-scenes,[data-user-content]';
    const textExcluded = 'script,style,input,textarea,select,option,code,pre,' + userContent;
    const found = [];
    const nodePath = element => {
      const parts = [];
      for (let current = element; current && parts.length < 7; current = current.parentElement) {
        const classes = typeof current.className === 'string' ? current.className.trim().split(/\\s+/).filter(Boolean).slice(0, 2) : [];
        parts.unshift(current.tagName.toLowerCase() + (current.id ? '#' + current.id : '') + classes.map(name => '.' + name).join(''));
      }
      return parts.join(' > ');
    };
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const parent = node.parentElement;
      const value = node.nodeValue.trim();
      if (!value || !/[\u0E00-\u0E7F]/.test(value) || parent.closest(textExcluded)) continue;
      if (!parent.getClientRects().length) continue;
      found.push({ kind: 'text', tag: parent.tagName.toLowerCase(), path: nodePath(parent), text: value.slice(0, 120) });
    }
    for (const element of document.querySelectorAll('[title],[aria-label],[placeholder]')) {
      if (element.closest(userContent) || !element.getClientRects().length) continue;
      for (const attr of ['title', 'aria-label', 'placeholder']) {
        const value = element.getAttribute(attr) || '';
        if (/[\u0E00-\u0E7F]/.test(value)) {
          found.push({ kind: attr, tag: element.tagName.toLowerCase(), path: nodePath(element), text: value.slice(0, 120) });
        }
      }
    }
    return found;
  });
  console.log(JSON.stringify({
    localizationAudit: { page: label, thaiTextNodeCount: rows.length, samples: rows.slice(0, 80) },
  }, null, 2));
  if (strict && rows.length) throw new Error('English UI contains untranslated Thai text on ' + label);
  return rows;
}

async function waitForBoardCanvas(page) {
  try {
    await page.waitForFunction(() => {
      const board = document.querySelector('#boardMain');
      const canvas = document.querySelector('#canvas[role="region"]');
      if (!board || !canvas) return false;
      const boardRect = board.getBoundingClientRect();
      const canvasRect = canvas.getBoundingClientRect();
      return getComputedStyle(board).display !== 'none'
        && getComputedStyle(canvas).display !== 'none'
        && boardRect.width > 0 && boardRect.height > 0
        && canvasRect.width > 0 && canvasRect.height > 0;
    }, null, { timeout: 15000 });
  } catch (_) {
    const state = await page.evaluate(() => {
      const describe = element => {
        if (!element) return null;
        const rect = element.getBoundingClientRect();
        const style = getComputedStyle(element);
        return {
          id: element.id,
          display: style.display,
          visibility: style.visibility,
          width: Math.round(rect.width),
          height: Math.round(rect.height),
          parent: element.parentElement?.id || element.parentElement?.tagName || null,
        };
      };
      return {
        bodyClass: document.body.className,
        dashboard: describe(document.querySelector('#dashboard')),
        board: describe(document.querySelector('#boardMain')),
        canvas: describe(document.querySelector('#canvas')),
      };
    });
    throw new Error('Board canvas did not receive visible layout: ' + JSON.stringify(state));
  }
}

async function scan(page, label) {
  await page.addScriptTag({ path: require.resolve('axe-core/axe.min.js') });
  const result = await page.evaluate(async () => window.axe.run(document, {
    runOnly: {
      type: 'tag',
      values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'],
    },
  }));
  const summary = {
    page: label,
    passes: result.passes.length,
    incomplete: result.incomplete.length,
    violations: result.violations.map(item => ({
      id: item.id,
      impact: item.impact,
      help: item.help,
      nodes: item.nodes.length,
      nodes: item.nodes.slice(0, 8).map(node => ({ target: node.target, html: node.html, failureSummary: node.failureSummary, checks: [...node.any, ...node.all, ...node.none].map(check => ({ id: check.id, data: check.data, message: check.message })) })),
    })),
  };
  violations.push(...summary.violations.map(item => ({ page: label, ...item })));
  console.log(JSON.stringify({ accessibility: summary }, null, 2));
  return summary;
}

(async () => {
  if (!process.env.DWB_E2E_BASE_URL) {
    server = spawn(python, ['app.py', '--workspace', workspace, '--port', String(port)], {
      cwd: workspace,
      stdio: ['ignore', 'pipe', 'pipe'],
      env: { ...process.env, PYTHONUNBUFFERED: '1', DWB_AI_API_KEY: 'test-key-never-used', DWB_AI_MODEL: 'test-model', DWB_AI_BASE_URL: 'http://127.0.0.1:9/v1/chat/completions' },
    });
    server.stdout.on('data', chunk => { serverOutput += chunk.toString(); });
    server.stderr.on('data', chunk => { serverOutput += chunk.toString(); });
    await waitForServer(server);
  }

  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({
    viewport: { width: 1440, height: 1000 },
    reducedMotion: 'reduce',
  });
  const errors = [];
  const httpFailures = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('console', message => {
    if (message.type() === 'error' && !message.text().includes('Failed to load resource')) {
      errors.push(message.text());
    }
  });
  page.on('response', response => {
    if (response.status() >= 500) errors.push('HTTP ' + response.status() + ' ' + response.url());
    else if (response.status() >= 400) {
      const failure = { status: response.status(), url: response.url(), body: '' };
      httpFailures.push(failure);
      response.text().then(body => { failure.body = body.slice(0, 500); }).catch(() => {});
    }
  });

  try {
    // The production CSP is verified separately by HTTP tests. Remove only the
    // document CSP in this isolated audit page so axe-core can be injected inline;
    // application scripts and all normal browser interactions remain unchanged.
    await page.route(baseURL + '/', async route => {
      const response = await route.fetch();
      const headers = { ...response.headers() };
      delete headers['content-security-policy'];
      await route.fulfill({ response, headers });
    });
    await page.goto(baseURL, { waitUntil: 'networkidle' });
    if (await page.locator('html').getAttribute('lang') !== 'th') {
      throw new Error('Thai document language is not declared');
    }

    await page.keyboard.press('Tab');
    const firstFocus = await page.evaluate(() => ({
      id: document.activeElement.id,
      className: document.activeElement.className,
      href: document.activeElement.getAttribute('href'),
    }));
    if (!String(firstFocus.className).includes('skip-dashboard')) {
      throw new Error('First keyboard focus is not the dashboard skip link: ' + JSON.stringify(firstFocus));
    }
    const dashboardRouteBeforeSkip = await page.evaluate(() => location.hash);
    await page.keyboard.press('Enter');
    await page.locator('#projectGrid').waitFor({ state: 'attached' });
    const dashboardSkipState = await page.evaluate(() => ({
      focusedId: document.activeElement.id,
      hash: location.hash,
    }));
    if (dashboardSkipState.focusedId !== 'projectGrid') throw new Error('Dashboard skip link did not focus project grid');
    if (dashboardSkipState.hash !== dashboardRouteBeforeSkip) throw new Error('Dashboard skip link changed the application route');

    const reducedMotion = await page.evaluate(() =>
      getComputedStyle(document.documentElement).scrollBehavior === 'auto'
      || getComputedStyle(document.body).scrollBehavior === 'auto'
    );
    if (!reducedMotion) throw new Error('Reduced-motion preference did not disable smooth scrolling');

    const language = page.locator('#uiLanguage');
    await language.selectOption('en');
    try {
      await page.waitForFunction(() => document.documentElement.lang === 'en', null, { timeout: 5000 });
    } catch (cause) {
      const state = await page.evaluate(() => ({
        documentLang: document.documentElement.lang,
        selectorValue: document.querySelector('#uiLanguage')?.value,
        storedLocale: localStorage.getItem('dwb-ui-language'),
        setLocaleType: typeof window.setLocale,
        catalogTitle: document.querySelector('#catalogTitle')?.textContent,
        title: document.title,
      }));
      throw new Error('English locale switch did not apply: ' + JSON.stringify({ state, browserErrors: errors, cause: cause.message }));
    }
    if (!(await page.locator('#catalogTitle').innerText()).includes('Project Library')) {
      throw new Error('English locale did not update the dashboard title');
    }
    await page.reload({ waitUntil: 'networkidle' });
    if (await page.locator('#uiLanguage').inputValue() !== 'en') {
      throw new Error('Language preference did not persist after reload');
    }
    await scan(page, 'project-library-en');
    await auditUntranslatedThai(page, 'project-library-en');

    const exampleResponse = await page.request.get(baseURL + '/api/boards/examples/yuna');
    if (!exampleResponse.ok()) {
      throw new Error('The checked-in Yuna example is unavailable to the browser audit: HTTP ' + exampleResponse.status());
    }
    await page.goto(baseURL + '/#examples/yuna', { waitUntil: 'networkidle' });
    await page.waitForFunction(() => {
      const title = document.title;
      const board = document.querySelector('#boardMain');
      return !document.body.classList.contains('at-home')
        && board
        && getComputedStyle(board).display !== 'none'
        && title !== 'Project Library · DWB Colab Kit'
        && title !== 'คลังโปรเจกต์ · DWB Colab Kit'
        && document.querySelector('#title')?.textContent.trim() !== 'เลือกโปรเจกต์';
    }, null, { timeout: 15000 });
    await waitForBoardCanvas(page);
    await page.keyboard.press('Tab');
    const boardSkipFocus = await page.evaluate(() => ({
      id: document.activeElement.id,
      className: document.activeElement.className,
    }));
    if (!String(boardSkipFocus.className).includes('skip-board')) {
      throw new Error('First board keyboard focus is not the board skip link: ' + JSON.stringify(boardSkipFocus));
    }
    const boardRouteBeforeSkip = await page.evaluate(() => location.hash);
    await page.keyboard.press('Enter');
    const boardSkipState = await page.evaluate(() => ({
      focusedId: document.activeElement.id,
      hash: location.hash,
      bodyClass: document.body.className,
    }));
    if (boardSkipState.focusedId !== 'canvas') {
      throw new Error('Board skip link did not move focus to canvas: ' + JSON.stringify(boardSkipState));
    }
    if (boardSkipState.hash !== boardRouteBeforeSkip || boardSkipState.bodyClass.includes('at-home')) {
      throw new Error('Board skip link changed or lost the active project route: ' + JSON.stringify(boardSkipState));
    }
    await waitForBoardCanvas(page);
    const canvasLabel = await page.locator('#canvas').getAttribute('aria-label');
    if (!canvasLabel) throw new Error('Board canvas has no accessible name');
    await scan(page, 'board-en');
    await auditUntranslatedThai(page, 'board-en');

    await page.waitForTimeout(250);
    const boardReadyState = await page.evaluate(() => {
      const board = document.querySelector('#boardMain');
      const rect = board.getBoundingClientRect();
      return {
        hash: location.hash,
        title: document.title,
        bodyClass: document.body.className,
        boardDisplay: getComputedStyle(board).display,
        boardWidth: Math.round(rect.width),
        boardHeight: Math.round(rect.height),
        catalogMessage: document.querySelector('#catalogMessage')?.textContent,
        boardMessage: document.querySelector('#message')?.textContent,
      };
    });
    if (boardReadyState.bodyClass.includes('at-home') || boardReadyState.boardDisplay === 'none' ||
        !boardReadyState.hash.includes('examples/yuna') || boardReadyState.boardWidth <= 0) {
      throw new Error('Board route did not remain loaded for keyboard audit: ' + JSON.stringify(boardReadyState));
    }
    const cutTrigger = page.locator('#openCut');
    const cutTriggerState = await cutTrigger.evaluate(element => ({
      disabled: element.disabled,
      hidden: element.hidden,
      display: getComputedStyle(element).display,
      visibility: getComputedStyle(element).visibility,
      tabIndex: element.tabIndex,
      connected: element.isConnected,
      hasClickHandler: typeof element.onclick === 'function',
    }));
    if (cutTriggerState.disabled || cutTriggerState.hidden || cutTriggerState.display === 'none' ||
        cutTriggerState.visibility === 'hidden' || !cutTriggerState.connected) {
      throw new Error('Timeline trigger is not keyboard-operable: ' + JSON.stringify(cutTriggerState));
    }
    await cutTrigger.focus();
    const focusedTrigger = await page.evaluate(() => {
      const active = document.activeElement;
      const ancestors = [];
      let element = document.querySelector('#openCut');
      while (element) {
        const style = getComputedStyle(element);
        const rect = element.getBoundingClientRect();
        ancestors.push({
          tag: element.tagName,
          id: element.id,
          className: typeof element.className === 'string' ? element.className : '',
          hidden: element.hidden,
          inert: element.inert,
          ariaHidden: element.getAttribute('aria-hidden'),
          display: style.display,
          visibility: style.visibility,
          pointerEvents: style.pointerEvents,
          width: Math.round(rect.width),
          height: Math.round(rect.height),
        });
        element = element.parentElement;
      }
      return {
        id: active?.id,
        tag: active?.tagName,
        className: typeof active?.className === 'string' ? active.className : '',
        isTrigger: active === document.querySelector('#openCut'),
        ancestors,
      };
    });
    if (!focusedTrigger.isTrigger) {
      throw new Error('Timeline trigger did not receive keyboard focus: ' + JSON.stringify({ focusedTrigger, cutTriggerState }));
    }
    await page.keyboard.press('Enter');
    let activated = false;
    try {
      await page.waitForFunction(() => document.querySelector('#cutDialog')?.open === true, null, { timeout: 1500 });
      activated = true;
    } catch (_) { /* try the other native button activation key */ }
    if (!activated) {
      await cutTrigger.focus();
      await page.keyboard.press('Space');
      try {
        await page.waitForFunction(() => document.querySelector('#cutDialog')?.open === true, null, { timeout: 3500 });
        activated = true;
      } catch (_) { /* diagnostics below explain why neither key worked */ }
    }
    if (!activated) {
      const activationState = await page.evaluate(() => ({
        activeElement: document.activeElement?.id || document.activeElement?.tagName,
        triggerDisabled: document.querySelector('#openCut')?.disabled,
        handler: typeof document.querySelector('#openCut')?.onclick,
        dialogOpen: document.querySelector('#cutDialog')?.open,
        dialogDisplay: getComputedStyle(document.querySelector('#cutDialog')).display,
      }));
      throw new Error('Neither Enter nor Space activated the Timeline dialog: ' + JSON.stringify({ cutTriggerState, activationState }));
    }
    await scan(page, 'timeline-dialog-en');
    await auditUntranslatedThai(page, 'timeline-dialog-en');
    await page.keyboard.press('Escape');
    await page.locator('#cutDialog').waitFor({ state: 'hidden' });
    if (await page.evaluate(() => document.activeElement.id) !== 'openCut') {
      throw new Error('Timeline dialog did not restore focus to its trigger');
    }

    const modalAudits = [
      ['#story', 'story-workspace-en'],
      ['#bible', 'story-bible-en'],
      ['#continuity', 'continuity-en'],
      ['#assetBrowser', 'asset-browser-en'],
      ['#agentReview', 'agent-qc-en'],
      ['#storyAssistant', 'story-assistant-en'],
      ['#storyboard', 'storyboard-en'],
      ['#screenplay', 'screenplay-en'],
      ['#export', 'export-en'],
      ['#review', 'review-en'],
      ['#script', 'script-editor-en'],
    ];
    for (const [selector, label] of modalAudits) {
      await page.locator(selector).click();
      await page.locator('#editor').waitFor({ state: 'visible', timeout: 15000 });
      await auditUntranslatedThai(page, label);
      await scan(page, label);
      await page.keyboard.press('Escape');
      await page.locator('#editor').waitFor({ state: 'hidden' });
    }

    const nestedModalAudits = [
      ['#story', '#editStoryMetadata', 'story-metadata-form-en'],
      ['#story', '#addAct', 'story-add-act-form-en'],
      ['#story', '#addScene', 'story-add-scene-form-en'],
      ['#bible', '#addBibleEntity', 'bible-add-character-form-en'],
      ['#storyAssistant', '#newStoryProposal', 'story-proposal-form-en'],
      ['#storyAssistant', '#generateStoryWithAI', 'story-ai-provider-form-en'],
    ];
    for (const [parentSelector, actionSelector, label] of nestedModalAudits) {
      await page.locator(parentSelector).click();
      await page.locator('#editor').waitFor({ state: 'visible', timeout: 15000 });
      await page.locator(actionSelector).click();
      await page.locator('#editor').waitFor({ state: 'visible', timeout: 15000 });
      await page.waitForFunction(() => {
        const dialog = document.querySelector('#editor');
        return !!dialog && dialog.contains(document.activeElement);
      }, null, { timeout: 3000 });
      const focusInsideDialog = await page.evaluate(() => {
        const dialog = document.querySelector('#editor');
        return !!dialog && dialog.contains(document.activeElement);
      });
      if (!focusInsideDialog) throw new Error('Dialog did not move focus to its active content: ' + label);
      await auditUntranslatedThai(page, label);
      await scan(page, label);
      await page.keyboard.press('Escape');
      await page.locator('#editor').waitFor({ state: 'hidden' });
      await page.waitForFunction(selector => {
        const element = document.querySelector(selector);
        return !!element && element === document.activeElement;
      }, parentSelector, { timeout: 3000 });
      const focusReturned = await page.locator(parentSelector).evaluate(element => element === document.activeElement);
      if (!focusReturned) throw new Error('Dialog did not restore focus to its invoking control: ' + label);
    }

    for (const collection of ['locations', 'props', 'wardrobe']) {
      await page.locator('#bible').click();
      await page.locator('#editor').waitFor({ state: 'visible', timeout: 15000 });
      await page.locator('[data-bible-tab="' + collection + '"]').click();
      await page.locator('#addBibleEntity').waitFor({ state: 'visible', timeout: 10000 });
      await page.locator('#addBibleEntity').click();
      await page.locator('#editor').waitFor({ state: 'visible', timeout: 15000 });
      await page.waitForFunction(() => {
        const dialog = document.querySelector('#editor');
        return !!dialog && dialog.contains(document.activeElement);
      }, null, { timeout: 3000 });
      const focusInsideDialog = await page.evaluate(() => {
        const dialog = document.querySelector('#editor');
        return !!dialog && dialog.contains(document.activeElement);
      });
      if (!focusInsideDialog) throw new Error('Bible entity form did not receive focus: ' + collection);
      await auditUntranslatedThai(page, 'bible-add-' + collection + '-form-en');
      await scan(page, 'bible-add-' + collection + '-form-en');
      await page.keyboard.press('Escape');
      await page.locator('#editor').waitFor({ state: 'hidden' });
      await page.waitForFunction(() => {
        const element = document.querySelector('#bible');
        return !!element && element === document.activeElement;
      }, null, { timeout: 3000 });
      const focusReturned = await page.locator('#bible').evaluate(element => element === document.activeElement);
      if (!focusReturned) throw new Error('Bible form did not restore focus to the Bible control: ' + collection);
    }

    await page.evaluate(() => window.setLocale('th'));
    await page.waitForFunction(() => document.documentElement.lang === 'th');
    await page.locator('#world [data-live-shot]').first().click();
    await page.locator('#liveDialog').waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('#queuePriority').waitFor({ state: 'visible', timeout: 10000 });
    const priorityValues = await page.locator('#queuePriority option').evaluateAll(options => options.map(option => option.value));
    if (JSON.stringify(priorityValues) !== JSON.stringify(['0', '1', '-1'])) throw new Error('Live queue priority options are incomplete: ' + JSON.stringify(priorityValues));
    if (await page.locator('#queuePriority').getAttribute('aria-label') !== 'ความสำคัญ') throw new Error('Thai queue priority label is missing');
    const thaiPriorityLabels = await page.locator('#queuePriority option').allTextContents();
    if (JSON.stringify(thaiPriorityLabels) !== JSON.stringify(['ปกติ', 'สูง', 'ต่ำ'])) throw new Error('Thai queue priority labels are incomplete: ' + JSON.stringify(thaiPriorityLabels));
    await page.locator('#closeLive').click();
    await page.locator('#liveDialog').waitFor({ state: 'hidden' });
    await page.evaluate(() => window.setLocale('en'));
    await page.waitForFunction(() => document.documentElement.lang === 'en');
    await page.locator('#world [data-live-shot]').first().click();
    await page.locator('#liveDialog').waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('#queuePriority').waitFor({ state: 'visible', timeout: 10000 });
    if (await page.locator('#queuePriority').getAttribute('aria-label') !== 'Priority') throw new Error('English queue priority label is missing');
    await auditUntranslatedThai(page, 'live-colab-dialog-en');
    await scan(page, 'live-colab-dialog-en');
    await page.locator('#liveBody [data-op="settings"]').waitFor({ state: 'visible', timeout: 10000 });
    await page.locator('#liveBody [data-op="settings"]').click();
    await page.locator('#driveDialog').waitFor({ state: 'visible', timeout: 10000 });
    await auditUntranslatedThai(page, 'drive-settings-dialog-en');
    await scan(page, 'drive-settings-dialog-en');
    await page.locator('#driveForm [data-pick="root"]').click();
    await page.locator('#folderDialog').waitFor({ state: 'visible', timeout: 10000 });
    await auditUntranslatedThai(page, 'drive-folder-picker-en');
    await scan(page, 'drive-folder-picker-en');
    await page.locator('#cancelFolder').click();
    await page.locator('#folderDialog').waitFor({ state: 'hidden' });
    await page.locator('#closeDrive').click();
    await page.locator('#driveDialog').waitFor({ state: 'hidden' });
    await page.locator('#closeLive').click();
    await page.locator('#liveDialog').waitFor({ state: 'hidden' });

    // Create a disposable project so Beat editing is audited without mutating samples.
    if (!process.env.DWB_E2E_BASE_URL) {
      await page.goto(baseURL + '/', { waitUntil: 'networkidle' });
      await page.locator('#createProject').waitFor({ state: 'visible' });
      await page.locator('#createProject').click();
      await page.locator('#f-title').fill('E2E Localization ' + Date.now());
      await page.locator('#f-script').fill('Temporary project for the Beat editor localization audit.');
      await page.locator('#formActions button[type="submit"]').click();
      await waitForBoardCanvas(page);
      const projectId = await page.evaluate(() => decodeURIComponent(location.hash.slice(1)));
      const projectMatch = projectId.match(/^projects\/([A-Za-z0-9_.-]+)$/);
      if (!projectMatch || projectMatch[1] === '.' || projectMatch[1] === '..') {
        throw new Error('Temporary localization project ID is unsafe: ' + projectId);
      }
      temporaryProjectDir = path.join(workspace, 'projects', projectMatch[1]);

      await page.locator('#story').click();
      await page.locator('#addAct').click();
      await page.locator('#f-structureTitle').fill('Act One');
      await page.locator('#f-structureOrder').fill('1');
      await page.locator('#f-structureDescription').fill('Establish the central conflict.');
      await page.locator('#formActions button[type="submit"]').click();
      await page.locator('#editor').waitFor({ state: 'hidden' });

      await page.locator('#story').click();
      await page.locator('[data-beat-add]').first().click();
      await page.locator('#f-structureTitle').fill('Opening Beat');
      await page.locator('#f-structureOrder').fill('1');
      await page.locator('#f-structureDescription').fill('Introduce the protagonist and the story question.');
      await page.locator('#f-structureAct').selectOption('ACT01');
      await page.locator('#formActions button[type="submit"]').click();
      await page.locator('#editor').waitFor({ state: 'hidden' });

      await page.locator('#story').click();
      await page.locator('[data-beat-edit="BEAT01"]').click();
      await page.locator('#f-structureTitle').waitFor({ state: 'visible' });
      const beatTitle = await page.locator('#dialogTitle').innerText();
      if (!beatTitle.includes('Edit Beat · BEAT01')) throw new Error('Beat edit title was not localized: ' + beatTitle);
      await auditUntranslatedThai(page, 'story-beat-edit-form-en');
      await scan(page, 'story-beat-edit-form-en');
      await page.keyboard.press('Escape');
      await page.locator('#editor').waitFor({ state: 'hidden' });

      await page.locator('#storyAssistant').click();
      await page.locator('#newStoryProposal').waitFor({ state: 'visible' });
      await page.locator('#newStoryProposal').click();
      await page.locator('#f-proposalTitle').fill('E2E Story Proposal');
      await page.locator('#f-proposalRationale').fill('A concise rationale for the proposed logline.');
      await page.locator('#proposalTarget').selectOption('story.themes');
      await page.locator('#proposalValue').fill('not-json');
      await page.locator('#formActions button[type="submit"]').click();
      await page.waitForFunction(() =>
        document.querySelector('#error')?.textContent.trim() === 'This field must contain valid JSON',
        null, { timeout: 10000 });
      await auditUntranslatedThai(page, 'story-proposal-json-validation-en');
      await scan(page, 'story-proposal-json-validation-en');
      await page.locator('#proposalValue').fill('["Mystery"]');
      await page.locator('#formActions button[type="submit"]').click();
      await page.locator('#editor').waitFor({ state: 'hidden' });
      await page.waitForFunction(() =>
        document.querySelector('#message')?.textContent.trim() === 'Suggestion saved — the original Story is unchanged',
        null, { timeout: 10000 });

      await page.locator('#storyAssistant').click();
      await page.locator('[data-proposal]').first().click();
      await page.waitForFunction(() =>
        document.querySelector('#dialogTitle')?.textContent.trim() === 'E2E Story Proposal',
        null, { timeout: 10000 });
      await auditUntranslatedThai(page, 'story-proposal-detail-en');
      await scan(page, 'story-proposal-detail-en');
      await page.locator('#rejectStoryProposal').click();
      await page.locator('#editor').waitFor({ state: 'hidden' });
      await page.waitForFunction(() =>
        document.querySelector('#message')?.textContent.trim() === 'Suggestion rejected — the Story is unchanged',
        null, { timeout: 10000 });
      await auditUntranslatedThai(page, 'story-proposal-rejection-toast-en');
      await scan(page, 'story-proposal-rejection-toast-en');

      await page.locator('#storyAssistant').click();
      await page.locator('#newStoryProposal').waitFor({ state: 'visible' });
      await page.locator('#newStoryProposal').click();
      await page.locator('#f-proposalTitle').fill('E2E Approval Proposal');
      await page.locator('#f-proposalRationale').fill('Verify the approval feedback in the disposable project.');
      await page.locator('#proposalValue').fill('A mystery unfolds in the opening scene.');
      await page.locator('#formActions button[type="submit"]').click();
      await page.locator('#editor').waitFor({ state: 'hidden' });
      await page.waitForFunction(() =>
        document.querySelector('#message')?.textContent.trim() === 'Suggestion saved — the original Story is unchanged',
        null, { timeout: 10000 });
      await page.locator('#storyAssistant').click();
      await page.locator('[data-proposal]').filter({ hasText: 'E2E Approval Proposal' }).click();
      await page.waitForFunction(() =>
        document.querySelector('#dialogTitle')?.textContent.trim() === 'E2E Approval Proposal',
        null, { timeout: 10000 });
      await page.locator('#approveStoryProposal').click();
      await page.locator('#editor').waitFor({ state: 'hidden' });
      await page.waitForFunction(() =>
        document.querySelector('#message')?.textContent.trim() === 'Suggestion approved and saved as a new Revision',
        null, { timeout: 10000 });
      await auditUntranslatedThai(page, 'story-proposal-approval-toast-en');
      await scan(page, 'story-proposal-approval-toast-en');
    }

    const cutResponsePromise = page.waitForResponse(response =>
      response.url().endsWith('/cut') && response.request().method() === 'POST');
    const audioTracksResponsePromise = page.waitForResponse(response =>
      response.url().endsWith('/audio-tracks') && response.request().method() === 'GET');
    await page.locator('#openCut').click();
    const [cutResponse, audioTracksResponse] = await Promise.all([cutResponsePromise, audioTracksResponsePromise]);
    if (!cutResponse.ok()) throw new Error('Cut editor initial load failed: ' + await cutResponse.text());
    if (!audioTracksResponse.ok()) throw new Error('Project audio library failed: ' + await audioTracksResponse.text());
    await page.locator('#cutDialog').waitFor({ state: 'visible', timeout: 15000 });
    await auditUntranslatedThai(page, 'cut-editor-dialog-en');
    await scan(page, 'cut-editor-dialog-en');
    await page.locator('#closeCut').click();
    await page.locator('#cutDialog').waitFor({ state: 'hidden' });

    await page.locator('.home-link').click();
    await page.locator('#dashboard').waitFor({ state: 'visible' });
    await page.locator('#manageBackups').click();
    await page.locator('#backupDialog').waitFor({ state: 'visible', timeout: 15000 });
    await auditUntranslatedThai(page, 'backup-manager-dialog-en');
    const backupButtonStyle = await page.locator('#createBackup').evaluate(element => {
      const style = getComputedStyle(element);
      return { disabled: element.disabled, opacity: style.opacity, color: style.color, background: style.backgroundColor, border: style.borderColor, filter: style.filter, bodyClass: document.body.className };
    });
    console.log(JSON.stringify({ backupButtonStyle }));
    await scan(page, 'backup-manager-dialog-en');
    await page.locator('#closeBackup').click();
    await page.locator('#backupDialog').waitFor({ state: 'hidden' });
    await page.locator('#uiLanguage').selectOption('th');
    await page.waitForFunction(() => document.documentElement.lang === 'th');
    await page.locator('#projectGrid a.project-open').first().click();
    await page.locator('#canvas[role="region"]').waitFor({ state: 'visible' });
    await page.locator('#story').click();
    await page.locator('#editStoryMetadata').click();
    const thaiStoryForm = await page.locator('#fields').innerText();
    const thaiStoryAction = await page.locator('#formActions').innerText();
    if (!thaiStoryForm.includes('Themes (คั่นแต่ละธีมด้วยเครื่องหมาย ,)') || !thaiStoryAction.includes('บันทึก Story Overview')) {
      throw new Error('Thai Story form labels were changed or missing');
    }
    await page.keyboard.press('Escape');
    await page.locator('#editor').waitFor({ state: 'hidden' });
    await scan(page, 'board-th');

    await page.setViewportSize({ width: 390, height: 844 });
    const overflowInfo = await page.evaluate(() => ({
      viewport: window.innerWidth,
      documentWidth: document.documentElement.scrollWidth,
      bodyWidth: document.body.scrollWidth,
      offenders: Array.from(document.querySelectorAll('body *')).map(element => {
        const rect = element.getBoundingClientRect();
        return {
          tag: element.tagName.toLowerCase(),
          id: element.id,
          className: typeof element.className === 'string' ? element.className : '',
          left: Math.round(rect.left),
          right: Math.round(rect.right),
          width: Math.round(rect.width),
          scrollWidth: element.scrollWidth,
          clientWidth: element.clientWidth,
        };
      }).filter(item => item.right > window.innerWidth + 1 || item.left < -1)
        .sort((a, b) => b.right - a.right).slice(0, 20),
    }));
    if (overflowInfo.documentWidth > overflowInfo.viewport + 1) {
      throw new Error('Board has horizontal page overflow at 390px viewport: ' + JSON.stringify(overflowInfo));
    }
    await scan(page, 'board-mobile-th');

    await page.locator('#openCut').focus();
    await page.keyboard.press('Enter');
    await page.locator('#cutDialog').waitFor({ state: 'visible' });
    await scan(page, 'timeline-dialog-th');
    await page.keyboard.press('Escape');
    await page.locator('#cutDialog').waitFor({ state: 'hidden' });

    if (httpFailures.some(item => item.url.includes('127.0.0.1:9'))) throw new Error('AI Provider form audit unexpectedly sent a generation request');
    if (httpFailures.length) throw new Error('Unexpected HTTP failures: ' + JSON.stringify(httpFailures));
    if (errors.length) throw new Error('Browser errors:\n' + errors.join('\n'));
    const blocking = violations.filter(item => item.impact === 'critical' || item.impact === 'serious');
    if (blocking.length) {
      throw new Error('Accessibility audit found ' + blocking.length +
        ' critical/serious violation groups. See report above.');
    }
    console.log(JSON.stringify({
      result: 'PASS',
      checks: [
        'dashboard skip link receives first keyboard focus',
        'skip link moves focus to project grid',
        'prefers-reduced-motion disables smooth scrolling',
        'Thai/English locale switch and persistence',
        'board canvas has an accessible name',
        'timeline dialog opens and closes with keyboard',
        'nested Story/Bible dialogs move focus in and restore focus to invoking controls',
        'AI Provider generation form is audited without sending a generation request',
        '33 workspace/dialog/toast/error surfaces have no untranslated Thai UI text or attributes, including Story Beat edit, proposal validation, detail, rejection and approval feedback',
        'axe WCAG 2.0/2.1/2.2 A/AA and best-practice scan has no critical/serious findings',
      ],
      violations,
      httpFailures,
      browserErrors: errors,
    }, null, 2));
  } finally {
    await browser.close();
    if (temporaryProjectDir) fs.rmSync(temporaryProjectDir, { recursive: true, force: true });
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
