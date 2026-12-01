'use strict';
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const labels = {pending:window.t('pending'),approved:window.t('approved'),changes:window.t('changes')};
const roles = {character_reference:window.t('uiCharacterSheet'),first_frame:window.t('uiFirstFrame')};
const refRoles={...roles,location:window.t('uiLocation'),wardrobe:window.t('uiWardrobe'),prop:window.t('uiProp')};
let id='', event=null, live=0, past=false, zoom=1, dragging=false, saving=false, submit=null;
const url = () => '/api/boards/'+id.split('/').map(encodeURIComponent).join('/');
async function api(path, body) {
  const r = await fetch(path, body===undefined ? {} : {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const data=await r.json(); if(!r.ok) throw Error(data.error || window.t('p6ErrorOpeningData')); return data;
}
function message(s=''){ $('message').textContent=s; $('message').hidden=!s; }
function error(e){if($('editor').open) $('error').textContent=e.message; else if(document.body.classList.contains('at-home')) $('catalogMessage').textContent=e.message; else message(e.message);}
async function select(key){
  if(decodeURIComponent(location.hash.slice(1))!==key){location.hash=key;return;}
  document.body.classList.remove('at-home');
  $('dashboard').hidden=true;
  const entering=id!==key;
  if(entering)focusedNode='';
  id=key; past=false; const target=url(); const data=await api(target); if(target!==url())return;
  if(decodeURIComponent(location.hash.slice(1))!==key)return;
  live=data.number; event=data; document.title=data.plan.title+' · DWB Colab Kit'; message(); render();
  if(entering){openBoardView();window.dispatchEvent(new Event('boardopened'));}
}
async function openHash(){
  const key=decodeURIComponent(location.hash.slice(1));
  if(/^(examples|projects)\/.+/.test(key)){
    try {
      if(id!==key||!event)await select(key);
    } catch(err) {
      if(decodeURIComponent(location.hash.slice(1))!==key)return;
      history.replaceState(null,'',location.pathname);
      await openHash();
      error(err);
    }
    return;
  }
  id=''; event=null; live=0; past=false;
  document.body.classList.add('at-home');$('dashboard').hidden=false;
  document.title=window.t('homeTitle');
  await loadCatalog();
}
window.addEventListener('hashchange',()=>openHash().catch(error));
window.addEventListener('localechange', () => { if (event) { document.title = event.plan.title + ' · DWB Colab Kit'; paintView(); } else document.title = window.t('homeTitle'); });
function coords(key,i){return event.plan.layout?.[key] || (key==='@script'?[26,28]:[350+(i%3)*372,28+Math.floor(i/3)*625]);}
function card(key,i,content,heading,cls=''){
  const [x,y]=coords(key,i);
  return '<article class="card '+cls+'" data-key="'+esc(key)+'" style="left:'+x+'px;top:'+y+'px"><div class="handle"><span>'+esc(heading)+'</span><span aria-hidden="true">⠿</span></div>'+content+'</article>';
}
const view = {x:0,y:0};
const pane = $('canvas');
function paintView(){
  $('world').style.transform='translate('+view.x+'px,'+view.y+'px) scale('+zoom+')';
  const controlsEnabled=zoom>=0.9;
  for(const control of $('world').querySelectorAll('button')){
    if(control.dataset.zoomBaseDisabled===undefined)control.dataset.zoomBaseDisabled=String(control.disabled);
    control.disabled=!controlsEnabled||control.dataset.zoomBaseDisabled==='true';
  }
  const zoomLabel=controlsEnabled?window.t('uiReturn100'):window.t('zoomInToInteract');
  const scaleText=Math.round(zoom*100)+'%';
  $('scale').textContent=scaleText;
  $('scale').setAttribute('aria-label',scaleText+' · '+zoomLabel);$('scale').title=zoomLabel;
  const spacing=18*zoom*Math.pow(2,Math.ceil(Math.log2(0.75/zoom)));
  pane.style.backgroundSize=spacing+'px '+spacing+'px';
  pane.style.backgroundPosition=view.x+'px '+view.y+'px';
}
function frame(){
  let w=1,h=1;
  for(const c of $('world').querySelectorAll('.card')){w=Math.max(w,c.offsetLeft+c.offsetWidth+40);h=Math.max(h,c.offsetTop+c.offsetHeight+56);}
  $('world').style.width=w+'px'; $('world').style.height=h+'px';
  paintView();drawCables();
}
function fitCards(cards,maxZoom=1){
  if(!cards.length)return;
  const left=Math.min(...cards.map(c=>c.offsetLeft)),top=Math.min(...cards.map(c=>c.offsetTop));
  const right=Math.max(...cards.map(c=>c.offsetLeft+c.offsetWidth)),bottom=Math.max(...cards.map(c=>c.offsetTop+c.offsetHeight));
  const margin=pane.clientWidth<620?14:32;
  zoom=Math.max(.025,Math.min(maxZoom,(pane.clientWidth-2*margin)/(right-left),(pane.clientHeight-2*margin)/(bottom-top)));
  view.x=(pane.clientWidth-(right+left)*zoom)/2;
  view.y=(pane.clientHeight-(bottom+top)*zoom)/2;
  paintView();
}
function openBoardView(){
  const cards=Array.from($('world').querySelectorAll('.card'));
  const shot=cards.find(c=>c.classList.contains('shot-node'));
  if(!shot){fitCards(cards);return;}
  if(event.plan.layout_direction==='horizontal'){
    if(pane.clientWidth<620){fitCards([shot]);return;}
    const count=Math.max(1,Math.floor((pane.clientWidth+48)/400));
    const start=cards.filter(c=>c.classList.contains('shot-node')).slice(0,count);
    const frames=new Set(start.map(c=>event.raw[c.dataset.key].first_frame).filter(Boolean));
    fitCards([...start,...cards.filter(c=>c.classList.contains('ff-card') && frames.has(event.graph.nodes[c.dataset.key]?.image))]);
    return;
  }
  const opening=cards.filter(c=>c===shot || (c.classList.contains('media-card') &&
    Math.abs(c.offsetTop-shot.offsetTop)<shot.offsetHeight/2 && Math.abs(c.offsetLeft-shot.offsetLeft)<1100));
  fitCards(pane.clientWidth<620?[shot]:opening);
}
function zoomAt(value,x=pane.clientWidth/2,y=pane.clientHeight/2){
  const next=Math.min(2.5,Math.max(.025,value)),factor=next/zoom;
  view.x=x-(x-view.x)*factor;
  view.y=y-(y-view.y)*factor;
  zoom=next;paintView();
}
function render(){
  const {plan,script,review,number}=event;
  $('title').textContent=plan.title; $('status').textContent=labels[review.status]; $('status').dataset.state=review.status;
  const total=plan.shots.reduce((t,s)=>t+s.seconds,0);
  $('meta').textContent=plan.shots.length+' '+window.t('shots')+' · '+total+' '+window.t('secondsUnit')+' · '+window.t('version')+' '+number;
  let at=0;
  $('sequence').hidden=!plan.shots.length; $('connections').hidden=!plan.shots.length;
  $('shotCount').textContent=plan.shots.length;
  $('sequence').innerHTML=plan.shots.map(s=>{
    const start=at;at+=s.seconds;
    const pic=shotPicture(event.raw[s.id]);
    return '<button data-jump="'+esc(s.id)+'">'+(pic?'<img src="'+esc(thumbUrl(pic))+'" alt="">':'<i></i>')+
      '<span><small>'+esc(s.scene_id||window.t('uiUnlinkedScene'))+' · '+esc(s.id)+' · '+start+'–'+at+' '+window.t('secondsUnit')+'</small><strong>'+esc(s.title)+'</strong></span></button>';
  }).join(''); $('past').hidden=!past;
  $('past').querySelector('span').textContent=window.t('versionReadOnly')+' '+number+' · '+window.t('readOnly');
  for(const b of ['add','script','story','bible','continuity','agentReview','storyboard','storyAssistant','export','screenplay','review','newAsset','assetBrowser','openLive','openCut']) $(b).disabled=past;
  $('history').disabled=false; $('agent').disabled=false;
  $('world').innerHTML=graphMarkup();frame();markSequence();
}
function jump(key){
  const c=Array.from($('world').children).find(c=>c.dataset.key===key);
  if(c){
    focusedNode=key;paintLinks(key);markSequence();
    fitCards([c],Math.max(1,zoom));
  }
}
$('sequence').onclick=e=>{const key=e.target.closest('[data-jump]')?.dataset.jump;if(key)jump(key);};
$('connections').onclick=()=>{
  const shots=event.plan.shots;
  const refs=new Map();
  for(const s of shots)for(const r of [...(s.references||[]),...(s.context||[])]){
    const k=JSON.stringify([r.role,r.image]);if(!refs.has(k))refs.set(k,{...r,shots:new Set()});
    refs.get(k).shots.add(s.id);
  }
  const openShot=s=>'<button data-jump="'+esc(s.id)+'" type="button">'+esc(s.id)+'</button>';
  const header='<tr><th>'+window.t('p6ImagesUsed')+'</th>'+shots.map(s=>'<th>'+openShot(s)+'</th>').join('')+'</tr>';
  const first=s=>s.role==='first_frame'?s.image:(s.references||[]).find(r=>r.role==='first_frame')?.image;
  const openings='<tr><th>'+window.t('uiFirstFrame')+'</th>'+shots.map(s=>'<td>'+(first(s)?'<button data-jump="'+esc(s.id)+'" type="button"><img src="'+url()+'/'+esc(first(s))+'" alt="First Frame '+esc(s.id)+'"></button>':'—')+'</td>').join('')+'</tr>';
  const rows=[...refs.values()].filter(r=>r.role!=='first_frame').map(r=>'<tr><th><button type="button" data-ref="'+esc(r.image)+'"><img src="'+url()+'/'+esc(r.image)+'" alt="">'+esc(r.label)+'<small>'+esc(refRoles[r.role])+'</small></button></th>'+
    shots.map(s=>'<td>'+(r.shots.has(s.id)?'<button class="bound" type="button" data-jump="'+esc(s.id)+'" aria-label="'+esc(r.label+' '+window.t('uiUseInShots')+' '+s.id)+'">●</button>':'—')+'</td>').join('')+'</tr>').join('');
  modal(window.t('p6BoardReferences'),'<div class="refmatrix"><table><thead>'+header+'</thead><tbody>'+openings+rows+'</tbody></table></div>','',null);
  $('editor').classList.add('wide');
  $('fields').onclick=e=>{const r=e.target.closest('[data-ref]')?.dataset.ref,k=e.target.closest('[data-jump]')?.dataset.jump;
    if(r)photoUses(r);else if(k){$('editor').close();jump(k);shotForm(k);}
  };
};
function photoUses(path){
  const uses=event.plan.shots.filter(s=>s.image===path||[...(s.references||[]),...(s.context||[])].some(r=>r.image===path));
  const ref=Object.values(event.graph.nodes).find(r=>r.image===path);
  const label=ref?.label||window.t('p6ShotImage');
  modal(label,'<div class="photo-wrap"><img class="fullref" src="'+url()+'/'+esc(path)+'" alt="'+esc(label)+'">'+expandPhotoButton(path,label)+'</div><h3>'+window.t('uiUseInShots')+'</h3>'+
    uses.map(s=>'<button type="button" class="histrow" data-jump="'+esc(s.id)+'">'+esc(s.id+' · '+s.title)+'</button>').join(''),'',null);
  $('fields').onclick=e=>{const k=e.target.closest('[data-jump]')?.dataset.jump;if(k){$('editor').close();jump(k);}};
}
const lightbox=$('photoLightbox');
function setPhotoScale(original){
  lightbox.classList.toggle('original-size',original);
  $('photoScale').setAttribute('aria-pressed',String(original));
  $('photoStage').scrollTo(0,0);
}
document.addEventListener('click',e=>{
  const button=e.target.closest('[data-expand-photo]');
  if(!button)return;
  const label=button.dataset.imageLabel;
  $('photoTitle').textContent=label;
  $('lightboxImage').alt=label;
  $('lightboxImage').src=url()+'/'+button.dataset.expandPhoto;
  setPhotoScale(false);
  lightbox.showModal();
});
$('photoScale').onclick=()=>setPhotoScale(!lightbox.classList.contains('original-size'));
$('closePhoto').onclick=()=>lightbox.close();
lightbox.addEventListener('click',e=>{
  if(e.target===lightbox||e.target===$('photoStage'))lightbox.close();
});
lightbox.addEventListener('close',()=>$('lightboxImage').removeAttribute('src'));
window.addEventListener('hashchange',()=>{if(lightbox.open)lightbox.close();});
$('world').onclick=e=>{const path=e.target.closest('[data-ref]')?.dataset.ref;if(path){photoUses(path);return;}const k=e.target.closest('[data-edit]')?.dataset.edit;if(k) k==='@script'?scriptForm():shotForm(k);};
$('world').onpointerdown=e=>{
  const handle=e.target.closest('.handle');if(!handle||past||saving||e.button!==0)return;
  const c=handle.parentElement,startX=e.clientX,startY=e.clientY,x=c.offsetLeft,y=c.offsetTop;
  const old=live; dragging=true;handle.setPointerCapture(e.pointerId);
  handle.onpointermove=p=>{c.style.left=(x+(p.clientX-startX)/zoom)+'px';c.style.top=(y+(p.clientY-startY)/zoom)+'px'; drawCables();};
  handle.onpointerup=async()=>{handle.onpointermove=null;dragging=false;const xy=[c.offsetLeft,c.offsetTop];
    if(xy[0]===x && xy[1]===y)return;
    try{await mutate({op:'move',key:c.dataset.key,xy},old);}catch(err){render();error(err);}
  };
  handle.onpointercancel=()=>{handle.onpointermove=null;dragging=false;render();};
};
$('minus').onclick=()=>zoomAt(zoom/1.2);
$('plus').onclick=()=>zoomAt(zoom*1.2);
$('scale').onclick=()=>zoomAt(1);
$('fitBoard').onclick=()=>fitCards(Array.from($('world').querySelectorAll('.card')));
async function mutate(body,version){
  saving=true;
  try{const key=id, data=await api(url(),{...body,version});if(id===key){live=data.number;event=data;past=false;message();render();}}
  finally{saving=false;}
}
function modal(title,fields,action,handler){
  $('fields').onclick=null; $('editor').classList.remove('wide');
  $('dialogTitle').textContent=title;$('fields').innerHTML=fields;$('error').textContent='';window.refreshLocale?.();
  $('formActions').innerHTML=action?'<button class="primary" type="submit">'+esc(action)+'</button>':'';
  submit=handler;if(!$('editor').open)$('editor').showModal();
}
$('close').onclick=()=>$('editor').close();

async function openAssetBrowser(){
  const snapshot=live;
  const registry=await api(url()+'/assets');
  if(snapshot!==live)return;
  const statusLabels={referenced:window.t('uiAssetReferenced'),orphaned:window.t('uiAssetOrphaned'),missing:window.t('uiAssetMissing'),hash_mismatch:window.t('uiAssetHashMismatch'),unreadable:window.t('uiAssetUnreadable')};
  const roleLabels={character_reference:window.t('uiCharacters'),first_frame:'First Frame',location:window.t('uiLocation'),wardrobe:window.t('uiWardrobe'),prop:window.t('uiProp')};
  const summary=registry.summary||{};
  const header='<div class="asset-browser-head"><div class="asset-browser-stats"><span>'+window.t('uiProjectFileCount')+' '+Number(summary.files||0)+'</span><span>'+window.t('uiReferenceCount')+' '+Number(summary.referenced||0)+'</span><span>Orphan '+Number(summary.orphaned||0)+'</span><span>'+window.t('uiProblemCount')+' '+(Number(summary.missing||0)+Number(summary.hash_mismatch||0)+Number(summary.invalid_names||0))+'</span></div>'+
    '<div class="asset-browser-filters"><input id="assetSearch" type="search" placeholder="'+window.t('uiSearchAsset')+'" aria-label="'+window.t('uiSearchAsset')+'"><select id="assetStatus" aria-label="'+window.t('uiFilterStatus')+'"><option value="all">'+window.t('uiStatusAll')+'</option><option value="referenced">'+window.t('uiAssetStatusReferenced')+'</option><option value="orphaned">'+window.t('uiAssetStatusUnused')+'</option><option value="missing">'+window.t('uiAssetStatusMissing')+'</option><option value="hash_mismatch">'+window.t('uiAssetStatusHash')+'</option></select></div></div>';
  const rows=(registry.entries||[]).map((item,index)=>{
    const label=(item.labels||[]).join(' · ')||item.path.split('/').pop();
    const roles=(item.roles||[]).map(role=>roleLabels[role]||role).join(' · ');
    const uses=(item.uses||[]).map(use=>use.shot_id+' · '+use.shot_title+' ('+(use.kind==='context'?'Context':'Input')+')');
    const searchable=[item.path,label,roles,item.sha256,...uses].join(' ').toLowerCase();
    const preview=item.exists?'<button type="button" class="asset-browser-preview" data-asset-preview="'+esc(item.path)+'" data-asset-label="'+esc(label)+'"><img loading="lazy" src="'+url()+'/cover/'+encodeURIComponent(item.path.split('/').pop())+'" alt="'+esc(label)+'"></button>':'<div class="asset-browser-missing">'+window.t('uiAssetNoFile')+'</div>';
    return '<article class="asset-browser-item" data-status="'+esc(item.status)+'" data-search="'+esc(searchable)+'">'+preview+'<div class="asset-browser-info"><strong>'+esc(label)+'</strong><small>'+esc(item.path)+'</small><div class="asset-browser-tags"><span>'+esc(statusLabels[item.status]||item.status)+'</span>'+(roles?'<span>'+esc(roles)+'</span>':'')+'</div><small>'+Number(item.size_bytes||0).toLocaleString('th-TH')+' bytes · '+esc((item.extension||'').toUpperCase()||'—')+'</small>'+(item.sha256?'<code>'+esc(item.sha256)+'</code>':'')+(uses.length?'<small>'+window.t('uiAssetUsedIn')+' '+esc(uses.join(', '))+'</small>':'<small>'+window.t('uiAssetUnusedInShots')+'</small>')+'</div></article>';
  }).join('');
  const content=header+'<div id="assetBrowserList" class="asset-browser-list">'+(rows||'<p class="note">'+window.t('uiAssetProjectEmpty')+'</p>')+'</div><p id="assetBrowserEmpty" class="note" hidden>'+window.t('uiAssetFilterEmpty')+'</p><p class="note">'+window.t('p6AssetRegistryNote')+' · '+(registry.ok?window.t('uiAssetIntegrityOk'):window.t('uiAssetIntegrityWarning'))+'</p>';
  modal(window.t('uiAssetBrowser'),content,'',null);
  $('editor').classList.add('wide');
  const filter=()=>{
    const q=$('assetSearch').value.trim().toLowerCase(),status=$('assetStatus').value;
    let shown=0;
    for(const row of $('assetBrowserList').querySelectorAll('.asset-browser-item')){
      const visible=(status==='all'||row.dataset.status===status)&&row.dataset.search.includes(q);
      row.hidden=!visible;if(visible)shown++;
    }
    $('assetBrowserEmpty').hidden=shown>0;
  };
  $('assetSearch').oninput=filter;$('assetStatus').onchange=filter;
  $('fields').onclick=e=>{
    const preview=e.target.closest('[data-asset-preview]');
    if(preview){$('photoTitle').textContent=preview.dataset.assetLabel;$('lightboxImage').alt=preview.dataset.assetLabel;$('lightboxImage').src=url()+'/'+preview.dataset.assetPreview;setPhotoScale(false);lightbox.showModal();}
  };
}
$('assetBrowser').onclick=()=>openAssetBrowser().catch(error);
$('form').onsubmit=async e=>{
  e.preventDefault();if(!submit)return;
  const btn=$('formActions').querySelector('[type=submit]');if(btn)btn.disabled=true;
  try{await submit();$('editor').close();}catch(err){error(err);}finally{if(btn)btn.disabled=false;}
};
function field(name,title,value='',area=false,type='text'){
  return '<label for="f-'+name+'">'+title+'</label>'+(area?'<textarea required id="f-'+name+'">'+esc(value)+'</textarea>':'<input required id="f-'+name+'" type="'+type+'" value="'+esc(value)+'">');
}
const val=k=>$('f-'+k).value;
function scriptForm(create=false){
  const v=live;
  modal(create?window.t('createProject'):window.t('uiProjectScript'),field('title',window.t('uiProjectName'),create?'':event.plan.title)+field('script',create?window.t('uiScriptOrSynopsis'):window.t('uiProjectScript'),create?'':event.script,true),
    create?window.t('uiCreateBoard'):past?'':window.t('uiSaveScript'),async()=>{
    const body={title:val('title'),script:val('script')};
    if(create){const p=await api('/api/boards',body);await select(p.id);}
    else await mutate({op:'script',...body},v);
  });
  $('f-script').required=false;
  if(past&&!create)readonly();
}
function readonly(){$('fields').querySelectorAll('input,select,textarea').forEach(el=>el.disabled=true);submit=null;}
function options(name,label,items,current){return '<label for="f-'+name+'">'+label+'</label><select id="f-'+name+'">'+Object.entries(items).map(([v,k])=>'<option value="'+esc(v)+'" '+(v===current?'selected':'')+'>'+esc(k)+'</option>').join('')+'</select>';}
function multiOptions(name,label,items,selected=[]){const chosen=new Set(selected);return '<label for="f-'+name+'">'+label+'</label><select id="f-'+name+'" multiple size="4">'+Object.entries(items).map(([v,k])=>'<option value="'+esc(v)+'" '+(chosen.has(v)?'selected':'')+'>'+esc(k)+'</option>').join('')+'</select>';}
function optionalField(name,label,value='',area=false){return '<label for="f-'+name+'">'+label+'</label>'+(area?'<textarea id="f-'+name+'">'+esc(value)+'</textarea>':'<input id="f-'+name+'" value="'+esc(value)+'">');}
function nextId(){let i=1;while(event.plan.shots.some(s=>s.id==='S'+String(i).padStart(2,'0')))i++;return 'S'+String(i).padStart(2,'0');}
function readUpload(file){return new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(String(r.result).split(',')[1]);r.onerror=()=>reject(Error(window.t('p6ImageReadError')));r.readAsDataURL(file);});}
function shotForm(key){
  const s=event.plan.shots.find(row=>row.id===key)||{id:nextId(),seconds:5,aspect:'16:9',role:'character_reference'};
  const v=live, assets=Object.fromEntries(Object.values(event.graph.nodes).map(ref=>[ref.image,ref.label]));
  for(const row of event.plan.shots){
    assets[row.image]=roles[row.role]+' · '+row.id;
    for(const ref of row.references||[]) assets[ref.image]=ref.label;
  }
  const structured=s.prompt_format==='structured_v1'?s.prompt||{}:{positive:s.action||'',negative:'',camera:s.camera||'',motion:'',dialogue:'',sound:s.sound||''};
  const preview='<img id="imgpreview" class="preview" '+(s.image?'src="'+url()+'/'+esc(s.image)+'"':'hidden')+' alt="'+window.t('p6ShotImage')+'">';
  const scenes=event.plan.story?.scenes||[];
  const sceneChoices={'':window.t('uiUnlinkedScene'),...Object.fromEntries(scenes.map(scene=>[scene.id,scene.id+' · '+scene.heading]))};
  modal((key?window.t('uiShot')+' ':window.t('uiAddShotTitle')+' ')+s.id,
    field('title',window.t('uiShotName'),s.title)+options('scene_id',window.t('uiSceneAssignment'),sceneChoices,s.scene_id||'')+preview+options('image',window.t('uiBoardImage'),{'':window.t('uiChooseImage'),...assets},s.image)+
    (past?'':'<label for="upload">'+window.t('uiImportImage')+'</label><input id="upload" type="file" accept="image/png,image/jpeg,image/webp">')+
    options('role',window.t('uiPrimaryImageRole'),refRoles,s.role)+'<section class="refbox"><h3>'+window.t('uiShotReferences')+'</h3><div id="refs"></div>'+(past?'':'<button id="addref" type="button">'+window.t('uiAttachImage')+'</button>')+'</section>'+'<section class="prompt-builder"><h3>Prompt Builder · H3</h3>'+field('prompt_positive','Positive Prompt',structured.positive,true)+field('prompt_negative',window.t('uiNegativePrompt'),structured.negative,true)+field('prompt_camera',window.t('uiCameraAngle'),structured.camera,true)+field('prompt_motion',window.t('uiMotion'),structured.motion,true)+field('prompt_dialogue',window.t('uiDialogue'),structured.dialogue,true)+'<p class="note">'+window.t('uiH3Hint')+'</p>'+field('prompt_sound',window.t('uiSound'),structured.sound,true)+'</section>'+optionalField('storyboard_note',window.t('uiStoryboardNote'),s.storyboard_note,true)+
    '<div class="pair"><div>'+field('seconds',window.t('uiDuration'),s.seconds,false,'number')+'</div><div>'+options('aspect',window.t('uiAspect'),{'16:9':'16:9','9:16':'9:16','1:1':'1:1'},s.aspect)+'</div></div>',
    past?'':window.t('uiSaveShot'),async()=>{
      const file=$('upload').files[0], shot={id:s.id};
      for(const k of ['title','image','role','aspect'])shot[k]=val(k);
      shot.prompt_format='structured_v1';
      shot.prompt={positive:val('prompt_positive'),negative:val('prompt_negative'),camera:val('prompt_camera'),motion:val('prompt_motion'),dialogue:val('prompt_dialogue'),sound:val('prompt_sound')};
      // Keep the legacy fields synchronized for older clients and exports.
      shot.action=shot.prompt.positive;shot.camera=shot.prompt.camera;shot.sound=shot.prompt.sound;
      shot.scene_id=val('scene_id');shot.storyboard_note=val('storyboard_note');
      shot.seconds=Number(val('seconds'));
      // An unwired draft can receive a media card on the canvas.
      if(file && file.size>22*1024*1024)throw Error(window.t('uiImageTooLarge'));
      shot.references=[];
      for(const r of $('refs').children){
        const upload=r.querySelector('[data-file]').files[0];
        if(upload && upload.size>22*1024*1024)throw Error(window.t('uiChooseImageTooLarge'));
        const ref={role:r.querySelector('[data-role]').value,label:r.querySelector('[data-label]').value,image:r.querySelector('[data-image]').value};
        if(upload)ref.upload=await readUpload(upload);
        if(!upload&&!ref.image)throw Error(window.t('uiNoFileForReference')+' '+ref.label);
        shot.references.push(ref);
      }
      await mutate({op:'shot',shot,new:!key,upload:file?await readUpload(file):null},v);
    });
  $('f-seconds').min=4;$('f-seconds').max=15;
  function addReference(ref={}){
    const row=document.createElement('div');row.className='refedit';
    const choices=(items,sel)=>Object.entries(items).map(([k,v])=>'<option value="'+esc(k)+'" '+(sel===k?'selected':'')+'>'+esc(v)+'</option>').join('');
    row.innerHTML='<img alt="" class="preview" '+(ref.image?'src="'+url()+'/'+esc(ref.image)+'"':'hidden')+'>'+
      '<label>'+window.t('uiRole')+'<select data-role>'+choices(refRoles,ref.role||'character_reference')+'</select></label>'+
      '<label>'+window.t('uiReferenceName')+'<input required data-label value="'+esc(ref.label)+'"></label>'+
      '<label>'+window.t('uiBoardUseImage')+'<select data-image>'+choices({'':window.t('uiChooseImage'),...assets},ref.image)+'</select></label>'+
      (past?'':'<label>'+window.t('uiOrChooseFile')+'<input type="file" data-file accept="image/png,image/jpeg,image/webp"></label><button type="button" data-remove>'+window.t('uiRemoveReference')+'</button>');
    $('refs').append(row);
    if(!past){
      const thumb=row.querySelector('img'), source=row.querySelector('[data-image]'), file=row.querySelector('[data-file]');
      function show(src){if(thumb.src.startsWith('blob:'))URL.revokeObjectURL(thumb.src);thumb.hidden=!src;if(src)thumb.src=src;}
      source.onchange=()=>{file.value='';show(source.value?url()+'/'+source.value:'');};
      file.onchange=()=>show(file.files[0]?URL.createObjectURL(file.files[0]):source.value?url()+'/'+source.value:'');
      row.querySelector('[data-remove]').onclick=()=>row.remove();
    }
  }
  for(const ref of s.references||[])addReference(ref);
  if(past){readonly();return;}
  $('addref').onclick=()=>addReference();
  const previewFile=()=>{const img=$('imgpreview'),f=$('upload').files[0]; if(img.src.startsWith('blob:'))URL.revokeObjectURL(img.src);
    img.hidden=!f&&!val('image');if(!img.hidden)img.src=f?URL.createObjectURL(f):url()+'/'+val('image');};
  $('f-image').onchange=()=>{$('upload').value='';previewFile();};$('upload').onchange=previewFile;
}
function nextSceneId(){let i=1;while((event.plan.story?.scenes||[]).some(scene=>scene.id==='SC'+String(i).padStart(2,'0')))i++;return 'SC'+String(i).padStart(2,'0');}
function nextStructureId(collection){
  const prefix=collection==='acts'?'ACT':'BEAT',items=event.plan.story?.[collection]||[];let i=1;
  while(items.some(item=>item.id===prefix+String(i).padStart(2,'0')))i++;
  return prefix+String(i).padStart(2,'0');
}
function storyWorkspace(){
  const story=event.plan.story||{},acts=[...(story.acts||[])].sort((a,b)=>a.order-b.order);
  const beats=story.beats||[],scenes=story.scenes||[];
  const sceneRows=scenes.map(scene=>{
    const linked=event.plan.shots.filter(shot=>shot.scene_id===scene.id);
    const sceneBeats=beats.filter(beat=>beat.scene_id===scene.id);
    return '<article class="scene-row"><div><strong>'+esc(scene.id)+' · '+esc(scene.heading)+'</strong><small>'+linked.length+' '+window.t('shots')+' · '+sceneBeats.length+' '+window.t('beats')+' · '+esc(scene.status)+'</small></div><div class="scene-actions"><button type="button" data-scene-edit="'+esc(scene.id)+'">'+window.t('uiEdit')+'</button><button type="button" data-scene-delete="'+esc(scene.id)+'">'+window.t('uiDelete')+'</button></div></article>';
  }).join('');
  const actRows=acts.map(act=>{
    const rows=beats.filter(beat=>beat.act_id===act.id).sort((a,b)=>a.order-b.order).map(beat=>
      '<article class="structure-row"><div><strong>'+esc(beat.id)+' · '+esc(beat.title)+'</strong><small>'+esc(beat.description||'')+'</small></div><div class="scene-actions"><button type="button" data-beat-edit="'+esc(beat.id)+'">'+window.t('uiEdit')+'</button><button type="button" data-beat-delete="'+esc(beat.id)+'">'+window.t('uiDelete')+'</button></div></article>').join('');
    return '<section class="act-block"><div class="act-heading"><div><strong>'+esc(act.id)+' · '+esc(act.title)+'</strong><small>'+window.t('p6ActLabel')+' '+act.order+' · '+beats.filter(beat=>beat.act_id===act.id).length+' '+window.t('p6BeatCount')+'</small></div><div class="scene-actions"><button type="button" data-act-edit="'+esc(act.id)+'">'+window.t('uiEdit')+'</button><button type="button" data-act-delete="'+esc(act.id)+'">'+window.t('uiDelete')+'</button><button type="button" data-beat-add="'+esc(act.id)+'">'+window.t('uiActBeatAdd')+'</button></div></div><p>'+esc(act.summary||'')+'</p>'+(rows||'<small class="note" data-i18n="uiNoBeat">ยังไม่มี Beat ในองก์นี้</small>')+'</section>';
  }).join('');
  const overview='<section class="story-overview"><div><small>'+window.t('p6Logline')+'</small><p>'+esc(story.logline||window.t('uiStoryLoglineEmpty'))+'</p></div><div><small>'+window.t('p6GenreAudience')+'</small><p>'+esc(story.genre||window.t('uiStoryGenreEmpty'))+' · '+esc(story.target_audience||window.t('uiAudienceEmpty'))+'</p></div><div><small>'+window.t('p6Synopsis')+'</small><p>'+esc(story.synopsis||window.t('uiSynopsisEmpty'))+'</p></div><div><small>'+window.t('p6Premise')+'</small><p>'+esc(story.premise||window.t('uiPremiseEmpty'))+'</p></div><div><small>'+window.t('p6Conflict')+'</small><p>'+esc(story.central_conflict||window.t('uiConflictEmpty'))+'</p></div><div><small>'+window.t('p6Stakes')+'</small><p>'+esc(story.stakes||window.t('uiStakesEmpty'))+'</p></div><div><small>'+window.t('p6Themes')+'</small><p>'+esc((story.themes||[]).join(' · ')||window.t('uiThemesEmpty'))+'</p></div><button type="button" id="editStoryMetadata" data-i18n="uiEditStoryOverviewButton">แก้ไข Story Overview</button></section>';
  modal(window.t('uiStoryWorkspace'),overview+'<h3 data-i18n="uiActBeatStructure">โครงสร้างองก์และบีต</h3>'+(actRows||'<p class="note" data-i18n="uiNoActs">ยังไม่มี Act เริ่มจากกำหนดโครงสร้างเรื่อง</p>')+
    (past?'':'<button type="button" id="addAct" class="primary" data-i18n="uiAddAct">＋ เพิ่ม Act</button>')+
    '<h3>'+window.t('uiSceneBreakdown')+'</h3>'+(sceneRows||'<p class="note" data-i18n="uiNoScenes">ยังไม่มีฉาก เริ่มจากเพิ่มฉากแรกของเรื่อง</p>')+
    (past?'':'<button type="button" id="addScene" class="primary" data-i18n="uiAddScene">＋ เพิ่มฉาก</button>'),'',null);
  $('editor').classList.add('wide');
  $('fields').onclick=async e=>{
    if(e.target.closest('#editStoryMetadata')){storyMetadataForm();return;}
    if(e.target.closest('#addAct')){storyStructureForm('acts',null);return;}
    if(e.target.closest('#addScene')){sceneForm(null);return;}
    const actAdd=e.target.closest('[data-beat-add]')?.dataset.beatAdd;
    if(actAdd){storyStructureForm('beats',null,actAdd);return;}
    const actEdit=e.target.closest('[data-act-edit]')?.dataset.actEdit;
    if(actEdit){storyStructureForm('acts',actEdit);return;}
    const beatEdit=e.target.closest('[data-beat-edit]')?.dataset.beatEdit;
    if(beatEdit){storyStructureForm('beats',beatEdit);return;}
    const actDelete=e.target.closest('[data-act-delete]')?.dataset.actDelete;
    const beatDelete=e.target.closest('[data-beat-delete]')?.dataset.beatDelete;
    const sceneEdit=e.target.closest('[data-scene-edit]')?.dataset.sceneEdit;
    const sceneDelete=e.target.closest('[data-scene-delete]')?.dataset.sceneDelete;
    if(actDelete||beatDelete){
      const collection=actDelete?'acts':'beats',target=actDelete||beatDelete;
      if(!confirm(window.t('confirmDelete')+' '+target+'?'))return;
      try{await mutate({op:'delete_story_structure',collection,id:target},live);storyWorkspace();}catch(err){error(err);}
      return;
    }
    if(sceneEdit){sceneForm(sceneEdit);return;}
    if(sceneDelete){
      if(!confirm(window.t('confirmDeleteScene')+' '+sceneDelete+'?'))return;
      try{await mutate({op:'delete_scene',id:sceneDelete},live);storyWorkspace();}catch(err){error(err);}
    }
  };
}
function storyMetadataForm(){
  const story=event.plan.story||{},v=live;
  modal('Story Overview',optionalField('logline','Logline',story.logline,true)+
    optionalField('synopsis','Synopsis',story.synopsis,true)+optionalField('genre','Genre',story.genre)+
    optionalField('target_audience','Target Audience',story.target_audience)+
    optionalField('premise','Premise',story.premise,true)+optionalField('central_conflict','Central Conflict',story.central_conflict,true)+
    optionalField('stakes','Stakes',story.stakes,true)+
    optionalField('themes',window.t('p6ThemesInputLabel'),(story.themes||[]).join(', ')),past?'':window.t('uiStoryMetadataSave'),async()=>{
      const themes=val('themes').split(',').map(item=>item.trim()).filter(Boolean);
      await mutate({op:'story_metadata',logline:val('logline'),synopsis:val('synopsis'),genre:val('genre'),target_audience:val('target_audience'),premise:val('premise'),central_conflict:val('central_conflict'),stakes:val('stakes'),themes},v);
    });
  if(past)readonly();
}
function storyStructureForm(collection,key,defaultAct=''){
  const story=event.plan.story||{},items=story[collection]||[],current=items.find(item=>item.id===key);
  const isAct=collection==='acts',item=current||{id:nextStructureId(collection),order:Math.max(0,...items.map(row=>row.order||0))+1};
  const v=live;
  let fields=field('structureTitle',isAct?window.t('uiActTitle'):window.t('uiBeatTitle'),item.title)+
    field('structureOrder',window.t('uiOrder'),item.order,false,'number')+
    optionalField('structureDescription',isAct?window.t('uiActSummary'):window.t('uiBeatDescription'),isAct?item.summary:item.description,true);
  if(!isAct){
    const actChoices=Object.fromEntries((story.acts||[]).map(act=>[act.id,act.id+' · '+act.title]));
    if(!Object.keys(actChoices).length)throw Error(window.t('uiAddActFirst'));
    const sceneChoices={'':window.t('uiNoSceneLink'),...Object.fromEntries((story.scenes||[]).map(scene=>[scene.id,scene.id+' · '+scene.heading]))};
    fields+=options('structureAct',window.t('uiParentAct'),actChoices,item.act_id||defaultAct||Object.keys(actChoices)[0]);
    fields+=options('structureScene',window.t('uiRelatedScene'),sceneChoices,item.scene_id||'');
  }
  modal((key?window.t('uiEdit'):window.t('uiAdd'))+(isAct?'Act':'Beat')+' · '+item.id,fields,past?'':window.t('uiSave'),async()=>{
    const value={id:item.id,title:val('structureTitle'),order:Number(val('structureOrder'))};
    if(isAct)value.summary=val('structureDescription');
    else{value.act_id=val('structureAct');value.description=val('structureDescription');if(val('structureScene'))value.scene_id=val('structureScene');}
    await mutate({op:'story_structure',collection,item:value,new:!key},v);
  });
  $('f-structureOrder').min=1;
  if(past)readonly();
}

