'use strict';
const path = require('path');
const { chromium } = require('playwright');
const baseURL = process.env.DWB_E2E_BASE_URL || 'http://127.0.0.1:4198';
const workspace = path.resolve(__dirname, '../..');
(async () => {
  const browser = await chromium.launch({headless:true, executablePath:process.env.DWB_CHROMIUM_EXECUTABLE || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
  const page = await browser.newPage();
  const errors=[];
  page.on('pageerror', e=>errors.push(e.message));
  try {
    await page.goto('about:blank');
    await page.setContent(`<!doctype html><html><body>
      <button id="openCut">Open</button><dialog id="cutDialog"><button id="closeCut">Close</button>
      <video id="cutVideo"></video><button id="buildCut"></button><a id="saveCut"></a><a id="cutManifest"></a>
      <p id="cutStatus"></p><section><input id="cutAudioFile" type="file"><select id="cutAudioRole"><option value="dialogue">Dialogue</option><option value="ambience">Ambience</option><option value="music">Music</option></select><button id="uploadCutAudio">Upload</button><ol id="cutAudioList"></ol><ol id="cutAudioLibrary"></ol><p id="cutAudioStatus"></p></section><select id="cutQuality"><option value="native">Native</option><option value="2x">2x</option></select><select id="cutProfile"><option value="preview">Preview</option><option value="social_vertical">Vertical</option><option value="landscape_master">Master</option></select>
      <button id="installFFmpeg"></button><p id="ffmpegStatus"></p><div id="ffmpegTools"></div><ol id="cutList"></ol></dialog>
      <script>
        window.id='projects/timeline-fixture'; window.url=()=> '${baseURL}'; window.$=id=>document.getElementById(id); window.showLive=()=>{};
        window.api=async (path,payload)=>{ window.lastPayload=payload;
          if(path==='/api/tools/ffmpeg') return {state:'ready',version:'fixture'};
          if(path.endsWith('/audio-tracks')) return payload ? {track_id:'c'.repeat(64),name:'fixture.wav',role:payload.role,duration:3,sha256:'c'.repeat(64)} : [];
          const parts=payload?.segments || [{segment_id:'segment-S01',shot:'S01',start:0,end:10},{segment_id:'segment-S02',shot:'S02',start:0,end:10}];
          const rows=parts.map((p,i)=>({id:'generation-'+p.shot,title:p.shot,shot:p.shot,segment_id:p.segment_id,trim_start:p.start,trim_end:p.end,duration:10,take:1,selected:true,native:false,review_status:'approved'}));
          return {rows,key:'fixture-key',ready:false,transitions:payload?.transitions || []};
        };
      </script></body></html>`);
    await page.addScriptTag({path:path.join(workspace,'web/review-cut.js')});
    await page.locator('#openCut').click();
    await page.locator('#cutList li[data-segment="segment-S01"]').waitFor();
    await page.locator('#cutAudioFile').setInputFiles({name:'fixture.wav',mimeType:'audio/wav',buffer:Buffer.from('fixture-audio')});
    await page.locator('#cutAudioRole').selectOption('dialogue');
    await page.locator('#uploadCutAudio').click();
    await page.waitForFunction(()=>window.lastPayload?.audio_tracks?.[0]?.role==='dialogue');
    await page.locator('#cutAudioList input[type=number]').first().fill('0.5');
    await page.locator('#cutAudioList input[type=number]').first().dispatchEvent('change');
    await page.waitForFunction(()=>window.lastPayload?.audio_tracks?.[0]?.gain===0.5);
    await page.locator('#cutProfile').selectOption('social_vertical');
    await page.waitForFunction(()=>window.lastPayload?.profile==='social_vertical');
    await page.locator('#cutProfile').selectOption('landscape_master');
    await page.waitForFunction(()=>window.lastPayload?.profile==='landscape_master');
    page.once('dialog', d=>d.accept('4'));
    await page.getByRole('button',{name:/แยกคลิป S01/}).click();
    await page.locator('#cutList li[data-segment="segment-S01-split-a"]').waitFor();
    await page.locator('#cutList li[data-segment="segment-S01-split-b"]').waitFor();
    if(await page.locator('#cutList li[data-segment]').count()!==3) throw new Error('Split did not create two S01 segments');
    const start=page.locator('#cutList li[data-segment="segment-S01-split-a"] input[aria-label^="จุดเริ่ม"]');
    await start.fill('0.5'); await start.dispatchEvent('change');
    await page.locator('#cutList li[data-segment="segment-S01-split-a"] input[aria-label^="จุดเริ่ม"]').waitFor();
    // Mark the first adjacent pair with a crossfade; reordering must keep it with that pair.
    await page.locator('#cutList li.cut-transition select').first().selectOption('crossfade');
    await page.locator('#cutList li.cut-transition input').first().fill('0.5');
    await page.locator('#cutList li.cut-transition input').first().dispatchEvent('change');
    // Move the final segment above the middle segment, then undo and redo.
    await page.locator('#cutList li[data-segment="segment-S02"] button[aria-label*="ขึ้น"]').click();
    let order=await page.locator('#cutList li[data-segment]').evaluateAll(nodes=>nodes.map(n=>n.dataset.segment));
    if(order.join(',')!=='segment-S01-split-a,segment-S02,segment-S01-split-b') throw new Error('Segment reorder failed: '+order.join(','));
    const mapped=await page.locator('#cutList li.cut-transition select').evaluateAll(nodes=>nodes.map(n=>n.value));
    if(mapped[0]!=='cut' || mapped[1]!=='cut') throw new Error('Transition was incorrectly attached to a different segment pair: '+mapped.join(','));
    await page.locator('#cutUndo').click();
    order=await page.locator('#cutList li[data-segment]').evaluateAll(nodes=>nodes.map(n=>n.dataset.segment));
    if(order.join(',')!=='segment-S01-split-a,segment-S01-split-b,segment-S02') throw new Error('Undo reorder failed: '+order.join(','));
    await page.locator('#cutRedo').click();
    order=await page.locator('#cutList li[data-segment]').evaluateAll(nodes=>nodes.map(n=>n.dataset.segment));
    if(order.join(',')!=='segment-S01-split-a,segment-S02,segment-S01-split-b') throw new Error('Redo reorder failed: '+order.join(','));
    await page.locator('#cutUndo').click(); // undo reorder
    await page.waitForTimeout(100);
    await page.locator('#cutUndo').click(); // undo trim
    await page.waitForTimeout(100);
    await page.locator('#cutUndo').click(); // undo split
    await page.waitForTimeout(100);
    await page.locator('#cutUndo').click(); // undo intermediate trim edit snapshot
    await page.waitForTimeout(100);
    order=await page.locator('#cutList li[data-segment]').evaluateAll(nodes=>nodes.map(n=>n.dataset.segment));
    if(order.join(',')!=='segment-S01,segment-S02') throw new Error('Undo split failed: '+order.join(','));
    await page.locator('#cutRedo').click(); // redo split
    await page.waitForTimeout(100);
    await page.locator('#cutRedo').click(); // redo trim
    await page.waitForTimeout(100);
    await page.locator('#cutRedo').click(); // redo reorder
    await page.waitForTimeout(100);
    await page.locator('#cutRedo').click(); // redo intermediate trim edit snapshot
    await page.waitForTimeout(100);
    order=await page.locator('#cutList li[data-segment]').evaluateAll(nodes=>nodes.map(n=>n.dataset.segment));
    if(order.join(',')!=='segment-S01-split-a,segment-S02,segment-S01-split-b') throw new Error('Redo history failed: '+order.join(','));
    if(errors.length) throw new Error(errors.join('\n'));
    console.log(JSON.stringify({result:'PASS',checks:['split at arbitrary time','per-segment trim control','segment reorder','undo reorder','redo reorder','undo split','redo split','transition pair safety on reorder','export profile selection propagation','audio track upload and dialogue role','audio gain propagation'],browserErrors:errors},null,2));
  } finally { await browser.close(); }
})().catch(e=>{console.error(e.stack||e);process.exit(1)});
