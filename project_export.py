"""Revision-pinned storyboard CSV and portable project export package."""
import csv
import hashlib
from io import BytesIO, StringIO
import json
from zipfile import ZIP_DEFLATED, ZipFile
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image as PDFImage, KeepTogether, PageBreak,
                                Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle)

import board
import continuity
import graph
import story as story_model


def scene_breakdown_csv(plan):
    story = plan.get("story", {})
    stream = StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\r\n")
    writer.writerow(("scene_id", "order", "act_id", "beat_id", "heading", "summary",
                     "location_id", "character_ids", "prop_ids", "wardrobe_ids", "status"))
    for scene in sorted(story.get("scenes", []), key=lambda item: (item.get("order", 0), item.get("id", ""))):
        writer.writerow((scene.get("id", ""), scene.get("order", ""), scene.get("act_id", ""),
                         scene.get("beat_id", ""), scene.get("heading", ""), scene.get("summary", ""),
                         scene.get("location_id", ""), ";".join(scene.get("character_ids", [])),
                         ";".join(scene.get("prop_ids", [])), ";".join(scene.get("wardrobe_ids", [])),
                         scene.get("status", "")))
    return ("\ufeff" + stream.getvalue()).encode("utf-8")


def storyboard_csv(plan):
    scenes = {scene["id"]: scene for scene in plan.get("story", {}).get("scenes", [])}
    stream = StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\r\n")
    writer.writerow((
        "frame_order", "scene_id", "scene_heading", "shot_id", "title",
        "duration_seconds", "aspect_ratio", "role", "action", "camera",
        "sound", "storyboard_note", "image_asset",
    ))
    for index, shot in enumerate(plan.get("shots", []), 1):
        scene = scenes.get(shot.get("scene_id"), {})
        writer.writerow((
            index, shot.get("scene_id", ""), scene.get("heading", ""),
            shot.get("id", ""), shot.get("title", ""), shot.get("seconds", ""),
            shot.get("aspect", ""), shot.get("role", ""), shot.get("action", ""),
            shot.get("camera", ""), shot.get("sound", ""),
            shot.get("storyboard_note", ""), shot.get("image", ""),
        ))
    return ("\ufeff" + stream.getvalue()).encode("utf-8")


def _pdf_styles():
    """Register the bundled Thai-capable font and return compact document styles."""
    from pathlib import Path

    font_path = Path(__file__).resolve().parent / "web" / "fonts" / "Anuphan.ttf"
    if not font_path.is_file():
        raise RuntimeError("ไม่พบฟอนต์ Anuphan สำหรับสร้าง PDF")
    if "Anuphan" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("Anuphan", str(font_path)))
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ThaiTitle", fontName="Anuphan", fontSize=20,
                              leading=27, alignment=TA_CENTER, spaceAfter=8))
    styles.add(ParagraphStyle(name="ThaiHeading", fontName="Anuphan", fontSize=13,
                              leading=19, textColor=colors.HexColor("#173d43"),
                              spaceBefore=10, spaceAfter=6, keepWithNext=True))
    styles.add(ParagraphStyle(name="ThaiBody", fontName="Anuphan", fontSize=9,
                              leading=14, wordWrap="CJK", spaceAfter=5))
    styles.add(ParagraphStyle(name="ThaiSmall", fontName="Anuphan", fontSize=7.5,
                              leading=11, wordWrap="CJK", textColor=colors.HexColor("#53666a")))
    styles.add(ParagraphStyle(name="ThaiCue", fontName="Anuphan", fontSize=9,
                              leading=13, alignment=TA_CENTER, spaceBefore=7, spaceAfter=2))
    styles.add(ParagraphStyle(name="ThaiDialogue", fontName="Anuphan", fontSize=9,
                              leading=14, leftIndent=35*mm, rightIndent=35*mm,
                              wordWrap="CJK", spaceAfter=4))
    return styles


def _pdf_bytes(story):
    from io import BytesIO
    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=18*mm,
                                 leftMargin=18*mm, topMargin=17*mm, bottomMargin=17*mm,
                                 title="AI Film Studio Export", author="DWB AI Film Studio")
    document.build(story)
    return output.getvalue()


def screenplay_pdf(plan, script, revision):
    """Create a real PDF screenplay with the bundled Thai font."""
    from reportlab.lib.styles import ParagraphStyle
    styles = _pdf_styles()
    story = [Paragraph(escape(plan["title"]), styles["ThaiTitle"]),
             Paragraph("บทภาพยนตร์ · ฉบับ " + escape(revision), styles["ThaiSmall"]),
             Spacer(1, 12)]
    # Preserve source line breaks and blank lines; Preformatted avoids rewriting Fountain.
    screenplay_style = ParagraphStyle("FountainSource", fontName="Anuphan", fontSize=9,
                                       leading=14, leftIndent=0, rightIndent=0,
                                       spaceAfter=0, wordWrap="CJK")
    story.append(Preformatted(script, screenplay_style, maxLineLength=88))
    return _pdf_bytes(story)


