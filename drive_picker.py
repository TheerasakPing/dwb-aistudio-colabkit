"""Directory navigation for the folder dialog in the local board."""
import os
from pathlib import Path
import string


def locations():
    if os.name == "nt":
        import ctypes
        mask = ctypes.windll.kernel32.GetLogicalDrives()
        return [Path(letter + ":/") for i, letter in enumerate(string.ascii_uppercase) if mask & (1 << i)]
    return list(dict.fromkeys([Path.home(), Path("/")]))


def listing(body):
    kind = body.get("kind")
    if kind not in ("root", "project"):
        raise ValueError("เลือกชนิดโฟลเดอร์ก่อน")
    root = None
    if kind == "project":
        root = Path(body.get("local") or ".")
        if not root.is_absolute() or not root.is_dir():
            raise ValueError("เลือก My Drive บนเครื่องก่อน")
        root = root.resolve()
    def entry(path):
        return {"name": path.name or str(path), "path": str(path)}

    requested = body.get("path") or ""
    if not requested and root is None:
        return {"path":"", "parent":None, "value":None, "folders":[entry(p) for p in locations()]}
    path = Path(requested) if requested else root
    if not path.is_absolute():
        raise ValueError("ระบุพาธเต็มของโฟลเดอร์บนเครื่อง")
    path = path.resolve(strict=True)
    if root and not path.is_relative_to(root):
        raise ValueError("เลือกโฟลเดอร์ภายใน My Drive ที่ระบุ")
    children = []
    for child in path.iterdir():
        try:
            if child.is_dir() and (root is None or child.resolve().is_relative_to(root)):
                children.append(entry(child))
        except OSError:
            continue
    children.sort(key=lambda item:item["name"].casefold())
    parent = None if path == root else "" if path.parent == path else str(path.parent)
    value = None if path == root else path.relative_to(root).as_posix() if root else str(path)
    return {"path":str(path), "parent":parent, "value":value, "folders":children}
