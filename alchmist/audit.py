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
    ("private_key", re.compile(
        r"-----BEGIN (?:RSA |EC |OPENSSH |PGP |DSA )?PRIVATE KEY-----")),
    ("bearer", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{20,}")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"
                       r"\.[A-Za-z0-9_\-]{10,}\b")),
    ("stripe_key", re.compile(r"\b[rs]k_(?:live|test)_[A-Za-z0-9]{16,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b")),
    ("google_key", re.compile(r"\bAIza[A-Za-z0-9_\-]{30,}\b")),
    ("basic_auth", re.compile(
        r"(?i)Authorization:\s*Basic\s+[A-Za-z0-9+/=]{12,}")),
    ("url_password", re.compile(
        r"\b[a-z][a-z0-9+.-]*://[^\s:/@]+:([^\s@/]{6,})@")),
    ("generic_assignment", re.compile(
        r"(?i)\b(?:api[_-]?key|secret|token|password|senha|passwd)\b"
        r"\s*[:=]\s*[\"']?([^\"'\s]{12,})[\"']?")),
    ("sk_key", re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}\b")),
]
_PERSONAL = [
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")),
    ("cpf_format", re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")),
    ("phone_br", re.compile(r"\b\(?\d{2}\)?\s?9\d{4}[- ]\d{4}\b")),
    ("home_path", re.compile(r"/(?:home|Users)/[\w.\-]+/")),
]
_SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv",
              ".alchmist", ".ruff_cache", ".pytest_cache"}
_TEXT_EXT = {".py", ".md", ".txt", ".json", ".toml", ".yaml", ".yml",
             ".cfg", ".ini", ".sh", ".js", ".ts", ".html", ".csv", "",
             ".pem", ".key", ".env", ".xml", ".properties", ".svg"}
_BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico",
               ".zip", ".gz", ".pdf", ".mp3", ".mp4", ".woff", ".woff2"}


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
            for m in pattern.finditer(line):
                if kind == "email" and re.search(
                        r"@(?:[\w-]+\.)*(?:exemplo|example)\.[a-z]{2,}$",
                        m.group(0)):
                    continue  # só o e-mail de exemplo é suprimido
                findings.append({"kind": kind, "where": where,
                                 "line": lineno, "severity": "personal"})
                break
    return findings


def audit_package(root: str | Path, max_file_bytes: int = 2_000_000) -> dict:
    """Varre um diretório antes de publicar. Limpo ou lista o furo."""
    root = Path(root)
    if not root.exists():
        # caminho errado nunca vira "LIMPO": é erro, não aprovação
        raise FileNotFoundError(f"nada para auditar em: {root}")
    findings: list[dict] = []
    files = 0
    skipped = 0
    paths = [root] if root.is_file() else sorted(root.rglob("*"))
    for path in paths:
        rel_parts = path.relative_to(root).parts if not root.is_file() \
            else (path.name,)
        if any(part in _SKIP_DIRS for part in rel_parts):
            continue
        if not path.is_file() or path.is_symlink():
            continue
        if path.suffix.lower() in _BINARY_EXT:
            continue
        if path.suffix.lower() not in _TEXT_EXT and \
                not path.name.startswith(".env"):
            skipped += 1
            continue
        if path.stat().st_size > max_file_bytes:
            skipped += 1
            continue
        files += 1
        text = path.read_text(encoding="utf-8", errors="ignore")
        where = path.name if root.is_file() else str(path.relative_to(root))
        findings.extend(scan_text(text, where))
    secrets = [f for f in findings if f["severity"] == "secret"]
    personal = [f for f in findings if f["severity"] == "personal"]
    return {"root": str(root), "files_scanned": files,
            "files_skipped": skipped,
            "secrets": secrets, "personal": personal,
            # arquivo pulado sem varrer nunca vira selo de limpo
            "clean": not findings and skipped == 0,
            "verdict": ("LIMPO" if not findings and skipped == 0
                        else "REVISAR")}


# --- metadado de imagem: o ouro do mat2/exiftool em stdlib ------------------

