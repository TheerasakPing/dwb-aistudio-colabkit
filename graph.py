"""Persistent media nodes, shot bindings and the local H3 input contract."""
import re
import unicodedata


def node_id(ref):
    return ref["role"] + "-" + ref["image"].split("/")[-1].split(".")[0]


def inputs(shot):
    refs = list(shot.get("references", []))
    if shot.get("image"):
        label = "FF · " + shot["id"] if shot["role"] == "first_frame" else shot.get("image_label", shot["title"])
        refs.insert(0, dict(role=shot["role"], image=shot["image"], label=label))
    return refs


def library(plan):
    nodes = dict(plan.get("library", {}))
    for shot in plan["shots"]:
        for ref in inputs(shot) + shot.get("context", []):
            nodes.setdefault(node_id(ref), ref)
    return nodes


def legacy_input(shot):
    first = None
    pictures = []
    definitions = []
    for ref in inputs(shot):
        if ref["role"] == "first_frame":
            first = ref["image"]
        else:
            number = len(pictures) + 1
            pictures.append({"picture": number, **ref})
            definitions.append(f'<Picture {number}> = {ref["role"]}: {ref["label"]}')
    sections = []
    if definitions:
        sections.append("subject_definitions:\n" + "\n".join(definitions))
    sections.extend(["detailed_description:\n[Shot 1] " + shot["camera"] + "\n" + shot["action"],
                     "overall_soundscape:\n" + shot["sound"]])
    return {"prompt": "\n\n".join(sections), "first_frame": first, "references": pictures,
            "seconds": shot["seconds"], "aspect_ratio": shot["aspect"]}


def compile_shot(shot):
    # Structured prompts are additive: legacy shots keep their byte-for-byte
    # compiler path unless the new format is explicitly selected.
    if shot.get("prompt_format") == "structured_v1":
        prompt = shot.get("prompt") or {}
        camera = prompt.get("camera", shot.get("camera", ""))
        positive = prompt.get("positive", shot.get("action", ""))
        motion = prompt.get("motion", "")
        dialogue = prompt.get("dialogue", "")
        negative = prompt.get("negative", "")
        sound = prompt.get("sound", shot.get("sound", ""))
        parts = [part for part in (positive, motion, dialogue) if part]
        if negative:
            parts.append("Avoid: " + negative)
        structured = dict(shot, camera=camera, action="\n".join(parts), sound=sound,
                          caption_format="native_v1")
        return _compile_native_shot(structured)
    if shot.get("caption_format") != "native_v1":
        return legacy_input(shot)
    return _compile_native_shot(shot)


def _compile_native_shot(shot):
    first = None
    pictures = []
    for ref in inputs(shot):
        if ref["role"] == "first_frame":
            first = ref["image"]
        else:
            pictures.append({"picture": len(pictures) + 1, **ref})
    sections = []
    anchor = ""
    if pictures:
        definitions, retention = [], []
        nouns = {"character_reference": "character", "location": "environment",
                 "wardrobe": "outfit", "prop": "object"}
        for ref in pictures:
            n = ref["picture"]
            noun = nouns[ref["role"]]
            definitions.append(f"<Subject {n}> is the {noun} in <Picture {n}>.")
            retention.append(f"<Subject {n}>: fully_preserved - retain the {noun} design from <Picture {n}>.")
        sections.extend(["subject_definitions:\n" + "\n".join(definitions),
                         "summary:\n[reference generation] " + shot["camera"],
                         "retention_analysis:\n" + "\n".join(retention)])
        header = "detailed_description"
        if first:
            anchor = "Begin from the supplied first frame. "
    else:
        header = "integrated_multimodal_description"
        if first:
            sections.append("For the target video, at 0.00 seconds into the target video, "
                            "<Picture 1> (from [Shot 1]) is fully referenced.")
            anchor = "Begin from <Picture 1>. "
    sections.extend([f"{header}:\n[Shot 1] {anchor}{shot['camera']}\n{shot['action']}",
                     "overall_soundscape:\n" + shot["sound"], "non_diegetic_music:\nN/A"])
    return {"prompt": "\n\n".join(sections), "first_frame": first, "references": pictures,
            "seconds": shot["seconds"], "aspect_ratio": shot["aspect"]}


