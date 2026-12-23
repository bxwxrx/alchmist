"""Cofre de snapshots: o ouro do restic/age sem binário pesado.

Snapshot endereçado por conteúdo: arquivo igual entra uma vez só
(dedupe), manifesto com hash de cada arquivo, restauração verificada
hash a hash. Criptografia de verdade fica com ferramenta provada do
sistema (gpg/openssl) — aqui não se inventa cifra.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import time
from pathlib import Path

_SKIP = {".git", "__pycache__", "node_modules", ".venv"}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def snapshot(source: str | Path, vault: str | Path) -> dict:
    source, vault = Path(source), Path(vault)
    objects = vault / "objects"
    objects.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, dict] = {}
    stored = deduped = total_bytes = 0
    for path in sorted(source.rglob("*")):
        if any(part in _SKIP for part in path.parts) or not path.is_file():
            continue
        data = path.read_bytes()
        digest = _sha(data)
        rel = str(path.relative_to(source))
        manifest[rel] = {"sha256": digest, "bytes": len(data)}
        total_bytes += len(data)
        obj = objects / digest[:2] / digest
        if obj.exists():
            deduped += 1
        else:
            obj.parent.mkdir(parents=True, exist_ok=True)
            obj.write_bytes(data)
            stored += 1
    snap = {"ts": int(time.time()), "source": source.name,
            "files": manifest, "total_bytes": total_bytes}
    snap_id = _sha(json.dumps(manifest, sort_keys=True).encode())[:16]
    (vault / f"snapshot-{snap_id}.json").write_text(
        json.dumps(snap, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"snapshot": snap_id, "files": len(manifest),
            "stored_new": stored, "deduped": deduped,
            "total_bytes": total_bytes}


def restore(vault: str | Path, snap_id: str, dest: str | Path) -> dict:
    vault, dest = Path(vault), Path(dest)
    snap = json.loads((vault / f"snapshot-{snap_id}.json")
                      .read_text(encoding="utf-8"))
    restored = verified = 0
    for rel, meta in snap["files"].items():
        obj = vault / "objects" / meta["sha256"][:2] / meta["sha256"]
        data = obj.read_bytes()
        if _sha(data) != meta["sha256"]:
            raise ValueError(f"objeto corrompido no cofre: {rel}")
        verified += 1
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        restored += 1
    return {"snapshot": snap_id, "restored": restored, "verified": verified}


def verify_vault(vault: str | Path) -> dict:
    vault = Path(vault)
    objects = list((vault / "objects").rglob("*"))
    files = [o for o in objects if o.is_file()]
    bad = [o.name for o in files if _sha(o.read_bytes()) != o.name]
    return {"objects": len(files), "corrupted": bad, "ok": not bad}
