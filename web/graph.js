'use strict';

let focusedNode='';
const shotIcons = {
  raw: '<path d="m8 7-5 5 5 5m8-10 5 5-5 5m-3-13-2 16"/>',
  takes: '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="m10 8 6 4-6 4z"/>',
  edit: '<path d="m14.5 5.5 4 4M4 20l4.8-1 12-12a2.8 2.8 0 0 0-4-4l-12 12z"/>'
};
function shotAction(icon, attr, id, label, disabled=false){
  const name=esc(label+' · '+id);
  return '<button type="button" class="shot-action" '+attr+'="'+esc(id)+'" aria-label="'+name+'" title="'+name+'"'+
    (disabled?' disabled':'')+'><svg aria-hidden="true" focusable="false" viewBox="0 0 24 24">'+shotIcons[icon]+'</svg></button>';
}
const shotPicture=input=>input.first_frame||input.references[0]?.image;
const thumbUrl=path=>url()+'/cover/'+encodeURIComponent(path.split('/').pop());

function expandPhotoButton(path,label){
  const title=esc(window.t('uiExpandImage')+' · '+label);
  return '<button type="button" class="expand-photo" data-expand-photo="'+esc(path)+'" data-image-label="'+esc(label)+'" aria-label="'+title+'" title="'+title+'">'+
    '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5"/></svg></button>';
}

function promptMarkup(prompt){
  return prompt.split(/(^[a-z_]+:(?=\n)|<d>[^]*?<\/d>|<Picture \d+>|\[Shot \d+\])/gm)
    .map((part,i)=>i%2?'<span class="'+(part.startsWith('<d>')?'dialogue-token':'prompt-token')+'">'+esc(part)+'</span>':esc(part)).join('');
}

function markSequence(){
  for(const b of $('sequence').querySelectorAll('[data-jump]'))
    b.setAttribute('aria-pressed',String(b.dataset.jump===focusedNode));
}