function sceneForm(key){
  const scenes=event.plan.story?.scenes||[];
  const current=scenes.find(scene=>scene.id===key);
  const scene=current||{id:nextSceneId(),heading:'',summary:'',order:Math.max(0,...scenes.map(row=>row.order||0))+1,character_ids:[],prop_ids:[],wardrobe_ids:[],status:'planned'};
  const v=live, bible=event.plan.story||{};
  const locationChoices={'':window.t('uiNoSceneLocation'),...Object.fromEntries((bible.locations||[]).map(item=>[item.id,item.id+' · '+item.name]))};
  const characterChoices=Object.fromEntries((bible.characters||[]).map(item=>[item.id,item.id+' · '+item.name]));
  const propChoices=Object.fromEntries((bible.props||[]).map(item=>[item.id,item.id+' · '+item.name]));
  const wardrobeChoices=Object.fromEntries((bible.wardrobe||[]).map(item=>[item.id,item.id+' · '+item.name]));
  const actChoices={'':window.t('uiNoAct'),...Object.fromEntries((bible.acts||[]).map(item=>[item.id,item.id+' · '+item.title]))};
  modal((key?window.t('p6EditScene'):window.t('p6AddScene'))+' '+scene.id,
    field('heading',window.t('uiSceneHeading'),scene.heading)+
    '<label for="f-summary">'+window.t('uiSceneSummary')+'</label><textarea id="f-summary">'+esc(scene.summary||'')+'</textarea>'+
    '<div class="pair"><div>'+field('order',window.t('uiSceneOrder'),scene.order,false,'number')+'</div><div>'+options('scene_status',window.t('uiSceneStatus'),{planned:window.t('uiPlanned'),ready:window.t('uiReadyShoot'),shot:window.t('uiShotStatus'),reviewed:window.t('uiReviewed')},scene.status||'planned')+'</div></div>'+
    options('act_id',window.t('uiAct'),actChoices,scene.act_id||'')+options('location_id',window.t('uiLocation'),locationChoices,scene.location_id||'')+
    multiOptions('character_ids',window.t('uiCharactersScene'),characterChoices,scene.character_ids||[])+
    multiOptions('prop_ids',window.t('uiPropsScene'),propChoices,scene.prop_ids||[])+
    multiOptions('wardrobe_ids',window.t('uiWardrobeScene'),wardrobeChoices,scene.wardrobe_ids||[]),
    past?'':window.t('uiSaveScene'),async()=>{
      const value={...scene,heading:val('heading'),summary:val('summary'),order:Number(val('order')),status:val('scene_status')};
      value.act_id=val('act_id')||undefined;value.location_id=val('location_id')||undefined;
      value.character_ids=Array.from($('f-character_ids').selectedOptions,option=>option.value);
      value.prop_ids=Array.from($('f-prop_ids').selectedOptions,option=>option.value);
      value.wardrobe_ids=Array.from($('f-wardrobe_ids').selectedOptions,option=>option.value);
      await mutate({op:'scene',scene:value,new:!key},v);
    });
  $('f-order').min=1;
  if(past)readonly();
}
async function screenplayWorkspace(){
  try{
    const outline=await api(url()+'/screenplay/outline');
    const stats=outline.stats;
    const sceneRows=outline.scenes.map(scene=>'<li><span>'+esc(String(scene.number).padStart(2,'0'))+'</span><strong>'+esc(scene.heading)+'</strong><small>'+window.t('uiLine')+' '+scene.line+'</small></li>').join('');
    const characters=outline.characters.length?outline.characters.map(name=>'<span class="fountain-character">'+esc(name)+'</span>').join(''):'<span class="note" data-i18n="uiNoCharacterCue">ยังไม่พบ Character Cue</span>';
    modal(window.t('uiScreenplay'),
      '<div class="fountain-stats"><div><strong>'+stats.scenes+'</strong><small>'+window.t('uiSceneLabel')+'</small></div><div><strong>'+stats.characters+'</strong><small>'+window.t('uiCharactersLabel')+'</small></div><div><strong>'+stats.dialogue_blocks+'</strong><small>'+window.t('uiDialogueLabel')+'</small></div><div><strong>'+stats.words+'</strong><small>'+window.t('uiWordsLabel')+'</small></div></div>'+
      '<h3>'+window.t('uiSceneOutline')+'</h3>'+(sceneRows?'<ol class="fountain-scenes">'+sceneRows+'</ol>':'<p class="note" data-i18n="uiSceneHeadingMissing">ไม่พบ Scene Heading มาตรฐาน เนื้อหาต้นฉบับยังคงอยู่ครบ</p>')+
      '<h3>'+window.t('uiCharactersLabel')+'</h3><div class="fountain-characters">'+characters+'</div>'+
      '<a class="fountain-export" href="'+url()+'/screenplay/fountain">'+window.t('uiDownloadFountainLink')+'</a>'+
      (past?'':'<label for="fountainFile">'+window.t('uiImportFountainLabel')+'</label><input id="fountainFile" type="file" accept=".fountain,.txt,text/plain"><button type="button" id="importFountain" class="primary">'+window.t('uiImportFountainButton')+'</button>'),'',null);
    if(!past)$('importFountain').onclick=async()=>{
      const file=$('fountainFile').files[0];
      if(!file){$('error').textContent=window.t('chooseFountainFile');return;}
      if(file.size>24*1024*1024){$('error').textContent=window.t('fileTooLarge24');return;}
      try{const bytes=await file.arrayBuffer();const text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes);await mutate({op:'fountain_import',text},live);$('editor').close();}
      catch(err){error(err);}
    };
  }catch(err){error(err);}
}
const bibleDefinitions={
  characters:{label:window.t('uiCharacters'),prefix:'CH'},locations:{label:window.t('uiLocation'),prefix:'LOC'},
  props:{label:window.t('uiProp'),prefix:'PROP'},wardrobe:{label:window.t('uiWardrobe'),prefix:'WARD'}
};
window.addEventListener('localechange', () => {
  roles.character_reference=window.t('uiCharacterSheet');roles.first_frame=window.t('uiFirstFrame');
  refRoles.location=window.t('uiLocation');refRoles.wardrobe=window.t('uiWardrobe');refRoles.prop=window.t('uiProp');
  bibleDefinitions.characters.label=window.t('uiCharacters');bibleDefinitions.locations.label=window.t('uiLocation');
  bibleDefinitions.props.label=window.t('uiProp');bibleDefinitions.wardrobe.label=window.t('uiWardrobe');
});
function nextBibleId(collection){const prefix=bibleDefinitions[collection].prefix,items=event.plan.story?.[collection]||[];let i=1;while(items.some(item=>item.id===prefix+String(i).padStart(2,'0')))i++;return prefix+String(i).padStart(2,'0');}
function bibleWorkspace(collection='characters'){
  const story=event.plan.story||{},items=story[collection]||[],definition=bibleDefinitions[collection];
  const tabs=Object.entries(bibleDefinitions).map(([key,item])=>'<button type="button" data-bible-tab="'+key+'" '+(key===collection?'aria-pressed="true"':'')+'>'+item.label+' ('+(story[key]||[]).length+')</button>').join('');
  const rows=items.map(item=>{
    const detail=collection==='characters'?item.role:collection==='locations'?item.kind:collection==='props'?(item.state||window.t('uiProp')):((story.characters||[]).find(ch=>ch.id===item.character_id)?.name||item.character_id);
    return '<article class="bible-row">'+(item.image?'<img src="'+url()+'/'+esc(item.image)+'" alt="">':'<span class="bible-placeholder">'+esc(item.id.slice(0,2))+'</span>')+
      '<div><strong>'+esc(item.id)+' · '+esc(item.name)+'</strong><small>'+esc(detail||window.t('uiNoDetails'))+'</small></div>'+
      '<div class="scene-actions"><button type="button" data-bible-edit="'+esc(item.id)+'">'+window.t('uiEdit')+'</button><button type="button" data-bible-delete="'+esc(item.id)+'">'+window.t('uiDelete')+'</button></div></article>';
  }).join('');
  modal('Story Bible · '+definition.label,'<nav class="bible-tabs">'+tabs+'</nav>'+
    (rows||'<p class="note">'+window.t('uiNoEntity')+' '+definition.label+' '+window.t('uiAddFirstForBreakdown')+'</p>')+
    (past?'':'<button type="button" id="addBibleEntity" class="primary">＋ '+window.t('uiAdd')+' '+definition.label+'</button>'),'',null);
  $('fields').onclick=async e=>{
    const tab=e.target.closest('[data-bible-tab]')?.dataset.bibleTab;
    const edit=e.target.closest('[data-bible-edit]')?.dataset.bibleEdit;
    const remove=e.target.closest('[data-bible-delete]')?.dataset.bibleDelete;
    if(tab){bibleWorkspace(tab);return;}
    if(edit){bibleEntityForm(collection,edit);return;}
    if(remove){
      if(!confirm(window.t('deleteConfirm')+' '+remove+'?'))return;
      try{await mutate({op:'delete_story_entity',collection,id:remove},live);bibleWorkspace(collection);}catch(err){error(err);}
    }
  };
  if(!past)$('addBibleEntity').onclick=()=>bibleEntityForm(collection,null);
}
function bibleEntityForm(collection,key){
  const story=event.plan.story||{},items=story[collection]||[],current=items.find(item=>item.id===key);
  const entity=current||{id:nextBibleId(collection)};const v=live;
  const characters=Object.fromEntries((story.characters||[]).map(item=>[item.id,item.id+' · '+item.name]));
  let fields='';
  if(collection==='characters'){
    fields=field('name',window.t('uiCharacterName'),entity.name)+field('role',window.t('uiImageRole'),entity.role)+
      optionalField('age_range',window.t('uiAgeRange'),entity.age_range)+optionalField('personality',window.t('uiPersonality'),entity.personality,true)+
      optionalField('motivation',window.t('uiMotivation'),entity.motivation,true)+optionalField('goal',window.t('uiGoal'),entity.goal,true)+
      optionalField('conflict',window.t('uiConflict'),entity.conflict,true)+optionalField('arc',window.t('uiCharacterArc'),entity.arc,true)+
      optionalField('backstory',window.t('uiBackstory'),entity.backstory,true)+optionalField('appearance',window.t('uiAppearance'),entity.appearance,true)+optionalField('voice',window.t('uiVoice'),entity.voice,true);
  }else if(collection==='locations'){
    fields=field('name',window.t('uiPlaceName'),entity.name)+options('kind',window.t('uiType'),{interior:window.t('uiInterior'),exterior:window.t('uiExterior'),mixed:window.t('uiMixed'),virtual:window.t('uiVirtual')},entity.kind||'interior')+
      optionalField('description',window.t('uiDescription'),entity.description,true)+
      options('time_of_day',window.t('uiTimeOfDay'),{'':window.t('uiUnspecified'),dawn:window.t('uiDawn'),day:window.t('uiDay'),dusk:window.t('uiDusk'),night:window.t('uiNight'),continuous:window.t('uiContinuous'),unspecified:window.t('uiUnspecified')},entity.time_of_day||'')+
      optionalField('weather',window.t('uiWeather'),entity.weather)+optionalField('lighting',window.t('uiLighting'),entity.lighting,true);
  }else if(collection==='props'){
    fields=field('name',window.t('uiPropName'),entity.name)+options('owner_character_id',window.t('uiOwner'),{'':window.t('uiUnspecified'),...characters},entity.owner_character_id||'')+
      optionalField('description',window.t('uiDescription'),entity.description,true)+optionalField('state',window.t('uiState'),entity.state)+optionalField('continuity_notes',window.t('uiContinuityNotes'),entity.continuity_notes,true);
  }else{
    fields=field('name',window.t('uiWardrobeName'),entity.name)+options('character_id',window.t('uiWornBy'),characters,entity.character_id||'')+
      optionalField('description',window.t('uiDescription'),entity.description,true)+optionalField('state',window.t('uiState'),entity.state)+optionalField('continuity_notes',window.t('uiContinuityNotes'),entity.continuity_notes,true);
  }
  fields+='<section class="bible-image-field"><label for="bibleImageFile">'+window.t('uiReferenceImage')+'</label><img id="bibleImagePreview" alt="'+window.t('uiReferenceImage')+'" '+(entity.image?'src="'+url()+'/'+esc(entity.image)+'"':'hidden')+'>'+
    '<input id="bibleImageFile" type="file" accept="image/png,image/jpeg,image/webp">'+
    (entity.image?'<label class="bible-remove-image"><input id="removeBibleImage" type="checkbox">'+window.t('uiRemoveOldReference')+'</label>':'')+'</section>';
  modal((key?window.t('uiEdit'):window.t('uiAdd'))+bibleDefinitions[collection].label+' · '+entity.id,fields,past?'':window.t('uiSaveData'),async()=>{
    const value={id:entity.id,name:val('name')};let upload=null;
    if(collection==='characters'){
      value.role=val('role');for(const k of ['age_range','personality','motivation','goal','conflict','arc','backstory','appearance','voice'])value[k]=val(k);
    }else if(collection==='locations'){
      value.kind=val('kind');for(const k of ['description','weather','lighting'])value[k]=val(k);if(val('time_of_day'))value.time_of_day=val('time_of_day');
    }else if(collection==='props'){
      for(const k of ['description','state','continuity_notes'])value[k]=val(k);if(val('owner_character_id'))value.owner_character_id=val('owner_character_id');
    }else{
      if(!val('character_id'))throw Error(window.t('uiAddCharacterFirst'));
      value.character_id=val('character_id');for(const k of ['description','state','continuity_notes'])value[k]=val(k);
    }
    if(entity.image&&!$('removeBibleImage')?.checked)value.image=entity.image;
    const file=$('bibleImageFile').files[0];
    if(file){if(file.size>22*1024*1024)throw Error(window.t('uiChooseImageTooLarge'));upload=await readUpload(file);}
    await mutate({op:'story_entity',collection,entity:value,new:!key,upload},v);
  });
  if(past){readonly();return;}
  $('bibleImageFile').onchange=()=>{const file=$('bibleImageFile').files[0],img=$('bibleImagePreview');if(img.src.startsWith('blob:'))URL.revokeObjectURL(img.src);img.hidden=!file&&!entity.image;if(!img.hidden)img.src=file?URL.createObjectURL(file):url()+'/'+entity.image;};
}
function continuityFindingText(item,field){
  const data={
    shot_without_scene:['uiSceneNoShotMessage','uiSceneNoShotAction'],scene_without_shots:['uiSceneEmptyMessage','uiSceneEmptyAction'],
    scene_without_location:['uiSceneLocationMessage','uiSceneLocationAction'],prop_owner_absent:['uiPropOwnerAbsentMessage','uiPropOwnerAbsentAction'],
    wardrobe_character_absent:['uiWardrobeAbsentMessage','uiWardrobeAbsentAction'],character_wardrobe_unspecified:['uiCharacterWardrobeMessage','uiCharacterWardrobeAction'],
    scene_shots_split:['uiSceneSplitMessage','uiSceneSplitAction'],prop_continuity_notes_missing:['uiPropNotesMissingMessage','uiPropNotesMissingAction'],
    scene_order_gaps:['uiSceneOrderGapsMessage','uiSceneOrderGapsAction']
  };
  const keys=data[item.code];if(!keys)return item[field];
  let value=window.t(keys[field==='message'?0:1]);
  const match=item.message.match(/(?:ฉาก|scene)\s+([A-Za-z0-9_-]+)/i);
  const scene=match?.[1]||'';
  const prop=item.message.match(/(?:พร็อพ|ชุด)\s+([A-Za-z0-9_-]+)/)?.[1]||'';
  const character=item.message.match(/ตัวละคร\s+([A-Za-z0-9_-]+)/)?.[1]||'';
  return value.replace('{scene}',scene).replace('{prop}',prop).replace('{wardrobe}',prop).replace('{character}',character);
}
async function continuityWorkspace(){
  try{
    const report=await api(url()+'/continuity'),counts=report.summary;
    const labels={error:window.t('uiNeedFix'),warning:window.t('uiShouldReview'),info:window.t('uiInfo')};
    const findings=report.findings.map(item=>'<article class="continuity-finding '+item.severity+'"><div class="continuity-head"><strong>'+esc(item.code)+'</strong><span>'+esc(labels[item.severity]||item.severity)+'</span></div><p>'+esc(continuityFindingText(item,'message'))+'</p><small>'+window.t('uiContinuityRecommendation')+': '+esc(continuityFindingText(item,'action'))+'</small><div class="continuity-paths">'+item.source_paths.map(path=>'<code>'+esc(path)+'</code>').join('')+'</div></article>').join('');
    modal(window.t('uiContinuityReview'),
      '<div class="continuity-stats"><div><strong>'+counts.total+'</strong><small>'+window.t('uiContinuityFindings')+'</small></div><div><strong>'+counts.error+'</strong><small>'+window.t('uiContinuityFix')+'</small></div><div><strong>'+counts.warning+'</strong><small>'+window.t('uiContinuityReviewLabel')+'</small></div><div><strong>'+counts.info+'</strong><small>'+window.t('uiContinuityInfo')+'</small></div></div>'+
      '<p class="note">'+window.t('uiContinuityReadOnly')+'</p>'+
      (findings||'<p class="continuity-clean">'+window.t('uiContinuityNone')+'</p>')+'<p class="continuity-foot">'+window.t('uiContinuitySourcePaths')+'</p>','',null);
  }catch(err){error(err);}
}
async function storyboardWorkspace(){
  const shots=event.plan.shots,scenes=[...(event.plan.story?.scenes||[])].sort((a,b)=>a.order-b.order);
  const groups=scenes.map(scene=>({id:scene.id,title:scene.id+' · '+scene.heading,shots:shots.map((shot,index)=>({shot,index})).filter(row=>row.shot.scene_id===scene.id)}));
  const unassigned=shots.map((shot,index)=>({shot,index})).filter(row=>!row.shot.scene_id);
  if(unassigned.length)groups.push({id:'',title:window.t('uiUnassignedScene'),shots:unassigned});
  let animaticState={ready:false,ffmpeg_available:false};
  try{animaticState=await api(url()+'/animatic');}catch(err){error(err);}
  const player=animaticState.ready?'<video class="animatic-preview" controls preload="metadata" src="'+url()+'/animatic/'+esc(animaticState.key)+'"></video><small class="continuity-foot">Revision '+esc(animaticState.revision_number)+' · '+animaticState.duration_seconds+' '+window.t('secondsUnit')+' · '+(animaticState.audio_attached?window.t('p6AudioAttached'):window.t('p6NoAudio'))+'</small>':'<p class="note">'+(animaticState.ffmpeg_available?window.t('uiAnimaticEmpty'):window.t('uiNoAnimaticFfmpeg'))+'</p>';
  const animaticPanel='<section class="animatic-panel"><h3>'+window.t('p6AnimaticPreview')+'</h3><p class="note">'+window.t('uiAnimaticDescription')+'</p>'+player+
    (past?'':'<div class="animatic-controls"><label for="animaticAspect">'+window.t('uiVideoAspect')+'</label><select id="animaticAspect"><option value="16:9">16:9 Landscape</option><option value="9:16">9:16 Vertical</option><option value="1:1">1:1 Square</option></select><label for="animaticAudio">'+window.t('uiAnimaticAudioOptional')+'</label><input id="animaticAudio" type="file" accept="audio/wav,audio/mpeg,audio/mp4,audio/aac,audio/ogg,.wav,.mp3,.m4a,.aac,.ogg"><button type="button" id="renderAnimatic" class="primary" '+(!animaticState.ffmpeg_available?'disabled':'')+'>'+window.t('uiCreateUpdateAnimatic')+'</button></div>')+
    '<small class="continuity-foot">'+window.t('uiAnimaticRenderInclude')+'</small></section>';
  const content=groups.map(group=>'<section class="storyboard-group"><h3>'+esc(group.title)+'</h3>'+
    (group.shots.map(({shot,index})=>'<article class="frame-row"><div class="frame-thumb">'+(shot.image?'<img src="'+url()+'/'+esc(shot.image)+'" alt="">':'<span>'+window.t('p6NoFrame')+'</span>')+'</div><div class="frame-copy"><strong>'+esc(shot.id)+' · '+esc(shot.title)+'</strong><small>'+shot.seconds+' '+window.t('secondsUnit')+' · '+esc(shot.aspect)+'</small><p>'+esc(shot.storyboard_note||shot.action)+'</p></div><div class="frame-order"><button type="button" data-frame-move="'+esc(shot.id)+'" data-target="'+(index-1)+'" '+(index===0||past?'disabled':'')+' aria-label="'+window.t('uiMoveUp')+'">↑</button><button type="button" data-frame-move="'+esc(shot.id)+'" data-target="'+(index+1)+'" '+(index===shots.length-1||past?'disabled':'')+' aria-label="'+window.t('uiMoveDown')+'">↓</button></div></article>').join('')||'<p class="note" data-i18n="uiNoFrames">ยังไม่มีเฟรมในฉากนี้</p>')+'</section>').join('');
  modal(window.t('uiStoryboard'),animaticPanel+'<p class="note">'+window.t('uiFrameOrderDescription')+'</p>'+(content||'<p class="note">'+window.t('uiAddSceneShotBeforeStoryboard')+'</p>'),'',null);
  $('editor').classList.add('wide');
  $('fields').onclick=async e=>{
    const button=e.target.closest('[data-frame-move]');
    if(button&&!button.disabled){
      try{await mutate({op:'reorder_shot',id:button.dataset.frameMove,index:Number(button.dataset.target)},live);storyboardWorkspace();}catch(err){error(err);}
      return;
    }
    if(e.target.closest('#renderAnimatic')){
      const renderButton=$('renderAnimatic'),file=$('animaticAudio').files[0];
      if(file&&file.size>20*1024*1024){error(Error(window.t('uiScratchAudioLimit')));return;}
      renderButton.disabled=true;renderButton.textContent=window.t('buildingAnimatic');
      try{
        const result=await api(url()+'/animatic',{version:live,aspect:$('animaticAspect').value,
          audio:file?await readUpload(file):null,audio_name:file?file.name:''});
        await select(id);
        await storyboardWorkspace();
        message(result.stale?window.t('uiAnimaticStaleRevision'):window.t('uiAnimaticDone'));
      }catch(err){error(err);renderButton.disabled=false;renderButton.textContent=window.t('buildAnimatic');}
    }
  };
}
const proposalTargets={
  'story.logline':'Logline','story.synopsis':'Synopsis','story.genre':'Genre','story.target_audience':'Target Audience','story.premise':'Premise','story.central_conflict':'Central Conflict','story.stakes':'Stakes',
  'story.themes':'Themes (JSON array)','story.acts':'Acts (JSON array)',
  'story.beats':'Beats (JSON array)','story.characters':'Characters (JSON array)',
  'story.locations':'Locations (JSON array)','story.props':'Props (JSON array)',
  'story.wardrobe':'Wardrobe (JSON array)','story.scenes':'Scenes (JSON array)',
  'script':'Screenplay / Fountain text'
};
function proposalCurrent(target){
  if(target==='script')return event.script;
  const field=target.split('.')[1],story=event.plan.story||{};
  return ['logline','synopsis','genre','target_audience','premise','central_conflict','stakes'].includes(field)?(story[field]||''):(story[field]||[]);
}
function storyAssistantWorkspace(){
  Promise.all([api(url()+'/proposals'),api(url()+'/assistant/status')]).then(([rows,provider])=>{
    const status={pending:window.t('pending'),approved:window.t('uiAssistantStatusApproved'),rejected:window.t('uiReject')};
    const providerPanel=provider.configured?'<div class="provider-ready"><strong>'+window.t('uiAiProviderReady')+'</strong><small>'+esc(provider.provider)+' · '+esc(provider.model)+' · '+esc(provider.endpoint_host)+'</small><button type="button" id="generateStoryWithAI">'+window.t('uiAssistantGenerate')+'</button></div>':'<p class="note">'+window.t('uiProviderNotConfiguredNote')+'</p>';
    const content='<p class="note">'+window.t('uiProposalSafetyNote')+'</p>'+providerPanel+
      '<button type="button" class="primary" id="newStoryProposal">'+window.t('uiAssistantNewProposal')+'</button>'+
      (rows.length?rows.map(row=>'<button type="button" class="proposal-row" data-proposal="'+esc(row.id)+'"><span><strong>'+esc(row.title)+'</strong><small>'+esc(row.source)+' · '+esc(new Date(row.created_at).toLocaleString(window.getLocale()==='en'?'en-US':'th-TH'))+'</small></span><span class="proposal-status" data-status="'+esc(row.status)+'">'+esc(status[row.status]||row.status)+'</span><small>'+row.patches.length+' patch</small></button>').join(''):'<p class="continuity-clean">'+window.t('uiAssistantProposalEmpty')+'</p>')+
      '<p class="continuity-foot">'+window.t('uiProposalAuditSaved')+'</p>';
    modal(window.t('uiAssistant'),content,'',null);
    $('editor').classList.add('wide');
    $('fields').onclick=e=>{
      if(e.target.closest('#newStoryProposal')){storyProposalForm();return;}
      if(e.target.closest('#generateStoryWithAI')){storyAIGenerateForm(provider);return;}
      const pid=e.target.closest('[data-proposal]')?.dataset.proposal;
      if(pid)storyProposalDetail(pid);
    };
  }).catch(error);
}
function storyAIGenerateForm(provider){
  const opts=Object.entries(proposalTargets).map(([key,label])=>'<option value="'+esc(key)+'">'+esc(label)+'</option>').join('');
  modal(window.t('p6CreateAiProposal'),'<p class="note">'+window.t('p6AiProposalInfo')+' '+esc(provider.endpoint_host)+' · '+esc(provider.model)+' '+window.t('p6NoWriteUntilApproved')+'</p>'+
    '<label for="aiProposalTarget">'+window.t('p6TargetToDevelop')+'</label><select id="aiProposalTarget">'+opts+'</select>'+optionalField('aiProposalInstructions',window.t('uiExtraInstructions'),'',true),
    window.t('uiCreateProposalReview'),async()=>{
      const proposal=await api(url()+'/assistant/generate',{target:$('aiProposalTarget').value,instructions:$('f-aiProposalInstructions').value});
      message(window.t('p6ProposalCreated')+' '+proposal.id+' · '+window.t('p6NoWriteUntilApproved'));
    });
}
function storyProposalForm(){
  const target='story.logline';
  const opts=Object.entries(proposalTargets).map(([key,label])=>'<option value="'+esc(key)+'">'+esc(label)+'</option>').join('');
  const current=JSON.stringify(proposalCurrent(target),null,2);
  const content='<p class="note">'+window.t('p6ProposalCompareNote')+'</p>'+
    field('proposalTitle',window.t('uiProposalName'),window.t('uiAdjustLogline'))+
    field('proposalRationale',window.t('uiRationale'),'',true)+
    '<label for="proposalTarget">'+window.t('p6StoryProposalTarget')+'</label><select id="proposalTarget">'+opts+'</select>'+
    '<label for="proposalCurrent">'+window.t('uiCurrentReadOnly')+'</label><textarea id="proposalCurrent" disabled>'+esc(current)+'</textarea>'+
    '<label for="proposalValue">'+window.t('uiProposedValue')+'</label><textarea id="proposalValue" required placeholder="'+window.t('p6ProposalValuePlaceholder')+'"></textarea>'+
    '<button type="button" id="copyStoryPrompt">'+window.t('uiAssistantCopyPrompt')+'</button><textarea id="storyPromptFallback" hidden readonly></textarea>'+
    '<p class="continuity-foot">'+window.t('uiArrayJsonHint')+'</p>';
  modal(window.t('p6CreateStoryProposal'),content,window.t('uiSaveProposalNoChange'),async()=>{
    const selected=$('proposalTarget').value;
    let value=$('proposalValue').value;
    if(!value.trim())throw Error(window.t('uiEnterProposal'));
    if(!['script','story.logline','story.synopsis','story.genre','story.target_audience','story.premise','story.central_conflict','story.stakes'].includes(selected)){
      try{value=JSON.parse(value);}catch(_){throw Error(window.t('uiInvalidJson'));}
    }
    await api(url()+'/proposals',{version:live,title:$('f-proposalTitle').value,
      rationale:$('f-proposalRationale').value,source:'external-ai',patches:[{target:selected,value}]});
    message(window.t('uiProposalSaved'));
  });
  $('proposalTarget').onchange=()=>{
    const selected=$('proposalTarget').value;
    $('proposalCurrent').value=JSON.stringify(proposalCurrent(selected),null,2);
    $('proposalValue').value='';
  };
  $('copyStoryPrompt').onclick=async()=>{
    const selected=$('proposalTarget').value;
    const prompt='คุณเป็นผู้ช่วยพัฒนาบทภาพยนตร์ โปรดเสนอการปรับปรุงเฉพาะ '+selected+' โดยรักษาข้อเท็จจริงและความต่อเนื่องของเรื่อง ห้ามสมมติว่ามีการบันทึกข้อมูลแล้ว\n\nข้อมูลปัจจุบัน:\n'+JSON.stringify(proposalCurrent(selected),null,2)+'\n\nส่งกลับเฉพาะค่าที่เสนอใหม่เท่านั้น ไม่ต้องมี JSON wrapper หรือคำอธิบาย หาก target เป็น Array ให้ส่ง JSON array ที่ถูกต้อง ห้ามเปลี่ยน target อื่น';
    try{await navigator.clipboard.writeText(prompt);$('copyStoryPrompt').textContent=window.t('copyPromptDone');}
    catch(_){$('storyPromptFallback').hidden=false;$('storyPromptFallback').value=prompt;$('storyPromptFallback').focus();$('storyPromptFallback').select();$('copyStoryPrompt').textContent=window.t('selectPromptCopy');}
  };
}
async function storyProposalDetail(pid){
  try{
    const data=await api(url()+'/proposals/'+pid),p=data.proposal;
    const states={pending:window.t('pending'),approved:window.t('uiAssistantStatusApproved'),rejected:window.t('uiReject')};
    const patches=p.patches.map((patch,i)=>'<section class="proposal-diff"><strong>'+esc(proposalTargets[patch.target]||patch.target)+'</strong><div><small>'+window.t('p6Before')+'</small><pre>'+esc(JSON.stringify(patch.before,null,2))+'</pre></div><div><small>'+window.t('uiProposedValue')+'</small><pre>'+esc(JSON.stringify(patch.after,null,2))+'</pre></div></section>').join('');
    const audit=data.audit.map(row=>'<li><strong>'+esc(row.action)+'</strong><small>'+esc(new Date(row.time).toLocaleString(window.getLocale()==='en'?'en-US':'th-TH'))+' · '+esc(row.actor)+'</small></li>').join('');
    const actions=p.status==='pending'?'<button type="button" class="primary" id="approveStoryProposal">'+window.t('uiApproveAndWrite')+'</button><label for="proposalRejectReason">'+window.t('uiAssistantRejectReason')+'</label><input id="proposalRejectReason" placeholder="'+window.t('p6RejectReasonPlaceholder')+'"><button type="button" id="rejectStoryProposal">'+window.t('uiRejectProposal')+'</button>':'<p class="note">'+window.t('uiAssistantProposalState')+' '+esc(states[p.status]||p.status)+'</p>';
    modal(p.title,'<p>'+esc(p.rationale)+'</p><p class="note">'+window.t('uiAssistantRevisionRef')+' '+esc(p.base_revision_number)+' · '+esc(p.base_revision)+'</p>'+patches+actions+'<h3>'+window.t('uiAuditTrail')+'</h3><ol class="proposal-audit">'+audit+'</ol>','',null);
    $('editor').classList.add('wide');
    $('fields').onclick=async e=>{
      if(e.target.closest('#approveStoryProposal')){
        try{await api(url()+'/proposals/'+pid+'/approve',{version:live});$('editor').close();await select(id);message(window.t('uiProposalApproved'));}
        catch(err){error(err);}
      }else if(e.target.closest('#rejectStoryProposal')){
        try{await api(url()+'/proposals/'+pid+'/reject',{reason:$('proposalRejectReason').value});$('editor').close();message(window.t('uiProposalRejected'));}
        catch(err){error(err);}
      }
    };
  }catch(err){error(err);}
}
$('storyAssistant').onclick=storyAssistantWorkspace;
function exportWorkspace(){
  const revision=event.review.revision,number=event.number;
  modal(window.t('uiExportProject'),'<p class="note">'+window.t('uiProjectFileCount')+' · Revision '+esc(revision)+' · History #'+number+'</p>'+
    '<div class="export-option"><strong>Screenplay PDF</strong><small>'+window.t('uiExportScreenplayText')+'</small><a href="'+url()+'/export/screenplay.pdf">'+window.t('uiDownloadPdf')+'</a></div>'+
    '<div class="export-option"><strong>Storyboard PDF</strong><small>'+window.t('uiExportStoryboardText')+'</small><a href="'+url()+'/export/storyboard.pdf">'+window.t('uiDownloadPdf')+'</a></div>'+
    '<div class="export-option"><strong>Scene Breakdown CSV</strong><small>'+window.t('uiExportSceneCsvText')+'</small><a href="'+url()+'/export/scenes.csv">'+window.t('uiDownloadCsv')+'</a></div>'+
    '<div class="export-option"><strong>Storyboard CSV</strong><small>'+window.t('uiExportStoryboardCsvText')+'</small><a href="'+url()+'/export/storyboard.csv">'+window.t('uiDownloadCsv')+'</a></div>'+
    '<div class="export-option"><strong>Portable Production Package</strong><small>'+window.t('uiExportPackageText')+'</small><a href="'+url()+'/export/package.zip">'+window.t('uiDownloadZip')+'</a></div>'+
    '<p class="continuity-foot">'+window.t('uiExportReadOnlyNote')+'</p>','',null);
}
async function agentReviewWorkspace(){
  try{
    const data=await api(url()+'/agents');
    const status={pending:window.t('uiAgentRunPending'),running:window.t('uiAgentRunning'),completed:window.t('uiAgentCompleted'),failed:window.t('uiAgentFailed'),cancelled:window.t('uiCancel'),stale:window.t('uiAgentStale')};
    const rows=(data.tasks||[]).map(t=>'<article class="continuity-finding"><div class="continuity-head"><strong>'+esc(t.role)+'</strong><span>'+esc(status[t.status]||t.status)+'</span></div><small>'+esc(t.task_id)+' · '+esc(new Date(t.created_at*1000).toLocaleString(window.getLocale()==='en'?'en-US':'th-TH'))+'</small>'+
      (t.report?'<p>'+window.t('uiAgentTaskFindings')+' '+t.report.findings.length+' '+window.t('uiAgentTaskItems')+' · SHA-256 '+esc((t.report_sha256||'').slice(0,16))+'…</p>'+t.report.findings.map(f=>'<p><b>'+esc(f.severity.toUpperCase())+' · '+esc(f.code)+'</b> — '+esc(f.message)+'</p>').join(''):'')+
      (t.status==='pending'?'<button type="button" data-agent-run="'+esc(t.task_id)+'">'+window.t('uiAgentTaskRun')+'</button> <button type="button" data-agent-cancel="'+esc(t.task_id)+'">'+window.t('uiAgentTaskCancel')+'</button>':'')+
      (t.status==='completed'&&!t.reviewed_at?'<button type="button" data-agent-review="'+esc(t.task_id)+'">'+window.t('uiAgentReviewAcknowledged')+'</button>':t.reviewed_at?'<small>'+window.t('uiAgentTaskReviewed')+' · '+esc(t.review_note||window.t('uiAgentTaskNoNote'))+'</small>':'' )+'</article>').join('');
    modal('AI Director · Agent QC',
      '<p class="note">'+window.t('uiAgentDescription')+'</p>'+
      '<div class="tool-group"><button type="button" data-agent-create="continuity_reviewer">'+window.t('uiAgentContinuityTaskButton')+'</button><button type="button" data-agent-create="media_qc">'+window.t('uiAgentMediaTaskButton')+'</button></div>'+
      (rows||'<p class="continuity-clean" data-i18n="uiAgentTasksEmpty">ยังไม่มี Agent Task ในโปรเจกต์นี้</p>')+
      '<h3>'+window.t('uiAuditTrail')+'</h3><div class="continuity-paths">'+(data.audit||[]).map(a=>'<p><code>#'+a.seq+' '+esc(a.event.type)+' · '+(a.valid?window.t('uiAuditHashValid'):window.t('p6HashInvalid'))+'</code></p>').join('')+'</div>', '', null);
    $('fields').onclick=async e=>{
      const create=e.target.closest('[data-agent-create]')?.dataset.agentCreate;
      const run=e.target.closest('[data-agent-run]')?.dataset.agentRun;
      const cancel=e.target.closest('[data-agent-cancel]')?.dataset.agentCancel;
      const review=e.target.closest('[data-agent-review]')?.dataset.agentReview;
      try{
        if(create){const task=await api(url()+'/agents',{role:create});await api(url()+'/agents/'+task.task_id+'/run',{});}
        else if(run)await api(url()+'/agents/'+run+'/run',{});
        else if(cancel)await api(url()+'/agents/'+cancel+'/cancel',{});
        else if(review)await api(url()+'/agents/'+review+'/review',{note:window.t('uiAgentReviewNote')});
        else return;
        $('editor').close();agentReviewWorkspace();
      }catch(err){error(err);}
    };
  }catch(err){error(err);}
}
$('agentReview').onclick=agentReviewWorkspace;
$('script').onclick=()=>scriptForm();$('story').onclick=()=>storyWorkspace();$('bible').onclick=()=>bibleWorkspace();$('continuity').onclick=()=>continuityWorkspace();$('storyboard').onclick=()=>storyboardWorkspace();$('export').onclick=()=>exportWorkspace();$('screenplay').onclick=()=>screenplayWorkspace();$('add').onclick=()=>shotForm(null);
$('review').onclick=()=>{
  const v=live; modal(window.t('renderReview'),'<p>'+esc(event.plan.title)+' · '+event.plan.shots.length+' '+window.t('shots')+'</p>'+
  (event.review.note?'<p class="note">'+esc(event.review.note)+'</p>':'')+
  '<label for="note">'+window.t('p6ReviewNotes')+'</label><textarea id="note"></textarea>',window.t('acceptPlan'),()=>mutate({op:'approve'},v));
  const b=document.createElement('button');b.type='button';b.textContent=window.t('requestChanges');b.onclick=async()=>{try{await mutate({op:'changes',note:$('note').value},v);$('editor').close();}catch(e){error(e);}};
  $('formActions').prepend(b);
};
$('history').onclick=async()=>{
  try{const rows=await api(url()+'/history');const authors={user:window.t('uiUser'),agent:'Agent',file:window.t('uiProjectFile')};
  modal(window.t('uiHistory'),rows.map(r=>'<button class="histrow" type="button" data-rev="'+r.number+'"><strong>'+window.t('version')+' '+r.number+' · '+esc(r.action)+'</strong><small>'+esc(authors[r.author]||r.author)+' · '+esc(new Date(r.time).toLocaleString(window.getLocale()==='en'?'en-US':'th-TH'))+'</small></button>').join(''),'',null);
  $('fields').onclick=async e=>{const n=e.target.closest('[data-rev]')?.dataset.rev;if(!n)return;
    try{event=await api(url()+'/history/'+n);past=true;$('editor').close();render();}catch(err){error(err);}};
  }catch(e){error(e);}
};
$('back').onclick=()=>select(id).catch(error);
$('restore').onclick=()=>{const old=event.number, v=live;modal(window.t('p6RestoreRevision')+' '+old,'<p>'+window.t('p6RestoreRevisionDescription')+'</p>',window.t('uiRestoreVersion'),()=>mutate({op:'restore',number:old},v));};
$('agent').onclick=()=>{
  modal(window.t('uiAgentCollaboration'),'<p>'+window.t('p6AgentCollaborationDescription')+'</p>'+
    '<label for="agentpath">'+window.t('p6ProjectFolderLabel')+'</label><input id="agentpath" readonly value="'+esc(id)+'">'+
    '<p class="note">'+window.t('uiAgentInstructionsLabel')+'</p>','',null);
};
pane.addEventListener('wheel',e=>{
  e.preventDefault();
  if(dragging||$('world').classList.contains('wiring'))return;
  const rect=pane.getBoundingClientRect();
  const unit=e.deltaMode===1?16:e.deltaMode===2?pane.clientHeight:1;
  zoomAt(zoom*Math.exp(-Math.max(-300,Math.min(300,e.deltaY*unit))*.002),
    e.clientX-rect.left,e.clientY-rect.top);
},{passive:false});
const pointers=new Map();
pane.addEventListener('pointerdown',e=>{
  const onCard=e.target.closest('.card,.wire-hit');
  if(e.button!==1 && (e.button!==0 || (onCard && !(e.pointerType==='touch' && pointers.size))))return;
  if(pointers.size>=2 || dragging)return;
  e.preventDefault();e.stopPropagation();
  pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
  pane.setPointerCapture(e.pointerId);pane.classList.add('panning');
},true);
pane.addEventListener('pointermove',e=>{
  const old=pointers.get(e.pointerId);if(!old)return;
  const other=Array.from(pointers).find(([key])=>key!==e.pointerId)?.[1];
  if(other){
    const rect=pane.getBoundingClientRect();
    const before=Math.hypot(old.x-other.x,old.y-other.y);
    const after=Math.hypot(e.clientX-other.x,e.clientY-other.y);
    if(before>1 && after>1)zoomAt(zoom*after/before,(old.x+other.x)/2-rect.left,(old.y+other.y)/2-rect.top);
  }
  const count=pointers.size;
  view.x+=(e.clientX-old.x)/count;view.y+=(e.clientY-old.y)/count;
  pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
  paintView();
});
function endPan(e){
  pointers.delete(e.pointerId);
  if(!pointers.size)pane.classList.remove('panning');
}
for(const type of ['pointerup','pointercancel','lostpointercapture'])pane.addEventListener(type,endPan);
let paneWidth=0,paneHeight=0;
new ResizeObserver(()=>{
  const width=pane.clientWidth,height=pane.clientHeight;
  if(width && height && paneWidth && paneHeight && id && event){
    view.x+=(width-paneWidth)/2;view.y+=(height-paneHeight)/2;paintView();
  }
  paneWidth=width;paneHeight=height;
}).observe(pane);
let polling=false;
setInterval(async()=>{
  if(!id||dragging||saving||polling)return;polling=true;
  try{const key=id, head=await api(url()+'/head');if(key!==id)return;
    if(head.number!==live){if($('editor').open||past){message(window.t('uiBoardUpdated'));}
    else await select(key);}
  }catch(e){message(window.t('uiBoardReconnect'));}finally{polling=false;}
},2000);
openHash().catch(error);

// Skip links move focus without changing the project hash handled by openHash().
document.querySelectorAll('.skip-link').forEach(link => {
  link.addEventListener('click', event => {
    const target = document.querySelector(link.getAttribute('href'));
    if (!target) return;
    event.preventDefault();
    target.focus({preventScroll:false});
  });
});
