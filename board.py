"""Build two offline views of the same reviewed inputs."""
from html import escape

LABELS = {"pending": "รอผู้เรียนตรวจ", "changes": "ขอแก้ไข", "approved": "ผู้เรียนรับแผนแล้ว"}
FIELDS = (("action", "การแสดง"), ("camera", "กล้อง"), ("sound", "เสียงจาก MiniMax"))

STYLE = """
:root{color-scheme:light;font-family:'Leelawadee UI','Noto Sans Thai',Tahoma,sans-serif;color:#182c2e;background:#f4f3ee}
*{box-sizing:border-box}body{max-width:1140px;margin:auto;padding:42px 32px 60px}
header{border-bottom:2px solid #1a3d41;padding-bottom:24px}
header p,footer{color:#476162}h1{font-size:clamp(2rem,5vw,3.3rem);letter-spacing:-.035em;line-height:1.18;margin:12px 0 18px}
h2{font-size:1.4rem;margin:0 0 12px}h3{font-size:1.2rem;margin:4px 0 16px}
p,dd{line-height:1.7;margin:0;white-space:pre-wrap;overflow-wrap:anywhere}
.tag{display:inline-block;padding:4px 12px;background:#d6eae4;color:#143c35;border-radius:4px;font-weight:600}
section{margin:28px 0}.script{max-width:76ch}.scene-group{margin:26px 0 12px;padding:12px 16px;background:#e6ece8;border-left:4px solid #1a3d41}.scene-group h2{margin:0}.scene-group p{margin-top:6px}.storyboard-note{padding:10px;background:#f2f5f2;border-radius:5px}.card{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);background:white;border:1px solid #d3dad5;margin-bottom:18px;border-radius:8px;overflow:hidden}
figure{margin:0;padding:18px;align-self:center}img{width:100%;height:auto;display:block;border-radius:3px}
figcaption,dt{font-size:.85rem;color:#4a6263}figcaption{margin-top:8px}
.detail{padding:22px;border-left:1px solid #d3dad5}dl{margin:13px 0 0}dd{margin:0 0 9px}footer{font-size:.85rem;border-top:1px solid #b6c0ba;padding-top:16px}
@media(max-width:760px){body{padding:22px 14px}.card{grid-template-columns:1fr}.detail{border-left:0;border-top:1px solid #d3dad5}}
@media print{body{max-width:none;padding:8mm;background:#fff}.scene-group{break-after:avoid;background:#fff}.card{break-inside:avoid;page-break-inside:avoid}.script{max-width:none}a{color:inherit;text-decoration:none}}
"""


def write_board(root, plan, script, review, roles, save):
    title = plan["title"]
    status = LABELS[review["status"]]
    revision = review["revision"]
    target = plan["target"]
    target_line = f'{target["model"]} · {target["gpu"]} · เป้าหมาย {target["fps"]} fps / {target["megapixels"]} MP'
    md = [f"# {title}", status, target_line, "## บท", script.strip(), "## กระดานช็อต"]
    cards = []
    story = plan.get("story", {})
    scenes = {scene["id"]: scene for scene in story.get("scenes", [])}
    previous_scene = object()
    for shot in plan["shots"]:
        scene_id = shot.get("scene_id")
        if scene_id != previous_scene:
            scene = scenes.get(scene_id)
            scene_label = f'{scene_id} · {scene["heading"]}' if scene else "ยังไม่ผูกฉาก"
            md.extend([f"## {scene_label}"])
            cards.append(f'<div class="scene-group"><h2>{escape(scene_label)}</h2>' +
                         (f'<p>{escape(scene.get("summary", ""))}</p>' if scene else '') + '</div>')
            previous_scene = scene_id
        sid, label, image = (shot[k] for k in ("id", "title", "image"))
        caption = roles.get(shot["role"], shot["role"])
        timing = f'{shot["seconds"]} วินาที · {shot["aspect"]}'
        md.extend([f"### {sid} · {label}", timing, f"![{caption}]({image})", caption])
        linked = []
        for ref in shot.get("references", []):
            label = roles.get(ref["role"], {"location": "สถานที่", "wardrobe": "ชุดที่ใช้ในฉาก", "prop": "พร็อพ"}.get(ref["role"], ref["role"]))
            name = label + " · " + ref["label"]
            md.append(f'[{name}]({ref["image"]})')
            linked.append(f'<a href="{ref["image"]}">{escape(name)}</a>')
        details = []
        for field, heading in FIELDS:
            md.append(f"**{heading}** {shot[field]}")
            details.append(f"<dt>{heading}</dt><dd>{escape(shot[field])}</dd>")
        storyboard_note = shot.get("storyboard_note", "").strip()
        if storyboard_note:
            md.extend(["**บันทึก Storyboard**", storyboard_note])
        cards.append(f"""<article class="card"><figure><a href="{image}"><img src="{image}" alt="{caption}"></a>
<figcaption>{caption} · คลิกภาพเพื่อดูขนาดเต็ม</figcaption></figure><div class="detail">
<h3>{sid} · {escape(label)}</h3><p>{timing}</p><dl>{''.join(details)}</dl><p>{" · ".join(linked)}</p>
{('<p class="storyboard-note"><strong>บันทึก Storyboard</strong><br>'+escape(storyboard_note)+'</p>') if storyboard_note else ''}</div></article>""")
    note = review["note"]
    if note:
        md.extend(["## ข้อแก้ไข", note])
    md.append(f"ฉบับ {revision}")
    page = f"""<!doctype html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'">
<title>{escape(title)} · กระดานช็อต</title><style>{STYLE}</style></head>
<body><header><span class="tag">{status}</span><h1>{escape(title)}</h1><p>{target_line}</p></header>
<main><section class="script"><h2>บท</h2><p>{escape(script.strip())}</p></section>
<section><h2>กระดานช็อต</h2>{''.join(cards) or '<p>รอเพิ่มช็อต</p>'}</section>
{('<section><h2>ข้อแก้ไข</h2><p>'+escape(note)+'</p></section>') if note else ''}</main>
<footer>ฉบับ {revision} · ตรวจบท ภาพ การแสดง กล้อง และเสียง แล้วบอก agent ว่ารับฉบับนี้หรือต้องการแก้ช็อตใด</footer></body></html>
"""
    save(root / "BOARD.md", ("\n\n".join(md) + "\n").encode("utf-8"))
    save(root / "BOARD.html", page.encode("utf-8"))

