"""Alchmist — torneio ataque/defesa com evidência, divergência e placar.

Ferramenta de decisão, criação e verdade. Licença pendente de decisão do dono.
"""
from .core import Arena, Candidate, Judge, Verdict, run_arena
from .evidence import evidence_gate, spec_gate
from .ledger import Ledger
from .memory import Memory
from .pack import pack_context, count_tokens
from .safety import check_command
from .freedom import decide, PluginManifest, MODES
from .guard import check_target, probe_own_asset, TargetRefused
from .truth import evidence_seal, truth_report, SourceRegistry, find_contradictions
from .audit import audit_package, scan_text, inspect_metadata, clean_metadata
from .forge import forge_variants, forge_pipeline, dedupe, pareto_prune
from .vault import snapshot, restore, verify_vault
from .empire import create_from_zero, read_business, recovery_plan, empire_demo
from .publicdata import brasilapi
from .intel import IntelFeed, generate_strategies
from .persuasion import METHODS, check_copy, negotiation_brief
from .engine import Hypothesis, PrivateEngine, load_private_engine, engine_status, redact_summary

__all__ = [
    "Arena", "Candidate", "Judge", "Verdict", "run_arena",
    "evidence_gate", "spec_gate", "Ledger", "Memory",
    "pack_context", "count_tokens", "check_command", "decide",
    "PluginManifest", "MODES", "check_target", "probe_own_asset",
    "TargetRefused", "evidence_seal", "truth_report", "SourceRegistry",
    "find_contradictions", "audit_package", "scan_text",
    "inspect_metadata", "clean_metadata", "forge_variants",
    "forge_pipeline", "dedupe", "pareto_prune", "snapshot", "restore",
    "verify_vault", "create_from_zero", "read_business", "recovery_plan",
    "empire_demo", "brasilapi", "IntelFeed", "generate_strategies",
    "METHODS", "check_copy", "negotiation_brief",
    "Hypothesis", "PrivateEngine", "load_private_engine",
    "engine_status", "redact_summary",
]
__version__ = "0.2.0"
