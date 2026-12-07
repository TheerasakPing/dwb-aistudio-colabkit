'use strict';
const $ = id => document.getElementById(id);

// Skip links must not mutate location.hash: the hash is the active project route.
document.querySelectorAll('.skip-link').forEach(link => {
  link.addEventListener('click', event => {
    const targetId = link.getAttribute('href')?.slice(1);
    const target = targetId && document.getElementById(targetId);
    if (!target) return;
    event.preventDefault();
    target.focus({ preventScroll: true });
    target.scrollIntoView({ block: 'start', behavior: 'auto' });
  });
});
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const labels = {pending:'pending',approved:'approved',changes:'changes'};
const roles = {character_reference:'ชีตตัวละคร',first_frame:'เฟรมเริ่มต้น'};
const refRoles={...roles,location:'สถานที่',wardrobe:'ชุดที่ใช้ในฉาก',prop:'พร็อพ'};
let id='', event=null, live=0, past=false, zoom=1, dragging=false, saving=false, submit=null;
const url = () => '/api/boards/'+id.split('/').map(encodeURIComponent).join('/');
async function api(path, body) {
  const r = await fetch(path, body===undefined ? {} : {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const data=await r.json(); if(!r.ok) throw Error(data.error || 'เปิดข้อมูลไม่ได้'); return data;
}
function message(s=''){ $('message').textContent=s; if(window.getLocale?.()==='en') window.localizeUiFragment?.($('message')); $('message').hidden=!s; }
function error(e){const text=window.localizeError?.(e.message)||e.message;if($('editor').open){$('error').textContent=text;window.localizeUiFragment?.($('error'));}else if(document.body.classList.contains('at-home')){$('catalogMessage').textContent=text;window.localizeUiFragment?.($('catalogMessage'));}else message(text);}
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
  document.title=window.t('homeTitle')+' · DWB Colab Kit';
  await loadCatalog();
}
window.addEventListener('hashchange',()=>openHash().catch(error));
window.addEventListener('localechange', () => { if (event) document.title = event.plan.title + ' · DWB Colab Kit'; else document.title = window.t('homeTitle')+' · DWB Colab Kit'; if ($('editor').open) window.localizeUiFragment?.($('editor')); });
function coords(key,i){return event.plan.layout?.[key] || (key==='@script'?[26,28]:[350+(i%3)*372,28+Math.floor(i/3)*625]);}
function card(key,i,content,heading,cls=''){
  const [x,y]=coords(key,i);
  return '<article class="card '+cls+'" data-key="'+esc(key)+'" style="left:'+x+'px;top:'+y+'px"><div class="handle"><span>'+esc(heading)+'</span><span aria-hidden="true">⠿</span></div>'+content+'</article>';
}
const view = {x:0,y:0};
const pane = $('canvas');
function paintView(){
  $('world').style.transform='translate('+view.x+'px,'+view.y+'px) scale('+zoom+')';
  const spacing=18*zoom*Math.pow(2,Math.ceil(Math.log2(0.75/zoom)));
  pane.style.backgroundSize=spacing+'px '+spacing+'px';
  pane.style.backgroundPosition=view.x+'px '+view.y+'px';
  $('scale').textContent=Math.round(zoom*100)+'%';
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
  $('title').textContent=plan.title; $('status').textContent=window.t(labels[review.status]||review.status); $('status').dataset.state=review.status;
  const total=plan.shots.reduce((t,s)=>t+s.seconds,0);
  $('meta').textContent=plan.shots.length+' '+window.t('shots')+' · '+total+' '+window.t('secondsUnit')+' · '+window.t('version')+' '+number;
  let at=0;
  $('sequence').hidden=!plan.shots.length; $('connections').hidden=!plan.shots.length;
  $('shotCount').textContent=plan.shots.length;
  $('sequence').innerHTML=plan.shots.map(s=>{
    const start=at;at+=s.seconds;
    const pic=shotPicture(event.raw[s.id]);
    return '<button data-jump="'+esc(s.id)+'">'+(pic?'<img src="'+esc(thumbUrl(pic))+'" alt="">':'<i></i>')+
      '<span><small>'+esc(s.scene_id||'ยังไม่ผูกฉาก')+' · '+esc(s.id)+' · '+start+'–'+at+' วิ</small><strong>'+esc(s.title)+'</strong></span></button>';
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
  const header='<tr><th>ภาพที่ใช้</th>'+shots.map(s=>'<th>'+openShot(s)+'</th>').join('')+'</tr>';
  const first=s=>s.role==='first_frame'?s.image:(s.references||[]).find(r=>r.role==='first_frame')?.image;
  const openings='<tr><th>First Frame</th>'+shots.map(s=>'<td>'+(first(s)?'<button data-jump="'+esc(s.id)+'" type="button"><img src="'+url()+'/'+esc(first(s))+'" alt="First Frame '+esc(s.id)+'"></button>':'—')+'</td>').join('')+'</tr>';
  const rows=[...refs.values()].filter(r=>r.role!=='first_frame').map(r=>'<tr><th><button type="button" data-ref="'+esc(r.image)+'"><img src="'+url()+'/'+esc(r.image)+'" alt="">'+esc(r.label)+'<small>'+esc(refRoles[r.role])+'</small></button></th>'+
    shots.map(s=>'<td>'+(r.shots.has(s.id)?'<button class="bound" type="button" data-jump="'+esc(s.id)+'" aria-label="'+esc(r.label+' ใช้ใน '+s.id)+'">●</button>':'—')+'</td>').join('')+'</tr>').join('');
  modal('ภาพบนกระดานกับช็อต','<div class="refmatrix"><table><thead>'+header+'</thead><tbody>'+openings+rows+'</tbody></table></div>','',null);
  $('editor').classList.add('wide');
  $('fields').onclick=e=>{const r=e.target.closest('[data-ref]')?.dataset.ref,k=e.target.closest('[data-jump]')?.dataset.jump;
    if(r)photoUses(r);else if(k){$('editor').close();jump(k);shotForm(k);}
  };
};
function photoUses(path){
  const uses=event.plan.shots.filter(s=>s.image===path||[...(s.references||[]),...(s.context||[])].some(r=>r.image===path));
  const ref=Object.values(event.graph.nodes).find(r=>r.image===path);
  const label=ref?.label||'ภาพของช็อต';
  modal(label,'<div class="photo-wrap"><img class="fullref" src="'+url()+'/'+esc(path)+'" alt="'+esc(label)+'">'+expandPhotoButton(path,label)+'</div><h3>ใช้ในช็อต</h3>'+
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
  lightbox.showModal();window.localizeUiFragment?.(lightbox);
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
  $('dialogTitle').textContent=title;$('fields').innerHTML=fields;$('error').textContent='';
  $('formActions').innerHTML=action?'<button class="primary" type="submit">'+esc(action)+'</button>':'';
  window.localizeUiFragment?.($('dialogTitle'));
  window.localizeUiFragment?.($('fields'));
  window.localizeUiFragment?.($('formActions'));
  const editor=$('editor'),wasOpen=editor.open;
  submit=handler;if(!wasOpen)editor.showModal();
  const focusTarget=$('fields').querySelector('input:not([disabled]),select:not([disabled]),textarea:not([disabled]),button:not([disabled]),a[href],[tabindex]:not([tabindex="-1"])')||$('close');
  requestAnimationFrame(()=>{if(editor.open&&focusTarget.isConnected)focusTarget.focus({preventScroll:true});});
}
$('close').onclick=()=>$('editor').close();

async function openAssetBrowser(){
  const snapshot=live;
  const registry=await api(url()+'/assets');
  if(snapshot!==live)return;
  const statusLabels={referenced:'มีการใช้งาน',orphaned:'ยังไม่ถูกใช้งาน',missing:'ไฟล์หาย',hash_mismatch:'Hash ไม่ตรง',unreadable:'อ่านไม่ได้'};
  const roleLabels={character_reference:'ตัวละคร',first_frame:'First Frame',location:'สถานที่',wardrobe:'เครื่องแต่งกาย',prop:'พร็อพ'};
  const summary=registry.summary||{};
  const header='<div class="asset-browser-head"><div class="asset-browser-stats"><span>ไฟล์ '+Number(summary.files||0)+'</span><span>อ้างอิง '+Number(summary.referenced||0)+'</span><span>Orphan '+Number(summary.orphaned||0)+'</span><span>ปัญหา '+(Number(summary.missing||0)+Number(summary.hash_mismatch||0)+Number(summary.invalid_names||0))+'</span></div>'+
    '<div class="asset-browser-filters"><input id="assetSearch" type="search" placeholder="ค้นหาชื่อ, ไฟล์ หรือ SHA-256" aria-label="ค้นหาคลังภาพ"><select id="assetStatus" aria-label="กรองสถานะ"><option value="all">ทุกสถานะ</option><option value="referenced">มีการใช้งาน</option><option value="orphaned">ยังไม่ถูกใช้งาน</option><option value="missing">ไฟล์หาย</option><option value="hash_mismatch">Hash ไม่ตรง</option></select></div></div>';
  const rows=(registry.entries||[]).map((item,index)=>{
    const label=(item.labels||[]).join(' · ')||item.path.split('/').pop();
    const roles=(item.roles||[]).map(role=>roleLabels[role]||role).join(' · ');
    const uses=(item.uses||[]).map(use=>use.shot_id+' · '+use.shot_title+' ('+(use.kind==='context'?'Context':'Input')+')');
    const searchable=[item.path,label,roles,item.sha256,...uses].join(' ').toLowerCase();
    const preview=item.exists?'<button type="button" class="asset-browser-preview" data-asset-preview="'+esc(item.path)+'" data-asset-label="'+esc(label)+'"><img loading="lazy" src="'+url()+'/cover/'+encodeURIComponent(item.path.split('/').pop())+'" alt="'+esc(label)+'"></button>':'<div class="asset-browser-missing">ไม่มีไฟล์</div>';
    return '<article class="asset-browser-item" data-status="'+esc(item.status)+'" data-search="'+esc(searchable)+'">'+preview+'<div class="asset-browser-info"><strong>'+esc(label)+'</strong><small>'+esc(item.path)+'</small><div class="asset-browser-tags"><span>'+esc(statusLabels[item.status]||item.status)+'</span>'+(roles?'<span>'+esc(roles)+'</span>':'')+'</div><small>'+Number(item.size_bytes||0).toLocaleString('th-TH')+' bytes · '+esc((item.extension||'').toUpperCase()||'—')+'</small>'+(item.sha256?'<code>'+esc(item.sha256)+'</code>':'')+(uses.length?'<small>ใช้ใน: '+esc(uses.join(', '))+'</small>':'<small>ยังไม่มีการอ้างอิงในช็อต</small>')+'</div></article>';
  }).join('');
  const content=header+'<div id="assetBrowserList" class="asset-browser-list">'+(rows||'<p class="note">โปรเจกต์นี้ยังไม่มี Asset</p>')+'</div><p id="assetBrowserEmpty" class="note" hidden>ไม่พบภาพที่ตรงกับตัวกรอง</p><p class="note">คลังนี้อ่านจาก Asset Registry จริง ไม่แก้ไขหรือลบไฟล์อัตโนมัติ · '+(registry.ok?'ตรวจสอบโครงสร้างโปรเจกต์ผ่าน':'พบปัญหาความสมบูรณ์ของ Asset โปรดตรวจสถานะรายไฟล์')+'</p>';
  modal('คลังภาพ · Asset Browser',content,'',null);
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
    if(preview){$('photoTitle').textContent=preview.dataset.assetLabel;$('lightboxImage').alt=preview.dataset.assetLabel;$('lightboxImage').src=url()+'/'+preview.dataset.assetPreview;setPhotoScale(false);lightbox.showModal();window.localizeUiFragment?.(lightbox);}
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
  modal(create?'สร้างโปรเจกต์':'บทของโปรเจกต์',field('title','ชื่อโปรเจกต์',create?'':event.plan.title)+field('script',create?'บทหรือเรื่องย่อ (เพิ่มภายหลังได้)':'บท',create?'':event.script,true),
    create?'สร้างกระดาน':past?'':'บันทึกบท',async()=>{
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
function readUpload(file){return new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(String(r.result).split(',')[1]);r.onerror=()=>reject(Error('อ่านรูปไม่ได้'));r.readAsDataURL(file);});}
function shotForm(key){
  const s=event.plan.shots.find(row=>row.id===key)||{id:nextId(),seconds:5,aspect:'16:9',role:'character_reference'};
  const v=live, assets=Object.fromEntries(Object.values(event.graph.nodes).map(ref=>[ref.image,ref.label]));
  for(const row of event.plan.shots){
    assets[row.image]=roles[row.role]+' · '+row.id;
    for(const ref of row.references||[]) assets[ref.image]=ref.label;
  }
  const structured=s.prompt_format==='structured_v1'?s.prompt||{}:{positive:s.action||'',negative:'',camera:s.camera||'',motion:'',dialogue:'',sound:s.sound||''};
  const preview='<img id="imgpreview" class="preview" '+(s.image?'src="'+url()+'/'+esc(s.image)+'"':'hidden')+' alt="ภาพของช็อต">';
  const scenes=event.plan.story?.scenes||[];
  const sceneChoices={'':'ไม่ผูกกับฉาก',...Object.fromEntries(scenes.map(scene=>[scene.id,scene.id+' · '+scene.heading]))};
  modal((key?'ช็อต ':'เพิ่มช็อต ')+s.id,
    field('title','ชื่อช็อต',s.title)+options('scene_id','ฉากที่สังกัด',sceneChoices,s.scene_id||'')+preview+options('image','ภาพบนกระดาน',{'':'เลือกภาพ',...assets},s.image)+
    (past?'':'<label for="upload">นำเข้าภาพจากเครื่อง</label><input id="upload" type="file" accept="image/png,image/jpeg,image/webp">')+
    options('role','บทบาทภาพหลัก',refRoles,s.role)+'<section class="refbox"><h3>ภาพแนบของช็อต</h3><div id="refs"></div>'+(past?'':'<button id="addref" type="button">＋ แนบภาพ</button>')+'</section>'+'<section class="prompt-builder"><h3>Prompt Builder · H3</h3>'+field('prompt_positive','Positive Prompt',structured.positive,true)+field('prompt_negative','Negative Prompt / สิ่งที่ไม่ต้องการ',structured.negative,true)+field('prompt_camera','Camera / มุมกล้อง',structured.camera,true)+field('prompt_motion','Motion / การเคลื่อนไหว',structured.motion,true)+field('prompt_dialogue','Dialogue / บทพูด',structured.dialogue,true)+'<p class="note">บทพูดให้ใช้รูปแบบ H3 เช่น &lt;d&gt;[Thai] ข้อความ&lt;/d&gt; และระบุผู้พูด (S1) ใน Positive Prompt</p>'+field('prompt_sound','Sound / เสียง',structured.sound,true)+'</section>'+optionalField('storyboard_note','บันทึกสำหรับ Storyboard',s.storyboard_note,true)+
    '<div class="pair"><div>'+field('seconds','ความยาว (วินาที)',s.seconds,false,'number')+'</div><div>'+options('aspect','สัดส่วน',{'16:9':'16:9','9:16':'9:16','1:1':'1:1'},s.aspect)+'</div></div>',
    past?'':'บันทึกช็อต',async()=>{
      const file=$('upload').files[0], shot={id:s.id};
      for(const k of ['title','image','role','aspect'])shot[k]=val(k);
      shot.prompt_format='structured_v1';
      shot.prompt={positive:val('prompt_positive'),negative:val('prompt_negative'),camera:val('prompt_camera'),motion:val('prompt_motion'),dialogue:val('prompt_dialogue'),sound:val('prompt_sound')};
      // Keep the legacy fields synchronized for older clients and exports.
      shot.action=shot.prompt.positive;shot.camera=shot.prompt.camera;shot.sound=shot.prompt.sound;
      shot.scene_id=val('scene_id');shot.storyboard_note=val('storyboard_note');
      shot.seconds=Number(val('seconds'));
      // An unwired draft can receive a media card on the canvas.
      if(file && file.size>22*1024*1024)throw Error('เลือกรูปที่มีขนาดไม่เกิน 22 MB');
      shot.references=[];
      for(const r of $('refs').children){
        const upload=r.querySelector('[data-file]').files[0];
        if(upload && upload.size>22*1024*1024)throw Error('เลือกภาพไม่เกิน 22 MB');
        const ref={role:r.querySelector('[data-role]').value,label:r.querySelector('[data-label]').value,image:r.querySelector('[data-image]').value};
        if(upload)ref.upload=await readUpload(upload);
        if(!upload&&!ref.image)throw Error('เลือกไฟล์หรือภาพเดิมสำหรับ '+ref.label);
        shot.references.push(ref);
      }
      await mutate({op:'shot',shot,new:!key,upload:file?await readUpload(file):null},v);
    });
  $('f-seconds').min=4;$('f-seconds').max=15;
  function addReference(ref={}){
    const row=document.createElement('div');row.className='refedit';
    const choices=(items,sel)=>Object.entries(items).map(([k,v])=>'<option value="'+esc(k)+'" '+(sel===k?'selected':'')+'>'+esc(v)+'</option>').join('');
    row.innerHTML='<img alt="" class="preview" '+(ref.image?'src="'+url()+'/'+esc(ref.image)+'"':'hidden')+'>'+
      '<label>บทบาท<select data-role>'+choices(refRoles,ref.role||'character_reference')+'</select></label>'+
      '<label>ชื่อภาพ<input required data-label value="'+esc(ref.label)+'"></label>'+
      '<label>ใช้ภาพบนกระดาน<select data-image>'+choices({'':'เลือกภาพ',...assets},ref.image)+'</select></label>'+
      (past?'':'<label>หรือเลือกไฟล์<input type="file" data-file accept="image/png,image/jpeg,image/webp"></label><button type="button" data-remove>เอาภาพแนบนี้ออก</button>');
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
    return '<article class="scene-row"><div><strong>'+esc(scene.id)+' · '+esc(scene.heading)+'</strong><small>'+linked.length+' ช็อต · '+sceneBeats.length+' บีต · '+esc(scene.status)+'</small></div><div class="scene-actions"><button type="button" data-scene-edit="'+esc(scene.id)+'">แก้ไข</button><button type="button" data-scene-delete="'+esc(scene.id)+'">ลบ</button></div></article>';
  }).join('');
  const actRows=acts.map(act=>{
    const rows=beats.filter(beat=>beat.act_id===act.id).sort((a,b)=>a.order-b.order).map(beat=>
      '<article class="structure-row"><div><strong>'+esc(beat.id)+' · '+esc(beat.title)+'</strong><small>'+esc(beat.description||'')+'</small></div><div class="scene-actions"><button type="button" data-beat-edit="'+esc(beat.id)+'">แก้ไข</button><button type="button" data-beat-delete="'+esc(beat.id)+'">ลบ</button></div></article>').join('');
    return '<section class="act-block"><div class="act-heading"><div><strong>'+esc(act.id)+' · '+esc(act.title)+'</strong><small>Act '+act.order+' · '+beats.filter(beat=>beat.act_id===act.id).length+' Beats</small></div><div class="scene-actions"><button type="button" data-act-edit="'+esc(act.id)+'">แก้ไข</button><button type="button" data-act-delete="'+esc(act.id)+'">ลบ</button><button type="button" data-beat-add="'+esc(act.id)+'">＋ Beat</button></div></div><p>'+esc(act.summary||'')+'</p>'+(rows||'<small class="note">ยังไม่มี Beat ในองก์นี้</small>')+'</section>';
  }).join('');
  const overview='<section class="story-overview"><div><small>LOGLINE</small><p>'+esc(story.logline||'ยังไม่ได้กำหนด Logline')+'</p></div><div><small>GENRE / TARGET AUDIENCE</small><p>'+esc(story.genre||'ยังไม่ได้กำหนด Genre')+' · '+esc(story.target_audience||'ยังไม่ได้กำหนดกลุ่มผู้ชม')+'</p></div><div><small>SYNOPSIS</small><p>'+esc(story.synopsis||'ยังไม่ได้เขียน Synopsis')+'</p></div><div><small>PREMISE</small><p>'+esc(story.premise||'ยังไม่ได้กำหนด Premise')+'</p></div><div><small>CENTRAL CONFLICT</small><p>'+esc(story.central_conflict||'ยังไม่ได้กำหนดความขัดแย้งหลัก')+'</p></div><div><small>STAKES</small><p>'+esc(story.stakes||'ยังไม่ได้กำหนดเดิมพันของเรื่อง')+'</p></div><div><small>THEMES</small><p>'+esc((story.themes||[]).join(' · ')||'ยังไม่ได้กำหนด Themes')+'</p></div><button type="button" id="editStoryMetadata">แก้ไข Story Overview</button></section>';
  modal('Story Workspace',overview+'<h3>โครงสร้างองก์และบีต</h3>'+(actRows||'<p class="note">ยังไม่มี Act เริ่มจากกำหนดโครงสร้างเรื่อง</p>')+
    (past?'':'<button type="button" id="addAct" class="primary">＋ เพิ่ม Act</button>')+
    '<h3>Scene Breakdown</h3>'+(sceneRows||'<p class="note">ยังไม่มีฉาก เริ่มจากเพิ่มฉากแรกของเรื่อง</p>')+
    (past?'':'<button type="button" id="addScene" class="primary">＋ เพิ่มฉาก</button>'),'',null);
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
    optionalField('themes','Themes (คั่นแต่ละธีมด้วยเครื่องหมาย ,)',(story.themes||[]).join(', ')),past?'':'บันทึก Story Overview',async()=>{
      const themes=val('themes').split(',').map(item=>item.trim()).filter(Boolean);
      await mutate({op:'story_metadata',logline:val('logline'),synopsis:val('synopsis'),genre:val('genre'),target_audience:val('target_audience'),premise:val('premise'),central_conflict:val('central_conflict'),stakes:val('stakes'),themes},v);
    });
  if(past)readonly();
}
function storyStructureForm(collection,key,defaultAct=''){
  const story=event.plan.story||{},items=story[collection]||[],current=items.find(item=>item.id===key);
  const isAct=collection==='acts',item=current||{id:nextStructureId(collection),order:Math.max(0,...items.map(row=>row.order||0))+1};
  const v=live;
  let fields=field('structureTitle',isAct?'ชื่อองก์':'ชื่อบีต',item.title)+
    field('structureOrder','ลำดับ',item.order,false,'number')+
    optionalField('structureDescription',isAct?'สรุปองก์':'รายละเอียดบีต',isAct?item.summary:item.description,true);
  if(!isAct){
    const actChoices=Object.fromEntries((story.acts||[]).map(act=>[act.id,act.id+' · '+act.title]));
    if(!Object.keys(actChoices).length)throw Error('เพิ่ม Act ก่อนสร้าง Beat');
    const sceneChoices={'':'ไม่ผูกฉาก',...Object.fromEntries((story.scenes||[]).map(scene=>[scene.id,scene.id+' · '+scene.heading]))};
    fields+=options('structureAct','Act ที่สังกัด',actChoices,item.act_id||defaultAct||Object.keys(actChoices)[0]);
    fields+=options('structureScene','Scene ที่เกี่ยวข้อง',sceneChoices,item.scene_id||'');
  }
  modal((key?'แก้ไข':'เพิ่ม')+(isAct?'Act':'Beat')+' · '+item.id,fields,past?'':'บันทึก',async()=>{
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
  const locationChoices={'':'ไม่ระบุสถานที่',...Object.fromEntries((bible.locations||[]).map(item=>[item.id,item.id+' · '+item.name]))};
  const characterChoices=Object.fromEntries((bible.characters||[]).map(item=>[item.id,item.id+' · '+item.name]));
  const propChoices=Object.fromEntries((bible.props||[]).map(item=>[item.id,item.id+' · '+item.name]));
  const wardrobeChoices=Object.fromEntries((bible.wardrobe||[]).map(item=>[item.id,item.id+' · '+item.name]));
  const actChoices={'':'ไม่ระบุองก์',...Object.fromEntries((bible.acts||[]).map(item=>[item.id,item.id+' · '+item.title]))};
  modal((key?'แก้ไขฉาก ':'เพิ่มฉาก ')+scene.id,
    field('heading','หัวฉาก (เช่น INT. ห้องนอน - NIGHT)',scene.heading)+
    '<label for="f-summary">สรุปเหตุการณ์ในฉาก</label><textarea id="f-summary">'+esc(scene.summary||'')+'</textarea>'+
    '<div class="pair"><div>'+field('order','ลำดับฉาก',scene.order,false,'number')+'</div><div>'+options('scene_status','สถานะฉาก',{planned:'วางแผน',ready:'พร้อมถ่าย',shot:'ถ่ายแล้ว',reviewed:'ตรวจแล้ว'},scene.status||'planned')+'</div></div>'+
    options('act_id','องก์',actChoices,scene.act_id||'')+options('location_id','สถานที่',locationChoices,scene.location_id||'')+
    multiOptions('character_ids','ตัวละครในฉาก',characterChoices,scene.character_ids||[])+
    multiOptions('prop_ids','พร็อพในฉาก',propChoices,scene.prop_ids||[])+
    multiOptions('wardrobe_ids','เครื่องแต่งกายในฉาก',wardrobeChoices,scene.wardrobe_ids||[]),
    past?'':'บันทึกฉาก',async()=>{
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
    const sceneRows=outline.scenes.map(scene=>'<li><span>'+esc(String(scene.number).padStart(2,'0'))+'</span><strong>'+esc(scene.heading)+'</strong><small>บรรทัด '+scene.line+'</small></li>').join('');
    const characters=outline.characters.length?outline.characters.map(name=>'<span class="fountain-character">'+esc(name)+'</span>').join(''):'<span class="note">ยังไม่พบ Character Cue</span>';
    modal('บทภาพยนตร์ · Fountain',
      '<div class="fountain-stats"><div><strong>'+stats.scenes+'</strong><small>ฉาก</small></div><div><strong>'+stats.characters+'</strong><small>ตัวละคร</small></div><div><strong>'+stats.dialogue_blocks+'</strong><small>บทพูด</small></div><div><strong>'+stats.words+'</strong><small>คำ</small></div></div>'+
      '<h3>Scene Outline</h3>'+(sceneRows?'<ol class="fountain-scenes">'+sceneRows+'</ol>':'<p class="note">ไม่พบ Scene Heading มาตรฐาน เนื้อหาต้นฉบับยังคงอยู่ครบ</p>')+
      '<h3>ตัวละคร</h3><div class="fountain-characters">'+characters+'</div>'+
      '<a class="fountain-export" href="'+url()+'/screenplay/fountain">ดาวน์โหลดต้นฉบับ .fountain</a>'+
      (past?'':'<label for="fountainFile">นำเข้าไฟล์ Fountain (.fountain / .txt)</label><input id="fountainFile" type="file" accept=".fountain,.txt,text/plain"><button type="button" id="importFountain" class="primary">นำเข้าและบันทึกเป็นฉบับใหม่</button>'),'',null);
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
  characters:{label:'ตัวละคร',prefix:'CH'},locations:{label:'สถานที่',prefix:'LOC'},
  props:{label:'พร็อพ',prefix:'PROP'},wardrobe:{label:'เครื่องแต่งกาย',prefix:'WARD'}
};
function nextBibleId(collection){const prefix=bibleDefinitions[collection].prefix,items=event.plan.story?.[collection]||[];let i=1;while(items.some(item=>item.id===prefix+String(i).padStart(2,'0')))i++;return prefix+String(i).padStart(2,'0');}
function bibleWorkspace(collection='characters'){
  const story=event.plan.story||{},items=story[collection]||[],definition=bibleDefinitions[collection];
  const tabs=Object.entries(bibleDefinitions).map(([key,item])=>'<button type="button" data-bible-tab="'+key+'" '+(key===collection?'aria-pressed="true"':'')+'>'+item.label+' ('+(story[key]||[]).length+')</button>').join('');
  const rows=items.map(item=>{
    const detail=collection==='characters'?item.role:collection==='locations'?item.kind:collection==='props'?(item.state||'พร็อพ'):((story.characters||[]).find(ch=>ch.id===item.character_id)?.name||item.character_id);
    return '<article class="bible-row">'+(item.image?'<img src="'+url()+'/'+esc(item.image)+'" alt="">':'<span class="bible-placeholder">'+esc(item.id.slice(0,2))+'</span>')+
      '<div><strong>'+esc(item.id)+' · '+esc(item.name)+'</strong><small>'+esc(detail||'ยังไม่มีรายละเอียด')+'</small></div>'+
      '<div class="scene-actions"><button type="button" data-bible-edit="'+esc(item.id)+'">แก้ไข</button><button type="button" data-bible-delete="'+esc(item.id)+'">ลบ</button></div></article>';
  }).join('');
  modal('Story Bible · '+definition.label,'<nav class="bible-tabs">'+tabs+'</nav>'+
    (rows||'<p class="note">ยังไม่มีข้อมูล'+definition.label+' เพิ่มรายการแรกเพื่อใช้ใน Scene Breakdown</p>')+
    (past?'':'<button type="button" id="addBibleEntity" class="primary">＋ เพิ่ม'+definition.label+'</button>'),'',null);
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
    fields=field('name','ชื่อตัวละคร',entity.name)+field('role','บทบาท',entity.role)+
      optionalField('age_range','ช่วงอายุ',entity.age_range)+optionalField('personality','บุคลิก',entity.personality,true)+
      optionalField('motivation','แรงจูงใจ',entity.motivation,true)+optionalField('goal','เป้าหมาย',entity.goal,true)+
      optionalField('conflict','ความขัดแย้ง',entity.conflict,true)+optionalField('arc','พัฒนาการตัวละคร',entity.arc,true)+
      optionalField('backstory','ภูมิหลัง',entity.backstory,true)+optionalField('appearance','รูปลักษณ์',entity.appearance,true)+optionalField('voice','น้ำเสียง',entity.voice,true);
  }else if(collection==='locations'){
    fields=field('name','ชื่อสถานที่',entity.name)+options('kind','ประเภท',{interior:'ภายใน',exterior:'ภายนอก',mixed:'ผสม',virtual:'เสมือน'},entity.kind||'interior')+
      optionalField('description','รายละเอียด',entity.description,true)+
      options('time_of_day','ช่วงเวลา',{'':'ไม่ระบุ',dawn:'รุ่งเช้า',day:'กลางวัน',dusk:'พลบค่ำ',night:'กลางคืน',continuous:'ต่อเนื่อง',unspecified:'ไม่ระบุ'},entity.time_of_day||'')+
      optionalField('weather','สภาพอากาศ',entity.weather)+optionalField('lighting','แนวทางแสง',entity.lighting,true);
  }else if(collection==='props'){
    fields=field('name','ชื่อพร็อพ',entity.name)+options('owner_character_id','เจ้าของ',{'':'ไม่ระบุ',...characters},entity.owner_character_id||'')+
      optionalField('description','รายละเอียด',entity.description,true)+optionalField('state','สภาพ/สถานะ',entity.state)+optionalField('continuity_notes','บันทึกความต่อเนื่อง',entity.continuity_notes,true);
  }else{
    fields=field('name','ชื่อชุด/เครื่องแต่งกาย',entity.name)+options('character_id','ตัวละครที่สวมใส่',characters,entity.character_id||'')+
      optionalField('description','รายละเอียด',entity.description,true)+optionalField('state','สภาพ/สถานะ',entity.state)+optionalField('continuity_notes','บันทึกความต่อเนื่อง',entity.continuity_notes,true);
  }
  fields+='<section class="bible-image-field"><label for="bibleImageFile">ภาพอ้างอิง</label><img id="bibleImagePreview" alt="ภาพอ้างอิง" '+(entity.image?'src="'+url()+'/'+esc(entity.image)+'"':'hidden')+'>'+
    '<input id="bibleImageFile" type="file" accept="image/png,image/jpeg,image/webp">'+
    (entity.image?'<label class="bible-remove-image"><input id="removeBibleImage" type="checkbox"> เอาภาพอ้างอิงเดิมออก</label>':'')+'</section>';
  modal((key?'แก้ไข':'เพิ่ม')+bibleDefinitions[collection].label+' · '+entity.id,fields,past?'':'บันทึกข้อมูล',async()=>{
    const value={id:entity.id,name:val('name')};let upload=null;
    if(collection==='characters'){
      value.role=val('role');for(const k of ['age_range','personality','motivation','goal','conflict','arc','backstory','appearance','voice'])value[k]=val(k);
    }else if(collection==='locations'){
      value.kind=val('kind');for(const k of ['description','weather','lighting'])value[k]=val(k);if(val('time_of_day'))value.time_of_day=val('time_of_day');
    }else if(collection==='props'){
      for(const k of ['description','state','continuity_notes'])value[k]=val(k);if(val('owner_character_id'))value.owner_character_id=val('owner_character_id');
    }else{
      if(!val('character_id'))throw Error('เพิ่มตัวละครก่อน แล้วเลือกผู้สวมใส่');
      value.character_id=val('character_id');for(const k of ['description','state','continuity_notes'])value[k]=val(k);
    }
    if(entity.image&&!$('removeBibleImage')?.checked)value.image=entity.image;
    const file=$('bibleImageFile').files[0];
    if(file){if(file.size>22*1024*1024)throw Error('เลือกภาพไม่เกิน 22 MB');upload=await readUpload(file);}
    await mutate({op:'story_entity',collection,entity:value,new:!key,upload},v);
  });
  if(past){readonly();return;}
  $('bibleImageFile').onchange=()=>{const file=$('bibleImageFile').files[0],img=$('bibleImagePreview');if(img.src.startsWith('blob:'))URL.revokeObjectURL(img.src);img.hidden=!file&&!entity.image;if(!img.hidden)img.src=file?URL.createObjectURL(file):url()+'/'+entity.image;};
}
async function continuityWorkspace(){
  try{
    const report=await api(url()+'/continuity'),counts=report.summary;
    const labels={error:'ต้องแก้ไข',warning:'ควรตรวจสอบ',info:'ข้อมูลประกอบ'};
    const findings=report.findings.map(item=>'<article class="continuity-finding '+item.severity+'"><div class="continuity-head"><strong>'+esc(item.code)+'</strong><span>'+esc(labels[item.severity]||item.severity)+'</span></div><p>'+esc(item.message)+'</p><small>แนวทาง: '+esc(item.action)+'</small><div class="continuity-paths">'+item.source_paths.map(path=>'<code>'+esc(path)+'</code>').join('')+'</div></article>').join('');
    modal('ตรวจสอบความต่อเนื่อง',
      '<div class="continuity-stats"><div><strong>'+counts.total+'</strong><small>ข้อค้นพบ</small></div><div><strong>'+counts.error+'</strong><small>ต้องแก้ไข</small></div><div><strong>'+counts.warning+'</strong><small>ควรตรวจสอบ</small></div><div><strong>'+counts.info+'</strong><small>ข้อมูลประกอบ</small></div></div>'+
      '<p class="note">การตรวจนี้เป็นแบบอ่านอย่างเดียว ไม่แก้ไขบท ฉาก ช็อต หรือตัวละครโดยอัตโนมัติ</p>'+
      (findings||'<p class="continuity-clean">ไม่พบประเด็นจากกฎตรวจสอบที่เปิดใช้งาน</p>')+'<p class="continuity-foot">ทุกข้อค้นพบมี source path สำหรับย้อนกลับไปยังข้อมูลต้นทาง</p>','',null);
  }catch(err){error(err);}
}
async function storyboardWorkspace(){
  const shots=event.plan.shots,scenes=[...(event.plan.story?.scenes||[])].sort((a,b)=>a.order-b.order);
  const groups=scenes.map(scene=>({id:scene.id,title:scene.id+' · '+scene.heading,shots:shots.map((shot,index)=>({shot,index})).filter(row=>row.shot.scene_id===scene.id)}));
  const unassigned=shots.map((shot,index)=>({shot,index})).filter(row=>!row.shot.scene_id);
  if(unassigned.length)groups.push({id:'',title:'ยังไม่ผูกฉาก',shots:unassigned});
  let animaticState={ready:false,ffmpeg_available:false};
  try{animaticState=await api(url()+'/animatic');}catch(err){error(err);}
  const player=animaticState.ready?'<video class="animatic-preview" controls preload="metadata" src="'+url()+'/animatic/'+esc(animaticState.key)+'"></video><small class="continuity-foot">Revision '+esc(animaticState.revision_number)+' · '+animaticState.duration_seconds+' วินาที · '+(animaticState.audio_attached?'มี Scratch audio':'ไม่มีเสียงประกอบ')+'</small>':'<p class="note">'+(animaticState.ffmpeg_available?'ยังไม่มี Animatic สำหรับ Revision นี้':'ไม่พบ FFmpeg/ffprobe บนเครื่อง ต้องติดตั้งก่อนสร้าง Animatic')+'</p>';
  const animaticPanel='<section class="animatic-panel"><h3>Animatic Preview</h3><p class="note">สร้างวิดีโอร่างจาก First Frame ของทุกช็อตตามลำดับและระยะเวลาจริง สามารถแนบ Scratch audio เพื่อใช้ตรวจจังหวะได้</p>'+player+
    (past?'':'<div class="animatic-controls"><label for="animaticAspect">สัดส่วนวิดีโอ</label><select id="animaticAspect"><option value="16:9">16:9 Landscape</option><option value="9:16">9:16 Vertical</option><option value="1:1">1:1 Square</option></select><label for="animaticAudio">Scratch audio (ไม่บังคับ · WAV/MP3/M4A/AAC/OGG · ไม่เกิน 20 MB)</label><input id="animaticAudio" type="file" accept="audio/wav,audio/mpeg,audio/mp4,audio/aac,audio/ogg,.wav,.mp3,.m4a,.aac,.ogg"><button type="button" id="renderAnimatic" class="primary" '+(!animaticState.ffmpeg_available?'disabled':'')+'>สร้าง / อัปเดต Animatic</button></div>')+
    '<small class="continuity-foot">ไฟล์อยู่ใน renders/animatics และจะถูกรวมใน Backup เมื่อเลือก “รวม renders”</small></section>';
  const content=groups.map(group=>'<section class="storyboard-group"><h3>'+esc(group.title)+'</h3>'+
    (group.shots.map(({shot,index})=>'<article class="frame-row"><div class="frame-thumb">'+(shot.image?'<img src="'+url()+'/'+esc(shot.image)+'" alt="">':'<span>NO FRAME</span>')+'</div><div class="frame-copy"><strong>'+esc(shot.id)+' · '+esc(shot.title)+'</strong><small>'+shot.seconds+' วินาที · '+esc(shot.aspect)+'</small><p>'+esc(shot.storyboard_note||shot.action)+'</p></div><div class="frame-order"><button type="button" data-frame-move="'+esc(shot.id)+'" data-target="'+(index-1)+'" '+(index===0||past?'disabled':'')+' aria-label="เลื่อนขึ้น">↑</button><button type="button" data-frame-move="'+esc(shot.id)+'" data-target="'+(index+1)+'" '+(index===shots.length-1||past?'disabled':'')+' aria-label="เลื่อนลง">↓</button></div></article>').join('')||'<p class="note">ยังไม่มีเฟรมในฉากนี้</p>')+'</section>').join('');
  modal('Storyboard · ลำดับเฟรม',animaticPanel+'<p class="note">ลำดับจากบนลงล่างคือ frame order จริง การเลื่อนจะบันทึกเป็น revision ใหม่ และบันทึก Storyboard อยู่ในข้อมูลของแต่ละช็อต</p>'+(content||'<p class="note">เพิ่มฉากและช็อตก่อนจัด Storyboard</p>'),'',null);
  $('editor').classList.add('wide');
  $('fields').onclick=async e=>{
    const button=e.target.closest('[data-frame-move]');
    if(button&&!button.disabled){
      try{await mutate({op:'reorder_shot',id:button.dataset.frameMove,index:Number(button.dataset.target)},live);storyboardWorkspace();}catch(err){error(err);}
      return;
    }
    if(e.target.closest('#renderAnimatic')){
      const renderButton=$('renderAnimatic'),file=$('animaticAudio').files[0];
      if(file&&file.size>20*1024*1024){error(Error('Scratch audio ต้องมีขนาดไม่เกิน 20 MB'));return;}
      renderButton.disabled=true;renderButton.textContent=window.t('buildingAnimatic');
      try{
        const result=await api(url()+'/animatic',{version:live,aspect:$('animaticAspect').value,
          audio:file?await readUpload(file):null,audio_name:file?file.name:''});
        await select(id);
        await storyboardWorkspace();
        message(result.stale?'สร้าง Animatic จาก Revision ก่อนหน้า เนื่องจากมีการแก้ไขโปรเจกต์ระหว่างเรนเดอร์':'สร้าง Animatic เรียบร้อยแล้ว');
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
    const status={pending:'รอตรวจ',approved:'อนุมัติแล้ว',rejected:'ปฏิเสธ'};
    const providerPanel=provider.configured?'<div class="provider-ready"><strong>AI Provider พร้อมใช้งาน</strong><small>'+esc(provider.provider)+' · '+esc(provider.model)+' · '+esc(provider.endpoint_host)+'</small><button type="button" id="generateStoryWithAI">สร้างข้อเสนอด้วย AI</button></div>':'<p class="note">ยังไม่ได้ตั้งค่า AI Provider — ใช้ Prompt helper เพื่อส่งไปยัง AI ภายนอกแล้วนำผลกลับมาสร้างข้อเสนอได้</p>';
    const content='<p class="note">ข้อเสนอจะไม่เปลี่ยน Story จนกว่าจะตรวจ Diff และกดอนุมัติ การเรียก AI จะส่งข้อมูลเฉพาะเมื่อผู้ใช้กดสร้างข้อเสนอ และใช้ค่าที่ตั้งไว้ในเครื่อง</p>'+providerPanel+
      '<button type="button" class="primary" id="newStoryProposal">＋ สร้างข้อเสนอจาก AI ภายนอก / เขียนเอง</button>'+
      (rows.length?rows.map(row=>'<button type="button" class="proposal-row" data-proposal="'+esc(row.id)+'"><span><strong>'+esc(row.title)+'</strong><small>'+esc(row.source)+' · '+esc(new Date(row.created_at).toLocaleString(window.getLocale?.()==='en'?'en-US':'th-TH'))+'</small></span><span class="proposal-status" data-status="'+esc(row.status)+'">'+esc(status[row.status]||row.status)+'</span><small>'+row.patches.length+' patch</small></button>').join(''):'<p class="continuity-clean">ยังไม่มีข้อเสนอในโปรเจกต์นี้</p>')+
      '<p class="continuity-foot">ข้อเสนอและ Audit Trail ถูกเก็บในโฟลเดอร์โปรเจกต์และรวมอยู่ใน Backup/Restore</p>';
    modal('AI Story Assistant',content,'',null);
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
  modal('สร้างข้อเสนอด้วย AI Provider','<p class="note">ระบบจะส่ง Target ที่เลือก พร้อม Logline/Synopsis และข้อมูลปัจจุบันของ Target ไปยัง '+esc(provider.endpoint_host)+' · '+esc(provider.model)+' ข้อมูลจะยังไม่ถูกเขียนลง Story</p>'+
    '<label for="aiProposalTarget">ส่วนที่ต้องการพัฒนา</label><select id="aiProposalTarget">'+opts+'</select>'+optionalField('aiProposalInstructions','คำสั่งเพิ่มเติม เช่น โทนเรื่อง จุดประสงค์ หรือข้อจำกัด','',true),
    'สร้างข้อเสนอเพื่อรอตรวจ',async()=>{
      const proposal=await api(url()+'/assistant/generate',{target:$('aiProposalTarget').value,instructions:$('f-aiProposalInstructions').value});
      message('AI สร้างข้อเสนอ '+proposal.id+' แล้ว — ยังไม่แก้ Story จนกว่าจะอนุมัติ');
    });
}
function storyProposalForm(){
  const target='story.logline';
  const opts=Object.entries(proposalTargets).map(([key,label])=>'<option value="'+esc(key)+'">'+esc(label)+'</option>').join('');
  const current=JSON.stringify(proposalCurrent(target),null,2);
  const content='<p class="note">เลือกส่วนที่จะเสนอแก้ไข ระบบเก็บค่าปัจจุบันและค่าที่เสนอเพื่อให้เปรียบเทียบก่อนอนุมัติ</p>'+
    field('proposalTitle','ชื่อข้อเสนอ','ปรับ Logline')+
    field('proposalRationale','เหตุผล / เป้าหมาย','',true)+
    '<label for="proposalTarget">ส่วนของ Story ที่ต้องการเสนอ</label><select id="proposalTarget">'+opts+'</select>'+
    '<label for="proposalCurrent">ข้อมูลปัจจุบัน (อ่านอย่างเดียว)</label><textarea id="proposalCurrent" disabled>'+esc(current)+'</textarea>'+
    '<label for="proposalValue">ข้อมูลที่เสนอใหม่'+ '</label><textarea id="proposalValue" required placeholder="วางผลลัพธ์จาก AI หรือเขียนข้อเสนอที่นี่"></textarea>'+
    '<button type="button" id="copyStoryPrompt">คัดลอก Prompt สำหรับ AI</button><textarea id="storyPromptFallback" hidden readonly></textarea>'+
    '<p class="continuity-foot">ฟิลด์ประเภท Array ต้องใส่ JSON array ที่ถูกต้อง ระบบจะตรวจ Schema และความสัมพันธ์ก่อนบันทึกข้อเสนอ</p>';
  modal('สร้างข้อเสนอ Story',content,'บันทึกเป็นข้อเสนอ (ยังไม่แก้บท)',async()=>{
    const selected=$('proposalTarget').value;
    let value=$('proposalValue').value;
    if(!value.trim())throw Error('กรอกข้อมูลที่เสนอใหม่');
    if(!['script','story.logline','story.synopsis','story.genre','story.target_audience','story.premise','story.central_conflict','story.stakes'].includes(selected)){
      try{value=JSON.parse(value);}catch(_){throw Error('ฟิลด์นี้ต้องเป็น JSON ที่ถูกต้อง');}
    }
    await api(url()+'/proposals',{version:live,title:$('f-proposalTitle').value,
      rationale:$('f-proposalRationale').value,source:'external-ai',patches:[{target:selected,value}]});
    message('บันทึกข้อเสนอแล้ว — Story ต้นฉบับยังไม่เปลี่ยน');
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
    const states={pending:'รอตรวจ',approved:'อนุมัติแล้ว',rejected:'ปฏิเสธ'};
    const patches=p.patches.map((patch,i)=>'<section class="proposal-diff"><strong>'+esc(proposalTargets[patch.target]||patch.target)+'</strong><div><small>ก่อนแก้</small><pre data-user-content>'+esc(JSON.stringify(patch.before,null,2))+'</pre></div><div><small>ข้อเสนอ</small><pre data-user-content>'+esc(JSON.stringify(patch.after,null,2))+'</pre></div></section>').join('');
    const audit=data.audit.map(row=>'<li><strong>'+esc(row.action)+'</strong><small>'+esc(new Date(row.time).toLocaleString(window.getLocale?.()==='en'?'en-US':'th-TH'))+' · '+esc(row.actor)+'</small></li>').join('');
    const actions=p.status==='pending'?'<button type="button" class="primary" id="approveStoryProposal">อนุมัติและเขียนลง Story</button><label for="proposalRejectReason">เหตุผลที่ปฏิเสธ</label><input id="proposalRejectReason" value="ไม่ตรงกับทิศทางของเรื่อง"><button type="button" id="rejectStoryProposal">ปฏิเสธข้อเสนอ</button>':'<p class="note">สถานะ: '+esc(states[p.status]||p.status)+'</p>';
    modal(p.title,'<p data-user-content>'+esc(p.rationale)+'</p><p class="note">อ้างอิง Revision '+esc(p.base_revision_number)+' · '+esc(p.base_revision)+'</p>'+patches+actions+'<h3>Audit Trail</h3><ol class="proposal-audit">'+audit+'</ol>','',null);
    $('editor').classList.add('wide');
    $('fields').onclick=async e=>{
      if(e.target.closest('#approveStoryProposal')){
        try{await api(url()+'/proposals/'+pid+'/approve',{version:live});$('editor').close();await select(id);message('อนุมัติข้อเสนอและบันทึกเป็น Revision ใหม่แล้ว');}
        catch(err){error(err);}
      }else if(e.target.closest('#rejectStoryProposal')){
        try{await api(url()+'/proposals/'+pid+'/reject',{reason:$('proposalRejectReason').value});$('editor').close();message('ปฏิเสธข้อเสนอแล้ว — Story ไม่เปลี่ยนแปลง');}
        catch(err){error(err);}
      }
    };
  }catch(err){error(err);}
}
$('storyAssistant').onclick=storyAssistantWorkspace;
function exportWorkspace(){
  const revision=event.review.revision,number=event.number;
  modal('ส่งออกโปรเจกต์','<p class="note">ไฟล์ทั้งหมดอ้างอิงจาก Revision '+esc(revision)+' · History #'+number+'</p>'+
    '<div class="export-option"><strong>Screenplay PDF</strong><small>บทภาพยนตร์พร้อมรองรับภาษาไทยและรักษาบรรทัดต้นฉบับ</small><a href="'+url()+'/export/screenplay.pdf">ดาวน์โหลด PDF</a></div>'+
    '<div class="export-option"><strong>Storyboard PDF</strong><small>ภาพเฟรม ฉาก ระยะเวลา กล้อง เสียง และบันทึกกำกับ</small><a href="'+url()+'/export/storyboard.pdf">ดาวน์โหลด PDF</a></div>'+
    '<div class="export-option"><strong>Scene Breakdown CSV</strong><small>ฉาก สถานที่ นักแสดง พร็อพ และชุด</small><a href="'+url()+'/export/scenes.csv">ดาวน์โหลด CSV</a></div>'+
    '<div class="export-option"><strong>Storyboard CSV</strong><small>ลำดับเฟรม ฉาก ระยะเวลา กล้อง เสียง และบันทึก</small><a href="'+url()+'/export/storyboard.csv">ดาวน์โหลด CSV</a></div>'+
    '<div class="export-option"><strong>Portable Production Package</strong><small>บท Fountain, Story Bible, Storyboard PDF/CSV, BOARD, continuity report, JSON และภาพพร้อม manifest SHA-256</small><a href="'+url()+'/export/package.zip">ดาวน์โหลด ZIP Package</a></div>'+
    '<p class="continuity-foot">การส่งออกเป็นแบบอ่านอย่างเดียว ไม่สร้าง Revision และไม่แก้ไฟล์ต้นฉบับ</p>','',null);
}
async function agentReviewWorkspace(){
  try{
    const data=await api(url()+'/agents');
    const status={pending:'รอทำงาน',running:'กำลังทำงาน',completed:'เสร็จ · รอตรวจ',failed:'ล้มเหลว',cancelled:'ยกเลิก',stale:'Revision เก่า'};
    const rows=(data.tasks||[]).map(t=>'<article class="continuity-finding"><div class="continuity-head"><strong>'+esc(t.role)+'</strong><span>'+esc(status[t.status]||t.status)+'</span></div><small>'+esc(t.task_id)+' · '+esc(new Date(t.created_at*1000).toLocaleString('th-TH'))+'</small>'+
      (t.report?'<p>ข้อค้นพบ '+t.report.findings.length+' รายการ · SHA-256 '+esc((t.report_sha256||'').slice(0,16))+'…</p>'+t.report.findings.map(f=>'<p><b>'+esc(f.severity.toUpperCase())+' · '+esc(f.code)+'</b> — '+esc(f.message)+'</p>').join(''):'')+
      (t.status==='pending'?'<button type="button" data-agent-run="'+esc(t.task_id)+'">เริ่มตรวจ</button> <button type="button" data-agent-cancel="'+esc(t.task_id)+'">ยกเลิก</button>':'')+
      (t.status==='completed'&&!t.reviewed_at?'<button type="button" data-agent-review="'+esc(t.task_id)+'">ยืนยันตรวจรายงานแล้ว</button>':t.reviewed_at?'<small>มนุษย์ตรวจแล้ว · '+esc(t.review_note||'ไม่มีหมายเหตุ')+'</small>':'' )+'</article>').join('');
    modal('AI Director · Agent QC',
      '<p class="note">Agent ทำงานแบบ local deterministic reviewer ในเวอร์ชันนี้: อ่าน Story/Generation Manifest, ตรวจด้วยกฎจริง และบันทึกผลพร้อม hash ไม่มีการเรียกโมเดลภายนอกหรือแก้ไขบท/ไฟล์/คิว Render</p>'+
      '<div class="tool-group"><button type="button" data-agent-create="continuity_reviewer">＋ ตรวจความต่อเนื่องของ Story</button><button type="button" data-agent-create="media_qc">＋ ตรวจไฟล์ Media/Manifest</button></div>'+
      (rows||'<p class="continuity-clean">ยังไม่มี Agent Task ในโปรเจกต์นี้</p>')+
      '<h3>Audit Trail</h3><div class="continuity-paths">'+(data.audit||[]).map(a=>'<p><code>#'+a.seq+' '+esc(a.event.type)+' · '+(a.valid?'ตรวจ hash ผ่าน':'HASH INVALID')+'</code></p>').join('')+'</div>', '', null);
    $('fields').onclick=async e=>{
      const create=e.target.closest('[data-agent-create]')?.dataset.agentCreate;
      const run=e.target.closest('[data-agent-run]')?.dataset.agentRun;
      const cancel=e.target.closest('[data-agent-cancel]')?.dataset.agentCancel;
      const review=e.target.closest('[data-agent-review]')?.dataset.agentReview;
      try{
        if(create){const task=await api(url()+'/agents',{role:create});await api(url()+'/agents/'+task.task_id+'/run',{});}
        else if(run)await api(url()+'/agents/'+run+'/run',{});
        else if(cancel)await api(url()+'/agents/'+cancel+'/cancel',{});
        else if(review)await api(url()+'/agents/'+review+'/review',{note:'ตรวจรายงานผ่านหน้าจอ Agent QC'});
        else return;
        $('editor').close();agentReviewWorkspace();
      }catch(err){error(err);}
    };
  }catch(err){error(err);}
}
$('agentReview').onclick=agentReviewWorkspace;
$('script').onclick=()=>scriptForm();$('story').onclick=()=>storyWorkspace();$('bible').onclick=()=>bibleWorkspace();$('continuity').onclick=()=>continuityWorkspace();$('storyboard').onclick=()=>storyboardWorkspace();$('export').onclick=()=>exportWorkspace();$('screenplay').onclick=()=>screenplayWorkspace();$('add').onclick=()=>shotForm(null);
$('review').onclick=()=>{
  const v=live; modal(window.t('renderReview'),'<p data-user-content>'+esc(event.plan.title)+' · '+event.plan.shots.length+' ช็อต</p>'+
  (event.review.note?'<p class="note">'+esc(event.review.note)+'</p>':'')+
  '<label for="note">ข้อแก้ไข</label><textarea id="note"></textarea>',window.t('acceptPlan'),()=>mutate({op:'approve'},v));
  const b=document.createElement('button');b.type='button';b.textContent=window.t('requestChanges');b.onclick=async()=>{try{await mutate({op:'changes',note:$('note').value},v);$('editor').close();}catch(e){error(e);}};
  $('formActions').prepend(b);
};
$('history').onclick=async()=>{
  try{const rows=await api(url()+'/history');const authors={user:'ผู้ใช้',agent:'Agent',file:'ไฟล์โปรเจกต์'};
  modal('ประวัติกระดาน',rows.map(r=>'<button class="histrow" type="button" data-rev="'+r.number+'"><strong>ฉบับ '+r.number+' · '+esc(r.action)+'</strong><small>'+esc(authors[r.author]||r.author)+' · '+esc(new Date(r.time).toLocaleString('th-TH'))+'</small></button>').join(''),'',null);
  $('fields').onclick=async e=>{const n=e.target.closest('[data-rev]')?.dataset.rev;if(!n)return;
    try{event=await api(url()+'/history/'+n);past=true;$('editor').close();render();}catch(err){error(err);}};
  }catch(e){error(e);}
};
$('back').onclick=()=>select(id).catch(error);
$('restore').onclick=()=>{const old=event.number, v=live;modal('นำฉบับ '+old+' กลับมา','<p>บันทึกบทและการ์ดชุดนี้เป็นฉบับใหม่ ประวัติเดิมยังเปิดดูได้</p>','นำกลับมา',()=>mutate({op:'restore',number:old},v));};
$('agent').onclick=()=>{
  modal('ทำงานร่วมกับ Agent','<p>เปิดโฟลเดอร์ dwb-colab-kit ใน coding agent แล้วระบุกระดานนี้</p>'+
    '<label for="agentpath">โฟลเดอร์โปรเจกต์</label><input id="agentpath" readonly value="'+esc(id)+'">'+
    '<p class="note">ให้ agent อ่าน AGENTS.md และตรวจฉบับล่าสุดก่อนแก้ กระดานจะอัปเดตเมื่อบันทึก</p>','',null);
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
    if(head.number!==live){if($('editor').open||past){message('กระดานมีฉบับใหม่ · ปิดหน้าต่างแก้ไขหรือกลับปัจจุบันเพื่อดู');}
    else await select(key);}
  }catch(e){message('เชื่อมต่อกระดานไม่ได้ กำลังลองใหม่');}finally{polling=false;}
},2000);
for(const [selector,targetId] of [['.skip-dashboard','projectGrid'],['.skip-board','canvas']]){
  const link=document.querySelector(selector);
  link?.addEventListener('click',e=>{
    e.preventDefault();
    const target=$(targetId);
    if(!target)return;
    target.focus({preventScroll:true});
    target.scrollIntoView({block:'nearest'});
  });
}
openHash().catch(error);