function graphMarkup(){
  const {plan,graph,raw}=event;
  const nodes=Object.entries(graph.nodes);
  const shots=plan.shots;
  const horizontal=plan.layout_direction==='horizontal';
  const shotX=index=>24+index*408;
  function panel(key,position,classes,label,html){
    const [x,y]=plan.layout?.[key]||position;
    return '<article class="card graph-card '+classes+'" data-key="'+esc(key)+'" style="left:'+Number(x)+'px;top:'+Number(y)+'px"><div class="handle"><span>'+esc(label)+'</span><span aria-hidden="true">⠿</span></div>'+html+'</article>';
  }
  function port(attr,value,title,side){
    return '<button type="button" class="port '+side+'" '+attr+'="'+esc(value)+'" aria-label="'+esc(title)+'" title="'+esc(title)+'"></button>';
  }
  let html='<svg id="cables" aria-label="'+window.t('uiCableAria')+'"></svg>';
  let mediaRow=0,frameRow=0;
  for(const [key,r] of nodes){
    const outgoing=graph.edges.filter(e=>e.source===key);
    const targets=outgoing.map(e=>e.target);
    const ff=r.role==='first_frame';
    let pos;
    if(horizontal){
      const firstUse=shots.findIndex(s=>targets.includes(s.id));
      // Keep each opening above its first linked shot, even if the library has a different order.
      if(ff){
        const column=firstUse>=0?firstUse:shots.length+frameRow++;
        pos=[shotX(column)+92,24];
      }else{
        pos=[shotX(mediaRow++)+92,608];
      }
    }else if(ff){
      pos=[746,26+frameRow++*420];
    }else pos=[22,26+mediaRow++*189];
    const side=horizontal?(ff?'south':'north'):(ff?'left':'right');
    const image='<div class="photo-wrap"><button type="button" class="media-photo" data-ref="'+esc(r.image)+'" title="'+window.t('uiViewImageShots')+'"><img src="'+esc(thumbUrl(r.image))+'" alt="'+esc(r.label)+'"></button>'+expandPhotoButton(r.image,r.label)+'</div>';
    const detail='<div class="media-info"><strong>'+esc(r.label)+'</strong><small>'+esc([...new Set(targets)].join(' · ')||window.t('uiNotLinkedShot'))+'</small></div>';
    const kinds=new Set(outgoing.map(e=>e.kind));
    const pinStyle=kinds.size===2?'mixed-pin':kinds.has('context')?'context-pin':'';
    html+=panel(key,pos,'media-card '+(ff?'ff-card':'source-card'),ff?'First Frame':refRoles[r.role],image+detail+port('data-out',key,window.t('uiDragToLink')+' '+r.label,side+' '+pinStyle));
  }
  shots.forEach((s,i)=>{
    const input=raw[s.id];
    const edges=graph.edges.filter(e=>e.target===s.id);
    const pic=shotPicture(input),refCount=Number(Boolean(input.first_frame))+input.references.length;
    const imageLabel=(input.first_frame?window.t('uiOpenFirstFrame'):window.t('uiOpenReferenceImage'))+' · '+s.id;
    const poster=pic?'<button type="button" class="shot-poster" data-ref="'+esc(pic)+'" aria-label="'+esc(imageLabel)+'" title="'+esc(imageLabel)+'"><img src="'+esc(thumbUrl(pic))+'" alt=""></button>':'<div class="shot-poster no-picture">'+window.t('uiNoImageLinked')+'</div>';
    const header='<div class="shot-visual">'+poster+(pic?expandPhotoButton(pic,s.id+' · '+s.title):'')+'<span class="shot-state" hidden></span></div>'+
      '<div class="shot-name"><h2>'+esc(s.title)+'</h2><small>'+esc(s.seconds)+' '+window.t('secondsUnit')+' · '+esc(s.aspect)+'</small></div>';
    const chips=edges.map(e=>{
      const node=graph.nodes[e.source],type=e.kind==='input'?window.t('uiSendToH3'):window.t('uiContinuity');
      const kindLabel=e.kind==='input'?'H3':'Context';
      const label=esc(kindLabel+' · '+type+' · '+node.label);
      return '<button type="button" class="edge-chip '+e.kind+'" data-source-jump="'+esc(e.source)+'" data-edge-kind="'+e.kind+'" aria-label="'+label+' · '+window.t('p6JumpToSourceCard')+'" title="'+label+'"><img src="'+esc(thumbUrl(node.image))+'" alt=""><span>'+kindLabel+'</span></button>';
    }).join('');
    const actions='<div class="shot-tools"><div class="source-chips">'+chips+'</div><div class="shot-actions">'+
      shotAction('raw','data-raw',s.id,'Raw prompt / ref ('+refCount+')')+
      shotAction('takes','data-live-shot',s.id,window.t('uiViewTake'),past)+shotAction('edit','data-edit',s.id,window.t('uiEditShot'),past)+'</div></div>';
    html+=panel(s.id,horizontal?[shotX(i),246]:[295,26+i*420],'shot-node',s.id+' · MiniMax H3',
      header+actions+port('data-in','context',window.t('uiBoardContinuityContext'),horizontal?'south context':'left context')+
      port('data-in','input',window.t('uiSendImageH3'),horizontal?'north':'right')+
      port('data-in','input',window.t('uiSendImageH3'),horizontal?'south secondary':'left secondary'));
  });
  html+=panel('@script',horizontal?[-240,246]:[22,46+mediaRow*189],'script-card',window.t('uiProjectScript'),
    '<div class="content"><p class="excerpt">'+esc(event.script)+'</p><button data-edit="@script">'+window.t('uiOpenScript')+'</button></div>');
  return html;
}

