"""Lossless Fountain-compatible screenplay outline parser."""
import re


SCENE_HEADING = re.compile(r"^(?:INT\.?/EXT\.?|INT|EXT|EST|I/E)\.?\s+.+$", re.IGNORECASE)
TRANSITION = re.compile(
    r"^(?:FADE IN|FADE OUT|CUT TO|DISSOLVE TO|SMASH CUT TO|MATCH CUT TO|"
    r"WIPE TO|IRIS IN|IRIS OUT|BACK TO|JUMP CUT TO|TIME CUT TO)[.:]?$",
    re.IGNORECASE,
)
TITLE_FIELDS = {
    "title", "credit", "author", "authors", "source", "draft date",
    "contact", "copyright", "notes",
}


def _heading(line):
    value = line.strip()
    if value.startswith("."):
        value = value[1:].lstrip()
    return value if SCENE_HEADING.fullmatch(value) else None


def _transition(line):
    value = line.strip()
    if value.startswith(">"):
        value = value[1:].strip()
    return bool(TRANSITION.fullmatch(value))


def _character_cue(line):
    value = line.strip()
    if value.startswith("@"):
        value = value[1:].strip()
        return bool(value) and len(value) <= 80
    value = value.rstrip("^").strip()
    if not value or len(value) > 60 or ":" in value:
        return False
    if any(mark in value for mark in ("!", "?", "…", "。", "，", ",")):
        return False
    cased = [char for char in value if char.isalpha() and char.lower() != char.upper()]
    if cased and value != value.upper():
        return False
    # Thai and other uncased scripts have no uppercase form; allow short name cues
    # when they are isolated between blank lines and dialogue/parenthetical text.
    if not cased and len(value.split()) > 3:
        return False
    return True


def parse_fountain(text):
    """Extract a non-destructive outline and screenplay statistics from text.

    The parser never rewrites the source. Callers retain the original string for
    SCRIPT.md and Fountain export, so unknown syntax and whitespace round-trip.
    """
    if not isinstance(text, str):
        raise ValueError("บทภาพยนตร์ต้องเป็นข้อความ")
    lines = text.splitlines()
    scenes = []
    characters = []
    character_keys = set()
    sections = []
    synopses = []
    title_page = {}
    dialogue_blocks = 0
    dialogue_lines = 0
    parentheticals = 0
    transitions = 0
    page_breaks = 0
    notes = 0
    boneyard_blocks = 0
    in_boneyard = False
    in_dialogue = False

    for index, raw in enumerate(lines):
        line = raw.strip()
        if index == 0:
            line = line.lstrip("\ufeff")
        if not line:
            in_dialogue = False
            continue
        if "/*" in line:
            in_dialogue = False
            boneyard_blocks += 1
            in_boneyard = "*/" not in line.split("/*", 1)[1]
            continue
        if in_boneyard:
            if "*/" in line:
                in_boneyard = False
            continue
        if line.startswith("[[") and line.endswith("]]" ):
            in_dialogue = False
            notes += 1
            continue
        if line == "===":
            in_dialogue = False
            page_breaks += 1
            continue
        if line.startswith("#"):
            in_dialogue = False
            level = len(line) - len(line.lstrip("#"))
            sections.append({"title": line[level:].strip(), "level": level, "line": index + 1})
            continue
        if line.startswith("=") and not line.startswith("==="):
            in_dialogue = False
            synopses.append({"text": line[1:].strip(), "line": index + 1})
            continue
        heading = _heading(line)
        if heading:
            in_dialogue = False
            scenes.append({"heading": heading, "line": index + 1, "number": len(scenes) + 1})
            continue
        if _transition(line):
            in_dialogue = False
            transitions += 1
            continue

        field = re.match(r"^([A-Za-z][A-Za-z ]{0,30}):\s*(.*)$", line)
        if field and field.group(1).strip().casefold() in TITLE_FIELDS:
            in_dialogue = False
            key = field.group(1).strip().title()
            title_page.setdefault(key, []).append(field.group(2))
            continue

        previous_blank = index == 0 or not lines[index - 1].strip()
        next_line = lines[index + 1].strip() if index + 1 < len(lines) else ""
        has_cased = any(char.isalpha() and char.lower() != char.upper() for char in line)
        thai_cue = not has_cased and not line.startswith("@")
        if (previous_blank and next_line and _character_cue(line)
                and (not thai_cue or next_line.startswith("("))):
            cue = line[1:].strip() if line.startswith("@") else line.rstrip("^").strip()
            key = cue.casefold()
            if key not in character_keys:
                character_keys.add(key)
                characters.append(cue)
            dialogue_blocks += 1
            in_dialogue = True
            continue
        if line.startswith("(") and line.endswith(")") and in_dialogue:
            parentheticals += 1
            continue
        if in_dialogue:
            dialogue_lines += 1

    words = re.findall(r"\b[\w'-]+\b", text, flags=re.UNICODE)
    return {
        "format": "Fountain-compatible",
        "stats": {
            "characters": len(characters),
            "dialogue_blocks": dialogue_blocks,
            "dialogue_lines": dialogue_lines,
            "lines": len(lines),
            "words": len(words),
            "scenes": len(scenes),
            "sections": len(sections),
            "synopses": len(synopses),
            "transitions": transitions,
            "parentheticals": parentheticals,
            "page_breaks": page_breaks,
            "notes": notes,
            "boneyard_blocks": boneyard_blocks,
        },
        "title_page": {key: values[0] if len(values) == 1 else values for key, values in title_page.items()},
        "scenes": scenes,
        "characters": characters,
        "sections": sections,
        "synopses": synopses,
    }


def export_fountain(text):
    """Return the exact source text; no normalization or formatting loss."""
    if not isinstance(text, str):
        raise ValueError("บทภาพยนตร์ต้องเป็นข้อความ")
    return text