def storyboard_pdf(root, plan, revision):
    """Create a printable storyboard PDF with embedded reference frames."""
    styles = _pdf_styles()
    story = [Paragraph(escape(plan["title"]), styles["ThaiTitle"]),
             Paragraph("Storyboard · ฉบับ " + escape(revision), styles["ThaiSmall"]),
             Spacer(1, 10)]
    scenes = {scene["id"]: scene for scene in plan.get("story", {}).get("scenes", [])}
    previous_scene = object()
    for index, shot in enumerate(plan.get("shots", []), 1):
        scene_id = shot.get("scene_id")
        if scene_id != previous_scene:
            scene = scenes.get(scene_id, {})
            label = (scene_id + " · " + scene.get("heading", "")) if scene else "ยังไม่ผูกฉาก"
            story.append(Paragraph(escape(label), styles["ThaiHeading"]))
            if scene.get("summary"):
                story.append(Paragraph(escape(scene["summary"]), styles["ThaiBody"]))
            previous_scene = scene_id
        details = [Paragraph(f"<b>{index:02d} · {escape(shot.get('id', ''))} · {escape(shot.get('title', ''))}</b>", styles["ThaiBody"]),
                   Paragraph(f"{escape(str(shot.get('seconds', '')))} วินาที · {escape(shot.get('aspect', ''))}", styles["ThaiSmall"])]
        for label, key in (("การแสดง", "action"), ("กล้อง", "camera"), ("เสียง", "sound"), ("บันทึก", "storyboard_note")):
            value = shot.get(key, "")
            if value:
                details.append(Paragraph(f"<b>{label}:</b> {escape(value)}", styles["ThaiBody"]))
        image_path = shot.get("image")
        frame = None
        if image_path:
            candidate = root / image_path
            if candidate.is_file():
                frame = PDFImage(str(candidate), width=66*mm, height=44*mm, kind="proportional")
        cells = [[frame or Paragraph("ไม่มีภาพอ้างอิง", styles["ThaiSmall"]), details]]
        card = Table(cells, colWidths=[70*mm, 104*mm], hAlign="LEFT")
        card.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOX", (0, 0), (-1, -1), .45, colors.HexColor("#cbd5d3")),
            ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#f0f4f2")),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        story.extend([KeepTogether([card]), Spacer(1, 7)])
    if not plan.get("shots"):
        story.append(Paragraph("ยังไม่มีเฟรมใน Storyboard", styles["ThaiBody"]))
    return _pdf_bytes(story)


def package_bytes(root, event):
    """Build an in-memory ZIP pinned to one verified history event."""
    from dwb import ROLES, encoded

    plan = event["plan"]
    files = {
        "shots.json": encoded(plan),
        "SCRIPT.md": event["script"].encode("utf-8"),
        "review.json": encoded(event["review"]),
        "h3_inputs.json": encoded(graph.compiled(plan)),
        "SCREENPLAY.fountain": event["script"].encode("utf-8"),
        "STORYBOARD.csv": storyboard_csv(plan),
        "SCENES.csv": scene_breakdown_csv(plan),
        "STORY_BIBLE.json": json.dumps(plan.get("story", {}), ensure_ascii=False, indent=2).encode("utf-8"),
        "continuity.json": json.dumps(continuity.analyze(plan), ensure_ascii=False, indent=2).encode("utf-8"),
        "SCREENPLAY.pdf": screenplay_pdf(plan, event["script"], event["review"]["revision"]),
        "STORYBOARD.pdf": storyboard_pdf(root, plan, event["review"]["revision"]),
    }
    generated = {}
    board.write_board(root, plan, event["script"], event["review"], ROLES,
                      lambda path, data: generated.__setitem__(path.name, data))
    files.update(generated)
    assets = {ref["image"] for ref in graph.library(plan).values()}
    assets.update(story_model.asset_paths(plan))
    for relative in sorted(assets):
        files[relative] = (root / relative).read_bytes()

    files["README.txt"] = (
        f"{plan['title']}\nSource revision: {event['review']['revision']}\n"
        "This package is a read-only export. See manifest.json for per-file SHA-256 hashes.\n"
        "BOARD.html is print-ready; use the browser Print command and choose Save as PDF.\n"
    ).encode("utf-8")
    manifest = {
        "export_version": 1,
        "project_id": root.name,
        "project_title": plan["title"],
        "source_revision": event["review"]["revision"],
        "source_revision_number": event["number"],
        "source_event_time": event["time"],
        "source_event_author": event["author"],
        "source_event_action": event["action"],
        "review_status": event["review"]["status"],
        "file_count": len(files),
        "files": [
            {"path": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            for name, data in sorted(files.items())
        ],
    }
    files["manifest.json"] = json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8")

    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(name, data)
    return output.getvalue()