const SVG='http://www.w3.org/2000/svg';
function portSide(pin){
  return ['north','south','right','left'].find(side=>pin.classList.contains(side));
}
function pathBetween(start,end,side){
  const vertical=side==='north'||side==='south';
  const distance=vertical?end.y-start.y:end.x-start.x;
  const bend=Math.max(26,Math.min(120,Math.abs(distance)*.53));
  const dx=vertical?0:(side==='right'?bend:-bend);
  const dy=vertical?(side==='south'?bend:-bend):0;
  return 'M '+start.x+' '+start.y+' C '+(start.x+dx)+' '+(start.y+dy)+' '+(end.x-dx)+' '+(end.y-dy)+' '+end.x+' '+end.y;
}
function boardPoint(x,y){
  const rect=$('world').getBoundingClientRect();
  return {x:(x-rect.left)/zoom,y:(y-rect.top)/zoom};
}
function pinPoint(pin){
  const r=pin.getBoundingClientRect();return boardPoint(r.left+r.width/2,r.top+r.height/2);
}
function drawCables(){
  const layer=$('cables');if(!layer)return;
  layer.replaceChildren();
  const byKey=new Map(Array.from($('world').querySelectorAll('.card'),c=>[c.dataset.key,c]));
  for(const edge of event.graph.edges){
    const from=byKey.get(edge.source),to=byKey.get(edge.target);if(!from||!to)continue;
    const output=from.querySelector('[data-out]'),side=portSide(output);
    const pins=Array.from(to.querySelectorAll('[data-in="'+edge.kind+'"]'));
    const opposite={north:'south',south:'north',left:'right',right:'left'};
    const input=pins.find(pin=>pin.classList.contains(opposite[side]))||pins[0];
    const path=document.createElementNS(SVG,'path');
    path.setAttribute('d',pathBetween(pinPoint(output),pinPoint(input),side));
    path.setAttribute('class','wire '+edge.kind);path.dataset.source=edge.source;path.dataset.target=edge.target;
    const hit=path.cloneNode();hit.setAttribute('class','wire-hit');
    const length=path.getTotalLength(),trim=Math.min(18,length/3);
    hit.setAttribute('stroke-dasharray',Math.max(1,length-2*trim)+' '+length);
    hit.setAttribute('stroke-dashoffset',String(-trim));
    hit.addEventListener('click',()=>edgeDialog(edge));
    layer.append(path,hit);
  }
  if(focusedNode&&!byKey.has(focusedNode))focusedNode='';
  paintLinks(focusedNode);
}
function paintLinks(key){
  const linked=new Set();
  for(const line of $('world').querySelectorAll('.wire:not(.draft)')){
    const on=Boolean(key)&&(line.dataset.source===key||line.dataset.target===key);
    line.classList.toggle('lit',on);line.classList.toggle('faint',Boolean(key)&&!on);
    if(on){linked.add(line.dataset.source);linked.add(line.dataset.target);}
  }
  for(const c of $('world').querySelectorAll('.graph-card')){
    c.classList.toggle('tracked',c.dataset.key===key);
    c.classList.toggle('linked',linked.has(c.dataset.key)&&c.dataset.key!==key);
  }
}
function edgeDialog(edge){
  const v=live, media=event.graph.nodes[edge.source];
  modal(window.t('uiConnection')+' '+edge.target,'<p>'+esc(media.label)+' → '+esc(edge.target)+'</p><p>'+
    (edge.kind==='input'?window.t('uiSendMiniMax'):window.t('uiUseContinuityReview'))+'</p>',
    past?'':window.t('uiDisconnect'),()=>mutate({op:'disconnect',...edge},v));
}
function rawDialog(key){
  const data=event.raw[key];
  const edges=event.graph.edges.filter(e=>e.target===key);
  const {prompt,...bindings}=data;
  const media=[];
  if(data.first_frame)media.push([data.references.length?'First Frame':'First Frame · <Picture 1>',data.first_frame]);
  for(const ref of data.references)media.push(['<Picture '+ref.picture+'> · '+ref.label,ref.image]);
  const photos=media.map(([label,path])=>'<figure><a href="'+esc(url()+'/'+path)+'" target="_blank" rel="noopener"><img class="preview" alt="'+esc(label)+'" src="'+esc(url()+'/'+path)+'"></a><figcaption>'+esc(label)+'</figcaption></figure>').join('');
  modal('MiniMax H3 · '+key,'<h3>Raw prompt</h3><pre class="raw-full">'+promptMarkup(prompt)+'</pre>'+
    '<h3>Raw ref</h3>'+photos+'<pre class="raw-full">'+esc(JSON.stringify(bindings,null,2))+'</pre>'+
    '<button id="copyRaw" type="button">'+window.t('uiCopyJson')+'</button><h3>'+window.t('uiLinkedEdges')+'</h3>'+
    edges.map((e,i)=>'<button type="button" class="histrow" data-edge="'+i+'">'+esc(event.graph.nodes[e.source].label)+' · '+(e.kind==='input'?window.t('uiSendToH3'):window.t('uiContinuity'))+'</button>').join(''),'',null);
  $('editor').classList.add('wide');
  $('copyRaw').onclick=async()=>{const json=JSON.stringify(data,null,2);try{await navigator.clipboard.writeText(json);$('copyRaw').textContent=window.t('copyRaw');}catch{let box=$('copySource');if(!box){box=document.createElement('textarea');box.id='copySource';box.readOnly=true;$('copyRaw').after(box);}box.value=json;box.focus();box.select();}};
  $('fields').onclick=e=>{const n=e.target.closest('[data-edge]');if(n)edgeDialog(edges[Number(n.dataset.edge)]);};
}
function setupGraph(){
  const world=$('world');let armed=null, transient=null;
  function clear(){armed=null;transient?.remove();transient=null;world.classList.remove('wiring');}
  function attach(pin){
    if(!armed||!pin)return;
    if(armed.board!==id||armed.version!==live){clear();return;}
    const body={op:'connect',source:armed.key,target:pin.closest('.card').dataset.key,kind:pin.dataset.in};
    const version=armed.version;clear();mutate(body,version).catch(error);
  }
  world.addEventListener('pointerover',e=>{const c=e.target.closest('.graph-card');if(c&&!dragging&&e.pointerType==='mouse')paintLinks(c.dataset.key);});
  world.addEventListener('pointerout',e=>{if(!e.relatedTarget?.closest?.('.graph-card'))paintLinks(focusedNode);});
  world.addEventListener('click',e=>{
    const out=e.target.closest('[data-out]'),pin=e.target.closest('[data-in]');
    const c=e.target.closest('.graph-card'),source=e.target.closest('[data-source-jump]');
    if(source){jump(source.dataset.sourceJump);return;}
    if(c&&!pin&&!out){focusedNode=c.dataset.key;paintLinks(focusedNode);markSequence();}
    if(e.target.closest('[data-raw]')){rawDialog(e.target.closest('[data-raw]').dataset.raw);return;}
    if(past||saving)return;
    if(pin && armed){attach(pin);return;}
    if(out && !armed && e.detail===0){armed={key:out.dataset.out,version:live,board:id};world.classList.add('wiring');}
  });
  world.addEventListener('pointerdown',e=>{
    if(past||saving||e.button!==0)return;
    const out=e.target.closest('[data-out]'),pin=e.target.closest('[data-in]');
    if(pin && armed){e.preventDefault();attach(pin);return;}
    if(!out){clear();return;}
    e.preventDefault();clear();armed={key:out.dataset.out,version:live,board:id};
    const start=pinPoint(out),side=portSide(out);
    const px=e.clientX,py=e.clientY;
    world.classList.add('wiring');out.setPointerCapture(e.pointerId);
    transient=document.createElementNS(SVG,'path');transient.setAttribute('class','wire draft');$('cables').append(transient);
    out.onpointermove=p=>{transient?.setAttribute('d',pathBetween(start,boardPoint(p.clientX,p.clientY),side));};
    out.onpointerup=p=>{
      out.onpointermove=null;out.onpointerup=null;
      const target=document.elementFromPoint(p.clientX,p.clientY)?.closest('[data-in]');
      if(target){attach(target);return;}
      if(Math.hypot(p.clientX-px,p.clientY-py)>5)clear();
    };
    out.onpointercancel=clear;
  });
  document.addEventListener('keydown',e=>{if(e.key==='Escape')clear();});
  $('newAsset').onclick=()=>{
    const v=live;
    modal(window.t('uiAddImageCard'),field('label',window.t('uiCardName'))+options('type',window.t('uiImageType'),refRoles,'character_reference')+
      '<label>'+window.t('uiImageFile')+'<input type="file" id="assetFile" required accept="image/png,image/jpeg,image/webp"></label>',
      window.t('uiAddToBoard'),async()=>{
        const f=$('assetFile').files[0];if(f.size>22*1024*1024)throw Error(window.t('uiImage22Limit'));
        await mutate({op:'add_asset',label:val('label'),role:val('type'),upload:await readUpload(f)},v);
      });
  };
}
window.addEventListener('DOMContentLoaded',setupGraph);
