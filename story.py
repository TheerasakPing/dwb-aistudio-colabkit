"""Backward-compatible Story Bible model and relationship validation."""
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator, FormatChecker

DEFAULT_STORY = {
    "version": 1,
    "logline": "",
    "synopsis": "",
    "genre": "",
    "target_audience": "",
    "premise": "",
    "central_conflict": "",
    "stakes": "",
    "themes": [],
    "acts": [],
    "beats": [],
    "characters": [],
    "locations": [],
    "props": [],
    "wardrobe": [],
    "scenes": [],
}
COLLECTIONS = ("acts", "beats", "characters", "locations", "props", "wardrobe", "scenes")
IMAGE_COLLECTIONS = ("characters", "locations", "props", "wardrobe")
ASSET_PATTERN = re.compile(r"^assets/([a-f0-9]{64})\.png$")


def default_story():
    """Return a fresh, empty Story v1 object; never inserts demo content."""
    return deepcopy(DEFAULT_STORY)


def ensure(plan):
    """Explicitly initialize an empty Story model on a user-requested edit."""
    if not isinstance(plan, dict):
        raise ValueError("Project plan must be an object")
    if "story" not in plan:
        plan["story"] = default_story()
    return plan["story"]


@lru_cache(maxsize=1)
def _validator():
    schema_path = Path(__file__).resolve().parent / "docs" / "schemas" / "story-v1.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker())


def asset_paths(plan):
    """Return Story Bible image assets without adding them to the shot graph."""
    story = plan.get("story") if isinstance(plan, dict) else None
    if not isinstance(story, dict):
        return set()
    result = set()
    for collection in IMAGE_COLLECTIONS:
        items = story.get(collection, [])
        if not isinstance(items, list):
            continue
        for item in items:
            if isinstance(item, dict) and isinstance(item.get("image"), str):
                result.add(item["image"])
    return result


def _check_asset(root, relative):
    root = Path(root).resolve()
    match = ASSET_PATTERN.fullmatch(relative or "")
    if not match:
        raise ValueError(f"Story image path is not a content-addressed asset: {relative}")
    path = Path(root) / relative
    if path.is_symlink() or not path.is_file() or path.resolve().parent != (Path(root) / "assets").resolve():
        raise ValueError(f"Story image asset is missing or unsafe: {relative}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != match.group(1):
        raise ValueError(f"Story image asset checksum mismatch: {relative}")


def _require_ref(value, known, label):
    if value is not None and value not in known:
        raise ValueError(f"Story reference {label} does not exist: {value}")


def _unique_ids(story):
    known = {}
    for collection in COLLECTIONS:
        for item in story[collection]:
            item_id = item["id"]
            if item_id in known:
                raise ValueError(
                    f"Duplicate Story ID {item_id}: {known[item_id]} and {collection}"
                )
            known[item_id] = collection
    return known


def _check_orders(items, label, scope=None):
    seen = set()
    for item in items:
        key = (item.get(scope), item["order"]) if scope else item["order"]
        if key in seen:
            raise ValueError(f"Duplicate {label} order: {key}")
        seen.add(key)


def validate(plan, root, check_image=None):
    """Validate Story schema, stable IDs, foreign keys and optional image assets.

    A legacy plan without a story key is valid and remains untouched.
    """
    if not isinstance(plan, dict):
        raise ValueError("Project plan must be an object")
    if "story" not in plan:
        return
    story = plan["story"]
    if not isinstance(story, dict):
        raise ValueError("Story data must be an object")
    errors = sorted(
        _validator().iter_errors(story),
        key=lambda error: (tuple(str(part) for part in error.absolute_path), error.message),
    )
    if errors:
        error = errors[0]
        location = ".".join(str(part) for part in error.absolute_path) or "story"
        raise ValueError(f"Story schema invalid at {location}: {error.message[:240]}")

    _unique_ids(story)
    acts = {item["id"] for item in story["acts"]}
    characters = {item["id"] for item in story["characters"]}
    locations = {item["id"] for item in story["locations"]}
    props = {item["id"] for item in story["props"]}
    wardrobe = {item["id"] for item in story["wardrobe"]}
    scenes = {item["id"] for item in story["scenes"]}

    _check_orders(story["acts"], "act")
    _check_orders(story["scenes"], "scene")
    _check_orders(story["beats"], "beat", "act_id")

    for beat in story["beats"]:
        _require_ref(beat["act_id"], acts, "beat.act_id")
        _require_ref(beat.get("scene_id"), scenes, "beat.scene_id")
    for prop in story["props"]:
        _require_ref(prop.get("owner_character_id"), characters, "prop.owner_character_id")
    for item in story["wardrobe"]:
        _require_ref(item["character_id"], characters, "wardrobe.character_id")
    for scene in story["scenes"]:
        _require_ref(scene.get("act_id"), acts, "scene.act_id")
        _require_ref(scene.get("location_id"), locations, "scene.location_id")
        for item_id in scene["character_ids"]:
            _require_ref(item_id, characters, "scene.character_ids")
        for item_id in scene["prop_ids"]:
            _require_ref(item_id, props, "scene.prop_ids")
        for item_id in scene["wardrobe_ids"]:
            _require_ref(item_id, wardrobe, "scene.wardrobe_ids")
    shots = plan.get("shots", [])
    if not isinstance(shots, list):
        shots = []
    for shot in shots:
        if isinstance(shot, dict):
            _require_ref(shot.get("scene_id"), scenes, "shot.scene_id")

    for relative in asset_paths(plan):
        if check_image is not None:
            check_image(relative)
        else:
            _check_asset(root, relative)


def validate_schema_definition():
    """Meta-validate the bundled Story schema for tests and diagnostics."""
    schema_path = Path(__file__).resolve().parent / "docs" / "schemas" / "story-v1.schema.json"
    Draft202012Validator.check_schema(json.loads(schema_path.read_text(encoding="utf-8")))
