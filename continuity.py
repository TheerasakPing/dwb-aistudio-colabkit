"""Read-only continuity checks for Story Bible, scenes and shots."""


def analyze(plan):
    """Return actionable findings without mutating the supplied project plan."""
    if not isinstance(plan, dict):
        raise ValueError("ข้อมูลโปรเจกต์ไม่ถูกต้อง")
    story = plan.get("story") if isinstance(plan.get("story"), dict) else {}
    shots = plan.get("shots", []) if isinstance(plan.get("shots", []), list) else []
    scenes = story.get("scenes", [])
    characters = {item["id"]: item for item in story.get("characters", [])}
    locations = {item["id"]: item for item in story.get("locations", [])}
    props = {item["id"]: item for item in story.get("props", [])}
    wardrobe = {item["id"]: item for item in story.get("wardrobe", [])}
    findings = []

    def add(code, severity, message, paths, action):
        findings.append({
            "id": code + ":" + paths[0],
            "code": code,
            "severity": severity,
            "message": message,
            "source_paths": paths,
            "action": action,
        })

    scene_shots = {scene["id"]: [] for scene in scenes}
    for index, shot in enumerate(shots):
        scene_id = shot.get("scene_id")
        if not scene_id:
            add("shot_without_scene", "info",
                "ช็อตนี้ยังไม่ได้ผูกกับฉาก", [f"shots[{index}].scene_id"],
                "เลือกฉากในตัวแก้ไขช็อต หรือคงสถานะไม่ผูกฉากหากเป็นการ์ดอิสระ")
        elif scene_id in scene_shots:
            scene_shots[scene_id].append(index)

    for index, scene in enumerate(scenes):
        scene_id = scene["id"]
        scene_path = f"story.scenes[{index}]"
        if not scene_shots[scene_id]:
            add("scene_without_shots", "warning",
                f"ฉาก {scene_id} ยังไม่มีช็อตที่ผูกอยู่", [scene_path + ".id", "shots"],
                "สร้างช็อตและเลือกฉากนี้ในช่อง Scene")
        if not scene.get("location_id"):
            add("scene_without_location", "info",
                f"ฉาก {scene_id} ยังไม่ได้ระบุสถานที่", [scene_path + ".location_id"],
                "เลือก Location ใน Scene Breakdown หากฉากนี้มีสถานที่เฉพาะ")

        present_characters = set(scene.get("character_ids", []))
        for prop_id in scene.get("prop_ids", []):
            prop = props.get(prop_id)
            if prop and prop.get("owner_character_id") and prop["owner_character_id"] not in present_characters:
                prop_index = next(i for i, item in enumerate(story.get("props", [])) if item["id"] == prop_id)
                add("prop_owner_absent", "warning",
                    f"พร็อพ {prop_id} ระบุเจ้าของที่ไม่ได้อยู่ในฉาก {scene_id}",
                    [scene_path + ".prop_ids", f"story.props[{prop_index}].owner_character_id"],
                    "ตรวจสอบตัวละครในฉากหรือแก้เจ้าของพร็อพให้ตรงกับบท")
        for wardrobe_id in scene.get("wardrobe_ids", []):
            outfit = wardrobe.get(wardrobe_id)
            if outfit and outfit.get("character_id") not in present_characters:
                wardrobe_index = next(i for i, item in enumerate(story.get("wardrobe", [])) if item["id"] == wardrobe_id)
                add("wardrobe_character_absent", "warning",
                    f"ชุด {wardrobe_id} เป็นของตัวละครที่ไม่ได้อยู่ในฉาก {scene_id}",
                    [scene_path + ".wardrobe_ids", f"story.wardrobe[{wardrobe_index}].character_id"],
                    "เพิ่มตัวละครเจ้าของชุดในฉาก หรือถอดชุดนี้ออกจากฉาก")
        for character_id in present_characters:
            known_outfits = [item for item in wardrobe.values() if item.get("character_id") == character_id]
            if known_outfits and not any(item["id"] in scene.get("wardrobe_ids", []) for item in known_outfits):
                add("character_wardrobe_unspecified", "info",
                    f"ยังไม่ได้ระบุชุดของตัวละคร {character_id} ในฉาก {scene_id}",
                    [scene_path + ".character_ids", scene_path + ".wardrobe_ids"],
                    "เลือกชุดที่ตัวละครสวมใส่ หรือยืนยันว่าไม่จำเป็นต้องระบุชุดในฉากนี้")

    # A scene whose shots appear in multiple separated runs can indicate a broken
    # shot order or an intentional intercut that deserves a director's review.
    compressed = []
    for shot in shots:
        scene_id = shot.get("scene_id")
        if scene_id and (not compressed or compressed[-1] != scene_id):
            compressed.append(scene_id)
    seen = set()
    for index, scene_id in enumerate(compressed):
        if scene_id in seen:
            add("scene_shots_split", "warning",
                f"ช็อตของฉาก {scene_id} แยกเป็นหลายช่วงในลำดับกระดาน",
                [f"shots[{i}].scene_id" for i, shot in enumerate(shots) if shot.get("scene_id") == scene_id],
                "ตรวจสอบลำดับช็อต หรือยืนยันว่าตั้งใจตัดสลับฉาก")
            break
        seen.add(scene_id)

    prop_scene_usage = {}
    for scene_index, scene in enumerate(scenes):
        for prop_id in scene.get("prop_ids", []):
            prop_scene_usage.setdefault(prop_id, []).append(scene_index)
    for prop_id, used_in in prop_scene_usage.items():
        prop = props.get(prop_id)
        if len(used_in) > 1 and prop and not prop.get("continuity_notes", "").strip():
            prop_index = next(i for i, item in enumerate(story.get("props", [])) if item["id"] == prop_id)
            add("prop_continuity_notes_missing", "warning",
                f"พร็อพ {prop_id} ปรากฏในหลายฉาก แต่ยังไม่มีบันทึกความต่อเนื่อง",
                [f"story.props[{prop_index}].continuity_notes"] +
                [f"story.scenes[{i}].prop_ids" for i in used_in],
                "บันทึกตำแหน่ง สภาพ และการเปลี่ยนแปลงของพร็อพตามลำดับฉาก")

    order_values = sorted(scene.get("order", 0) for scene in scenes)
    if order_values and order_values != list(range(1, len(order_values) + 1)):
        add("scene_order_gaps", "info", "ลำดับฉากมีช่องว่างหรือไม่ได้เริ่มจาก 1",
            ["story.scenes[].order"], "ตรวจสอบลำดับฉากก่อนส่งต่อไปยังขั้นตอนถ่ายทำ")

    severity_rank = {"error": 0, "warning": 1, "info": 2}
    findings.sort(key=lambda item: (severity_rank[item["severity"]], item["source_paths"][0], item["code"]))
    counts = {level: sum(item["severity"] == level for item in findings) for level in severity_rank}
    return {
        "read_only": True,
        "summary": {"total": len(findings), **counts},
        "findings": findings,
    }
