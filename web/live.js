'use strict';
const liveDialog = $('liveDialog');
let liveShot = '', liveBusy = false, liveSignature = '', liveSequence = 0, liveState = null, liveBoard = '';
const takeLabels = {queued:'liveQueued',sending:'liveSending',running:'liveRendering',cancel_requested:'liveCancelPending',done:'liveDone',failed:'liveFailed',cancelled:'liveCancelled'};
const tr=key=>window.t?.(key)||key;
const takeLabel=status=>tr(takeLabels[status]||'liveFailed');
window.addEventListener('localechange', () => { liveSignature=''; if (liveDialog.open && liveState) refreshLive().catch(error); });
const inQueue=j=>['queued','sending','running','cancel_requested'].includes(j.status);
const submissionKey=(board,session,shot,version)=>JSON.stringify(['enqueue',board,session,shot,version]);
let seenSession='',lastActivity=null;
let thenUpscale=false;
const jobMode=j=>j.source?' · 2×':'';
let takeClock=new Intl.DateTimeFormat(window.getLocale?.()==='en'?'en-US':'th-TH',{hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false});
window.addEventListener('localechange',()=>{takeClock=new Intl.DateTimeFormat(window.getLocale?.()==='en'?'en-US':'th-TH',{hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false});});
const gpuLabel = worker => worker?.gpu === 't4' ? 'T4' : 'L4';
function duration(seconds){
  const s=Math.max(0,Math.floor(seconds));
  return (s>=3600?Math.floor(s/3600)+':':'')+String(Math.floor(s/60)%60).padStart(2,'0')+':'+String(s%60).padStart(2,'0');
}
function timeDetails(j){
  const at=t=>takeClock.format(t*1000);
  const items=[tr('liveQueuedAt')+' '+at(j.created)];
  if(j.published_at)items.push(tr('livePublishedAt')+' '+at(j.published_at));
  if(j.started_at)items.push(tr('liveStartedAt')+' '+gpuLabel(j)+' '+at(j.started_at));
  else if(j.claim_file_at)items.push(gpuLabel(j)+' '+tr('liveClaimedAt')+' '+at(j.claim_file_at));
  if(j.prepare_seconds!=null)items.push(tr('livePrepare')+' '+duration(j.prepare_seconds));
  if(j.process_seconds!=null)items.push((j.source?tr('liveUpscale')+' ':tr('liveCreateClip')+' ')+duration(j.process_seconds));
  else if(j.render_seconds!=null)items.push(tr('liveRender')+' '+duration(j.render_seconds));
  if(j.ended_at)items.push((j.status==='done'?tr('liveReceivedClip'):tr('liveEnded'))+(j.time_source==='file'?tr('liveApproximately')+' ':' ')+at(j.ended_at));
  return items.join(' · ');
}
const takeIcons={
  play:'<path d="m8 4 12 8-12 8z"/>',
  snapshot:shotIcons.raw,
  compare:'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M12 3v18"/>',
  upscale:'<path d="M9 3H3v6m12 12h6v-6M3 3l6 6m12 12-6-6"/>',
  select:'<path d="m4 12 5 5L20 6"/>',
  cancel:'<path d="m6 6 12 12M6 18 18 6"/>',
  retry:'<path d="M20 7v5h-5M4 17v-5h5m-4-4a8 8 0 0 1 13.7-2L20 7M4 17l1.3 1.3A8 8 0 0 0 19 14"/>',
  manifest:'<path d="M7 3h7l5 5v13H7zM14 3v5h5M10 13h6m-6 4h6"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  notebook:'<rect x="4" y="3" width="16" height="17" rx="2"/><path d="M8 3v17m3-12h6m-6 4h5"/>'
};
function takeIcon(key){
  return '<svg class="take-glyph" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'+takeIcons[key]+'</svg>';
}
function takeAction(op,id,label,disabled=false){
  return '<button class="take-action" type="button" data-op="'+op+'" data-job="'+esc(id)+'" title="'+esc(label)+'"'+(disabled?' disabled':'')+'>'+
    takeIcon(op)+'<span class="take-sr">'+esc(label)+'</span></button>';
}
function timing(j){
  return '<details class="take-timing" data-disclosure="'+esc(j.id)+'"><summary title="'+tr('liveTimeDetails')+'">'+takeIcon('clock')+
    '<span class="take-sr">'+tr('liveTimeDetails')+'</span>'+ (j.ended_at?duration(j.ended_at-j.created):'')+'</summary><div>'+
    timeDetails(j).split(' · ').map(t=>'<span>'+esc(t)+'</span>').join('')+'</div></details>';
}
function tickTakeClocks(){
  for(const timer of document.querySelectorAll('.take-signal [data-since]')){
    const value=duration(Date.now()/1000-Number(timer.dataset.since));
    if(timer.textContent!==value)timer.textContent=value;
  }
}
function takeSignal(el,j,state,previousClip){
  if(!j){el.hidden=true;el.dataset.key='';return;}
  const waiting=inQueue(j)&&(j.session!==state.session?.id||!state.pulse||state.pulse.phase==='stopped');
  const phase=waiting?'waiting':j.status;
  const label=waiting?tr('liveWaitColab'):j.status==='done'?tr('liveDoneClip'):
    j.status==='running'?tr('liveColabRendering'):j.status==='sending'&&j.published_at?tr('liveSentWait'):takeLabel(j.status);
  const clip=j.status==='done'?j:previousClip;
  const detail=state.pulse?.job===j.id && inQueue(j)?state.pulse.detail:'';
  const edition=el.id==='dialogTake'?queueEdition(j.version):null;
  const signature=JSON.stringify([phase,j,clip?.id,detail,edition?.number]);
  if(!el.hidden && el.dataset.key===signature)return;
  el.hidden=false;el.dataset.key=signature;el.dataset.phase=phase;
  const clock=j.ended_at?duration(j.ended_at-j.created):inQueue(j)?duration(Date.now()/1000-j.created):'—';
  const icon={done:'✓',failed:'!',cancelled:'×',waiting:'…',queued:'…',sending:'↑',running:'▶',cancel_requested:'…'}[phase];
  if(el.id==='dialogTake'){
    const ready=j.status==='done', raw=edition?.raw[j.shot];
    const pic=raw&&shotPicture(raw);
    const image=pic?'<img alt="'+tr('shotReference')+'" src="'+esc(thumbUrl(pic))+'">':'';
    const shotLabel=(liveShot?'':j.shot+' · ')+tr('liveTakePrefix')+' '+j.take;
    const play=ready?'<button class="take-cover" data-open-clip="'+esc(j.id)+'" data-shot="'+esc(j.shot)+'" title="'+tr('openClip')+'" aria-label="'+tr('openClip')+' '+esc(shotLabel)+'">'+image+'<i>'+takeIcon('play')+'</i></button>':
      '<div class="take-cover">'+image+'</div>';
    el.innerHTML=play+'<div class="take-feature"><small class="feature-phase" role="status">'+esc(ready?takeLabel('done'):detail||label)+'</small><strong>'+esc(shotLabel)+' <em>'+(j.source?'2×':tr('liveOriginal'))+'</em></strong>'+
      '<small>'+tr('totalTime')+' <b '+(inQueue(j)?'data-since="'+j.created+'"':'')+'>'+clock+'</b></small></div>';
    return;
  }
  const timesOpen=el.dataset.timesJob===j.id && el.querySelector('[data-toggle-times]')?.getAttribute('aria-expanded')==='true';
  el.dataset.timesJob=j.id;
  const shotLabel=j.shot+' / '+tr('liveTakePrefix')+' '+j.take+jobMode(j);
  const clipLabel=clip?tr('openClip')+' '+clip.shot+' · '+tr('liveTakePrefix')+' '+clip.take+jobMode(clip):'';
  const phaseText=j.status==='done'?takeLabel('done'):detail||label;
  el.innerHTML='<span class="take-symbol" aria-hidden="true">'+icon+'</span><div class="board-take-label" role="status"><strong>'+esc(phaseText)+'</strong><span>'+esc(shotLabel)+'</span></div>'+
    '<button class="board-clock" data-toggle-times aria-expanded="'+timesOpen+'" aria-controls="boardTimes" title="'+tr('totalTime')+' · '+tr('liveTimeDetails')+'" aria-label="'+tr('totalTime')+' · '+tr('liveTimeDetails')+'">'+takeIcon('clock')+
    '<b '+(inQueue(j)?'data-since="'+j.created+'"':'')+'>'+clock+'</b></button>'+
    (clip?'<button class="finished-clip" data-open-clip="'+esc(clip.id)+'" data-shot="'+esc(clip.shot)+'" title="'+esc(clipLabel)+'" aria-label="'+esc(clipLabel)+'">'+takeIcon('play')+
      '<span>'+esc(clip.id===j.id?tr('openClip'):clipLabel)+'</span></button>':'')+
    '<div id="boardTimes" '+(timesOpen?'':'hidden')+'>'+esc(timeDetails(j))+'</div>';
}
function updateSignals(state){
  function pick(jobs){
    const current=jobs.filter(j=>j.session===state.session?.id);
    return current.find(j=>['sending','running'].includes(j.status))||current.find(inQueue)||
      jobs.reduce((last,j)=>!last||(j.ended_at||j.created)>=(last.ended_at||last.created)?j:last,null);
  }
  const finished=state.jobs.filter(j=>j.status==='done').sort((a,b)=>(b.ended_at||b.created)-(a.ended_at||a.created))[0];
  takeSignal($('boardTake'),past?null:pick(state.jobs),state,finished);
  boardQueue(state);
  if(liveDialog.open)takeSignal($('dialogTake'),pick(state.jobs.filter(j=>!liveShot||j.shot===liveShot)),state,finished);
}
function sessionQueue(state){
  const jobs=state.jobs.filter(j=>j.session===state.session?.id && inQueue(j));
  const active=jobs.filter(j=>j.status!=='queued');
  const waiting=jobs.filter(j=>j.status==='queued').sort((a,b)=>
    Number(b.priority||0)-Number(a.priority||0) || Number(a.created||0)-Number(b.created||0));
  return active.concat(waiting);
}
const queueEditions=new Map();
let queueMarkup='';
function queueEdition(version){
  if(event?.number===version)return event;
  const key=id+'/'+version;
  if(queueEditions.has(key))return queueEditions.get(key);
  const board=id;
  queueEditions.set(key,null);
  api(url()+'/history/'+version).then(edition=>{
    if(id!==board)return;
    queueEditions.set(key,edition);
    if(lastActivity?.board===id)boardQueue(lastActivity);
    if(liveDialog.open&&liveState&&liveBoard===id){liveSignature='';livePanel(liveState);}
  }).catch(()=>queueEditions.delete(key));
  return null;
}
function queueItems(state,detail=false){
  let waiting=0;
  return sessionQueue(state).map(job=>{
    const edition=queueEdition(job.version),raw=edition?.raw[job.shot];
    const pic=raw&&shotPicture(raw),title=edition?.plan.shots.find(s=>s.id===job.shot)?.title||job.shot;
    const active=job.status!=='queued';
    const phase=active&&(!state.pulse||state.pulse.phase==='stopped')?'waiting':job.status;
    const status=active?(phase==='waiting'?tr('liveQueueWait'):job.status==='cancel_requested'?tr('liveCancelConfirm'):job.status==='running'?tr('liveColabAccepted'):job.published_at?tr('liveWaitAccept'):tr('liveSendingNow')):window.t('queuePosition')+' '+(++waiting);
    const photo='<span class="queue-frame">'+(pic?'<img alt="" src="'+esc(thumbUrl(pic))+'">':'')+'</span>';
    const priorityLabel=Number(job.priority||0)===1?' · '+tr('livePriorityHigh'):Number(job.priority||0)===-1?' · '+tr('livePriorityLow'):'';
    const info='<span class="queue-info"><span class="queue-meta"><b>'+esc(job.shot)+'</b> · เทค '+job.take+jobMode(job)+priorityLabel+'</span><strong>'+esc(title)+'</strong><span class="queue-phase">'+esc(state.pulse?.job===job.id?state.pulse.detail:status)+'</span></span>';
    const card=detail?'<div class="queue-card">'+photo+'<div class="queue-detail">'+info+timing(job)+'</div></div>':'<button class="queue-card" data-queue-shot="'+esc(job.shot)+'">'+photo+info+'</button>';
    const actions=detail?'<div class="queue-tools">'+takeAction('snapshot',job.id,tr('liveInputTake'))+''+
      (!active?takeAction('cancel',job.id,tr('liveRemoveQueue')):['sending','running'].includes(job.status)&&job.published_at?takeAction('cancel',job.id,tr('liveCancelTake')): '')+'</div>':'';
    return '<li data-phase="'+phase+'" data-queue-id="'+esc(job.id)+'">'+card+actions+'</li>';
  }).join('');
}
function boardQueue(state){
  const el=$('boardQueue'),track=$('queueTrack'),jobs=sessionQueue(state);
  el.hidden=past||!jobs.length;
  if(el.hidden){track.replaceChildren();queueMarkup='';return;}
  const markup=queueItems(state);
  if(queueMarkup!==markup){
    const focus=track.contains(document.activeElement)?document.activeElement.closest('li')?.dataset.queueId:null;
    const scroll=track.scrollLeft;
    track.innerHTML=markup;queueMarkup=markup;
    if(focus)Array.from(track.children).find(item=>item.dataset.queueId===focus)?.querySelector('button')?.focus({preventScroll:true});
    track.scrollLeft=scroll;
  }
  $('queueCount').textContent=tr('liveQueueCount')+' '+jobs.filter(j=>j.status==='queued').length+' '+tr('liveQueuedTakes');
}
$('queueTrack').onclick=e=>{
  const shot=e.target.closest('[data-queue-shot]')?.dataset.queueShot;
  if(shot)showLive(shot);
};
setInterval(tickTakeClocks,1000);
function paintConnection(state,label,detail=''){
  for(const el of [$('boardConnection'),$('dialogConnection')]){
    el.dataset.state=state;
    if(el.textContent!==label)el.textContent=label;
    el.title=detail||label;
  }
  $('openLive').title=detail||label;
}
function updateConnection({session,pulse,jobs}){
  lastActivity={board:id,session,pulse,jobs};
  updateSignals({session,pulse,jobs});
  if(!session){paintConnection('idle',tr('liveNotConnected'),tr('liveOpenToConnect'));return;}
  if(pulse)seenSession=session.id;
  if(!pulse){
    if(session.worker||seenSession===session.id)paintConnection('disconnected',tr('liveDisconnected'),tr('liveDisconnected'));
    else paintConnection('connecting',tr('liveConnectingWait'));
    return;
  }
  if(pulse.phase==='stopped'){paintConnection('disconnected',tr('liveDisconnected'),pulse.detail);return;}
  if(pulse.phase==='setup'){paintConnection('connecting',tr('livePreparing')+' '+gpuLabel(pulse),pulse.detail);return;}
  if(pulse.phase==='ready'||pulse.phase==='rendering'){
    const active=jobs.find(j=>j.session===session.id&&['running','sending','cancel_requested'].includes(j.status));
    const activity=active?(active.status==='sending'?tr('liveSendingShot')+' ':tr('liveRunning')+' ')+active.shot:
      pulse.phase==='rendering'?tr('liveRunning')+' '+tr('liveTakePrefix'):window.t('readyForTake');
    paintConnection('connected',tr('liveConnected')+' · '+activity,pulse.detail);
    return;
  }
  paintConnection('unknown',tr('liveCannotCheck'));
}
function applyTakeLabels(state){
  for(const button of $('world').querySelectorAll('[data-live-shot]')){
    const shot=button.dataset.liveShot, jobs=state.jobs.filter(j=>j.shot===shot);
    const latest=jobs.at(-1);
    const card=button.closest('.shot-node'), status=card.querySelector('.shot-state');
    status.hidden=!latest;
    card.dataset.takePhase=latest?.status||'';
    if(!latest)continue;
    const chosen=jobs.find(j=>j.id===state.selected[shot]);
    const label=chosen&&latest.status==='done'&&!latest.source?tr('liveUseTake')+' '+chosen.take:tr('liveTakePrefix')+' '+latest.take+jobMode(latest)+' · '+takeLabel(latest.status);
    status.textContent=label;
  }
}
function livePanel(state) {
  liveState = state;
  const pulse = state.pulse, session = state.session;
  const ready = ['rendering','ready'].includes(pulse?.phase);
  const shot = event.plan.shots.find(s=>s.id===liveShot);
  const signature = JSON.stringify([state.jobs,state.selected,session,state.drive,state.settings,state.configured,state.sessionRoute,pulse?.phase,pulse?.detail,pulse?.gpu,pulse?.upscale,liveShot,live,past]);
  if(signature===liveSignature)return;
  liveSignature=signature;
  const preview=pulse?.gpu==='t4';
  const dual=ready && !preview && pulse.upscale===true;
  const status = ready?(pulse.job?pulse.detail:tr('liveConnectedNotebook')+' '+gpuLabel(pulse)):pulse?.detail || (session ? (session.worker?tr('liveWaitNotebookSync'):tr('liveWaitNotebookOpen')) : tr('liveNotConnected'));
  const changed=session && (state.sessionRoute.local!==state.settings.local || state.sessionRoute.relative!==state.settings.relative);
  const settingLabel=state.configured?tr('liveDriveSettings'):tr('liveChooseDrive');
  const needsSetup=!session || (!ready&&!session.worker&&!pulse);
  const openBefore=new Map(Array.from($('liveBody').querySelectorAll('details[data-disclosure]'),d=>[d.dataset.disclosure,d.open]));
  const notebook='<details class="live-session" data-disclosure="notebook"'+((openBefore.get('notebook')??needsSetup)?' open':'')+'>'+
    '<summary>'+takeIcon('notebook')+' '+tr('liveNotebookDrive')+'</summary><div class="session-content">'+
    '<div class="drive-summary"><small>'+ (state.configured?'My Drive / '+esc(state.settings.relative):tr('liveChooseDriveHint'))+'</small><button data-op="settings">'+settingLabel+'</button></div>'+
    (changed?'<p>'+tr('livePreviousSession')+' · My Drive / '+esc(state.sessionRoute.relative)+'</p>':'')+
    (session?'<p>'+esc(status)+'</p><p>'+tr('liveUploadNotebook')+'</p><a download href="'+url()+'/live/notebook.ipynb">'+tr('liveDownloadNotebook')+'</a>'+
      (ready&&!dual?'<p>'+(preview?tr('liveT4Preview'):tr('liveNewSession2x'))+'</p>':'')+
      (state.drive && (!ready||changed||(!dual&&!sessionQueue(state).length))?'<button data-op="replace">'+tr('liveStartNewSession')+'</button>':''):
      state.drive?'<button data-op="connect">'+tr('livePrepareNotebook')+'</button>':state.configured?'<p>'+tr('liveOpenDriveDesktop')+'</p>':'')+'</div></details>';
  let html=needsSetup?notebook:'';
  if(shot){
    const takes=state.jobs.filter(j=>!j.source && j.shot===shot.id && j.session===session?.id);
    const key=submissionKey(id,session?.id,shot.id,live);
    const pendingId=sessionStorage.getItem(key);
    if(pendingId&&takes.some(j=>j.id===pendingId))sessionStorage.removeItem(key);
    const active=takes.find(inQueue),latest=takes.at(-1);
    const activity=active && (!ready && active.status!=='queued'?tr('liveWaitColab'):takeLabel(active.status));
    const longPreview=preview && Number(shot.seconds)>5;
    const reason=active?tr('liveTakePrefix')+' '+active.take+' · '+activity:past?tr('liveReturnCurrent'):event.review.status!=='approved'?tr('liveApproveFirst'):!ready?tr('liveWaitNotebook'):longPreview?tr('liveT4Limit'):'';
    const caption=activity || (latest?tr('liveRunAgain'):tr('liveRunTake'));
    html += '<section class="live-run"><div><label class="upscale-option"><input type="checkbox" id="thenUpscale" '+(dual&&thenUpscale?'checked ':'')+(dual&&!reason?'':'disabled')+'>'+tr('liveUpscaleAfter')+'</label>'+
      '<label class="queue-priority"><span>'+tr('livePriority')+'</span><select id="queuePriority" aria-label="'+tr('livePriority')+'"><option value="0">'+tr('livePriorityNormal')+'</option><option value="1">'+tr('livePriorityHigh')+'</option><option value="-1">'+tr('livePriorityLow')+'</option></select></label>'+
      (reason?'<small>'+esc(reason)+'</small>':'')+'</div><button class="primary" data-op="enqueue" data-phase="'+esc(active?.status||'')+'" '+(reason?'disabled':'')+'>'+esc(caption)+'</button></section>';
  }
  const pending = sessionQueue(state);
  if(pending.length)html+='<h3>'+tr('liveQueueOrder')+' <small>'+pending.length+'</small></h3><ol class="queue-list" aria-label="'+tr('renderQueueOrder')+'">'+queueItems(state,true)+'</ol>';
  function row(j) {
    const chosen = state.selected[j.shot]===j.id;
    let label = takeLabel(j.status);
    if(['running','sending','cancel_requested'].includes(j.status) && (j.session!==session?.id || !pulse || pulse.phase==='stopped'))label=tr('liveWaitOldSession');
    const child=state.jobs.find(x=>x.source===j.id&&(x.status==='done'||(x.session===session?.id&&inQueue(x))));
    let actions=takeAction('snapshot',j.id,tr('liveInputTake'));
    if(['sending','running'].includes(j.status)&&j.published_at)actions+=takeAction('cancel',j.id,tr('liveCancelTake'));
    if(j.status==='done'){
      actions+=takeAction('play',j.id,tr('liveViewClip'));
      if(j.manifest_available)actions+=takeAction('manifest',j.id,'Generation Manifest');
      if(j.source||child?.status==='done')actions+=takeAction('compare',j.source?j.id:child.id,tr('liveCompare'));
      else actions+=takeAction('upscale',j.id,child?'2× · '+takeLabel(child.status):tr('liveUpscaleAfter'),!dual||Boolean(child));
      if(!j.source&&!chosen)actions+=takeAction('select',j.id,tr('liveSelectTake'));
    }
    const retryExists=state.jobs.some(row=>row.retry_of===j.id&&['queued','sending','running','cancel_requested','done'].includes(row.status));
    if(j.status==='failed'&&!retryExists)actions+=takeAction('retry',j.id,tr('liveRetryOriginal'),pulse?.phase!=='ready'||!session||j.session!==session.id);
    const name=(shot?'':j.shot+' · ')+tr('liveTakePrefix')+' '+j.take;
    return '<article class="take-row"><div class="take-version"><strong>'+esc(name)+'</strong><em>'+(j.source?'2×':j.gpu==='t4'?tr('liveT4Preview'):tr('liveOriginal'))+'</em></div>'+
      '<small class="take-meta">'+esc(tr('version')+' '+j.version+' · '+label+(j.attempt>1?' · '+tr('liveAttempt')+' '+j.attempt:'')+(chosen?' · '+tr('liveSelected'):''))+'</small>'+
      '<div class="take-actions">'+actions+'</div>'+timing(j)+
      (j.status==='done'&&!j.source?'<div class="take-review"><label>'+tr('liveReviewNote')+'<textarea data-review-note maxlength="4000" placeholder="'+tr('liveReviewHint')+'">'+esc(j.review_note||'')+'</textarea></label><div><label>'+tr('liveReviewResult')+'<select data-review-status><option value="pending" '+((j.review_status||'pending')==='pending'?'selected':'')+'>'+tr('pending')+'</option><option value="approved" '+(j.review_status==='approved'?'selected':'')+'>'+tr('approved')+'</option><option value="rejected" '+(j.review_status==='rejected'?'selected':'')+'>'+tr('changes')+'</option></select></label><button type="button" data-op="review" data-job="'+esc(j.id)+'">'+tr('liveSaveReview')+'</button></div></div>':'')+
      (j.error?'<p class="take-error">'+esc(j.error)+'</p>':'')+'</article>';
  }
  const takes=state.jobs.filter(j=>(!shot||j.shot===shot.id)&&!pending.includes(j)).reverse();
  if(takes.length)html+='<h3>'+tr('liveHistory')+' <small>'+takes.length+'</small></h3>'+takes.map(row).join('');
  if(!takes.length&&!pending.length)html+='<p class="no-takes">'+tr('liveNoTakes')+'</p>';
  $('liveBody').innerHTML=html+(needsSetup?'':notebook);
  for(const d of $('liveBody').querySelectorAll('.take-timing'))d.open=openBefore.get(d.dataset.disclosure)??false;

}
async function refreshLive(){
  const current=id,sequence=++liveSequence;
  if(!current)return;
  try{
    const data=await api(url()+'/live');
    if(current!==id||sequence!==liveSequence)return;
    updateConnection(data);
    if(liveDialog.open && liveBoard===current)livePanel(data);
    if(!past)applyTakeLabels(data);
  }catch(err){
    if(current!==id||sequence!==liveSequence)return;
    paintConnection('unknown',tr('liveCannotCheck'),tr('liveConnectionFailed'));
    if(lastActivity?.board===current)updateSignals({...lastActivity,pulse:null});
    throw err;
  }
}
async function showLive(shot=''){
  if(!event || past)return;
  thenUpscale=false;liveShot=shot;liveBoard=id;liveSignature='';liveState=null;$('dialogTake').hidden=true;
  $('liveTitle').textContent=shot?tr('liveShotTake')+' '+shot:tr('liveTitle');
  $('liveSubtitle').textContent=shot?event.plan.shots.find(s=>s.id===shot)?.title||'':'Colab L4 / T4';
  $('liveBody').textContent=tr('liveReadingQueue');$('takePlayer').replaceChildren();$('liveError').textContent='';
  liveDialog.showModal();window.localizeUiFragment?.(liveDialog);
  try{await refreshLive();}catch(err){$('liveError').textContent=err.message;}
}
$('openLive').onclick=()=>showLive();
$('world').addEventListener('click',e=>{const b=e.target.closest('[data-live-shot]');if(b)showLive(b.dataset.liveShot);});
$('closeLive').onclick=()=>liveDialog.close();
liveDialog.addEventListener('close',()=>{$('takePlayer').replaceChildren();});
function playTake(job){
  const video=document.createElement('video');video.controls=true;video.src=url()+'/takes/'+job;
  $('takePlayer').replaceChildren(video);video.scrollIntoView({block:'nearest'});
}
$('liveBody').addEventListener('change',e=>{if(e.target.id==='thenUpscale')thenUpscale=e.target.checked;});
function compareTake(job){
  const holder=$('takePlayer'), video=document.createElement('video'), toggle=document.createElement('button');
  let original=false;
  video.controls=true;
  video.src=url()+'/takes/'+job.id;
  toggle.textContent=tr('liveView2x');
  toggle.onclick=()=>{
    const time=video.currentTime,playing=!video.paused;
    original=!original;
    toggle.disabled=true;
    video.onloadedmetadata=()=>{
      video.currentTime=Math.min(time,video.duration);
      if(playing)video.play().catch(()=>{});
      toggle.disabled=false;
    };
    video.onerror=()=>{toggle.disabled=false;};
    video.src=url()+'/takes/'+(original?job.source:job.id);
    toggle.textContent=original?tr('liveViewOriginal'):tr('liveView2x');
  };
  holder.replaceChildren(toggle,video);video.scrollIntoView({block:'nearest'});
}
for(const el of [$('boardTake'),$('dialogTake')])el.onclick=async e=>{
  const toggle=e.target.closest('[data-toggle-times]');
  if(toggle){
    const open=toggle.getAttribute('aria-expanded')==='true';
    toggle.setAttribute('aria-expanded',String(!open));
    $('boardTimes').hidden=open;
    return;
  }
  const button=e.target.closest('[data-open-clip]');if(!button)return;
  const board=id;
  if(!liveDialog.open)await showLive(button.dataset.shot);
  if(board===id&&liveDialog.open)playTake(button.dataset.openClip);
};
window.addEventListener('hashchange',()=>{if(liveDialog.open)liveDialog.close();});
$('liveBody').addEventListener('click',async e=>{
  const b=e.target.closest('[data-op]');if(!b||liveBusy||id!==liveBoard)return;
  const op=b.dataset.op, job=b.dataset.job;
  if(op==='settings'){openDriveSettings();return;}
  if(op==='review') {
    const row=b.closest('.take-row'), note=row?.querySelector('[data-review-note]')?.value||'', review_status=row?.querySelector('[data-review-status]')?.value||'pending';
    const board=id; b.disabled=true;
    try { const data=await api(url()+'/live',{op,id:job,note,review_status}); if(board===id){liveSignature='';updateConnection(data);livePanel(data);} }
    catch(err){$('liveError').textContent=err.message;b.disabled=false;}
    return;
  }
  if(op==='compare'){compareTake(liveState.jobs.find(j=>j.id===job));return;}
  if(op==='play'){
    playTake(job);return;
  }
  if(op==='snapshot'){
    const board=id;
    try{
      const info=await api(url()+'/live/snapshot/'+job);
      if(id!==board||!liveDialog.open)return;
      const pre=document.createElement('pre');
      pre.textContent=JSON.stringify(info,null,2);
      $('takePlayer').replaceChildren(pre);pre.scrollIntoView({block:'nearest'});
    }catch(err){$('liveError').textContent=err.message;}
    return;
  }
  if(op==='manifest'){
    const board=id;
    try{
      const info=await api(url()+'/live/manifest/'+job);
      if(id!==board||!liveDialog.open)return;
      const panel=document.createElement('section');panel.className='generation-manifest';
      const heading=document.createElement('h3');heading.textContent=tr('liveManifest')+' · '+info.shot_id+' / '+tr('liveTake')+' '+info.take;panel.append(heading);
      const summary=document.createElement('dl');
      for(const [label,value] of [[window.t('provider'),info.provider+' · '+info.provider_version],[window.t('revision'),info.project_revision],[window.t('recipe'),info.parameters?.recipe],[window.t('gpu'),info.parameters?.gpu],[window.t('seed'),info.parameters?.seed],[window.t('parent'),info.parent_generation_id],[window.t('outputHash'),info.output?.sha256],[window.t('outputSize'),info.output?.bytes+' bytes']]){
        if(value===undefined||value===null||value==='')continue;
        const dt=document.createElement('dt');dt.textContent=label;const dd=document.createElement('dd');dd.textContent=String(value);summary.append(dt,dd);
      }
      panel.append(summary);
      const inputs=document.createElement('pre');inputs.textContent=JSON.stringify(info.input_assets||[],null,2);panel.append(inputs);
      const raw=document.createElement('details');const label=document.createElement('summary');label.textContent=tr('liveManifestJson');const pre=document.createElement('pre');pre.textContent=JSON.stringify(info,null,2);raw.append(label,pre);panel.append(raw);
      $('takePlayer').replaceChildren(panel);panel.scrollIntoView({block:'nearest'});
    }catch(err){$('liveError').textContent=err.message;}
    return;
  }
  if(op==='replace' && !window.confirm(tr('liveRestartConfirm')))return;
  const body={op,id:job};
  if(op==='retry')Object.assign(body,{session:liveState.session.id});
  if(op==='replace')Object.assign(body,{op:'connect',replace:true,session:liveState.session.id});
  const board=id;
  const retryKey=submissionKey(id,liveState?.session?.id,op==='upscale'?'2x/'+job:liveShot,live);
  if(op==='enqueue'||op==='upscale'){
    const request=sessionStorage.getItem(retryKey)||crypto.randomUUID().replaceAll('-','');
    sessionStorage.setItem(retryKey,request);
    Object.assign(body,{session:liveState.session.id,shot:liveShot,version:live,request,
      priority:Number($('queuePriority')?.value||0),
      then_upscale:op==='enqueue'&&thenUpscale&&liveState.pulse?.gpu!=='t4'&&liveState.pulse?.upscale===true});
    b.textContent=tr('liveEnqueueing');b.dataset.phase='queued';
  }
  liveBusy=true;++liveSequence;b.disabled=true;$('liveError').textContent='';
  try{
    const data=await api(url()+'/live',body);
    if(op==='enqueue'||op==='upscale')sessionStorage.removeItem(retryKey);
    if(board===id){
      liveSignature='';updateConnection(data);applyTakeLabels(data);
      if(liveDialog.open&&liveBoard===board)livePanel(data);
    }
  }
  catch(err){
    if(board===id){
      $('liveError').textContent=err.message;
      if(op==='enqueue')b.textContent=tr('liveCheckSubmission');
      b.disabled=false;
    }
  }
  finally{liveBusy=false;}
});
function pollConnection(){
  if(!id||!event||liveBusy||document.hidden)return;
  refreshLive().catch(err=>{if(liveDialog.open)$('liveError').textContent=err.message;});
}
window.addEventListener('boardopened',()=>{$('boardTake').hidden=true;$('boardQueue').hidden=true;queueEditions.clear();paintConnection('unknown',tr('liveCannotCheck'));pollConnection();});
document.addEventListener('visibilitychange',pollConnection);
setInterval(pollConnection,4000);
pollConnection();

