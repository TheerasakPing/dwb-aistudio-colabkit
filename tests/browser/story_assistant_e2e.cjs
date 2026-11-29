/*
 * Real-browser E2E for the human-approved Story Assistant lifecycle.
 * Requires Playwright to be installed outside the application runtime.
 * Usage: node tests/browser/story_assistant_e2e.cjs
 */
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { chromium } = require('playwright');

const baseURL = process.env.DWB_E2E_BASE_URL || 'http://127.0.0.1:4198';
const workspace = path.resolve(__dirname, '../..');

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.DWB_CHROMIUM_EXECUTABLE ? { executablePath: process.env.DWB_CHROMIUM_EXECUTABLE } : {}) });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const errors = [];
  let projectId = '';
  page.on('pageerror', error => errors.push('pageerror: ' + error.message));
  page.on('console', message => {
    if (message.type() === 'error') errors.push('console: ' + message.text());
  });
  page.on('requestfailed', request => errors.push(
    'requestfailed: ' + request.url() + ' ' + request.failure()?.errorText
  ));

  try {
    await page.goto(baseURL, { waitUntil: 'networkidle' });
    await page.locator('#createProject').click();
    await page.locator('#f-title').fill('Browser E2E Temporary');
    await page.locator('#f-script').fill('A character enters a room.');
    await page.locator('#formActions button[type=submit]').click();
    await page.waitForFunction(() => location.hash.startsWith('#projects/'));
    projectId = decodeURIComponent(new URL(page.url()).hash.slice(1));

    // Structured Prompt Builder round-trip: six fields persist and compile for H3.
    await page.locator('#add').click();
    await page.locator('#f-title').fill('Structured prompt E2E');
    await page.locator('#f-prompt_positive').fill('A character walks forward (S1).');
    await page.locator('#f-prompt_negative').fill('No watermark, no subtitles.');
    await page.locator('#f-prompt_camera').fill('Slow dolly in.');
    await page.locator('#f-prompt_motion').fill('The coat moves in the wind.');
    await page.locator('#f-prompt_dialogue').fill('<d>[Thai] ไปกันเถอะ</d>');
    await page.locator('#f-prompt_sound').fill('Rain and distant traffic.');
    await page.locator('#formActions button[type=submit]').click();
    await page.locator('#editor').waitFor({ state: 'hidden' });
    let promptState = await readProject(page, projectId);
    const structuredShot = promptState.plan.shots.find(shot => shot.title === 'Structured prompt E2E');
    if (structuredShot?.prompt_format !== 'structured_v1') throw new Error('Structured prompt format not persisted');
    for (const [key, value] of Object.entries({positive:'A character walks forward (S1).',negative:'No watermark, no subtitles.',camera:'Slow dolly in.',motion:'The coat moves in the wind.',dialogue:'<d>[Thai] ไปกันเถอะ</d>',sound:'Rain and distant traffic.'})) {
      if (structuredShot.prompt?.[key] !== value) throw new Error('Structured prompt field not persisted: ' + key);
    }
    const compiledPrompt = promptState.raw[structuredShot.id].prompt;
    for (const value of ['A character walks forward (S1).','Avoid: No watermark, no subtitles.','Slow dolly in.','The coat moves in the wind.','<d>[Thai] ไปกันเถอะ</d>','Rain and distant traffic.']) {
      if (!compiledPrompt.includes(value)) throw new Error('Compiled H3 prompt missing: ' + value);
    }

    await page.locator('#storyAssistant').click();
    await page.locator('#editor').waitFor({ state: 'visible' });
    if (!(await page.locator('#fields').innerText()).includes('ยังไม่ได้ตั้งค่า AI Provider')) {
      throw new Error('Expected safe, unconfigured-provider guidance');
    }
    if (process.env.DWB_E2E_SCREENSHOT) {
      await page.screenshot({ path: process.env.DWB_E2E_SCREENSHOT, fullPage: false });
    }

    // Create a proposal and prove that it does not mutate the Story before approval.
    await page.locator('#newStoryProposal').click();
    await page.locator('#f-proposalTitle').fill('E2E approve logline');
    await page.locator('#f-proposalRationale').fill('Verify human approval gate');
    await page.locator('#proposalValue').fill('A quiet musician discovers a door to another world.');
    await page.locator('#formActions button[type=submit]').click();
    await page.locator('#editor').waitFor({ state: 'hidden' });
    let state = await readProject(page, projectId);
    if (state.plan.story?.logline) throw new Error('Proposal mutated Story before approval');

    // Approve explicitly and verify that exactly the accepted value is persisted.
    await page.locator('#storyAssistant').click();
    await page.locator('[data-proposal]').filter({ hasText: 'E2E approve logline' }).click();
    await page.locator('#approveStoryProposal').click();
    await page.getByText('อนุมัติข้อเสนอและบันทึกเป็น Revision ใหม่แล้ว').waitFor();
    state = await readProject(page, projectId);
    if (state.plan.story?.logline !== 'A quiet musician discovers a door to another world.') {
      throw new Error('Approved Story value not persisted');
    }
    const approvedRevision = state.number;

    // Reject a second proposal and prove Story/revision remain unchanged.
    await page.locator('#storyAssistant').click();
    await page.locator('#newStoryProposal').click();
    await page.locator('#f-proposalTitle').fill('E2E reject synopsis');
    await page.locator('#f-proposalRationale').fill('Verify reject is non-mutating');
    await page.locator('#proposalTarget').selectOption('story.synopsis');
    await page.locator('#proposalValue').fill('This synopsis must never be written.');
    await page.locator('#formActions button[type=submit]').click();
    await page.locator('#editor').waitFor({ state: 'hidden' });
    await page.locator('#storyAssistant').click();
    await page.locator('[data-proposal]').filter({ hasText: 'E2E reject synopsis' }).click();
    await page.locator('#rejectStoryProposal').click();
    await page.getByText('ปฏิเสธข้อเสนอแล้ว — Story ไม่เปลี่ยนแปลง').waitFor();
    state = await readProject(page, projectId);
    if (state.number !== approvedRevision || state.plan.story?.synopsis) {
      throw new Error('Rejected proposal changed Story or revision');
    }
    // Add one real image asset and verify the registry-backed browser metadata/search/preview.
    const imagePath = path.join(require('os').tmpdir(), 'dwb-asset-browser-e2e.png');
    fs.writeFileSync(imagePath, Buffer.from(
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/pWQAAAAASUVORK5CYII=', 'base64'
    ));
    await page.locator('#newAsset').click();
    await page.locator('#f-label').fill('E2E Asset Character');
    await page.locator('#f-type').selectOption('character_reference');
    await page.locator('#assetFile').setInputFiles(imagePath);
    await page.locator('#formActions button[type=submit]').click();
    await page.locator('#editor').waitFor({ state: 'hidden' });
    await page.locator('#assetBrowser').click();
    await page.locator('#assetBrowserList').getByText('E2E Asset Character').waitFor();
    await page.locator('#assetSearch').fill('E2E Asset Character');
    if (await page.locator('.asset-browser-item:not([hidden])').count() !== 1) {
      throw new Error('Asset Browser search did not return the uploaded asset');
    }
    await page.locator('[data-asset-preview]').click();
    await page.locator('#photoLightbox').waitFor({ state: 'visible' });
    await page.locator('#closePhoto').click();
    await page.locator('#close').click();
    fs.rmSync(imagePath, { force: true });

    // Exercise manifest visibility with an explicit local fixture (not a GPU execution claim).
    const projectRoot = path.join(workspace, ...projectId.split('/'));
    const renderDir = path.join(projectRoot, 'renders');
    const manifestDir = path.join(renderDir, 'manifests');
    fs.mkdirSync(manifestDir, { recursive: true });
    const generationId = 'a'.repeat(32);
    const movie = Buffer.from('browser-e2e-manifest-output');
    const outputPath = path.join(renderDir, generationId + '.mp4');
    fs.writeFileSync(outputPath, movie);
    const manifest = {
      schema_version: 1, generation_id: generationId, provider: 'h3-colab', provider_version: 'test-fixture',
      project_revision: 'browser-e2e-revision', shot_id: 'S01', take: 1, parent_generation_id: null,
      parameters: { recipe: 'fixture', gpu: 'L4', seed: 7, seconds: 5, aspect_ratio: '16:9' },
      input_assets: [], output: { path: 'renders/' + generationId + '.mp4',
        sha256: crypto.createHash('sha256').update(movie).digest('hex'), bytes: movie.length },
      status: 'completed', created_at: 1, completed_at: 2,
    };
    fs.writeFileSync(path.join(manifestDir, generationId + '.json'), JSON.stringify(manifest, null, 2));
    fs.writeFileSync(path.join(renderDir, 'live.json'), JSON.stringify({ session: null, selected: {}, jobs: [{
      id: generationId, shot: 'S01', take: 1, version: 3, status: 'done', created: 1, ended_at: 2,
      provider: 'h3-colab', provider_version: 'test-fixture',
    }] }));
    await page.locator('#openLive').click();
    await page.locator('#liveBody [data-op=manifest]').click();
    await page.getByText('Generation Manifest · S01 / Take 1').waitFor();
    await page.getByText(manifest.output.sha256, { exact: true }).first().waitFor();
    await page.locator('#closeLive').click();
    if (errors.length) throw new Error(errors.join('\n'));

    console.log(JSON.stringify({
      result: 'PASS', projectId, approvedRevision,
      lifecycle: 'create -> no mutation -> approve -> new revision; create -> reject -> no mutation',
      browserErrors: errors,
    }, null, 2));
  } finally {
    if (projectId) {
      const slug = projectId.split('/')[1];
      fs.rmSync(path.join(workspace, 'projects', slug), { recursive: true, force: true });
    }
    await browser.close();
  }
})().catch(error => {
  console.error(error.stack || error);
  process.exit(1);
});

async function readProject(page, projectId) {
  return page.evaluate(async id => {
    const response = await fetch('/api/boards/' + id.split('/').map(encodeURIComponent).join('/'));
    if (!response.ok) throw new Error('Project read failed: ' + response.status);
    return response.json();
  }, projectId);
}
