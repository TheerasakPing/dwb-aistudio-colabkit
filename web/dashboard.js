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
  const when = new Date(p.updated*1000).toLocaleDateString(window.getLocale?.()==='en'?'en-US':'th-TH', {day:'numeric',month:'short',year:'2-digit'});
  const status = p.shots ? (window.t ? window.t(p.status) : labels[p.status]) : (window.t ? window.t('draft') : 'ร่าง');
  const duration = Math.floor(p.seconds/60) + ':' + String(p.seconds%60).padStart(2,'0');
  return '<article class="project-tile" data-project="'+esc(p.id)+'"><a class="project-open" href="'+esc(href)+'" aria-label="เปิดกระดาน '+name+'">'+
    '<div class="contact-sheet covers-'+p.covers.length+'">'+(cover||'<span class="empty-cover">ยังไม่มีภาพบนกระดาน</span>')+'</div>'+
    '<span class="project-status" data-state="'+esc(p.status)+'">'+esc(status)+'</span>'+
    '<div class="poster-copy"><p class="tile-meta"><span>'+p.shots+' '+(window.getLocale?.()==='en'?'shots':'ช็อต')+'</span><span>'+duration+' '+(window.getLocale?.()==='en'?'min':'นาที')+'</span></p>'+
    '<h2>'+name+'</h2><span class="open-caption">'+(window.t?window.t('openBoard'):'เปิดกระดาน')+' <b aria-hidden="true">↗</b></span></div></a>'+
    '<div class="tile-foot">'+frames+'<span>'+(window.t?window.t('modified'):'แก้ไข')+' '+esc(when)+'</span><button type="button" data-manage="'+esc(p.id)+'" aria-label="'+(window.t?window.t('manage'):'จัดการ')+' '+name+'">'+(window.t?window.t('manage'):'จัดการ')+' <b aria-hidden="true">···</b></button></div></article>';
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
  $('catalogMessage').textContent = visible.length ? '' : query ? window.t('noMatch') :
    archived ? window.t('noArchived') : window.t('noActive');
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
  const backup = document.createElement('button');
  backup.type='button';backup.className='backup-action';backup.textContent='สำรอง / กู้คืน';
  backup.onclick=()=>{$('editor').close();openBackupManager(key);};
  $('formActions').prepend(backup);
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
window.addEventListener('localechange', () => { if (!id) drawCatalog(); });
window.addEventListener('focus',()=>{
  if(!id&&!$('editor').open)loadCatalog().catch(error);
});

function formatBackupBytes(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  return (bytes / (1024 * 1024 * 1024)).toFixed(2) + ' GB';
}

function openBackupManager(projectId='') {
  const select = $('backupProject');
  select.innerHTML = catalog.map(p => '<option value="'+esc(p.id)+'">'+esc(p.title)+' · '+esc(p.id)+'</option>').join('');
  if (projectId && catalog.some(p => p.id === projectId)) select.value = projectId;
  $('createBackup').disabled = !catalog.length;
  $('backupMessage').textContent = '';
  $('backupDialog').showModal();
  loadBackupList().catch(e => { $('backupMessage').textContent = e.message; });
}

async function loadBackupList() {
  const projectId = $('backupProject').value;
  const slug = projectId.split('/').pop().replace(/[^A-Za-z0-9_.-]+/g,'-').replace(/^[-_.]+|[-_.]+$/g,'').slice(0,80) || 'project';
  const items = await api('/api/backups');
  const relevant = items.filter(item => item.project_id === projectId || (!item.project_id && item.name.startsWith(slug + '-')));
  $('backupList').innerHTML = relevant.length ? relevant.map(item =>
    '<article class="backup-item" data-backup="'+esc(item.name)+'"><div><strong>'+esc(item.name)+'</strong>'+
    '<small>'+formatBackupBytes(item.bytes)+' · '+esc(new Date(item.updated*1000).toLocaleString('th-TH'))+'</small>'+
    '<span class="backup-verify" role="status"></span></div><div class="backup-actions">'+
    '<button type="button" data-verify="'+esc(item.name)+'">ตรวจสอบ</button>'+
    '<a href="/api/backups/'+encodeURIComponent(item.name)+'/download">ดาวน์โหลด</a>'+
    '<button type="button" data-restore="'+esc(item.name)+'">กู้คืนเป็นโปรเจกต์ใหม่</button></div></article>'
  ).join('') : '<p class="backup-empty">ยังไม่มีไฟล์สำรองของโปรเจกต์นี้</p>';
}

document.addEventListener('DOMContentLoaded', () => {
$('manageBackups').onclick = () => openBackupManager();
$('backupProject').onchange = () => loadBackupList().catch(e => { $('backupMessage').textContent = e.message; });
$('closeBackup').onclick = () => $('backupDialog').close();
$('backupForm').onsubmit = async e => {
  e.preventDefault();
  const projectId = $('backupProject').value;
  if (!projectId) return;
  const button = $('createBackup');
  button.disabled = true;
  $('backupMessage').textContent = 'กำลังสำรองและตรวจสอบ checksum…';
  try {
    const result = await api(boardPath(projectId)+'/backup', {
      include_renders: $('backupRenders').checked
    });
    $('backupMessage').textContent = 'สำรองสำเร็จ · '+result.files+' ไฟล์ · '+formatBackupBytes(result.bytes);
    await loadBackupList();
  } catch (e) {
    $('backupMessage').textContent = e.message;
  } finally {
    button.disabled = false;
  }
};
$('backupList').onclick = async e => {
  const verify = e.target.closest('[data-verify]');
  const restore = e.target.closest('[data-restore]');
  if (verify) {
    const name = verify.dataset.verify;
    const row = verify.closest('[data-backup]');
    const status = row.querySelector('.backup-verify');
    verify.disabled = true;
    status.textContent = 'กำลังตรวจสอบ…';
    try {
      const result = await api('/api/backups/'+encodeURIComponent(name)+'/verify');
      status.textContent = 'ผ่าน · '+result.files+' ไฟล์ · SHA-256 ถูกต้อง';
    } catch (err) {
      status.textContent = 'ไม่ผ่าน · '+err.message;
    } finally {
      verify.disabled = false;
    }
  }
  if (restore) {
    const name = restore.dataset.restore;
    if (!window.confirm('กู้คืนจาก '+name+' เป็นโปรเจกต์ใหม่หรือไม่? โปรเจกต์เดิมจะไม่ถูกเขียนทับ')) return;
    restore.disabled = true;
    $('backupMessage').textContent = 'กำลังกู้คืนและตรวจสอบโปรเจกต์…';
    try {
      const result = await api('/api/backups/'+encodeURIComponent(name)+'/restore', {});
      await loadCatalog();
      $('backupMessage').textContent = result.project_valid ?
        'กู้คืนสำเร็จ · โปรเจกต์ใหม่ '+result.id :
        'กู้คืนไฟล์สำเร็จ แต่ Project Inspector พบข้อสังเกต · '+result.id;
      const link = document.createElement('a');
      link.href = '#'+result.id;
      link.textContent = 'เปิดโปรเจกต์ที่กู้คืน';
      link.className = 'backup-restored-link';
      link.addEventListener('click', () => $('backupDialog').close());
      $('backupMessage').append(' ', link);
      await loadBackupList();
    } catch (err) {
      $('backupMessage').textContent = err.message;
    } finally {
      restore.disabled = false;
    }
  }
};

});