def _jpeg_segments(data: bytes):
    """(marker, início, fim) de cada segmento, pulando fill bytes FF."""
    i = 2
    while i + 2 <= len(data):
        if data[i] != 0xFF:
            return
        j = i
        while j < len(data) and data[j] == 0xFF:
            j += 1
        if j >= len(data):
            return
        marker = data[j]
        if marker in (0xDA, 0xD9) or 0xD0 <= marker <= 0xD7:
            yield marker, i, j + 1
            return
        if j + 3 > len(data):
            return
        length = struct.unpack(">H", data[j + 1:j + 3])[0]
        if length < 2 or j + 1 + length > len(data):
            yield marker, i, len(data)  # truncado
            return
        yield marker, i, j + 1 + length
        i = j + 1 + length


_PNG_KEEP = {"IHDR", "PLTE", "IDAT", "IEND", "tRNS"}


def inspect_metadata(data: bytes) -> dict:
    """Detecta metadado em JPEG/PNG sem biblioteca externa."""
    found = []
    if data[:2] == b"\xff\xd8":
        for marker, start, end in _jpeg_segments(data):
            if marker in (0xDA, 0xD9):
                break
            segment = data[start:end]
            if marker == 0xE1 and b"Exif" in segment[:16]:
                found.append("exif")
                if b"GPS" in segment or b"\x88\x25" in segment:
                    found.append("gps_possible")
            elif marker == 0xE1 and b"xmp" in segment[:60].lower():
                found.append("xmp")
            elif marker == 0xED:
                found.append("photoshop_iptc")
            elif marker == 0xFE:
                found.append("comment")
            elif 0xE0 <= marker <= 0xEF and marker not in (0xE0, 0xEE):
                found.append("app_segment")
        return {"format": "jpeg", "metadata": sorted(set(found))}
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        i = 8
        while i + 12 <= len(data):
            length = struct.unpack(">I", data[i:i + 4])[0]
            if i + 12 + length > len(data):
                found.append("truncated_chunk")
                break
            ctype = data[i + 4:i + 8].decode("latin1")
            if ctype in ("tEXt", "iTXt", "zTXt"):
                found.append("text_chunk")
            elif ctype == "eXIf":
                found.append("exif")
            elif ctype == "tIME":
                found.append("timestamp")
            elif ctype not in _PNG_KEEP:
                found.append("ancillary_chunk")
            i += 12 + length
            if ctype == "IEND":
                break
        return {"format": "png", "metadata": sorted(set(found))}
    return {"format": "unknown", "metadata": []}


def clean_metadata(data: bytes) -> bytes:
    """Remove metadado de JPEG/PNG mantendo a imagem. Stdlib puro.

    Formato desconhecido volta inalterado — quem chama precisa olhar
    inspect_metadata antes de declarar limpo (a CLI avisa e não grava).
    """
    if data[:2] == b"\xff\xd8":
        out = bytearray(data[:2])
        for marker, start, end in _jpeg_segments(data):
            if marker == 0xDA:  # SOS: resto é imagem, copia inteiro
                out += data[start:]
                return bytes(out)
            if marker == 0xD9:
                out += data[start:end]
                return bytes(out)
            # mantém APP0 (JFIF), APP14 (Adobe) e tabelas;
            # fora todo outro APPn e COM, onde metadado mora
            if marker == 0xFE or (0xE0 <= marker <= 0xEF
                                  and marker not in (0xE0, 0xEE)):
                continue
            out += data[start:end]
        return bytes(out)
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        out = bytearray(data[:8])
        i = 8
        while i + 12 <= len(data):
            length = struct.unpack(">I", data[i:i + 4])[0]
            if i + 12 + length > len(data):
                break  # chunk truncado não entra no arquivo limpo
            ctype = data[i + 4:i + 8].decode("latin1")
            if ctype in _PNG_KEEP:
                out += data[i:i + 12 + length]
            i += 12 + length
            if ctype == "IEND":
                break
        return bytes(out)
    return data