const driveDialog=$('driveDialog'), driveForm=$('driveForm');
let settingsBoard='';
function previewDrive(){
  const local=$('driveLocal').value.trim(),relative=$('driveRelative').value.trim().replaceAll('\\','/');
  const sep=local.includes('\\')?'\\':'/';
  $('driveLocalPreview').textContent=local && relative?local.replace(/[\\/]+$/,'')+sep+(relative+'/live').replaceAll('/',sep):'—';
  $('driveRemotePreview').textContent=relative?'/content/drive/MyDrive/'+relative+'/live':'—';
}
function openDriveSettings(){
  settingsBoard=id;
  $('driveProject').textContent=event.plan.title;
  $('driveLocal').value=liveState.settings.local;
  $('driveRelative').value=liveState.settings.relative;
  $('driveError').textContent='';
  $('driveNote').textContent=liveState.session?tr('liveDriveNewSession'):tr('liveSavedLocally');
  previewDrive();driveDialog.showModal();window.localizeUiFragment?.(driveDialog);
}
$('closeDrive').onclick=()=>driveDialog.close();
driveForm.oninput=previewDrive;
window.addEventListener('hashchange',()=>{if(driveDialog.open)driveDialog.close();});
const folderDialog=$('folderDialog');
let folderKind='', folderPage=null, folderRequest=null;
async function browseFolder(path){
  folderRequest?.abort();
  const request=new AbortController();
  folderRequest=request;
  const timeout=setTimeout(()=>request.abort(),12000);
  folderPage=null;
  $('folderPath').value=path;
  $('folderList').replaceChildren();
  $('folderUp').disabled=true;
  $('useFolder').disabled=true;
  $('folderStatus').textContent=tr('folderReading');
  try{
    const result=await fetch(url()+'/live/folders',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({kind:folderKind,local:$('driveLocal').value.trim(),path}),signal:request.signal});
    const data=await result.json();
    if(!result.ok)throw Error(data.error||tr('folderOpenFailed'));
    if(request!==folderRequest||!folderDialog.open)return;
    folderPage=data;
    $('folderPath').value=data.path;
    $('folderUp').disabled=data.parent===null;
    $('useFolder').disabled=!data.value;
    for(const item of data.folders){
      const button=document.createElement('button');
      button.type='button';button.textContent=item.name;button.dataset.path=item.path;
      $('folderList').append(button);
    }
    $('folderStatus').textContent=data.folders.length?'':tr('folderNoChildren');
  }catch(err){
    if(request===folderRequest && folderDialog.open)$('folderStatus').textContent=
      err.name==='AbortError'?tr('folderNoResponse'):err.message;
  }finally{clearTimeout(timeout);}
}
driveForm.onclick=e=>{
  const picker=e.target.closest('[data-pick]');
  if(!picker)return;
  folderKind=picker.dataset.pick;
  const local=$('driveLocal').value.trim();
  if(folderKind==='project'&&!local){$('driveError').textContent=tr('folderChooseDriveFirst');return;}
  $('driveError').textContent='';
  $('folderTitle').textContent=folderKind==='root'?tr('folderChooseMyDrive'):tr('folderChooseWork');
  folderDialog.showModal();window.localizeUiFragment?.(folderDialog);
  browseFolder(folderKind==='root'?local:'');
};
$('folderPathForm').onsubmit=e=>{e.preventDefault();browseFolder($('folderPath').value.trim());};
$('folderHome').onclick=()=>browseFolder('');
$('folderUp').onclick=()=>{if(folderPage?.parent!=null)browseFolder(folderPage.parent);};
$('folderList').onclick=e=>{const item=e.target.closest('[data-path]');if(item)browseFolder(item.dataset.path);};
$('cancelFolder').onclick=()=>folderDialog.close();
$('folderPath').oninput=()=>{$('useFolder').disabled=true;};
$('useFolder').onclick=()=>{
  if(!folderPage?.value || id!==settingsBoard)return;
  $(folderKind==='root'?'driveLocal':'driveRelative').value=folderPage.value;
  previewDrive();folderDialog.close();
};
folderDialog.onclose=()=>{folderRequest?.abort();folderRequest=null;};
driveDialog.addEventListener('close',()=>{if(folderDialog.open)folderDialog.close();});
driveForm.onsubmit=async e=>{
  e.preventDefault();
  if(id!==settingsBoard)return;
  const button=driveForm.querySelector('[type=submit]');
  button.disabled=true;
  try{
    await api(url()+'/live',{op:'configure',local:$('driveLocal').value.trim(),relative:$('driveRelative').value.trim()});
    driveDialog.close();await refreshLive();
  }catch(err){$('driveError').textContent=err.message;}
  finally{button.disabled=false;}
};

