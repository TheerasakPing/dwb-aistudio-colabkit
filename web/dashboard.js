'use strict';

let catalog = [];
let catalogRequest = 0;
const posterChoices = new Map();
const boardPath = key => '/api/boards/' + key.split('/').map(encodeURIComponent).join('/');
const archiveView = () => location.hash === '#archive';

async function loadCatalog() {
  const request = ++catalogRequest;
  const items = await api('/api/boards');
  if (id || request !== catalogRequest) return;
  catalog = items;
  drawCatalog();
}

function coverUrl(p, index) {
  const filename = p.covers[index].split('/').pop();
  return boardPath(p.id)+'/cover/'+encodeURIComponent(filename);
}

function projectCard(p) {
  const name = esc(p.title);
  const href = '#' + p.id.split('/').map(encodeURIComponent).join('/');
  const chosen = posterChoices.get(p.id);
  const index = p.covers.includes(chosen) ? p.covers.indexOf(chosen) : Math.min(1,p.covers.length-1);
  const cover = index < 0 ? '' : '<img class="poster-image" alt="" src="'+esc(coverUrl(p,index))+'">';
  const frames = p.covers.length<2 ? '' : '<div class="filmstrip" role="group" aria-label="เลือกภาพตัวอย่าง '+name+'">'+p.covers.map((_,i)=>
    '<button type="button" data-frame="'+i+'" aria-label="ดูภาพที่ '+(i+1)+' ของ '+name+'" aria-pressed="'+(i===index)+'"><img alt="" src="'+esc(coverUrl(p,i))+'"></button>').join('')+'</div>';
  const when = new Date(p.updated*1000).toLocaleDateString('th-TH', {day:'numeric',month:'short',year:'2-digit'});
  const status = p.shots ? labels[p.status] : 'ร่าง';
  const duration = Math.floor(p.seconds/60) + ':' + String(p.seconds%60).padStart(2,'0');
  return '<article class="project-tile" data-project="'+esc(p.id)+'"><a class="project-open" href="'+esc(href)+'" aria-label="เปิดกระดาน '+name+'">'+
    '<div class="contact-sheet covers-'+p.covers.length+'">'+(cover||'<span class="empty-cover">ยังไม่มีภาพบนกระดาน</span>')+'</div>'+
    '<span class="project-status" data-state="'+esc(p.status)+'">'+esc(status)+'</span>'+
    '<div class="poster-copy"><p class="tile-meta"><span>'+p.shots+' ช็อต</span><span>'+duration+' นาที</span></p>'+
    '<h2>'+name+'</h2><span class="open-caption">เปิดกระดาน <b aria-hidden="true">↗</b></span></div></a>'+
    '<div class="tile-foot">'+frames+'<span>แก้ไข '+esc(when)+'</span><button type="button" data-manage="'+esc(p.id)+'" aria-label="จัดการ '+name+'">จัดการ <b aria-hidden="true">···</b></button></div></article>';
}

function drawCatalog() {
  const archived = archiveView();
  const query = $('searchProject').value.trim().toLocaleLowerCase('th');
  const available = catalog.filter(p => p.archived === archived);
  const visible = available.filter(p => p.title.toLocaleLowerCase('th').includes(query));
  visible.sort((a,b) => ($('projectOrder').value === 'recent' ? b.updated-a.updated : 0) || a.title.localeCompare(b.title,'th'));
  for (const [tab, state] of [[$('activeTab'),false],[$('archiveTab'),true]]) {
    tab.querySelector('span').textContent = catalog.filter(p=>p.archived===state).length;
    if (state===archived) tab.setAttribute('aria-current','page');
    else tab.removeAttribute('aria-current');
  }
  $('projectGrid').innerHTML = visible.map(projectCard).join('');
  $('catalogMessage').textContent = visible.length ? '' : query ? 'ไม่พบโปรเจกต์ที่ตรงกับคำค้น' :
    archived ? 'ยังไม่มีโปรเจกต์ที่เก็บถาวร' : 'ยังไม่มีโปรเจกต์ที่กำลังใช้งาน';
}

async function manageProject(key) {
  const p = catalog.find(item => item.id===key);
  const snapshot = await api(boardPath(key));
  modal('จัดการโปรเจกต์',field('title','ชื่อโปรเจกต์',snapshot.plan.title)+field('script','บทหรือเรื่องย่อ',snapshot.script,true),
    'บันทึกการแก้ไข',async()=>{
      await api(boardPath(key),{op:'script',version:snapshot.number,title:val('title'),script:val('script')});
      await loadCatalog();
    });
  $('f-script').required=false;
  const archive = document.createElement('button');
  archive.type='button';archive.className='archive-action';
  archive.textContent=p.archived?'นำกลับมาใช้งาน':'เก็บถาวร';
  archive.onclick=async()=>{
    archive.disabled=true;
    try {
      await api(boardPath(key)+'/archive',{archived:!p.archived});
      $('editor').close();await loadCatalog();
      $('catalogMessage').textContent = p.archived?'นำโปรเจกต์กลับมาในแท็บกำลังใช้งานแล้ว':'ย้ายโปรเจกต์ไปยังแท็บเก็บถาวรแล้ว';
    } catch(e) {error(e);archive.disabled=false;}
  };
  // Editing text and shelving the saved project are independent actions.
  const form=$('form');
  form.oninput=()=>{archive.disabled=val('title')!==snapshot.plan.title || val('script')!==snapshot.script;};
  $('editor').addEventListener('close',()=>{form.oninput=null;},{once:true});
  $('formActions').prepend(archive);
}

document.getElementById('searchProject').oninput=drawCatalog;
document.getElementById('projectOrder').onchange=drawCatalog;
document.getElementById('projectGrid').onclick=e=>{
  const frame=e.target.closest('[data-frame]');
  if(frame){
    const tile=frame.closest('[data-project]');
    const project=catalog.find(p=>p.id===tile.dataset.project);
    const index=Number(frame.dataset.frame);
    posterChoices.set(project.id,project.covers[index]);
    tile.querySelector('.poster-image').src=coverUrl(project,index);
    for(const b of tile.querySelectorAll('[data-frame]'))b.setAttribute('aria-pressed',String(b===frame));
    return;
  }
  const button=e.target.closest('[data-manage]');
  if(button)manageProject(button.dataset.manage).catch(error);
};
document.getElementById('createProject').onclick=()=>scriptForm(true);
window.addEventListener('focus',()=>{
  if(!id&&!$('editor').open)loadCatalog().catch(error);
});
