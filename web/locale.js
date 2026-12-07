'use strict';
(() => {
  const dictionaries = {
    th: {
      language:'ภาษา', archived:'เก็บถาวร', catalog:'คลังโปรเจกต์', createProject:'สร้างโปรเจกต์', localWorkspace:'พื้นที่ทำงานในเครื่อง', searchLabel:'ค้นหาชื่อโปรเจกต์', projectList:'รายการโปรเจกต์', shots:'ช็อต', minutes:'นาที', homeTitle:'คลังโปรเจกต์ · DWB Colab Kit', pending:'รอตรวจ', approved:'รับแผนแล้ว', changes:'ขอแก้ไข', inputLegend:'Input / ส่งเข้า H3', inputLegendDesc:'ภาพที่ใช้เป็นอินพุตสร้างวิดีโอ', contextLegend:'Context / ความต่อเนื่อง', contextLegendDesc:'ภาพอ้างอิงประกอบการตรวจบนกระดาน ไม่ส่งเข้า H3', dragToConnect:'ลากจุดจากการ์ดภาพไปยังช่องรับของช็อตเพื่อกำหนดชนิดความสัมพันธ์', timelineInvalidOrder:'ลำดับ Timeline ต้องมี Shot ID ครบและไม่ซ้ำ', notFound:'ไม่พบข้อมูล', home:'คลังโปรเจกต์', local:'พื้นที่ทำงานในเครื่อง', diagnostics:'ตรวจสุขภาพระบบ', backups:'สำรอง / กู้คืน', create:'สร้างโปรเจกต์', active:'กำลังใช้งาน', archive:'เก็บถาวร', noMatch:'ไม่พบโปรเจกต์ที่ตรงกับคำค้น', noArchived:'ยังไม่มีโปรเจกต์ที่เก็บถาวร', noActive:'ยังไม่มีโปรเจกต์ที่กำลังใช้งาน', search:'ค้นหาชื่อโปรเจกต์', recent:'แก้ไขล่าสุด', byName:'ตามชื่อ', shotOrder:'ลำดับช็อต', chooseProject:'เลือกโปรเจกต์', connection:'ตรวจสถานะ…',
      script:'แก้บท', scenes:'ฉาก', continuity:'ตรวจบท', assetLibrary:'คลังภาพ', shot:'ช็อต', review:'ตรวจแผน', back:'กลับปัจจุบัน', restore:'นำฉบับนี้กลับมา', queue:'คิวเรนเดอร์', fit:'เห็นทั้งกระดาน', backupTitle:'สำรอง / กู้คืนโปรเจกต์', project:'โปรเจกต์', includeRenders:'รวมไฟล์ renders และวิดีโอ', createBackup:'สร้างไฟล์สำรอง', backupFiles:'ไฟล์สำรองในเครื่อง', close:'ปิด', cutTitle:'รวมคลิป', quality:'คุณภาพคลิปรวม', native:'เทคต้นฉบับ', upscale:'เทคอัปสเกล 2×', exportProfile:'โปรไฟล์ส่งออก', audioMixer:'มิกเซอร์เสียงหลายแทร็ก', addAudio:'เพิ่มไฟล์เสียง (สูงสุด 20 MiB)', trackType:'ประเภทแทร็ก', addTrack:'เพิ่มแทร็กเสียง', audioLibrary:'คลังไฟล์เสียงในโปรเจกต์', buildCut:'สร้างคลิปรวม', downloadMp4:'ดาวน์โหลด MP4', liveTitle:'Live Colab', driveTitle:'ตั้งค่า Drive ของโปรเจกต์', saveDrive:'บันทึกการตั้งค่า Drive', folderTitle:'เลือกโฟลเดอร์', folderLocation:'ตำแหน่งบนเครื่อง', goFolder:'ไปที่โฟลเดอร์', folderHome:'ตำแหน่งเริ่มต้น', folderUp:'ขึ้นหนึ่งระดับ', useFolder:'ใช้โฟลเดอร์นี้', draft:'ร่าง', openBoard:'เปิดกระดาน', modified:'แก้ไข', manage:'จัดการ', skipDashboard:'ข้ามไปยังรายการโปรเจกต์', skipBoard:'ข้ามไปยังพื้นที่กระดาน', take:'เทค', partClip:'ส่วนคลิป', selected:'เลือกไว้', latest:'ล่าสุด', waiting2x:'รอ 2×', waitingTake:'รอเทค', readyMachine:'กำลังตรวจเครื่อง…', hasAudio:'พร้อมเสียงของแต่ละเทค', secondsUnit:'วินาที', versionReadOnly:'กำลังดูฉบับ', deleteConfirm:'ยืนยันลบ', confirmDelete:'ยืนยันลบ', confirmDeleteScene:'ยืนยันลบฉาก', chooseFountainFile:'เลือกไฟล์ Fountain ก่อน', fileTooLarge24:'ไฟล์ต้องมีขนาดไม่เกิน 24 MB', buildingAnimatic:'กำลังสร้าง Animatic…', buildAnimatic:'สร้าง / อัปเดต Animatic', copyPromptDone:'คัดลอก Prompt แล้ว', selectPromptCopy:'เลือก Prompt ด้านล่างเพื่อคัดลอก', requestChanges:'ขอแก้ไข', renderReview:'ตรวจแผนก่อนเรนเดอร์', acceptPlan:'รับแผนฉบับนี้', shotMeta:'ช็อต', seconds:'วินาที', version:'ฉบับ', viewVersionReadOnly:'กำลังดูฉบับ', readOnly:'อ่านอย่างเดียว', noSceneStart:'ยังไม่มีฉาก เริ่มจากเพิ่มฉากแรกของเรื่อง', addAct:'＋ เพิ่ม Act', addScene:'＋ เพิ่มฉาก', editStoryOverview:'Story Overview', storyLogline:'Logline', storySynopsis:'Synopsis', storyGenre:'Genre', targetAudience:'Target Audience', premise:'Premise', centralConflict:'Central Conflict', stakes:'Stakes', copyRaw:'คัดลอกแล้ว', installing:'กำลังติดตั้ง…', retry:'ตรวจอีกครั้ง', installFfmpegMerge:'ติดตั้ง FFmpeg และรวมคลิป', installFfmpeg:'ติดตั้ง FFmpeg', startingDownload:'กำลังเริ่มดาวน์โหลด…', ready:'พร้อมใช้', installedByKit:'ติดตั้งโดย Kit', foundLocally:'พบในเครื่อง', downloading:'กำลังดาวน์โหลด', checkingInstalling:'กำลังตรวจไฟล์และติดตั้ง…', missingFfmpeg:'ยังขาดเครื่องมือรวมคลิป · ดาวน์โหลด 119 MB', ffmpegStatusError:'อ่านสถานะ FFmpeg ไม่ได้', gain:'Gain (0–2)', offsetSeconds:'Offset (วินาที)', audioStartSeconds:'เริ่มเสียง (วินาที)', audioEndSeconds:'จบเสียง (วินาที)', removeTimeline:'นำออกจาก Timeline', added:'เพิ่มแล้ว', useTimeline:'ใช้ใน Timeline', audioLibraryLoadError:'โหลดคลังเสียงไม่ได้', chooseAudioFirst:'เลือกไฟล์เสียงก่อน', audioTooLarge:'ไฟล์เสียงเกิน 50 MiB', checkingAddingAudio:'กำลังตรวจและเพิ่มไฟล์เสียง…', audioAdded:'เพิ่มแทร็กเสียงแล้ว', undo:'↶ เลิกทำ', redo:'↷ ทำซ้ำ', invalidTrimRange:'ช่วงตัดไม่ถูกต้อง', splitAt:'✂ แยกที่ตำแหน่ง…', splitPrompt:'ระบุตำแหน่ง Split เป็นวินาที', splitInsideRange:'ตำแหน่ง Split ต้องอยู่ภายในช่วงคลิป', viewTakeUpscale:'ดูเทค / อัปสเกล', transition:'รอยต่อ', cut:'ตัดตรง', crossfade:'Crossfade / Dissolve', readyContinuous:'พร้อมดูต่อเนื่อง', readyToMerge:'พร้อมรวม', waitUpscale:'รอไฟล์ 2× ของเทคที่เลือกให้ครบทุกช็อต', needCompletedTakes:'ต้องมีเทคที่เสร็จแล้วครบทุกช็อตจึงจะรวมคลิปได้', addShotsFirst:'เพิ่มช็อตบนกระดานก่อนรวมคลิป', buildingLocal:'กำลังรวมภาพและเสียงบนเครื่อง…', checkingTakes:'กำลังตรวจเทค…', emptyCover:'ยังไม่มีภาพบนกระดาน', chooseFrame:'เลือกภาพตัวอย่าง', viewFrame:'ดูภาพที่', openBoardAria:'เปิดกระดาน', manageProject:'จัดการโปรเจกต์', projectName:'ชื่อโปรเจกต์', scriptSummary:'บทหรือเรื่องย่อ', saveChanges:'บันทึกการแก้ไข', restoreProject:'นำกลับมาใช้งาน', archiveProject:'เก็บถาวร', archivedSuccess:'ย้ายโปรเจกต์ไปยังแท็บเก็บถาวรแล้ว', restoredToActive:'นำโปรเจกต์กลับมาในแท็บกำลังใช้งานแล้ว', backupRestore:'สำรอง / กู้คืน', backupEmpty:'ยังไม่มีไฟล์สำรองของโปรเจกต์นี้', verify:'ตรวจสอบ', download:'ดาวน์โหลด', restoreAsNew:'กู้คืนเป็นโปรเจกต์ใหม่', backupProgress:'กำลังสำรองและตรวจสอบ checksum…', backupSuccess:'สำรองสำเร็จ', verifying:'กำลังตรวจสอบ…', verified:'ผ่าน', hashValid:'SHA-256 ถูกต้อง', verifyFailed:'ไม่ผ่าน', restoreConfirm:'กู้คืนจาก', restoreQuestion:'เป็นโปรเจกต์ใหม่หรือไม่? โปรเจกต์เดิมจะไม่ถูกเขียนทับ', restoreProgress:'กำลังกู้คืนและตรวจสอบโปรเจกต์…', restoreSuccess:'กู้คืนสำเร็จ · โปรเจกต์ใหม่', restoreWarning:'กู้คืนไฟล์สำเร็จ แต่ Project Inspector พบข้อสังเกต', openRestored:'เปิดโปรเจกต์ที่กู้คืน', files:'ไฟล์',liveQueuedAt:'เข้าคิว', livePublishedAt:'ส่ง', liveStartedAt:'เริ่ม', liveClaimedAt:'รับงานประมาณ', livePrepare:'เตรียมโมเดล', liveUpscale:'อัปสเกล', liveCreateClip:'สร้างคลิป', liveRender:'เรนเดอร์', liveReceivedClip:'รับคลิป', liveEnded:'สิ้นสุด', liveApproximately:'ประมาณ',liveQueued:'รอคิว', liveSending:'กำลังส่งไป Colab', liveRendering:'กำลังเรนเดอร์', liveCancelPending:'กำลังยืนยันการยกเลิก', liveDone:'พร้อมดู', liveFailed:'ไม่สำเร็จ', liveCancelled:'ยกเลิกแล้ว', liveWaitColab:'รอยืนยันสถานะจาก Colab', liveDoneClip:'เสร็จแล้ว · คลิปพร้อมดู', liveColabRendering:'Colab รับแล้ว · กำลังเรนเดอร์', liveSentWait:'ส่งแล้ว · รอ Colab รับ', liveQueueWait:'รอยืนยันจาก Colab', liveCancelConfirm:'กำลังยืนยันการยกเลิก', liveColabAccepted:'Colab รับแล้ว', liveWaitAccept:'รอ Colab รับ', liveSendingNow:'กำลังส่ง', liveQueueCount:'รอ', liveQueuedTakes:'เทค', liveTimeDetails:'รายละเอียดเวลา', liveQueueOrder:'คิวของกระดาน', liveInputTake:'อินพุตของเทค', liveRemoveQueue:'นำออกจากคิว', liveCancelTake:'ยกเลิกเทค', liveRestartConfirm:'เริ่มเซสชันใหม่และยกเลิกเทคที่ยังรอคิว? เทคที่ส่งไปแล้วจะรอผลจาก Notebook เดิม', liveEnqueueing:'กำลังเข้าคิว…', liveCheckSubmission:'ตรวจการส่งอีกครั้ง', liveDriveNewSession:'การเปลี่ยนปลายทางใช้กับเซสชันใหม่ เทคที่ส่งแล้วรับผลจากปลายทางเดิม', liveSavedLocally:'บันทึกสำหรับโปรเจกต์นี้บนเครื่องนี้', folderReading:'กำลังอ่านโฟลเดอร์…', folderNoChildren:'ไม่มีโฟลเดอร์ย่อย', folderNoResponse:'โฟลเดอร์ไม่ตอบสนอง เลือกตำแหน่งอื่นหรือลองอีกครั้ง', folderOpenFailed:'เปิดโฟลเดอร์ไม่ได้', folderChooseDriveFirst:'เลือก My Drive บนเครื่องก่อน', folderChooseMyDrive:'เลือก My Drive บนเครื่อง', folderChooseWork:'เลือกโฟลเดอร์งาน', liveConnectionFailed:'เชื่อมต่อเว็บกระดานในเครื่องไม่ได้', liveCannotCheck:'ตรวจสถานะไม่ได้', liveDisconnected:'ขาดการติดต่อกับ Notebook', liveWaitNotebookSync:'ขาดการติดต่อ · รอ Notebook เดิมซิงก์ผล', liveWaitNotebookOpen:'รอเปิด Notebook', liveReadingQueue:'กำลังอ่านคิว…', liveWaitNotebook:'รอ Notebook พร้อมรับเทค', liveT4Limit:'T4 รองรับช็อต 4–5 วินาที', liveUpscaleAfter:'อัปสเกล 2× หลังรัน', liveRunTake:'รัน 1 เทค', liveWaitOldSession:'รอผลจากเซสชันเดิม', liveRunAgain:'รันเทคใหม่', liveManifest:'Generation Manifest', liveManifestJson:'Manifest JSON',
    },
    en: {
      language:'Language', archived:'Archived', catalog:'Project Library', createProject:'Create project', localWorkspace:'Local workspace', searchLabel:'Search project names', projectList:'Project list', shots:'shots', minutes:'min', homeTitle:'Project Library · DWB Colab Kit', pending:'Pending review', approved:'Plan accepted', changes:'Changes requested', inputLegend:'Input / H3 input', inputLegendDesc:'Image used as video-generation input', contextLegend:'Context / continuity', contextLegendDesc:'Reference image for board review; not sent to H3', dragToConnect:'Drag a port from an image card to a shot input to define the relationship type', timelineInvalidOrder:'Timeline order must contain every Shot ID exactly once', notFound:'Not found', home:'Project Library', local:'Local workspace', diagnostics:'System diagnostics', backups:'Backup / Restore', create:'New project', active:'Active', archive:'Archived', noMatch:'No projects match your search', noArchived:'No archived projects yet', noActive:'No active projects yet', search:'Search projects', recent:'Recently modified', byName:'Name', shotOrder:'Shot sequence', chooseProject:'Select a project', connection:'Checking status…',
      script:'Edit script', scenes:'Scenes', continuity:'Script review', assetLibrary:'Asset library', shot:'Shot', review:'Review plan', back:'Back to latest', restore:'Restore this version', queue:'Render queue', fit:'Fit board to view', backupTitle:'Project Backup / Restore', project:'Project', includeRenders:'Include renders and video files', createBackup:'Create backup', backupFiles:'Local backup files', close:'Close', cutTitle:'Assemble clips', quality:'Output quality', native:'Original takes', upscale:'Upscaled takes 2×', exportProfile:'Export profile', audioMixer:'Multi-track audio mixer', addAudio:'Add audio file (up to 20 MiB)', trackType:'Track type', addTrack:'Add audio track', audioLibrary:'Project audio library', buildCut:'Build final video', downloadMp4:'Download MP4', liveTitle:'Live Colab', driveTitle:'Project Drive settings', saveDrive:'Save Drive settings', folderTitle:'Choose folder', folderLocation:'Local path', goFolder:'Open folder', folderHome:'Home location', folderUp:'Up one level', useFolder:'Use this folder', draft:'Draft', openBoard:'Open board', modified:'Modified', manage:'Manage', skipDashboard:'Skip to project list', skipBoard:'Skip to board workspace', take:'Take', partClip:'Clip segment', selected:'Selected', latest:'Latest', waiting2x:'Waiting for 2×', waitingTake:'Waiting for take', readyMachine:'Checking system…', hasAudio:'with each take’s audio', secondsUnit:'seconds', versionReadOnly:'Viewing version', deleteConfirm:'Delete', confirmDelete:'Delete', confirmDeleteScene:'Delete scene', chooseFountainFile:'Choose a Fountain file first', fileTooLarge24:'File must be 24 MB or smaller', buildingAnimatic:'Building animatic…', buildAnimatic:'Create / Update Animatic', copyPromptDone:'Prompt copied', selectPromptCopy:'Select the prompt below to copy it', requestChanges:'Request changes', renderReview:'Pre-render plan review', acceptPlan:'Approve this plan', shotMeta:'shots', seconds:'seconds', version:'Version', viewVersionReadOnly:'Viewing version', readOnly:'read-only', noSceneStart:'No scenes yet. Add the first scene to begin.', addAct:'＋ Add act', addScene:'＋ Add scene', editStoryOverview:'Story Overview', storyLogline:'Logline', storySynopsis:'Synopsis', storyGenre:'Genre', targetAudience:'Target Audience', premise:'Premise', centralConflict:'Central Conflict', stakes:'Stakes', copyRaw:'Copied', installing:'Installing…', retry:'Check again', installFfmpegMerge:'Install FFmpeg and assemble', installFfmpeg:'Install FFmpeg', startingDownload:'Starting download…', ready:'Ready', installedByKit:'Installed by Kit', foundLocally:'Found locally', downloading:'Downloading', checkingInstalling:'Verifying files and installing…', missingFfmpeg:'Video assembly tools missing · 119 MB download', ffmpegStatusError:'Unable to read FFmpeg status', gain:'Gain (0–2)', offsetSeconds:'Offset (seconds)', audioStartSeconds:'Audio start (seconds)', audioEndSeconds:'Audio end (seconds)', removeTimeline:'Remove from timeline', added:'Added', useTimeline:'Use in timeline', audioLibraryLoadError:'Unable to load audio library', chooseAudioFirst:'Choose an audio file first', audioTooLarge:'Audio file exceeds 50 MiB', checkingAddingAudio:'Validating and adding audio…', audioAdded:'Audio track added', undo:'↶ Undo', redo:'↷ Redo', invalidTrimRange:'Invalid trim range', splitAt:'✂ Split at…', splitPrompt:'Enter split position in seconds', splitInsideRange:'Split position must be inside the clip range', viewTakeUpscale:'View take / Upscale', transition:'Transition', cut:'Cut', crossfade:'Crossfade / Dissolve', readyContinuous:'Ready for continuous playback', readyToMerge:'Ready to assemble', waitUpscale:'Waiting for selected 2× takes for every shot', needCompletedTakes:'Every shot needs a completed take before assembly', addShotsFirst:'Add shots to the board before assembling', buildingLocal:'Assembling video and audio locally…', checkingTakes:'Checking takes…', emptyCover:'No storyboard images yet', chooseFrame:'Choose preview image', viewFrame:'View image', openBoardAria:'Open board', manageProject:'Manage project', projectName:'Project name', scriptSummary:'Script or synopsis', saveChanges:'Save changes', restoreProject:'Restore to active', archiveProject:'Archive', archivedSuccess:'Project moved to Archived', restoredToActive:'Project restored to Active', backupRestore:'Backup / Restore', backupEmpty:'No backups for this project yet', verify:'Verify', download:'Download', restoreAsNew:'Restore as new project', backupProgress:'Creating backup and checking checksum…', backupSuccess:'Backup completed', verifying:'Verifying…', verified:'Passed', hashValid:'SHA-256 valid', verifyFailed:'Failed', restoreConfirm:'Restore', restoreQuestion:'as a new project? The original project will not be overwritten', restoreProgress:'Restoring and validating project…', restoreSuccess:'Restore completed · New project', restoreWarning:'Files restored, but Project Inspector reported warnings', openRestored:'Open restored project', files:'files',liveQueuedAt:'Queued at', livePublishedAt:'Sent', liveStartedAt:'Started', liveClaimedAt:'Claimed around', livePrepare:'Model setup', liveUpscale:'Upscaling', liveCreateClip:'Generating clip', liveRender:'Rendering', liveReceivedClip:'Clip received', liveEnded:'Ended', liveApproximately:'about',liveQueued:'Queued', liveSending:'Sending to Colab', liveRendering:'Rendering', liveCancelPending:'Confirming cancellation', liveDone:'Ready to view', liveFailed:'Failed', liveCancelled:'Cancelled', liveWaitColab:'Waiting for Colab status confirmation', liveDoneClip:'Completed · clip ready', liveColabRendering:'Colab accepted · rendering', liveSentWait:'Sent · waiting for Colab', liveQueueWait:'Awaiting Colab confirmation', liveCancelConfirm:'Confirming cancellation', liveColabAccepted:'Colab accepted', liveWaitAccept:'Waiting for Colab', liveSendingNow:'Sending', liveQueueCount:'Queued', liveQueuedTakes:'takes', liveTimeDetails:'Timing details', liveQueueOrder:'Board queue', liveInputTake:'Take inputs', liveRemoveQueue:'Remove from queue', liveCancelTake:'Cancel take', liveRestartConfirm:'Start a new session and cancel queued takes? Submitted takes will continue on the previous Notebook', liveEnqueueing:'Queuing…', liveCheckSubmission:'Check submission again', liveDriveNewSession:'Destination changes apply to new sessions; submitted takes remain on the previous destination', liveSavedLocally:'Saved locally for this project', folderReading:'Reading folders…', folderNoChildren:'No subfolders', folderNoResponse:'Folder did not respond. Choose another location or try again', folderOpenFailed:'Unable to open folder', folderChooseDriveFirst:'Choose local My Drive first', folderChooseMyDrive:'Choose local My Drive', folderChooseWork:'Choose project folder', liveConnectionFailed:'Unable to connect to the local board', liveCannotCheck:'Unable to check status', liveDisconnected:'Disconnected from Notebook', liveWaitNotebookSync:'Disconnected · waiting for the previous Notebook to sync', liveWaitNotebookOpen:'Waiting for Notebook to open', liveReadingQueue:'Reading queue…', liveWaitNotebook:'Waiting for Notebook to be ready', liveT4Limit:'T4 supports shots of 4–5 seconds', liveUpscaleAfter:'Upscale 2× after rendering', liveRunTake:'Run one take', liveWaitOldSession:'Waiting for previous session', liveRunAgain:'Run another take', liveManifest:'Generation Manifest', liveManifestJson:'Manifest JSON',
    }
  };
  Object.assign(dictionaries.th, {
    queueWaiting:'รอคิว', queueTakes:'เทค', queueSending:'กำลังส่งไป Colab', queueRendering:'กำลังเรนเดอร์', queueCancelConfirm:'กำลังยืนยันการยกเลิก', takeReady:'พร้อมดู', takeFailed:'ไม่สำเร็จ', takeCancelled:'ยกเลิกแล้ว',
    waitingColab:'รอยืนยันสถานะจาก Colab', clipReady:'เสร็จแล้ว · คลิปพร้อมดู', colabRendering:'Colab รับแล้ว · กำลังเรนเดอร์', sentWaiting:'ส่งแล้ว · รอ Colab รับ', queuedStatus:'รอคิว',
    queuedAt:'เข้าคิว', sentAt:'ส่ง', startedAt:'เริ่ม', workerClaimedAt:'รับงานประมาณ', modelPrep:'เตรียมโมเดล', upscaling:'อัปสเกล', createClip:'สร้างคลิป', rendering:'เรนเดอร์', clipReceived:'รับคลิป', ended:'สิ้นสุด', approximate:'ประมาณ',
    shotReference:'ภาพอ้างอิงของช็อต', openClip:'เปิดคลิป', totalTime:'เวลารวม', timeDetails:'รายละเอียดเวลา', waitingColabStatus:'รอยืนยันจาก Colab', cancelling:'กำลังยืนยันการยกเลิก', colabReceived:'Colab รับแล้ว', waitingColabReceive:'รอ Colab รับ', sending:'กำลังส่ง', queuePosition:'รอคิว',
    connect:'เชื่อมต่อ', openLiveToConnect:'เปิด Live Colab เพื่อเชื่อมต่อ Notebook', disconnected:'ขาดการติดต่อ', connecting:'กำลังเชื่อมต่อ', waitingNotebook:'รอ Notebook', preparingNotebook:'เตรียม', runningShot:'กำลังรัน', readyForTake:'พร้อมรับเทค', cannotCheckStatus:'ตรวจสถานะไม่ได้',
    useTake:'ใช้เทค', takeNumber:'เทค', selectedTake:'เลือกใช้แล้ว', original:'ต้นฉบับ', previewT4:'พรีวิว T4', upscale2x:'อัปสเกล 2×', watchOriginal:'ดูต้นฉบับ', watch2x:'ดู 2×',
    notebookDrive:'Notebook & Drive', chooseDrive:'เลือก My Drive เพื่อเชื่อม Colab', driveSettings:'ตั้งค่า Drive', chooseDriveFolder:'เลือกโฟลเดอร์ Drive', oldSession:'เซสชันเดิม', startNewSession:'เริ่มเซสชันใหม่', prepareNotebook:'เตรียม Notebook', uploadNotebook:'อัปโหลด Notebook ใน Colab → เลือก L4 หรือ T4 → Run all', downloadNotebook:'ดาวน์โหลด Notebook', t4Preview:'T4 · พรีวิวทดลอง 4–5 วินาที · ใช้ L4 สำหรับ RelayVSR 2×', restartFor2x:'เริ่มเซสชันใหม่เพื่อใช้ 2×',
    runUpscale:'อัปสเกล 2× หลังรัน', returnCurrent:'กลับฉบับปัจจุบันก่อน', approvePlanFirst:'รับแผนฉบับนี้ก่อนรัน', waitNotebookReady:'รอ Notebook พร้อมรับเทค', t4ShotLimit:'T4 รองรับช็อต 4–5 วินาที', runNewTake:'รันเทคใหม่', runOneTake:'รัน 1 เทค', boardQueue:'คิวของกระดาน', renderQueueOrder:'ลำดับคิวเรนเดอร์',
    takeHistory:'ประวัติเทค', noTakes:'ยังไม่มีเทค', takeInput:'อินพุตของเทค', cancelTake:'ยกเลิกเทค', retryOriginal:'Retry ด้วย Input เดิม', viewClip:'ดูคลิป', compareOriginal2x:'เทียบต้นฉบับ / 2×', chooseTake:'เลือกใช้', reviewNote:'ข้อสังเกตเรื่องภาพ การแสดง ความต่อเนื่อง หรือเสียง', reviewResult:'ผลการตรวจ', saveReview:'บันทึก Review', pendingReview:'รอตรวจ', passed:'ผ่าน', failedReview:'ไม่ผ่าน',
    driveSessionNote:'การเปลี่ยนปลายทางใช้กับเซสชันใหม่ เทคที่ส่งแล้วรับผลจากปลายทางเดิม', driveSavedLocal:'บันทึกสำหรับโปรเจกต์นี้บนเครื่องนี้', readingQueue:'กำลังอ่านคิว…', readingFolder:'กำลังอ่านโฟลเดอร์…', noSubfolders:'ไม่มีโฟลเดอร์ย่อย', folderUnresponsive:'โฟลเดอร์ไม่ตอบสนอง เลือกตำแหน่งอื่นหรือลองอีกครั้ง', openFolderFailed:'เปิดโฟลเดอร์ไม่ได้', chooseLocalDrive:'เลือก My Drive บนเครื่องก่อน', chooseLocalDriveTitle:'เลือก My Drive บนเครื่อง', chooseWorkFolder:'เลือกโฟลเดอร์งาน', startNewSessionConfirm:'เริ่มเซสชันใหม่และยกเลิกเทคที่ยังรอคิว? เทคที่ส่งไปแล้วจะรอผลจาก Notebook เดิม',
    manifestTitle:'Generation Manifest', manifestJson:'Manifest JSON', provider:'Provider', revision:'Revision', recipe:'Recipe', gpu:'GPU', seed:'Seed', parent:'Parent', outputHash:'Output SHA-256', outputSize:'Output size', bytes:'bytes',
    connectNotebook:'ยังไม่ได้เชื่อมต่อ', waitingOldNotebook:'ขาดการติดต่อ · รอ Notebook เดิมซิงก์ผล', waitingOpenNotebook:'รอเปิด Notebook', notConnected:'ยังไม่ได้เชื่อมต่อ', driveDesktopHint:'เปิด Drive for desktop หรือตรวจโฟลเดอร์อีกครั้ง',
    checkStatusFailed:'ตรวจสถานะไม่ได้', localBoardUnavailable:'เชื่อมต่อเว็บกระดานในเครื่องไม่ได้', selectOtherFolder:'เลือกตำแหน่งอื่นหรือลองอีกครั้ง',
  });
  Object.assign(dictionaries.en, {
    queueWaiting:'Queued', queueTakes:'takes', queueSending:'Sending to Colab', queueRendering:'Rendering', queueCancelConfirm:'Confirming cancellation', takeReady:'Ready to view', takeFailed:'Failed', takeCancelled:'Cancelled',
    waitingColab:'Waiting for Colab status confirmation', clipReady:'Completed · clip ready', colabRendering:'Colab received · rendering', sentWaiting:'Sent · waiting for Colab', queuedStatus:'Queued',
    queuedAt:'Queued', sentAt:'Sent', startedAt:'Started', workerClaimedAt:'Claimed around', modelPrep:'Model preparation', upscaling:'Upscaling', createClip:'Generating clip', rendering:'Rendering', clipReceived:'Clip received', ended:'Ended', approximate:'about',
    shotReference:'Shot reference image', openClip:'Open clip', totalTime:'Total time', timeDetails:'Timing details', waitingColabStatus:'Waiting for Colab confirmation', cancelling:'Confirming cancellation', colabReceived:'Colab received', waitingColabReceive:'Waiting for Colab', sending:'Sending', queuePosition:'Queue',
    connect:'Connect', openLiveToConnect:'Open Live Colab to connect the notebook', disconnected:'Disconnected', connecting:'Connecting', waitingNotebook:'Waiting for notebook', preparingNotebook:'Preparing', runningShot:'Running', readyForTake:'Ready for takes', cannotCheckStatus:'Unable to check status',
    useTake:'Use take', takeNumber:'Take', selectedTake:'Selected', original:'Original', previewT4:'T4 preview', upscale2x:'Upscale 2×', watchOriginal:'View original', watch2x:'View 2×',
    notebookDrive:'Notebook & Drive', chooseDrive:'Choose My Drive to connect Colab', driveSettings:'Drive settings', chooseDriveFolder:'Choose Drive folder', oldSession:'Previous session', startNewSession:'Start new session', prepareNotebook:'Prepare notebook', uploadNotebook:'Upload notebook in Colab → select L4 or T4 → Run all', downloadNotebook:'Download notebook', t4Preview:'T4 · 4–5 second preview · use L4 for RelayVSR 2×', restartFor2x:'Start a new session to use 2×',
    runUpscale:'Upscale 2× after rendering', returnCurrent:'Return to the latest version first', approvePlanFirst:'Approve this plan before rendering', waitNotebookReady:'Waiting for notebook to be ready', t4ShotLimit:'T4 supports 4–5 second shots', runNewTake:'Run another take', runOneTake:'Run 1 take', boardQueue:'Board queue', renderQueueOrder:'Render queue order',
    takeHistory:'Take history', noTakes:'No takes yet', takeInput:'Take inputs', cancelTake:'Cancel take', retryOriginal:'Retry with original input', viewClip:'View clip', compareOriginal2x:'Compare original / 2×', chooseTake:'Select take', reviewNote:'Notes on image, performance, continuity, or sound', reviewResult:'Review result', saveReview:'Save review', pendingReview:'Pending', passed:'Passed', failedReview:'Rejected',
    driveSessionNote:'Destination changes apply to new sessions. Submitted takes remain on the previous destination.', driveSavedLocal:'Saved locally for this project', readingQueue:'Loading queue…', readingFolder:'Reading folders…', noSubfolders:'No subfolders', folderUnresponsive:'Folder is not responding. Choose another location or try again.', openFolderFailed:'Unable to open folder', chooseLocalDrive:'Choose a local My Drive first', chooseLocalDriveTitle:'Choose local My Drive', chooseWorkFolder:'Choose project folder', startNewSessionConfirm:'Start a new session and cancel queued takes? Submitted takes will continue on the previous notebook.',
    manifestTitle:'Generation Manifest', manifestJson:'Manifest JSON', provider:'Provider', revision:'Revision', recipe:'Recipe', gpu:'GPU', seed:'Seed', parent:'Parent', outputHash:'Output SHA-256', outputSize:'Output size', bytes:'bytes',
    connectNotebook:'Not connected', waitingOldNotebook:'Disconnected · waiting for previous notebook to sync results', waitingOpenNotebook:'Waiting for notebook to open', notConnected:'Not connected', driveDesktopHint:'Open Drive for desktop or check the folder again',
    checkStatusFailed:'Unable to check status', localBoardUnavailable:'Cannot connect to the local board', selectOtherFolder:'Choose another location or try again',
  });

  Object.assign(dictionaries.th, {
    liveShotTake:'เทคของ', liveOriginal:'ต้นฉบับ', liveUseTake:'ใช้เทค', liveTakePrefix:'เทค', liveDisconnected:'ขาดการติดต่อ', liveConnectingWait:'กำลังเชื่อมต่อ · รอ Notebook', livePreparing:'กำลังเชื่อมต่อ · เตรียม', liveRunning:'กำลังรัน', liveSendingShot:'กำลังส่ง', liveConnected:'เชื่อมต่อแล้ว', liveConnectedNotebook:'เชื่อมต่อ Notebook บน', liveReadyNotebook:'เชื่อมต่อ Notebook แล้ว', liveNotConnected:'ยังไม่ได้เชื่อมต่อ', liveNotebookDrive:'Notebook & Drive', livePreviousSession:'เซสชันเดิม', liveUploadNotebook:'อัปโหลด Notebook ใน Colab → เลือก L4 หรือ T4 → Run all', liveDownloadNotebook:'ดาวน์โหลด Notebook', liveT4Preview:'T4 · พรีวิวทดลอง 4–5 วินาที · ใช้ L4 สำหรับ RelayVSR 2×', liveNewSession2x:'เริ่มเซสชันใหม่เพื่อใช้ 2×', liveStartNewSession:'เริ่มเซสชันใหม่', livePrepareNotebook:'เตรียม Notebook', liveOpenDriveDesktop:'เปิด Drive for desktop หรือตรวจโฟลเดอร์อีกครั้ง', liveView2x:'กำลังดู 2× · ดูต้นฉบับ', liveViewOriginal:'กำลังดูต้นฉบับ · ดู 2×', liveTakeOriginal:'เทคต้นฉบับ', liveShotCount:'ช็อต', liveRetryOriginal:'Retry ด้วย Input เดิม', liveReview:'Review', liveQueuePosition:'รอคิว',
  });
  Object.assign(dictionaries.en, {
    liveShotTake:'Take for', liveOriginal:'Original', liveUseTake:'Use take', liveTakePrefix:'Take', liveDisconnected:'Disconnected', liveConnectingWait:'Connecting · waiting for Notebook', livePreparing:'Connecting · preparing', liveRunning:'Running', liveSendingShot:'Sending', liveConnected:'Connected', liveConnectedNotebook:'Notebook connected on', liveReadyNotebook:'Notebook connected', liveNotConnected:'Not connected', liveNotebookDrive:'Notebook & Drive', livePreviousSession:'Previous session', liveUploadNotebook:'Upload the Notebook in Colab → select L4 or T4 → Run all', liveDownloadNotebook:'Download Notebook', liveT4Preview:'T4 · 4–5 second preview · use L4 for RelayVSR 2×', liveNewSession2x:'Start a new session to use 2×', liveStartNewSession:'Start new session', livePrepareNotebook:'Prepare Notebook', liveOpenDriveDesktop:'Open Drive for desktop or check the folder again', liveView2x:'Viewing 2× · View original', liveViewOriginal:'Viewing original · View 2×', liveTakeOriginal:'Original take', liveShotCount:'shots', liveRetryOriginal:'Retry with original input', liveReview:'Review', liveQueuePosition:'Queued',
  });
  Object.assign(dictionaries.th, {dialogueTrack:'บทสนทนา', ambienceTrack:'บรรยากาศ', musicTrack:'ดนตรี'});
  Object.assign(dictionaries.en, {dialogueTrack:'Dialogue', ambienceTrack:'Ambience', musicTrack:'Music'});
  Object.assign(dictionaries.th, {livePriority:'ความสำคัญ', livePriorityNormal:'ปกติ', livePriorityHigh:'สูง', livePriorityLow:'ต่ำ'});
  Object.assign(dictionaries.en, {livePriority:'Priority', livePriorityNormal:'Normal', livePriorityHigh:'High', livePriorityLow:'Low'});

  Object.assign(dictionaries.th, {liveAttempt:'ครั้งที่', liveSelected:'เลือกใช้แล้ว', liveReviewNote:'บันทึก Review', liveReviewHint:'ข้อสังเกตเรื่องภาพ การแสดง ความต่อเนื่อง หรือเสียง', liveReviewResult:'ผลการตรวจ', liveSaveReview:'บันทึก Review', liveHistory:'ประวัติเทค', liveNoTakes:'ยังไม่มีเทค'});
  Object.assign(dictionaries.en, {liveAttempt:'Attempt', liveSelected:'Selected', liveReviewNote:'Review note', liveReviewHint:'Notes on image, performance, continuity, or sound', liveReviewResult:'Review result', liveSaveReview:'Save review', liveHistory:'Take history', liveNoTakes:'No takes yet'});
  const uiEnglish = {
    'โครงสร้างองก์และบีต':'Act & Beat Structure',
    'ยังไม่มี Act เริ่มจากกำหนดโครงสร้างเรื่อง':'No acts yet. Start by defining the story structure.',
    '＋ เพิ่ม Act':'+ Add act',
    'ยังไม่มีฉาก เริ่มจากเพิ่มฉากแรกของเรื่อง':'No scenes yet. Add the first scene to begin.',
    '＋ เพิ่มฉาก':'+ Add scene',
    'แก้ไข Story Overview':'Edit Story Overview',
    'Themes (คั่นแต่ละธีมด้วยเครื่องหมาย ,)':'Themes (separate each theme with a comma)',
    'บันทึก Story Overview':'Save Story Overview',
    'ชื่อองก์':'Act title',
    'ชื่อบีต':'Beat title',
    'ลำดับ':'Order',
    'สรุปองก์':'Act summary',
    'รายละเอียดบีต':'Beat description',
    'Act ที่สังกัด':'Parent act',
    'Scene ที่เกี่ยวข้อง':'Related scene',
    'บันทึก':'Save',
    'ยังไม่ผูกฉาก':'Unassigned scene',
    'ข้อแก้ไข':'Requested changes',
    'ก่อนแก้':'Before',
    'ข้อเสนอ':'Proposal',
    'รอตรวจ':'Pending review',
    'อนุมัติแล้ว':'Approved',
    'ปฏิเสธ':'Rejected',
    'อนุมัติและเขียนลง Story':'Approve and apply to Story',
    'เหตุผลที่ปฏิเสธ':'Rejection reason',
    'ปฏิเสธข้อเสนอ':'Reject suggestion',
    'บันทึกข้อเสนอแล้ว — Story ต้นฉบับยังไม่เปลี่ยน':'Suggestion saved — the original Story is unchanged',
    'อนุมัติข้อเสนอและบันทึกเป็น Revision ใหม่แล้ว':'Suggestion approved and saved as a new Revision',
    'ปฏิเสธข้อเสนอแล้ว — Story ไม่เปลี่ยนแปลง':'Suggestion rejected — the Story is unchanged',
    'บทของโปรเจกต์':'Project script',
    'ชื่อโปรเจกต์':'Project title',
    'บท':'Script',
    'บันทึกบท':'Save script',
    'บท Fountain, Story Bible, Storyboard PDF/CSV, BOARD, continuity report, JSON และภาพพร้อม manifest SHA-256':'Fountain screenplay, Story Bible, Storyboard PDF/CSV, board, continuity report, JSON, and images with a SHA-256 manifest',
    'Story Bible · ตัวละคร':'Story Bible · Characters',
    'Story Bible · สถานที่':'Story Bible · Locations',
    'Story Bible · พร็อพ':'Story Bible · Props',
    'Story Bible · เครื่องแต่งกาย':'Story Bible · Wardrobe',
    'ตัวละคร':'Characters',
    'สถานที่':'Locations',
    'พร็อพ':'Props',
    'เครื่องแต่งกาย':'Wardrobe',
    'ยังไม่มีข้อมูลตัวละคร เพิ่มรายการแรกเพื่อใช้ใน Scene Breakdown':'No character entries yet. Add the first character for the scene breakdown.',
    'ยังไม่มีข้อมูลสถานที่ เพิ่มรายการแรกเพื่อใช้ใน Scene Breakdown':'No location entries yet. Add the first location for the scene breakdown.',
    'ยังไม่มีข้อมูลพร็อพ เพิ่มรายการแรกเพื่อใช้ใน Scene Breakdown':'No prop entries yet. Add the first prop for the scene breakdown.',
    'ยังไม่มีข้อมูลเครื่องแต่งกาย เพิ่มรายการแรกเพื่อใช้ใน Scene Breakdown':'No wardrobe entries yet. Add the first wardrobe item for the scene breakdown.',
    '＋ เพิ่มตัวละคร':'+ Add character',
    '＋ เพิ่มสถานที่':'+ Add location',
    '＋ เพิ่มพร็อพ':'+ Add prop',
    '＋ เพิ่มเครื่องแต่งกาย':'+ Add wardrobe item',
    'ตรวจสอบความต่อเนื่อง':'Continuity Check',
    'ข้อค้นพบ':'Findings',
    'ต้องแก้ไข':'Must fix',
    'ควรตรวจสอบ':'Review recommended',
    'ข้อมูลประกอบ':'Informational',
    'การตรวจนี้เป็นแบบอ่านอย่างเดียว ไม่แก้ไขบท ฉาก ช็อต หรือตัวละครโดยอัตโนมัติ':'This is a read-only review. It does not automatically modify the script, scenes, shots, or characters.',
    'ทุกข้อค้นพบมี source path สำหรับย้อนกลับไปยังข้อมูลต้นทาง':'Every finding includes a source path back to the original data.',
    'คลังภาพ · Asset Browser':'Asset Library · Asset Browser',
    'ค้นหาชื่อ, ไฟล์ หรือ SHA-256':'Search labels, files, or SHA-256',
    'ค้นหาคลังภาพ':'Search asset library',
    'กรองสถานะ':'Filter by status',
    'ทุกสถานะ':'All statuses',
    'มีการใช้งาน':'Referenced',
    'ยังไม่ถูกใช้งาน':'Orphaned',
    'ไฟล์หาย':'Missing file',
    'Hash ไม่ตรง':'Hash mismatch',
    'อ่านไม่ได้':'Unreadable',
    'ไม่มีไฟล์':'File missing',
    'ยังไม่มีการอ้างอิงในช็อต':'Not referenced by any shot',
    'โปรเจกต์นี้ยังไม่มี Asset':'This project has no assets yet.',
    'ไม่พบภาพที่ตรงกับตัวกรอง':'No assets match these filters.',
    'คลังนี้อ่านจาก Asset Registry จริง ไม่แก้ไขหรือลบไฟล์อัตโนมัติ · ตรวจสอบโครงสร้างโปรเจกต์ผ่าน':'This view reads the real Asset Registry. It does not modify or delete files automatically. Project structure check passed.',
    'AI Director · Agent QC':'AI Director · Agent QC',
    'Agent ทำงานแบบ local deterministic reviewer ในเวอร์ชันนี้: อ่าน Story/Generation Manifest, ตรวจด้วยกฎจริง และบันทึกผลพร้อม hash ไม่มีการเรียกโมเดลภายนอกหรือแก้ไขบท/ไฟล์/คิว Render':'In this version, the agent is a local deterministic reviewer. It reads the Story and Generation Manifest, applies explicit rules, and records results with hashes. It does not call external models or modify scripts, files, or the render queue.',
    '＋ ตรวจความต่อเนื่องของ Story':'+ Review Story continuity',
    '＋ ตรวจไฟล์ Media/Manifest':'+ Review media and manifest',
    'ยังไม่มี Agent Task ในโปรเจกต์นี้':'No agent tasks in this project yet.',
    'ข้อเสนอจะไม่เปลี่ยน Story จนกว่าจะตรวจ Diff และกดอนุมัติ การเรียก AI จะส่งข้อมูลเฉพาะเมื่อผู้ใช้กดสร้างข้อเสนอ และใช้ค่าที่ตั้งไว้ในเครื่อง':'Suggestions never change the Story until you review the diff and approve. Data is sent to an AI provider only when you explicitly generate a suggestion, using the settings stored on this device.',
    'ยังไม่ได้ตั้งค่า AI Provider — ใช้ Prompt helper เพื่อส่งไปยัง AI ภายนอกแล้วนำผลกลับมาสร้างข้อเสนอได้':'No AI provider is configured. Use the prompt helper with an external AI, then bring the result back as a suggestion.',
    '＋ สร้างข้อเสนอจาก AI ภายนอก / เขียนเอง':'+ Create suggestion with external AI / write manually',
    'ยังไม่มีข้อเสนอในโปรเจกต์นี้':'No suggestions in this project yet.',
    'ข้อเสนอและ Audit Trail ถูกเก็บในโฟลเดอร์โปรเจกต์และรวมอยู่ใน Backup/Restore':'Suggestions and the audit trail are stored in the project folder and included in Backup/Restore.',
    'Storyboard · ลำดับเฟรม':'Storyboard · Frame Order',
    'สร้างวิดีโอร่างจาก First Frame ของทุกช็อตตามลำดับและระยะเวลาจริง สามารถแนบ Scratch audio เพื่อใช้ตรวจจังหวะได้':'Create a draft video from each shot’s First Frame using the actual order and duration. Optional scratch audio can be added to review timing.',
    'ไม่พบ FFmpeg/ffprobe บนเครื่อง ต้องติดตั้งก่อนสร้าง Animatic':'FFmpeg/ffprobe was not found. Install it before creating an animatic.',
    'ยังไม่มี Animatic สำหรับ Revision นี้':'No animatic for this revision yet.',
    'สัดส่วนวิดีโอ':'Video aspect ratio',
    'Scratch audio (ไม่บังคับ · WAV/MP3/M4A/AAC/OGG · ไม่เกิน 20 MB)':'Scratch audio (optional · WAV/MP3/M4A/AAC/OGG · up to 20 MB)',
    'สร้าง / อัปเดต Animatic':'Create / Update Animatic',
    'ไฟล์อยู่ใน renders/animatics และจะถูกรวมใน Backup เมื่อเลือก “รวม renders”':'Files are stored in renders/animatics and included in backups when “Include renders” is selected.',
    'ลำดับจากบนลงล่างคือ frame order จริง การเลื่อนจะบันทึกเป็น revision ใหม่ และบันทึก Storyboard อยู่ในข้อมูลของแต่ละช็อต':'Top-to-bottom order is the actual frame order. Reordering creates a new revision, and storyboard data is stored with each shot.',
    'ยังไม่มีเฟรมในฉากนี้':'No frames in this scene yet.',
    'เพิ่มฉากและช็อตก่อนจัด Storyboard':'Add scenes and shots before arranging the storyboard.',
    'เลื่อนขึ้น':'Move up',
    'เลื่อนลง':'Move down',
    'บทภาพยนตร์ · Fountain':'Screenplay · Fountain',
    'ฉาก':'Scenes',
    'ตัวละคร':'Characters',
    'บทพูด':'Dialogue',
    'คำ':'Words',
    'ไม่พบ Scene Heading มาตรฐาน เนื้อหาต้นฉบับยังคงอยู่ครบ':'No standard scene headings were found. The original content remains unchanged.',
    'ยังไม่พบ Character Cue':'No character cues found.',
    'ดาวน์โหลดต้นฉบับ .fountain':'Download original .fountain file',
    'นำเข้าไฟล์ Fountain (.fountain / .txt)':'Import Fountain file (.fountain / .txt)',
    'นำเข้าและบันทึกเป็นฉบับใหม่':'Import and save as a new revision',
    'ส่งออกโปรเจกต์':'Export Project',
    'ดาวน์โหลด PDF':'Download PDF',
    'ดาวน์โหลด CSV':'Download CSV',
    'ดาวน์โหลด ZIP Package':'Download ZIP package',
    'การส่งออกเป็นแบบอ่านอย่างเดียว ไม่สร้าง Revision และไม่แก้ไฟล์ต้นฉบับ':'Export is read-only. It does not create a revision or modify source files.',
    'ไฟล์ทั้งหมดอ้างอิงจาก Revision':'All files are based on revision',
    'บทภาพยนตร์พร้อมรองรับภาษาไทยและรักษาบรรทัดต้นฉบับ':'Screenplay PDF supports Thai and preserves original line breaks.',
    'ภาพเฟรม ฉาก ระยะเวลา กล้อง เสียง และบันทึกกำกับ':'Frames, scenes, duration, camera, sound, and director notes.',
    'ฉาก สถานที่ นักแสดง พร็อพ และชุด':'Scenes, locations, cast, props, and wardrobe.',
    'ลำดับเฟรม ฉาก ระยะเวลา กล้อง เสียง และบันทึก':'Frame order, scenes, duration, camera, sound, and notes.',
    'ตัวละคร (0)':'Characters (0)',
    'สถานที่ (0)':'Locations (0)',
    'พร็อพ (0)':'Props (0)',
    'เครื่องแต่งกาย (0)':'Wardrobe (0)',
    'หัวฉาก (เช่น INT. ห้องนอน - NIGHT)':'Scene heading (e.g. INT. Bedroom - NIGHT)',
    'สรุปเหตุการณ์ในฉาก':'Scene summary',
    'ลำดับฉาก':'Scene order',
    'สถานะฉาก':'Scene status',
    'วางแผน':'Planned',
    'พร้อมถ่าย':'Ready to shoot',
    'ถ่ายแล้ว':'Shot',
    'ตรวจแล้ว':'Reviewed',
    'องก์':'Act',
    'ไม่ระบุองก์':'No act specified',
    'ไม่ระบุสถานที่':'No location specified',
    'ตัวละครในฉาก':'Characters in scene',
    'พร็อพในฉาก':'Props in scene',
    'เครื่องแต่งกายในฉาก':'Wardrobe in scene',
    'บันทึกฉาก':'Save scene',
    'ชื่อตัวละคร':'Character name',
    'บทบาท':'Role',
    'ช่วงอายุ':'Age range',
    'บุคลิก':'Personality',
    'แรงจูงใจ':'Motivation',
    'เป้าหมาย':'Goal',
    'ความขัดแย้ง':'Conflict',
    'พัฒนาการตัวละคร':'Character arc',
    'ภูมิหลัง':'Backstory',
    'รูปลักษณ์':'Appearance',
    'น้ำเสียง':'Voice',
    'ชื่อสถานที่':'Location name',
    'ประเภท':'Type',
    'ภายใน':'Interior',
    'ภายนอก':'Exterior',
    'ผสม':'Mixed',
    'เสมือน':'Virtual',
    'รายละเอียด':'Description',
    'ช่วงเวลา':'Time of day',
    'ไม่ระบุ':'Unspecified',
    'รุ่งเช้า':'Dawn',
    'กลางวัน':'Day',
    'พลบค่ำ':'Dusk',
    'กลางคืน':'Night',
    'ต่อเนื่อง':'Continuous',
    'สภาพอากาศ':'Weather',
    'แนวทางแสง':'Lighting',
    'ชื่อพร็อพ':'Prop name',
    'เจ้าของ':'Owner',
    'สภาพ/สถานะ':'Condition / status',
    'บันทึกความต่อเนื่อง':'Continuity notes',
    'ชื่อชุด/เครื่องแต่งกาย':'Wardrobe item name',
    'ตัวละครที่สวมใส่':'Worn by character',
    'ภาพอ้างอิง':'Reference image',
    'เอาภาพอ้างอิงเดิมออก':'Remove existing reference image',
    'บันทึกข้อมูล':'Save details',
    'สร้างข้อเสนอ Story':'Create Story suggestion',
    'เลือกส่วนที่จะเสนอแก้ไข ระบบเก็บค่าปัจจุบันและค่าที่เสนอเพื่อให้เปรียบเทียบก่อนอนุมัติ':'Choose what to propose. Current and proposed values are saved for comparison before approval.',
    'ชื่อข้อเสนอ':'Suggestion title',
    'เหตุผล / เป้าหมาย':'Rationale / goal',
    'ส่วนของ Story ที่ต้องการเสนอ':'Story field to update',
    'ข้อมูลปัจจุบัน (อ่านอย่างเดียว)':'Current value (read-only)',
    'ข้อมูลที่เสนอใหม่':'Proposed value',
    'คัดลอก Prompt สำหรับ AI':'Copy AI prompt',
    'ฟิลด์ประเภท Array ต้องใส่ JSON array ที่ถูกต้อง ระบบจะตรวจ Schema และความสัมพันธ์ก่อนบันทึกข้อเสนอ':'Array fields must contain valid JSON arrays. The schema and relationships are checked before saving.',
    'บันทึกเป็นข้อเสนอ (ยังไม่แก้บท)':'Save suggestion (script unchanged)',
    'กรอกข้อมูลที่เสนอใหม่':'Enter the proposed value',
    'วางผลลัพธ์จาก AI หรือเขียนข้อเสนอที่นี่':'Paste AI output or write your suggestion here',
    'ฟิลด์นี้ต้องเป็น JSON ที่ถูกต้อง':'This field must contain valid JSON',

    'DWB Colab Kit หน้าหลัก':'DWB Colab Kit home',
    'สถานะโปรเจกต์':'Project status',
    'ค้นหาชื่อโปรเจกต์':'Search project names',
    'ค้นหาโปรเจกต์':'Search projects',
    'เรียงโปรเจกต์':'Sort projects',
    'รายการโปรเจกต์':'Project list',
    'ลำดับช็อต':'Shot order',
    'เครื่องมือโปรเจกต์':'Project tools',
    'รวมคลิป':'Combine clips',
    'ใช้กับ Agent':'Use with Agent',
    'ประวัติ':'History',
    'จัดกระดาน':'Arrange board',
    'ภาพกับช็อต':'Images and shots',
    'แก้บท':'Edit script',
    'Agent ตรวจคุณภาพ':'Agent quality review',
    'ตรวจความต่อเนื่อง':'Continuity check',
    'จัดลำดับ Storyboard':'Arrange Storyboard',
    'เพิ่มการ์ดภาพ':'Add image card',
    'เพิ่มช็อต':'Add shot',
    'สถานะเทคของกระดาน':'Board take status',
    'ลำดับคิวเรนเดอร์':'Render queue order',
    'คำอธิบายเส้นเชื่อม':'Connection description',
    'พื้นที่กระดาน':'Board area',
    'จัดทุกการ์ดให้อยู่ในมุมมอง':'Fit all cards in view',
    'ย่อ':'Zoom out',
    'กลับไปที่ 100%':'Reset to 100%',
    'ขยาย':'Zoom in',
    'ปิด':'Close',
    'คลังไฟล์เสียงที่บันทึก':'Saved audio library',
    'รายการแทร็กเสียง':'Audio track list',
    'ลำดับเทคในคลิป':'Clip take order',
    'ดูภาพที่ขนาดจริง':'View image at original size',
    'ปิดภาพขยาย':'Close enlarged image',
    'สถานะเทค':'Take status',
    'เลือกโฟลเดอร์หรือวางพาธจากเครื่องนี้':'Choose a local folder or paste a path',
    'ยกเลิก':'Cancel',
    'เลือกจากรายการ หรือวางพาธเต็ม':'Choose from the list or paste a full path',

    'กำลังตรวจสถานะ…':'Checking status…',
    'ตรวจสถานะ…':'Checking status…',
    'ตั้งค่า Drive ของโปรเจกต์':'Configure project Drive',
    '1. เลือก My Drive ที่ซิงก์บนเครื่องนี้':'1. Choose My Drive synced on this device',
    'เปิด Google Drive for desktop แล้วเลือกโฟลเดอร์หลักของ My Drive ในบัญชีที่จะใช้กับ Colab':'Open Google Drive for desktop and choose the My Drive root for the account used with Colab',
    'เลือก My Drive…':'Choose My Drive…',
    '2. โฟลเดอร์งานของโปรเจกต์ภายใน My Drive':'2. Project workspace folder inside My Drive',
    'ใช้ชื่อที่แนะนำ พิมพ์ชื่อใหม่ หรือเลือกโฟลเดอร์เดิม เว็บสร้างโฟลเดอร์งานเมื่อกดเตรียม Notebook':'Use the suggested name, enter a new one, or choose an existing folder. The app creates it when preparing the Notebook.',
    'เลือกโฟลเดอร์งาน…':'Choose project folder…',
    'คิวบนเครื่อง':'Local queue',
    'คิวใน Notebook':'Notebook queue',
    'บันทึกการตั้งค่า Drive':'Save Drive settings',
    'เลือกโฟลเดอร์':'Choose folder',
    'ตำแหน่งบนเครื่อง':'Local path',
    'ไปที่โฟลเดอร์':'Go to folder',
    'ตำแหน่งเริ่มต้น':'Home',
    'ขึ้นหนึ่งระดับ':'Up one level',
    'ใช้โฟลเดอร์นี้':'Use this folder',
    'สำรอง / กู้คืนโปรเจกต์':'Backup / Restore Project',
    'รวมไฟล์ renders และวิดีโอ':'Include renders and videos',
    'สร้างไฟล์สำรอง':'Create backup',
    'ไฟล์สำรองในเครื่อง':'Local backups',
    'กำลังตรวจเครื่อง…':'Checking this device…',
    'ติดตั้ง FFmpeg':'Install FFmpeg',
    'คุณภาพคลิปรวม':'Combined clip quality',
    'เทคต้นฉบับ':'Original takes',
    'เทคอัปสเกล 2×':'2× upscaled takes',
    'โปรไฟล์ส่งออก':'Export profile',
    'มิกเซอร์เสียงหลายแทร็ก':'Multi-track audio mixer',
    'เพิ่มไฟล์เสียง (สูงสุด 20 MiB)':'Add audio file (up to 20 MiB)',
    'ประเภทแทร็ก':'Track type',
    'Dialogue · บทสนทนา':'Dialogue',
    'Ambience · บรรยากาศ':'Ambience',
    'Music · ดนตรี':'Music',
    'เพิ่มแทร็กเสียง':'Add audio track',
    'คลังไฟล์เสียงในโปรเจกต์':'Project audio library',
    'สร้างคลิปรวม':'Build combined clip',
    'ดาวน์โหลด MP4':'Download MP4',
    'ดาวน์โหลด Export Manifest (JSON)':'Download Export Manifest (JSON)',

    'AI Provider พร้อมใช้งาน':'AI Provider is ready',
    'สร้างข้อเสนอด้วย AI':'Generate AI proposal',
    'สร้างข้อเสนอด้วย AI Provider':'Generate proposal with AI Provider',
    'ส่วนที่ต้องการพัฒนา':'Target to develop',
    'คำสั่งเพิ่มเติม เช่น โทนเรื่อง จุดประสงค์ หรือข้อจำกัด':'Additional instructions, e.g. tone, purpose, or constraints',
    'สร้างข้อเสนอเพื่อรอตรวจ':'Generate proposal for review',

  };
  const uiOriginalText = new WeakMap();
  const uiOriginalAttributes = new WeakMap();

  function translateUiText(value) {
    const trimmed = value.trim();
    let translated = uiEnglish[trimmed];
    if (!translated) {
      const providerNote = trimmed.match(/^ระบบจะส่ง Target ที่เลือก พร้อม Logline\/Synopsis และข้อมูลปัจจุบันของ Target ไปยัง (.+) · (.+) ข้อมูลจะยังไม่ถูกเขียนลง Story$/);
    if (!translated && providerNote) translated = 'The selected Target, Logline/Synopsis and current Target data will be sent to ' + providerNote[1] + ' · ' + providerNote[2] + '. Nothing will be written to the Story yet.';
    const count = trimmed.match(/^(ตัวละคร|สถานที่|พร็อพ|เครื่องแต่งกาย) \((\d+)\)$/);
      if (count) translated = ({'ตัวละคร':'Characters','สถานที่':'Locations','พร็อพ':'Props','เครื่องแต่งกาย':'Wardrobe'})[count[1]] + ' (' + count[2] + ')';
    }
    if (!translated) {
      const count = trimmed.match(/^(ไฟล์|อ้างอิง|ปัญหา) (\d+)$/);
      if (count) translated = ({'ไฟล์':'Files','อ้างอิง':'References','ปัญหา':'Issues'})[count[1]] + ' ' + count[2];
    }
    if (!translated) {
      const revision = trimmed.match(/^ไฟล์ทั้งหมดอ้างอิงจาก Revision (.+) · History #(\d+)$/);
      if (revision) translated = 'All files are based on revision ' + revision[1] + ' · History #' + revision[2];
    }
    if (!translated) {
      const title = trimmed.match(/^(.*) · (\d+) ช็อต$/);
      if (title) translated = title[1] + ' · ' + title[2] + ' shots';
    }
    if (!translated) {
      const structure = trimmed.match(/^(เพิ่ม|แก้ไข)(Act|Beat) · ([A-Z]+\d+)$/);
      if (structure) translated = (structure[1] === 'เพิ่ม' ? 'Add ' : 'Edit ') + structure[2] + ' · ' + structure[3];
    }
    if (!translated) {
      const scene = trimmed.match(/^(เพิ่มฉาก|แก้ไขฉาก) ([A-Z]+\d+)$/);
      if (scene) translated = (scene[1] === 'เพิ่มฉาก' ? 'Add scene ' : 'Edit scene ') + scene[2];
    }
    if (!translated) {
      const entity = trimmed.match(/^(เพิ่ม|แก้ไข)(ตัวละคร|สถานที่|พร็อพ|เครื่องแต่งกาย) · ([A-Z]+\d+)$/);
      if (entity) {
        const label = ({'ตัวละคร':'character','สถานที่':'location','พร็อพ':'prop','เครื่องแต่งกาย':'wardrobe'})[entity[2]];
        translated = (entity[1] === 'เพิ่ม' ? 'Add ' : 'Edit ') + label + ' · ' + entity[3];
      }
    }
    if (!translated) {
      const proposalStatus = trimmed.match(/^สถานะ: (รอตรวจ|อนุมัติแล้ว|ปฏิเสธ)$/);
      if (proposalStatus) translated = 'Status: ' + ({'รอตรวจ':'Pending review','อนุมัติแล้ว':'Approved','ปฏิเสธ':'Rejected'})[proposalStatus[1]];
    }
    if (!translated) {
      const proposalRevision = trimmed.match(/^อ้างอิง Revision (\d+) · (.+)$/);
      if (proposalRevision) translated = 'Based on Revision ' + proposalRevision[1] + ' · ' + proposalRevision[2];
    }
    return translated || null;
  }

  function localizeUiAttributes(root) {
    if (!root) return;
    const elements = [];
    if (root.matches?.('[title],[aria-label],[placeholder]')) elements.push(root);
    elements.push(...root.querySelectorAll('[title],[aria-label],[placeholder]'));
    for (const element of elements) {
      if (element.closest('[data-user-content]')) continue;
      let state = uiOriginalAttributes.get(element);
      if (!state) { state = {}; uiOriginalAttributes.set(element, state); }
      for (const attr of ['title', 'aria-label', 'placeholder']) {
        const value = element.getAttribute(attr);
        if (value === null) continue;
        let item = state[attr];
        if (!item) { item = state[attr] = { original: value, translated: null }; }
        else if (item.translated !== null && value !== item.translated) {
          item.original = value;
          item.translated = null;
        }
        if (current === 'en') {
          const translated = uiEnglish[item.original];
          if (translated) {
            element.setAttribute(attr, translated);
            item.translated = translated;
          }
        } else if (item.translated !== null && value === item.translated) {
          element.setAttribute(attr, item.original);
          item.translated = null;
        }
      }
    }
  }

  function localizeUiFragment(root) {
    if (!root) return;
    const doc = root.ownerDocument || document;
    const walker = doc.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      if (node.parentElement?.closest('[data-user-content]')) continue;
      let state = uiOriginalText.get(node);
      const value = node.nodeValue || '';
      if (!state) { state = { original: value, translated: null }; uiOriginalText.set(node, state); }
      else if (state.translated !== null && value !== state.translated) {
        state.original = value;
        state.translated = null;
      }
      if (current === 'en') {
        const translated = translateUiText(state.original);
        if (translated) {
          node.nodeValue = state.original.replace(state.original.trim(), translated);
          state.translated = node.nodeValue;
        }
      } else if (state.translated !== null && value === state.translated) {
        node.nodeValue = state.original;
        state.translated = null;
      }
    }
    localizeUiAttributes(root);
  }
  const ids = {
    catalogTitle:'home', manageBackups:'backups', createProject:'create', activeTab:'active', archiveTab:'archive', projectOrder:'',
    shotCount:'', title:'chooseProject', script:'script', story:'scenes', continuity:'continuity', assetBrowser:'assetLibrary', add:'shot', review:'review',
    back:'back', restore:'restore', queueHeading:'queue', fitBoard:'fit', backupTitle:'backupTitle', backupProject:'', backupRenders:'', createBackup:'createBackup', closeBackup:'close',
    cutTitle:'cutTitle', cutQuality:'', cutProfile:'', cutAudioTitle:'audioMixer', cutAudioFile:'', cutAudioRole:'', uploadCutAudio:'addTrack',  buildCut:'buildCut', saveCut:'downloadMp4',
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
    document.querySelectorAll('[data-i18n-title]').forEach(el => { el.title = get(el.dataset.i18nTitle); });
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
    localizeUiAttributes(document.body);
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
  window.localizeUiFragment = localizeUiFragment;
  window.addEventListener('localechange', () => {
    document.querySelectorAll('dialog[open]').forEach(dialog => localizeUiFragment(dialog));
  });
  window.getLocale = () => current;
  Object.assign(dictionaries.en, {
    invalidJson: 'This field must contain valid JSON',
    requiredProposalValue: 'Enter the proposed value',
  });
  const errorKeys = {
    'ไม่พบข้อมูล': 'notFound',
    'ลำดับ Timeline ต้องมี Shot ID ครบและไม่ซ้ำ': 'timelineInvalidOrder',
    'ฟิลด์นี้ต้องเป็น JSON ที่ถูกต้อง': 'invalidJson',
    'กรอกข้อมูลที่เสนอใหม่': 'requiredProposalValue',
  };
  window.localizeError = message => current === 'en' && errorKeys[message] ? get(errorKeys[message]) : message;
  window.setLocale = setLocale;
  document.addEventListener('DOMContentLoaded', () => {
    const select = document.getElementById('uiLanguage');
    if (select) select.addEventListener('change', () => setLocale(select.value));
    apply();
  });
})();
