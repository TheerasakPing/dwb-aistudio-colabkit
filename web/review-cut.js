'use strict';
(() => {
  const dialog = $('cutDialog'), player = $('cutVideo'), build = $('buildCut'), save = $('saveCut'), manifestLink = $('cutManifest');
  const status = $('cutStatus');
  const quality = $('cutQuality');
  const profile = $('cutProfile');
  let request = 0, spec = null, trims = {}, shotOrder = [], timelineSegments = null, transitions = null, audioTracks = [];
  let undoStack = [], redoStack = [], restoringHistory = false;
  function snapshot() { return {segments: JSON.parse(JSON.stringify(timelineSegments || [])), transitions: JSON.parse(JSON.stringify(transitions || []))}; }
  function remember() { if (restoringHistory) return; undoStack.push(snapshot()); if (undoStack.length > 100) undoStack.shift(); redoStack = []; }
  function restoreHistory(from, to) { if (!from.length) return; to.push(snapshot()); const state=from.pop(); restoringHistory=true; timelineSegments=state.segments; transitions=state.transitions; restoringHistory=false; fetchCut(false); }
  function reorderSegments(fromId, toId) { const a=timelineSegments.findIndex(x=>x.segment_id===fromId), b=timelineSegments.findIndex(x=>x.segment_id===toId); if(a<0||b<0||a===b)return; remember(); const pairKey=(left,right)=>left+'\u0000'+right; const prior=new Map(); timelineSegments.slice(0,-1).forEach((part,i)=>prior.set(pairKey(part.segment_id,timelineSegments[i+1].segment_id),transitions?.[i]||{type:'cut',duration:0})); const [part]=timelineSegments.splice(a,1); timelineSegments.splice(b,0,part); transitions=timelineSegments.slice(0,-1).map((item,i)=>prior.get(pairKey(item.segment_id,timelineSegments[i+1].segment_id))||{type:'cut',duration:0}); fetchCut(false); }
  const install = $('installFFmpeg'), toolStatus = $('ffmpegStatus');
  let tools = {}, toolRequest = 0, poll = 0, building = false, mergeAfterInstall = false;
  function actions() {
    build.hidden = !spec?.key || spec.ready || tools.state !== 'ready';
    build.disabled = building;
    install.hidden = !['missing','error','installing','unavailable'].includes(tools.state);
    install.disabled = tools.state === 'installing';
    if (install.disabled) install.textContent = window.t('installing');
    else if (tools.state === 'unavailable') install.textContent = window.t('retry');
    else install.textContent = spec?.key && !spec.ready ? window.t('installFfmpegMerge') : window.t('installFfmpeg');
  }
  async function checkTools(start = false) {
    const token = ++toolRequest;
    clearTimeout(poll);
    if (start) {
      tools = {state:'installing'};
      toolStatus.textContent = window.t('startingDownload');
      actions();
    }
    try {
      const data = await api('/api/tools/ffmpeg', start ? {} : undefined);
      if (token !== toolRequest || !dialog.open) return;
      tools = data;
      $('ffmpegTools').dataset.state = data.state;
      if (data.state === 'ready') {
        toolStatus.textContent = window.t('ready')+' · ' + data.version + (data.source === 'kit' ? ' · '+window.t('installedByKit') : ' · '+window.t('foundLocally'));
      } else if (data.state === 'installing') {
        toolStatus.textContent = data.phase === 'download' ? window.t('downloading')+' · ' + data.percent + '%' : window.t('checkingInstalling');
        poll = setTimeout(checkTools, 900);
      } else {
        toolStatus.textContent = data.message || window.t('missingFfmpeg');
      }
      actions();
      if (mergeAfterInstall && data.state === 'ready') {
        mergeAfterInstall = false;
        if (spec?.key && !spec.ready) fetchCut(true);
      }
    } catch (err) {
      if (token !== toolRequest || !dialog.open) return;
      tools = {state:'unavailable'};
      toolStatus.textContent = window.t('ffmpegStatusError')+' · ' + err.message;
      actions();
    }
  }
  function renderAudioTracks() {
    const list = $('cutAudioList');
    if (!list) return;
    list.replaceChildren(...audioTracks.map(track => {
      const item = document.createElement('li');
      const title = document.createElement('strong'); title.textContent = track.name + ' · ' + ({dialogue:window.t('dialogueTrack'),ambience:window.t('ambienceTrack'),music:window.t('musicTrack')}[track.role] || track.role);
      const role = document.createElement('select');
      for(const [value,label] of [['dialogue',window.t('dialogueTrack')],['ambience',window.t('ambienceTrack')],['music',window.t('musicTrack')]]) { const option=document.createElement('option'); option.value=value; option.textContent=label; role.append(option); }
      role.value=track.role;
      const gainLabel = document.createElement('label'); gainLabel.textContent = window.t('gain')+' ';
      const gain = document.createElement('input'); gain.type='number'; gain.min='0'; gain.max='2'; gain.step='0.05'; gain.value=String(track.gain ?? 1);
      const offsetLabel = document.createElement('label'); offsetLabel.textContent = window.t('offsetSeconds')+' ';
      const offset = document.createElement('input'); offset.type='number'; offset.min='0'; offset.max='86400'; offset.step='0.05'; offset.value=String(track.offset ?? 0);
      const startLabel = document.createElement('label'); startLabel.textContent = window.t('audioStartSeconds')+' ';
      const start = document.createElement('input'); start.type='number'; start.min='0'; start.max=String(track.duration); start.step='0.05'; start.value=String(track.start ?? 0);
      const endLabel = document.createElement('label'); endLabel.textContent = window.t('audioEndSeconds')+' ';
      const end = document.createElement('input'); end.type='number'; end.min='0.05'; end.max=String(track.duration); end.step='0.05'; end.value=String(track.end ?? track.duration);
      const remove = document.createElement('button'); remove.type='button'; remove.textContent=window.t('removeTimeline');
      const update = () => { track.role=role.value; track.gain=Number(gain.value); track.offset=Number(offset.value); track.start=Number(start.value); track.end=Number(end.value); fetchCut(false); };
      role.onchange=gain.onchange=offset.onchange=start.onchange=end.onchange=update;
      remove.onclick=()=>{ audioTracks=audioTracks.filter(item=>item.track_id!==track.track_id); renderAudioTracks(); fetchCut(false); };
      item.append(title,role,gainLabel,gain,offsetLabel,offset,startLabel,start,endLabel,end,remove); return item;
    }));
  }
  async function loadAudioLibrary() {
    const list=$('cutAudioLibrary');
    if(!list) return;
    try {
      const assets=await api(url()+'/audio-tracks');
      const items=assets.map(asset=>{
        const item=document.createElement('li');
        const label=document.createElement('span'); label.textContent=asset.name+' · '+asset.role+' · '+Number(asset.duration).toFixed(1)+'s';
        const add=document.createElement('button'); add.type='button'; add.textContent=audioTracks.some(t=>t.track_id===asset.track_id)?window.t('added'):window.t('useTimeline');
        add.disabled=audioTracks.some(t=>t.track_id===asset.track_id);
        add.onclick=()=>{audioTracks.push({...asset,gain:1,offset:0,start:0,end:asset.duration});renderAudioTracks();fetchCut(false);add.disabled=true;add.textContent=window.t('added');};
        item.append(label,add); return item;
      });
      if(!items.length){const empty=document.createElement('li');empty.className='note';empty.textContent=window.t('uiNoSavedAudio');items.push(empty);}
      list.replaceChildren(...items);
    } catch(err) { $('cutAudioStatus').textContent=window.t('audioLibraryLoadError')+' · '+err.message; }
  }
  $('uploadCutAudio').onclick = async () => {
    const file=$('cutAudioFile').files?.[0];
    if(!file){ $('cutAudioStatus').textContent=window.t('chooseAudioFirst'); return; }
    if(file.size>50*1024*1024){ $('cutAudioStatus').textContent=window.t('audioTooLarge'); return; }
    try {
      $('cutAudioStatus').textContent=window.t('checkingAddingAudio');
      const bytes=new Uint8Array(await file.arrayBuffer());
      let binary=''; for(let i=0;i<bytes.length;i+=0x8000) binary+=String.fromCharCode(...bytes.subarray(i,i+0x8000));
      const data=await api(url()+'/audio-tracks',{filename:file.name,role:$('cutAudioRole').value,data:btoa(binary)});
      if(!audioTracks.some(track=>track.track_id===data.track_id)) audioTracks.push({...data,gain:1,offset:0});
      renderAudioTracks(); await fetchCut(false); $('cutAudioStatus').textContent=window.t('audioAdded')+' · '+data.name;
    } catch(err){ $('cutAudioStatus').textContent=err.message; }
  };
  function show(data) {
    spec = data;
    let historyBar=$('cutHistory');
    if(!historyBar){ historyBar=document.createElement('div'); historyBar.id='cutHistory'; historyBar.className='cut-history'; const undo=document.createElement('button'); undo.type='button'; undo.id='cutUndo'; undo.textContent=window.t('undo'); const redo=document.createElement('button'); redo.type='button'; redo.id='cutRedo'; redo.textContent=window.t('redo'); undo.onclick=()=>restoreHistory(undoStack,redoStack); redo.onclick=()=>restoreHistory(redoStack,undoStack); historyBar.append(undo,redo); $('cutList').before(historyBar); }
    $('cutUndo').disabled=!undoStack.length; $('cutRedo').disabled=!redoStack.length;
    if (timelineSegments === null && data.rows.length && data.rows.every(row => row.id && Number.isFinite(row.trim_end))) {
      timelineSegments = data.rows.map(row => ({segment_id:row.segment_id, shot:row.shot,
        start:row.trim_start, end:row.trim_end}));
    }
    shotOrder = [...new Set(data.rows.map(row => row.shot))];
    if (transitions === null || transitions.length !== Math.max(0, data.rows.length - 1)) {
      transitions = data.transitions || Array.from({length:Math.max(0,data.rows.length-1)},()=>({type:'cut',duration:0}));
    }
    const hasSplit = Boolean(timelineSegments?.some(part => part.segment_id !== 'segment-' + part.shot));
    $('cutList').replaceChildren(...data.rows.flatMap((row, index) => {
      const item = document.createElement('li');
      item.draggable = true;
      item.dataset.shot = row.shot;
      item.dataset.segment = row.segment_id;
      item.addEventListener('dragstart', event => { event.dataTransfer.setData('text/plain', row.segment_id); event.dataTransfer.effectAllowed='move'; item.classList.add('dragging'); });
      item.addEventListener('dragend', () => item.classList.remove('dragging'));
      item.addEventListener('dragover', event => { event.preventDefault(); event.dataTransfer.dropEffect='move'; });
      item.addEventListener('drop', event => { event.preventDefault(); const from=event.dataTransfer.getData('text/plain'); if(timelineSegments && timelineSegments.some(x=>x.segment_id!==('segment-'+x.shot))) reorderSegments(from,row.segment_id); else { const fromShot=timelineSegments?.find(x=>x.segment_id===from)?.shot; if(fromShot && fromShot!==row.shot){ const next=shotOrder.filter(id=>id!==fromShot); next.splice(next.indexOf(row.shot),0,fromShot); shotOrder=next; fetchCut(false); } } });
      const name = document.createElement('strong'), take = document.createElement('span');
      name.textContent = row.shot + ' · ' + row.title + (hasSplit ? ' · '+window.t('partClip') : '');
      take.textContent = row.id ? window.t('take')+' '+row.take + (quality.value==='2x'?' · 2×':'') + (row.selected ? ' · '+window.t('selected') : ' · '+window.t('latest')) + ' · '+window.t('review')+': ' + ({approved:window.t('approved'),rejected:window.t('rejected'),pending:window.t('pending')}[row.review_status||'pending']) : row.native?window.t('waiting2x'):window.t('waitingTake');
      const reorder=document.createElement('div'); reorder.className='cut-reorder';
      const up=document.createElement('button'), down=document.createElement('button');
      up.type=down.type='button'; up.textContent='↑'; down.textContent='↓';
      up.disabled=index===0 && !hasSplit; down.disabled=index===data.rows.length-1 && !hasSplit;
      up.setAttribute('aria-label',window.t('uiMoveUp')+' '+row.shot); down.setAttribute('aria-label',window.t('uiMoveDown')+' '+row.shot);
      up.onclick=()=>hasSplit?reorderSegments(row.segment_id,data.rows[index-1]?.segment_id):moveShot(index,-1); down.onclick=()=>hasSplit?reorderSegments(row.segment_id,data.rows[index+1]?.segment_id):moveShot(index,1);
      reorder.append(up,down); item.append(name,take,reorder);
      if (row.id && Number.isFinite(row.duration) && row.duration > 0) {
        const trim = document.createElement('div');
        trim.className = 'cut-trim-controls';
        const startLabel = document.createElement('label');
        const start = document.createElement('input');
        start.type = 'number'; start.min = '0'; start.max = String(row.duration); start.step = '0.1';
        start.value = String(row.trim_start); start.setAttribute('aria-label', window.t('uiTrimStart')+' '+row.shot);
        startLabel.append(window.t('uiTrimStart')+' ', start);
        const endLabel = document.createElement('label');
        const end = document.createElement('input');
        end.type = 'number'; end.min = '0.1'; end.max = String(row.duration); end.step = '0.1';
        end.value = String(row.trim_end); end.setAttribute('aria-label', window.t('uiTrimEnd')+' '+row.shot);
        endLabel.append(window.t('uiTrimEnd')+' ', end);
        const update = () => {
          const a = Number(start.value), b = Number(end.value);
          if (!Number.isFinite(a) || !Number.isFinite(b) || a < 0 || b <= a || b > row.duration + 0.05) {
            status.textContent = window.t('invalidTrimRange')+' · '+row.shot; return;
          }
          if(hasSplit){ const part=timelineSegments.find(x=>x.segment_id===row.segment_id); if(!part)return; remember(); part.start=a; part.end=b; } else trims[row.shot] = {start:a, end:b};
          fetchCut(false);
        };
        start.addEventListener('change', update); end.addEventListener('change', update);
        trim.append(startLabel, endLabel);
        item.append(trim);
      }
      if (row.id && Number.isFinite(row.duration) && row.trim_end - row.trim_start > 0.2) {
        const split = document.createElement('button');
        split.type = 'button'; split.textContent = window.t('splitAt');
        split.setAttribute('aria-label', window.t('uiSplitClip')+' '+row.shot+' '+window.t('uiIntoTwoParts'));
        split.onclick = () => {
          const raw = window.prompt(window.t('splitPrompt')+' ('+row.trim_start+'–'+row.trim_end+')', String(Math.round(((row.trim_start + row.trim_end) / 2)*1000)/1000));
          if(raw===null)return; const midpoint=Number(raw);
          if (!Number.isFinite(midpoint) || midpoint <= row.trim_start || midpoint >= row.trim_end) { status.textContent=window.t('splitInsideRange'); return; }
          const index = timelineSegments.findIndex(part => part.segment_id === row.segment_id);
          if (index < 0) return;
          remember();
          const base = row.segment_id + '-split';
          const left = {segment_id:base+'-a', shot:row.shot, start:row.trim_start, end:midpoint};
          const right = {segment_id:base+'-b', shot:row.shot, start:midpoint, end:row.trim_end};
          timelineSegments.splice(index, 1, left, right);
          transitions.splice(index, 0, {type:'cut',duration:0});
          fetchCut(false);
        };
        item.append(split);
      }
      if(row.native){
        const btn=document.createElement('button');
        btn.textContent=window.t('viewTakeUpscale');
        btn.onclick=()=>{dialog.close();showLive(row.shot);};
        item.append(btn);
      }
      const result = [item];
      if (index < data.rows.length - 1) {
        const transition = transitions[index] || {type:'cut',duration:0};
        const gap = document.createElement('li'); gap.className = 'cut-transition';
        const label = document.createElement('label'); label.textContent = window.t('transition')+' '+row.shot + ' → ' + data.rows[index+1].shot + ' ';
        const select = document.createElement('select');
        for (const [value, text] of [['cut',window.t('cut')],['crossfade','Crossfade / Dissolve']]) {
          const option = document.createElement('option'); option.value=value; option.textContent=text; select.append(option);
        }
        select.value = transition.type;
        const duration = document.createElement('input'); duration.type='number'; duration.min='0.1'; duration.max='2'; duration.step='0.1';
        duration.value=String(transition.duration || 0.5); duration.hidden=transition.type!=='crossfade';
        select.onchange=()=>{ transitions[index]={type:select.value,duration:select.value==='crossfade'?Number(duration.value):0}; duration.hidden=select.value!=='crossfade'; fetchCut(false); };
        duration.onchange=()=>{ transitions[index]={type:'crossfade',duration:Number(duration.value)}; fetchCut(false); };
        label.append(select,duration); gap.append(label); result.push(gap);
      }
      return result;
    }));
    actions();
    if (data.ready) {
      const src = url() + '/cuts/' + data.key;
      player.src = save.href = src;
      manifestLink.href = url() + '/cut-manifest/' + data.key;
      manifestLink.download = id.split('/').pop() + '-review-' + data.key.slice(0, 8) + '.json';
      manifestLink.hidden = false;
      save.download = id.split('/').pop() + '-review-' + quality.value + '-' + data.key.slice(0, 8) + '.mp4';
      player.hidden = save.hidden = false;
      status.textContent = window.t('readyContinuous')+' · ' + data.rows.length + ' ' + window.t('shots');
    } else if (data.key) {
      status.textContent = window.t('readyToMerge')+' ' + data.rows.length + ' ' + window.t('shots')+' '+window.t('hasAudio');
    } else {
      status.textContent = data.rows.length ? (quality.value==='2x'?window.t('waitUpscale'):window.t('needCompletedTakes')) : window.t('addShotsFirst');
    }
  }
  function moveShot(index, delta) {
    const target=index+delta;
    if(target<0||target>=shotOrder.length)return;
    const next=[...shotOrder]; [next[index],next[target]]=[next[target],next[index]];
    shotOrder=next; fetchCut(false);
  }
  async function fetchCut(create) {
    const token = ++request, base = url();
    building = create;
    actions();
    status.textContent = create ? window.t('buildingLocal') : window.t('checkingTakes');
    try {
      const payload = {trims, order:shotOrder, profile:profile.value, audio_tracks:audioTracks.map(({track_id,role,gain,offset,start,end})=>({track_id,role,gain,offset,...(start===undefined?{}:{start}),...(end===undefined?{}:{end})}))};
      if (timelineSegments) payload.segments = timelineSegments;
      if (transitions) payload.transitions = transitions;
      if (create) payload.key = spec.key;
      const data = await api(base + (quality.value==='2x'?'/cut/2x':'/cut'), payload);
      if (token === request && base === url()) show(data);
    } catch (err) {
      if (token === request) {
        status.textContent = err.message;
      }
    } finally {
      if (token === request) { building = false; actions(); }
    }
  }
  $('openCut').onclick = () => {
    quality.value='native';
    spec = null;
    trims = {};
    shotOrder = [];
    timelineSegments = null;
    transitions = null;
    audioTracks = []; renderAudioTracks();
    undoStack = []; redoStack = [];
    tools = {};
    building = mergeAfterInstall = false;
    toolStatus.textContent = window.t('readyMachine');
    $('ffmpegTools').dataset.state = '';
    actions();
    $('cutList').replaceChildren();
    build.hidden = player.hidden = save.hidden = manifestLink.hidden = true;
    dialog.showModal();
    fetchCut(false);
    loadAudioLibrary();
    checkTools();
  };
  profile.onchange=()=>{spec=null;player.pause();player.removeAttribute('src');player.load();build.hidden=player.hidden=save.hidden=manifestLink.hidden=true;fetchCut(false);};
  quality.onchange=()=>{
    mergeAfterInstall=false;spec=null;
    player.pause();player.removeAttribute('src');player.load();
    build.hidden=player.hidden=save.hidden=manifestLink.hidden=true;
    fetchCut(false);
  };
  install.onclick = () => {
    if (tools.state === 'unavailable') { checkTools(); return; }
    mergeAfterInstall = Boolean(spec?.key && !spec.ready);
    checkTools(true);
  };
  build.onclick = () => fetchCut(true);
  $('closeCut').onclick = () => dialog.close();
  dialog.addEventListener('close', () => {
    request++;
    toolRequest++;
    clearTimeout(poll);
    mergeAfterInstall = false;
    player.pause();
    player.removeAttribute('src');
    player.load();
  });
  window.addEventListener('hashchange', () => { if (dialog.open) dialog.close(); });
})();
