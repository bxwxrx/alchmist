"""Auditoria do pacote: segredo, dado pessoal e metadado, sem expor nada.

Ouro extraído de gitleaks/trufflehog/noseyparker (caçar segredo),
mat2/exiftool (metadado que vaza localização) e da família de
vazamento: virado para dentro, antes de publicar qualquer coisa.
Relatório nunca imprime o valor encontrado: só tipo, arquivo e linha.
"""
from __future__ import annotations

import math
import re
import struct
from collections import Counter
from pathlib import Path

_SECRET_PATTERNS = [
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("aws_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("bearer", re.compile(r"\bBearer\s+[A-Za-z0-9._\-]{20,}")),
    ("generic_assignment", re.compile(
        r"(?i)\b(?:api[_-]?key|secret|token|password|senha|passwd)\b"
        r"\s*[:=]\s*[\"']([^\"'\s]{12,})[\"']")),
    ("sk_key", re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}\b")),
]
_PERSONAL = [
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")),
    ("cpf_format", re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")),
    ("phone_br", re.compile(r"\b\(?\d{2}\)?\s?9\d{4}[- ]\d{4}\b")),
    ("home_path", re.compile(r"/(?:home|Users)/[\w.\-]+/")),
]
_SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", ".alchmist"}
_TEXT_EXT = {".py", ".md", ".txt", ".json", ".toml", ".yaml", ".yml",
             ".cfg", ".ini", ".sh", ".js", ".ts", ".html", ".csv", ""}


def _entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    return -sum((c / len(s)) * math.log2(c / len(s)) for c in counts.values())


def scan_text(text: str, where: str = "") -> list[dict]:
    """Achados redigidos: tipo e linha, nunca o valor."""
    findings = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for kind, pattern in _SECRET_PATTERNS:
            for m in pattern.finditer(line):
                value = m.group(1) if m.groups() else m.group(0)
                if kind == "generic_assignment" and _entropy(value) < 3.0:
                    continue  # placeholder óbvio não é segredo
                findings.append({"kind": kind, "where": where,
                                 "line": lineno, "severity": "secret"})
        for kind, pattern in _PERSONAL:
            # domínio de exemplo em doc/teste não é dado pessoal
            if kind == "email" and re.search(
                    r"@(?:[\w-]+\.)*(?:exemplo|example)\.", line):
                continue
            if pattern.search(line):
                findings.append({"kind": kind, "where": where,
                                 "line": lineno, "severity": "personal"})
    return findings


def audit_package(root: str | Path, max_file_bytes: int = 2_000_000) -> dict:
    """Varre um diretório antes de publicar. Limpo ou lista o furo."""
    root = Path(root)
    findings: list[dict] = []
    files = 0
    for path in sorted(root.rglob("*")):
        if any(part in _SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in _TEXT_EXT:
            continue
        if path.stat().st_size > max_file_bytes:
            continue
        files += 1
        text = path.read_text(encoding="utf-8", errors="ignore")
        findings.extend(scan_text(text, str(path.relative_to(root))))
    secrets = [f for f in findings if f["severity"] == "secret"]
    personal = [f for f in findings if f["severity"] == "personal"]
    return {"root": str(root), "files_scanned": files,
            "secrets": secrets, "personal": personal,
            "clean": not secrets and not personal,
            "verdict": "LIMPO" if not findings else "REVISAR"}


# --- metadado de imagem: o ouro do mat2/exiftool em stdlib ------------------

def inspect_metadata(data: bytes) -> dict:
    """Detecta metadado em JPEG/PNG sem biblioteca externa."""
    found = []
    if data[:2] == b"\xff\xd8":  # JPEG: segmentos APPn e COM
        i = 2
        while i + 4 <= len(data) and data[i] == 0xFF:
            marker = data[i + 1]
            if marker in (0xDA, 0xD9):  # SOS/EOI: imagem começou
                break
            length = struct.unpack(">H", data[i + 2:i + 4])[0]
            segment = data[i + 4:i + 2 + length]
            if marker == 0xE1 and segment.startswith(b"Exif"):
                found.append("exif")
                if b"GPS" in segment or b"\x88\x25" in segment:
                    found.append("gps_possible")
            elif marker == 0xE1 and b"xmp" in segment[:40].lower():
                found.append("xmp")
            elif marker == 0xED:
                found.append("photoshop_iptc")
            elif marker == 0xFE:
                found.append("comment")
            i += 2 + length
        return {"format": "jpeg", "metadata": sorted(set(found))}
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        i = 8
        while i + 12 <= len(data):
            length = struct.unpack(">I", data[i:i + 4])[0]
            ctype = data[i + 4:i + 8].decode("latin1")
            if ctype in ("tEXt", "iTXt", "zTXt"):
                found.append("text_chunk")
            elif ctype == "eXIf":
                found.append("exif")
            elif ctype == "tIME":
                found.append("timestamp")
            i += 12 + length
            if ctype == "IEND":
                break
        return {"format": "png", "metadata": sorted(set(found))}
    return {"format": "unknown", "metadata": []}


def clean_metadata(data: bytes) -> bytes:
    """Remove metadado de JPEG/PNG mantendo a imagem. Stdlib puro."""
    if data[:2] == b"\xff\xd8":
        out = bytearray(data[:2])
        i = 2
        while i + 4 <= len(data) and data[i] == 0xFF:
            marker = data[i + 1]
            if marker == 0xDA:  # SOS: resto é imagem, copia inteiro
                out += data[i:]
                return bytes(out)
            length = struct.unpack(">H", data[i + 2:i + 4])[0]
            segment = data[i:i + 2 + length]
            # mantém APP0 (JFIF) e tabelas; fora APP1/APP13/COM
            if marker not in (0xE1, 0xED, 0xFE):
                out += segment
            i += 2 + length
        out += data[i:]
        return bytes(out)
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        out = bytearray(data[:8])
        i = 8
        drop = {"tEXt", "iTXt", "zTXt", "eXIf", "tIME"}
        while i + 12 <= len(data):
            length = struct.unpack(">I", data[i:i + 4])[0]
            ctype = data[i + 4:i + 8].decode("latin1")
            if ctype not in drop:
                out += data[i:i + 12 + length]
            i += 12 + length
            if ctype == "IEND":
                break
        return bytes(out)
    return data
