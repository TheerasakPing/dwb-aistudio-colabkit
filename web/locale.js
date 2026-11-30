'use strict';
(() => {
  const dictionaries = {
    th: {
      language:'ภาษา', archived:'เก็บถาวร', catalog:'คลังโปรเจกต์', createProject:'สร้างโปรเจกต์', localWorkspace:'พื้นที่ทำงานในเครื่อง', searchLabel:'ค้นหาชื่อโปรเจกต์', projectList:'รายการโปรเจกต์', shots:'ช็อต', minutes:'นาที', homeTitle:'คลังโปรเจกต์ · DWB Colab Kit', pending:'รอตรวจ', approved:'รับแผนแล้ว', changes:'ขอแก้ไข', home:'คลังโปรเจกต์', local:'พื้นที่ทำงานในเครื่อง', diagnostics:'ตรวจสุขภาพระบบ', backups:'สำรอง / กู้คืน', create:'สร้างโปรเจกต์', active:'กำลังใช้งาน', archive:'เก็บถาวร', noMatch:'ไม่พบโปรเจกต์ที่ตรงกับคำค้น', noArchived:'ยังไม่มีโปรเจกต์ที่เก็บถาวร', noActive:'ยังไม่มีโปรเจกต์ที่กำลังใช้งาน', search:'ค้นหาชื่อโปรเจกต์', recent:'แก้ไขล่าสุด', byName:'ตามชื่อ', shotOrder:'ลำดับช็อต', chooseProject:'เลือกโปรเจกต์', connection:'ตรวจสถานะ…',
      script:'แก้บท', scenes:'ฉาก', continuity:'ตรวจบท', assetLibrary:'คลังภาพ', shot:'ช็อต', review:'ตรวจแผน', back:'กลับปัจจุบัน', restore:'นำฉบับนี้กลับมา', queue:'คิวเรนเดอร์', fit:'เห็นทั้งกระดาน', backupTitle:'สำรอง / กู้คืนโปรเจกต์', project:'โปรเจกต์', includeRenders:'รวมไฟล์ renders และวิดีโอ', createBackup:'สร้างไฟล์สำรอง', backupFiles:'ไฟล์สำรองในเครื่อง', close:'ปิด', cutTitle:'รวมคลิป', quality:'คุณภาพคลิปรวม', native:'เทคต้นฉบับ', upscale:'เทคอัปสเกล 2×', exportProfile:'โปรไฟล์ส่งออก', audioMixer:'มิกเซอร์เสียงหลายแทร็ก', addAudio:'เพิ่มไฟล์เสียง (สูงสุด 20 MiB)', trackType:'ประเภทแทร็ก', addTrack:'เพิ่มแทร็กเสียง', audioLibrary:'คลังไฟล์เสียงในโปรเจกต์', buildCut:'สร้างคลิปรวม', downloadMp4:'ดาวน์โหลด MP4', liveTitle:'Live Colab', driveTitle:'ตั้งค่า Drive ของโปรเจกต์', saveDrive:'บันทึกการตั้งค่า Drive', folderTitle:'เลือกโฟลเดอร์', folderLocation:'ตำแหน่งบนเครื่อง', goFolder:'ไปที่โฟลเดอร์', folderHome:'ตำแหน่งเริ่มต้น', folderUp:'ขึ้นหนึ่งระดับ', useFolder:'ใช้โฟลเดอร์นี้', draft:'ร่าง', openBoard:'เปิดกระดาน', modified:'แก้ไข', manage:'จัดการ', skipDashboard:'ข้ามไปยังรายการโปรเจกต์', skipBoard:'ข้ามไปยังพื้นที่กระดาน', take:'เทค', partClip:'ส่วนคลิป', selected:'เลือกไว้', latest:'ล่าสุด', waiting2x:'รอ 2×', waitingTake:'รอเทค', readyMachine:'กำลังตรวจเครื่อง…', hasAudio:'พร้อมเสียงของแต่ละเทค', secondsUnit:'วินาที', versionReadOnly:'กำลังดูฉบับ', deleteConfirm:'ยืนยันลบ', confirmDelete:'ยืนยันลบ', confirmDeleteScene:'ยืนยันลบฉาก', chooseFountainFile:'เลือกไฟล์ Fountain ก่อน', fileTooLarge24:'ไฟล์ต้องมีขนาดไม่เกิน 24 MB', buildingAnimatic:'กำลังสร้าง Animatic…', buildAnimatic:'สร้าง / อัปเดต Animatic', copyPromptDone:'คัดลอก Prompt แล้ว', selectPromptCopy:'เลือก Prompt ด้านล่างเพื่อคัดลอก', requestChanges:'ขอแก้ไข', renderReview:'ตรวจแผนก่อนเรนเดอร์', acceptPlan:'รับแผนฉบับนี้', shotMeta:'ช็อต', seconds:'วินาที', version:'ฉบับ', viewVersionReadOnly:'กำลังดูฉบับ', readOnly:'อ่านอย่างเดียว', noSceneStart:'ยังไม่มีฉาก เริ่มจากเพิ่มฉากแรกของเรื่อง', addAct:'＋ เพิ่ม Act', addScene:'＋ เพิ่มฉาก', editStoryOverview:'Story Overview', storyLogline:'Logline', storySynopsis:'Synopsis', storyGenre:'Genre', targetAudience:'Target Audience', premise:'Premise', centralConflict:'Central Conflict', stakes:'Stakes', copyRaw:'คัดลอกแล้ว', installing:'กำลังติดตั้ง…', retry:'ตรวจอีกครั้ง', installFfmpegMerge:'ติดตั้ง FFmpeg และรวมคลิป', installFfmpeg:'ติดตั้ง FFmpeg', startingDownload:'กำลังเริ่มดาวน์โหลด…', ready:'พร้อมใช้', installedByKit:'ติดตั้งโดย Kit', foundLocally:'พบในเครื่อง', downloading:'กำลังดาวน์โหลด', checkingInstalling:'กำลังตรวจไฟล์และติดตั้ง…', missingFfmpeg:'ยังขาดเครื่องมือรวมคลิป · ดาวน์โหลด 119 MB', ffmpegStatusError:'อ่านสถานะ FFmpeg ไม่ได้', gain:'Gain (0–2)', offsetSeconds:'Offset (วินาที)', audioStartSeconds:'เริ่มเสียง (วินาที)', audioEndSeconds:'จบเสียง (วินาที)', removeTimeline:'นำออกจาก Timeline', added:'เพิ่มแล้ว', useTimeline:'ใช้ใน Timeline', audioLibraryLoadError:'โหลดคลังเสียงไม่ได้', chooseAudioFirst:'เลือกไฟล์เสียงก่อน', audioTooLarge:'ไฟล์เสียงเกิน 50 MiB', checkingAddingAudio:'กำลังตรวจและเพิ่มไฟล์เสียง…', audioAdded:'เพิ่มแทร็กเสียงแล้ว', undo:'↶ เลิกทำ', redo:'↷ ทำซ้ำ', invalidTrimRange:'ช่วงตัดไม่ถูกต้อง', splitAt:'✂ แยกที่ตำแหน่ง…', splitPrompt:'ระบุตำแหน่ง Split เป็นวินาที', splitInsideRange:'ตำแหน่ง Split ต้องอยู่ภายในช่วงคลิป', viewTakeUpscale:'ดูเทค / อัปสเกล', transition:'รอยต่อ', cut:'ตัดตรง', crossfade:'Crossfade / Dissolve', readyContinuous:'พร้อมดูต่อเนื่อง', readyToMerge:'พร้อมรวม', waitUpscale:'รอไฟล์ 2× ของเทคที่เลือกให้ครบทุกช็อต', needCompletedTakes:'ต้องมีเทคที่เสร็จแล้วครบทุกช็อตจึงจะรวมคลิปได้', addShotsFirst:'เพิ่มช็อตบนกระดานก่อนรวมคลิป', buildingLocal:'กำลังรวมภาพและเสียงบนเครื่อง…', checkingTakes:'กำลังตรวจเทค…', emptyCover:'ยังไม่มีภาพบนกระดาน', chooseFrame:'เลือกภาพตัวอย่าง', viewFrame:'ดูภาพที่', openBoardAria:'เปิดกระดาน', manageProject:'จัดการโปรเจกต์', projectName:'ชื่อโปรเจกต์', scriptSummary:'บทหรือเรื่องย่อ', saveChanges:'บันทึกการแก้ไข', restoreProject:'นำกลับมาใช้งาน', archiveProject:'เก็บถาวร', archivedSuccess:'ย้ายโปรเจกต์ไปยังแท็บเก็บถาวรแล้ว', restoredToActive:'นำโปรเจกต์กลับมาในแท็บกำลังใช้งานแล้ว', backupRestore:'สำรอง / กู้คืน', backupEmpty:'ยังไม่มีไฟล์สำรองของโปรเจกต์นี้', verify:'ตรวจสอบ', download:'ดาวน์โหลด', restoreAsNew:'กู้คืนเป็นโปรเจกต์ใหม่', backupProgress:'กำลังสำรองและตรวจสอบ checksum…', backupSuccess:'สำรองสำเร็จ', verifying:'กำลังตรวจสอบ…', verified:'ผ่าน', hashValid:'SHA-256 ถูกต้อง', verifyFailed:'ไม่ผ่าน', restoreConfirm:'กู้คืนจาก', restoreQuestion:'เป็นโปรเจกต์ใหม่หรือไม่? โปรเจกต์เดิมจะไม่ถูกเขียนทับ', restoreProgress:'กำลังกู้คืนและตรวจสอบโปรเจกต์…', restoreSuccess:'กู้คืนสำเร็จ · โปรเจกต์ใหม่', restoreWarning:'กู้คืนไฟล์สำเร็จ แต่ Project Inspector พบข้อสังเกต', openRestored:'เปิดโปรเจกต์ที่กู้คืน', files:'ไฟล์',
    },
    en: {
      language:'Language', archived:'Archived', catalog:'Project Library', createProject:'Create project', localWorkspace:'Local workspace', searchLabel:'Search project names', projectList:'Project list', shots:'shots', minutes:'min', homeTitle:'Project Library · DWB Colab Kit', pending:'Pending review', approved:'Plan accepted', changes:'Changes requested', home:'Project Library', local:'Local workspace', diagnostics:'System diagnostics', backups:'Backup / Restore', create:'New project', active:'Active', archive:'Archived', noMatch:'No projects match your search', noArchived:'No archived projects yet', noActive:'No active projects yet', search:'Search projects', recent:'Recently modified', byName:'Name', shotOrder:'Shot sequence', chooseProject:'Select a project', connection:'Checking status…',
      script:'Edit script', scenes:'Scenes', continuity:'Script review', assetLibrary:'Asset library', shot:'Shot', review:'Review plan', back:'Back to latest', restore:'Restore this version', queue:'Render queue', fit:'Fit board to view', backupTitle:'Project Backup / Restore', project:'Project', includeRenders:'Include renders and video files', createBackup:'Create backup', backupFiles:'Local backup files', close:'Close', cutTitle:'Assemble clips', quality:'Output quality', native:'Original takes', upscale:'Upscaled takes 2×', exportProfile:'Export profile', audioMixer:'Multi-track audio mixer', addAudio:'Add audio file (up to 20 MiB)', trackType:'Track type', addTrack:'Add audio track', audioLibrary:'Project audio library', buildCut:'Build final video', downloadMp4:'Download MP4', liveTitle:'Live Colab', driveTitle:'Project Drive settings', saveDrive:'Save Drive settings', folderTitle:'Choose folder', folderLocation:'Local path', goFolder:'Open folder', folderHome:'Home location', folderUp:'Up one level', useFolder:'Use this folder', draft:'Draft', openBoard:'Open board', modified:'Modified', manage:'Manage', skipDashboard:'Skip to project list', skipBoard:'Skip to board workspace', take:'Take', partClip:'Clip segment', selected:'Selected', latest:'Latest', waiting2x:'Waiting for 2×', waitingTake:'Waiting for take', readyMachine:'Checking system…', hasAudio:'with each take’s audio', secondsUnit:'seconds', versionReadOnly:'Viewing version', deleteConfirm:'Delete', confirmDelete:'Delete', confirmDeleteScene:'Delete scene', chooseFountainFile:'Choose a Fountain file first', fileTooLarge24:'File must be 24 MB or smaller', buildingAnimatic:'Building animatic…', buildAnimatic:'Create / Update Animatic', copyPromptDone:'Prompt copied', selectPromptCopy:'Select the prompt below to copy it', requestChanges:'Request changes', renderReview:'Pre-render plan review', acceptPlan:'Approve this plan', shotMeta:'shots', seconds:'seconds', version:'Version', viewVersionReadOnly:'Viewing version', readOnly:'read-only', noSceneStart:'No scenes yet. Add the first scene to begin.', addAct:'＋ Add act', addScene:'＋ Add scene', editStoryOverview:'Story Overview', storyLogline:'Logline', storySynopsis:'Synopsis', storyGenre:'Genre', targetAudience:'Target Audience', premise:'Premise', centralConflict:'Central Conflict', stakes:'Stakes', copyRaw:'Copied', installing:'Installing…', retry:'Check again', installFfmpegMerge:'Install FFmpeg and assemble', installFfmpeg:'Install FFmpeg', startingDownload:'Starting download…', ready:'Ready', installedByKit:'Installed by Kit', foundLocally:'Found locally', downloading:'Downloading', checkingInstalling:'Verifying files and installing…', missingFfmpeg:'Video assembly tools missing · 119 MB download', ffmpegStatusError:'Unable to read FFmpeg status', gain:'Gain (0–2)', offsetSeconds:'Offset (seconds)', audioStartSeconds:'Audio start (seconds)', audioEndSeconds:'Audio end (seconds)', removeTimeline:'Remove from timeline', added:'Added', useTimeline:'Use in timeline', audioLibraryLoadError:'Unable to load audio library', chooseAudioFirst:'Choose an audio file first', audioTooLarge:'Audio file exceeds 50 MiB', checkingAddingAudio:'Validating and adding audio…', audioAdded:'Audio track added', undo:'↶ Undo', redo:'↷ Redo', invalidTrimRange:'Invalid trim range', splitAt:'✂ Split at…', splitPrompt:'Enter split position in seconds', splitInsideRange:'Split position must be inside the clip range', viewTakeUpscale:'View take / Upscale', transition:'Transition', cut:'Cut', crossfade:'Crossfade / Dissolve', readyContinuous:'Ready for continuous playback', readyToMerge:'Ready to assemble', waitUpscale:'Waiting for selected 2× takes for every shot', needCompletedTakes:'Every shot needs a completed take before assembly', addShotsFirst:'Add shots to the board before assembling', buildingLocal:'Assembling video and audio locally…', checkingTakes:'Checking takes…', emptyCover:'No storyboard images yet', chooseFrame:'Choose preview image', viewFrame:'View image', openBoardAria:'Open board', manageProject:'Manage project', projectName:'Project name', scriptSummary:'Script or synopsis', saveChanges:'Save changes', restoreProject:'Restore to active', archiveProject:'Archive', archivedSuccess:'Project moved to Archived', restoredToActive:'Project restored to Active', backupRestore:'Backup / Restore', backupEmpty:'No backups for this project yet', verify:'Verify', download:'Download', restoreAsNew:'Restore as new project', backupProgress:'Creating backup and checking checksum…', backupSuccess:'Backup completed', verifying:'Verifying…', verified:'Passed', hashValid:'SHA-256 valid', verifyFailed:'Failed', restoreConfirm:'Restore', restoreQuestion:'as a new project? The original project will not be overwritten', restoreProgress:'Restoring and validating project…', restoreSuccess:'Restore completed · New project', restoreWarning:'Files restored, but Project Inspector reported warnings', openRestored:'Open restored project', files:'files',
    }
  };
  const ids = {
    catalogTitle:'home', manageBackups:'backups', createProject:'create', activeTab:'active', archiveTab:'archive', projectOrder:'',
    shotCount:'', title:'chooseProject', script:'script', story:'scenes', continuity:'continuity', assetBrowser:'assetLibrary', add:'shot', review:'review',
    back:'back', restore:'restore', queueHeading:'queue', fitBoard:'fit', backupTitle:'backupTitle', backupProject:'', backupRenders:'', createBackup:'createBackup', closeBackup:'close',
    cutTitle:'cutTitle', cutQuality:'', cutProfile:'', cutAudioTitle:'audioMixer', cutAudioFile:'', cutAudioRole:'', uploadCutAudio:'addTrack', cutAudioLibrary:'audioLibrary', buildCut:'buildCut', saveCut:'downloadMp4',
    liveTitle:'liveTitle', driveTitle:'driveTitle', closeDrive:'close', folderTitle:'folderTitle', folderPath:'', folderPathForm:'', folderHome:'folderHome', folderUp:'folderUp', useFolder:'useFolder'
  };
  const textSelectors = {
    '.local-status':'local', '.diagnostics-link':'diagnostics', '.home-link':'home', '.library-head h2':'shotOrder',
    '#openLive > span:first-child':'liveTitle', '#cutAudioTitle':'audioMixer', '#backupForm > label[for="backupProject"]':'project',
    '.backup-library h3':'backupFiles', '#cutDialog > label[for="cutQuality"]':'quality', '#cutDialog > label[for="cutProfile"]':'exportProfile',
    '.cut-audio > label[for="cutAudioFile"]':'addAudio', '.cut-audio > label[for="cutAudioRole"]':'trackType',
    '#backupRenders + *':'includeRenders'
  };
  const attrs = {
    searchProject:{placeholder:'search', 'aria-label':'search'},
    projectOrder:{'aria-label':'recent'},
    skipDashboard:{text:'skipDashboard'}, skipBoard:{text:'skipBoard'}
  };
  let current = 'th';
  const get = key => dictionaries[current][key] || dictionaries.th[key] || key;
  function apply() {
    const d = dictionaries[current];
    document.querySelectorAll('[data-i18n]').forEach(el => { const key = el.dataset.i18n; if (d[key] || dictionaries.th[key]) el.textContent = get(key); });
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => { el.placeholder = get(el.dataset.i18nPlaceholder); });
    document.querySelectorAll('[data-i18n-aria-label]').forEach(el => { el.setAttribute('aria-label', get(el.dataset.i18nAriaLabel)); });
    document.documentElement.lang = current;
    document.title = current === 'en' ? 'Project Library · DWB Colab Kit' : 'คลังโปรเจกต์ · DWB Colab Kit';
    for (const [id,key] of Object.entries(ids)) {
      if (!key) continue;
      const el = document.getElementById(id);
      if (!el) continue;
      if (el.tagName === 'INPUT' && el.type === 'checkbox') continue;
      if (el.tagName === 'SELECT') continue;
      if (id === 'activeTab' || id === 'archiveTab') { const label = el.querySelector('[data-i18n]'); if (label) label.textContent = get(key); continue; }
      if (el.tagName === 'BUTTON' && el.querySelector('svg')) {
        const span = el.querySelector('span'); if (span) span.textContent = get(key);
      } else if (el.children.length === 0) el.textContent = get(key);
    }
    for (const [selector,key] of Object.entries(textSelectors)) {
      const el = document.querySelector(selector); if (!el) continue;
      if (selector === '.diagnostics-link' || selector === '.local-status') {
        const icon = el.querySelector('i,span[aria-hidden="true"]');
        for (const node of [...el.childNodes]) if (node.nodeType === Node.TEXT_NODE) node.textContent = ' ' + get(key) + ' ';
        if (!icon && !el.textContent.trim()) el.textContent = get(key);
      } else el.textContent = get(key);
    }
    for (const [id, config] of Object.entries(attrs)) {
      const el = document.getElementById(id); if (!el) continue;
      if (config.placeholder) el.placeholder = get(config.placeholder);
      if (config['aria-label']) el.setAttribute('aria-label', get(config['aria-label']));
      if (config.text) el.textContent = get(config.text);
    }
    const order = document.getElementById('projectOrder');
    if (order) { order.options[0].textContent = get('recent'); order.options[1].textContent = get('byName'); }
    const renders = document.getElementById('backupRenders');
    if (renders?.parentElement) { for (const node of [...renders.parentElement.childNodes]) if (node.nodeType === Node.TEXT_NODE) node.textContent = get('includeRenders'); }
    const lang = document.getElementById('uiLanguage'); if (lang) lang.value = current;
    window.dispatchEvent(new CustomEvent('localechange', {detail:{locale:current}}));
  }
  function setLocale(locale) {
    if (!dictionaries[locale]) return;
    current = locale;
    try { localStorage.setItem('dwb-ui-language', locale); } catch (_) {}
    apply();
  }
  try { const saved = localStorage.getItem('dwb-ui-language'); if (dictionaries[saved]) current = saved; } catch (_) {}
  window.t = get;
  window.getLocale = () => current;
  window.setLocale = setLocale;
  document.addEventListener('DOMContentLoaded', () => {
    const select = document.getElementById('uiLanguage');
    if (select) select.addEventListener('change', () => setLocale(select.value));
    apply();
  });
})();
