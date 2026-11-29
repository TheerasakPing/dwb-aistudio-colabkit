'use strict';
(() => {
  const dialog = $('cutDialog'), player = $('cutVideo'), build = $('buildCut'), save = $('saveCut'), manifestLink = $('cutManifest');
  const status = $('cutStatus');
  const quality = $('cutQuality');
  let request = 0, spec = null, trims = {};
  const install = $('installFFmpeg'), toolStatus = $('ffmpegStatus');
  let tools = {}, toolRequest = 0, poll = 0, building = false, mergeAfterInstall = false;
  function actions() {
    build.hidden = !spec?.key || spec.ready || tools.state !== 'ready';
    build.disabled = building;
    install.hidden = !['missing','error','installing','unavailable'].includes(tools.state);
    install.disabled = tools.state === 'installing';
    if (install.disabled) install.textContent = 'กำลังติดตั้ง…';
    else if (tools.state === 'unavailable') install.textContent = 'ตรวจอีกครั้ง';
    else install.textContent = spec?.key && !spec.ready ? 'ติดตั้ง FFmpeg และรวมคลิป' : 'ติดตั้ง FFmpeg';
  }
  async function checkTools(start = false) {
    const token = ++toolRequest;
    clearTimeout(poll);
    if (start) {
      tools = {state:'installing'};
      toolStatus.textContent = 'กำลังเริ่มดาวน์โหลด…';
      actions();
    }
    try {
      const data = await api('/api/tools/ffmpeg', start ? {} : undefined);
      if (token !== toolRequest || !dialog.open) return;
      tools = data;
      $('ffmpegTools').dataset.state = data.state;
      if (data.state === 'ready') {
        toolStatus.textContent = 'พร้อมใช้ · ' + data.version + (data.source === 'kit' ? ' · ติดตั้งโดย Kit' : ' · พบในเครื่อง');
      } else if (data.state === 'installing') {
        toolStatus.textContent = data.phase === 'download' ? 'กำลังดาวน์โหลด · ' + data.percent + '%' : 'กำลังตรวจไฟล์และติดตั้ง…';
        poll = setTimeout(checkTools, 900);
      } else {
        toolStatus.textContent = data.message || 'ยังขาดเครื่องมือรวมคลิป · ดาวน์โหลด 119 MB';
      }
      actions();
      if (mergeAfterInstall && data.state === 'ready') {
        mergeAfterInstall = false;
        if (spec?.key && !spec.ready) fetchCut(true);
      }
    } catch (err) {
      if (token !== toolRequest || !dialog.open) return;
      tools = {state:'unavailable'};
      toolStatus.textContent = 'อ่านสถานะ FFmpeg ไม่ได้ · ' + err.message;
      actions();
    }
  }
  function show(data) {
    spec = data;
    $('cutList').replaceChildren(...data.rows.map(row => {
      const item = document.createElement('li');
      const name = document.createElement('strong'), take = document.createElement('span');
      name.textContent = row.shot + ' · ' + row.title;
      take.textContent = row.id ? 'เทค ' + row.take + (quality.value==='2x'?' · 2×':'') + (row.selected ? ' · เลือกไว้' : ' · ล่าสุด') : row.native?'รอ 2×':'รอเทค';
      item.append(name, take);
      if (row.id && Number.isFinite(row.duration) && row.duration > 0) {
        const trim = document.createElement('div');
        trim.className = 'cut-trim-controls';
        const startLabel = document.createElement('label');
        const start = document.createElement('input');
        start.type = 'number'; start.min = '0'; start.max = String(row.duration); start.step = '0.1';
        start.value = String(row.trim_start); start.setAttribute('aria-label', 'จุดเริ่มตัดวินาที ' + row.shot);
        startLabel.append('เริ่ม (วินาที) ', start);
        const endLabel = document.createElement('label');
        const end = document.createElement('input');
        end.type = 'number'; end.min = '0.1'; end.max = String(row.duration); end.step = '0.1';
        end.value = String(row.trim_end); end.setAttribute('aria-label', 'จุดจบตัดวินาที ' + row.shot);
        endLabel.append('จบ (วินาที) ', end);
        const update = () => {
          const a = Number(start.value), b = Number(end.value);
          if (!Number.isFinite(a) || !Number.isFinite(b) || a < 0 || b <= a || b > row.duration + 0.05) {
            status.textContent = 'ช่วงตัดของ ' + row.shot + ' ไม่ถูกต้อง'; return;
          }
          trims[row.shot] = {start:a, end:b};
          fetchCut(false);
        };
        start.addEventListener('change', update); end.addEventListener('change', update);
        trim.append(startLabel, endLabel);
        item.append(trim);
      }
      if(row.native){
        const btn=document.createElement('button');
        btn.textContent='ดูเทค / อัปสเกล';
        btn.onclick=()=>{dialog.close();showLive(row.shot);};
        item.append(btn);
      }
      return item;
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
      status.textContent = 'พร้อมดูต่อเนื่อง · ' + data.rows.length + ' ช็อต';
    } else if (data.key) {
      status.textContent = 'พร้อมรวม ' + data.rows.length + ' ช็อต พร้อมเสียงของแต่ละเทค';
    } else {
      status.textContent = data.rows.length ? (quality.value==='2x'?'รอไฟล์ 2× ของเทคที่เลือกให้ครบทุกช็อต':'ต้องมีเทคที่เสร็จแล้วครบทุกช็อตจึงจะรวมคลิปได้') : 'เพิ่มช็อตบนกระดานก่อนรวมคลิป';
    }
  }
  async function fetchCut(create) {
    const token = ++request, base = url();
    building = create;
    actions();
    status.textContent = create ? 'กำลังรวมภาพและเสียงบนเครื่อง…' : 'กำลังตรวจเทค…';
    try {
      const payload = create ? {key:spec.key, trims} : {trims};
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
    tools = {};
    building = mergeAfterInstall = false;
    toolStatus.textContent = 'กำลังตรวจเครื่อง…';
    $('ffmpegTools').dataset.state = '';
    actions();
    $('cutList').replaceChildren();
    build.hidden = player.hidden = save.hidden = manifestLink.hidden = true;
    dialog.showModal();
    fetchCut(false);
    checkTools();
  };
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