def compiled(plan):
    return {s["id"]: compile_shot(s) for s in plan["shots"]}


def caption_issues(shot):
    raw = compile_shot(shot)
    issues = []
    if shot.get("caption_format") != "native_v1" and shot.get("prompt_format") != "structured_v1":
        issues.append("การ์ดใช้ prompt รุ่นเดิม ให้เขียน camera, action และ sound ตามคู่มือ H3")
    if not (raw["first_frame"] or raw["references"]):
        issues.append("ยังไม่มีภาพผูกเข้าช่อง H3")

    spoken = re.compile(r"<d>\[[A-Za-z][A-Za-z -]*\]\s*([^<>]+?)</d>")
    action = shot["action"]
    if shot.get("prompt_format") == "structured_v1":
        fields = shot.get("prompt") or {}
        action = " ".join(part for part in (fields.get("positive", action), fields.get("dialogue", "")) if part)
    if any("<d>" in shot[key] or "</d>" in shot[key] for key in ("camera", "sound")):
        issues.append("ใส่บทพูดที่มีแท็กใน action เพียงแห่งเดียว")
    prose = spoken.sub("", raw["prompt"])
    if "<d>" in prose or "</d>" in prose:
        issues.append("ตรวจคู่แท็กและภาษา เช่น <d>[Thai] บทพูด</d>")
    if any(c.isalpha() and "LATIN" not in unicodedata.name(c, "") for c in prose):
        issues.append("ใช้คำกำกับอังกฤษนอกแท็กบทพูด")
    seen = []
    start = 0
    for line in spoken.finditer(action):
        attribution = re.split(r"[.!?\n]", action[start:line.start()])[-1]
        voices = re.search(r"\(S\d+(?:\s*,\s*S\d+)*\)", attribution)
        if not voices or not line[1].strip():
            issues.append("วาง (S1) หรือเลขผู้พูดที่ตรงกับบทไว้ในประโยคเดียวกับคำพูด")
        else:
            for number in re.findall(r"S(\d+)", voices[0]):
                if int(number) not in seen:
                    seen.append(int(number))
        start = line.end()
    if seen != list(range(1, len(seen) + 1)):
        issues.append("เรียงผู้พูดตามลำดับที่เริ่มพูดในเทค โดยเริ่มที่ (S1)")
    refs = len(raw["references"])
    limits = {"Picture": refs or int(bool(raw["first_frame"])), "Subject": refs, "Video": 0, "Audio": 0}
    for kind, number in re.findall(r"<(Picture|Subject|Video|Audio)\s+(\d+)>", raw["prompt"]):
        if not 1 <= int(number) <= limits[kind]:
            issues.append(f"ไม่มีอินพุตสำหรับ <{kind} {number}>")
    return list(dict.fromkeys(issues))


def view(event):
    nodes = library(event["plan"])
    edges = []
    for shot in event["plan"]["shots"]:
        for kind, refs in (("input", inputs(shot)), ("context", shot.get("context", []))):
            for ref in refs:
                edges.append(dict(source=node_id(ref), target=shot["id"], kind=kind))
    return {**event, "graph": {"nodes": nodes, "edges": edges}, "raw": compiled(event["plan"])}


def wire(plan, shot, source, kind, remove=False):
    nodes = library(plan)
    if source not in nodes or kind not in ("input", "context"):
        raise ValueError("เลือกการ์ดต้นทางและช่องรับให้ถูกต้อง")
    ref = nodes[source]
    actual = inputs(shot)
    context = list(shot.get("context", []))
    linked = context if kind == "context" else actual
    if remove and not any(node_id(r) == source for r in linked):
        raise ValueError("ไม่พบเส้นที่ต้องการถอด")
    if not remove and any(node_id(r) == source for r in linked):
        return
    plan["library"] = nodes
    actual = [r for r in actual if node_id(r) != source]
    context = [r for r in context if node_id(r) != source]
    if not remove:
        if kind == "context":
            context.append(ref)
        elif ref["role"] == "first_frame":
            actual = [ref] + [r for r in actual if r["role"] != "first_frame"]
        else:
            actual.append(ref)
    shot["context"] = context
    primary = actual[0] if actual else {"image": "", "role": "first_frame", "label": ""}
    shot.update(image=primary["image"], role=primary["role"], image_label=primary["label"], references=actual[1:])
