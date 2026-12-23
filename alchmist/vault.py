"""Cofre de snapshots: o ouro do restic/age sem binário pesado.

Snapshot endereçado por conteúdo: arquivo igual entra uma vez só
(dedupe), manifesto com hash de cada arquivo, restauração verificada
hash a hash. Criptografia de verdade fica com ferramenta provada do
sistema (gpg/openssl) — aqui não se inventa cifra.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

_SKIP = {".git", "__pycache__", "node_modules", ".venv"}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def snapshot(source: str | Path, vault: str | Path) -> dict:
    source, vault = Path(source), Path(vault)
    if not source.is_dir():
        raise FileNotFoundError(f"origem do snapshot não é pasta: {source}")
    if vault.resolve() == source.resolve() or \
            source.resolve() in vault.resolve().parents:
        raise ValueError("cofre dentro da origem: snapshot comeria a si mesmo")
    objects = vault / "objects"
    objects.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, dict] = {}
    stored = deduped = total_bytes = 0
    for path in sorted(source.rglob("*")):
        rel_parts = path.relative_to(source).parts
        if any(part in _SKIP for part in rel_parts) or not path.is_file() \
                or path.is_symlink():
            continue
        data = path.read_bytes()
        digest = _sha(data)
        rel = str(path.relative_to(source))
        manifest[rel] = {"sha256": digest, "bytes": len(data)}
        total_bytes += len(data)
        obj = objects / digest[:2] / digest
        if obj.exists() and _sha(obj.read_bytes()) == digest:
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
    if not re.fullmatch(r"[0-9a-f]{16}", snap_id or ""):
        raise ValueError(f"id de snapshot inválido: {snap_id!r}")
    dest_resolved = dest.resolve()
    snap = json.loads((vault / f"snapshot-{snap_id}.json")
                      .read_text(encoding="utf-8"))
    # verifica tudo antes de gravar o primeiro arquivo: restore
    # parcial com objeto corrompido no meio não acontece
    staged = []
    for rel, meta in snap["files"].items():
        if rel in (".", "") or Path(rel).is_absolute():
            raise ValueError(f"caminho inválido no manifesto: {rel}")
        if not re.fullmatch(r"[0-9a-f]{64}", meta.get("sha256", "")):
            raise ValueError(f"manifesto com hash inválido: {rel}")
        target_check = (dest_resolved / rel).resolve()
        if dest_resolved not in target_check.parents:
            raise ValueError(f"caminho fora do destino no manifesto: {rel}")
        obj = vault / "objects" / meta["sha256"][:2] / meta["sha256"]
        data = obj.read_bytes()
        if _sha(data) != meta["sha256"]:
            raise ValueError(f"objeto corrompido no cofre: {rel}")
        staged.append((rel, data))
    for rel, data in staged:
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return {"snapshot": snap_id, "restored": len(staged),
            "verified": len(staged)}



def verify_vault(vault: str | Path) -> dict:
    vault = Path(vault)
    if not (vault / "objects").is_dir():
        raise FileNotFoundError(f"cofre não encontrado: {vault}")
    files = [o for o in (vault / "objects").rglob("*") if o.is_file()]
    bad = [o.name for o in files if _sha(o.read_bytes()) != o.name]
    # manifesto conferido contra objetos: objeto apagado denuncia
    missing = []
    for manifest in vault.glob("snapshot-*.json"):
        snap = json.loads(manifest.read_text(encoding="utf-8"))
        for rel, meta in snap.get("files", {}).items():
            obj = vault / "objects" / meta["sha256"][:2] / meta["sha256"]
            if not obj.is_file():
                missing.append(rel)
    return {"objects": len(files), "corrupted": bad, "missing": missing,
            "ok": not bad and not missing}
