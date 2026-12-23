"""Alchmist — torneio ataque/defesa com evidência, divergência e placar.

Ferramenta de decisão, criação e verdade. Licença MIT.
"""
from .audit import audit_package, clean_metadata, inspect_metadata, scan_text
from .core import Arena, Candidate, Judge, Verdict, run_arena
from .empire import (
    create_from_zero,
    empire_demo,
    read_business,
    recovery_plan,
    validate_demand_proof,
    validate_experiment,
    validate_paper_report,
)
from .engine import (
    Hypothesis,
    PrivateEngine,
    engine_status,
    load_private_engine,
    redact_summary,
)
from .evidence import evidence_gate, spec_gate
from .forge import dedupe, forge_pipeline, forge_variants, pareto_prune
from .freedom import MODES, PluginManifest, decide
from .guard import TargetRefused, check_target, probe_own_asset
from .intel import IntelFeed, generate_strategies
from .ledger import Ledger
from .memory import Memory
from .pack import count_tokens, pack_context
from .persuasion import METHODS, check_copy, negotiation_brief
from .publicdata import brasilapi
from .safety import check_command
from .truth import SourceRegistry, evidence_seal, find_contradictions, truth_report
from .vault import restore, snapshot, verify_vault

__all__ = [
    "METHODS",
    "MODES",
    "Arena",
    "Candidate",
    "Hypothesis",
    "IntelFeed",
    "Judge",
    "Ledger",
    "Memory",
    "PluginManifest",
    "PrivateEngine",
    "SourceRegistry",
    "TargetRefused",
    "Verdict",
    "audit_package",
    "brasilapi",
    "check_command",
    "check_copy",
    "check_target",
    "clean_metadata",
    "count_tokens",
    "create_from_zero",
    "decide",
    "dedupe",
    "empire_demo",
    "engine_status",
    "evidence_gate",
    "evidence_seal",
    "find_contradictions",
    "forge_pipeline",
    "forge_variants",
    "generate_strategies",
    "inspect_metadata",
    "load_private_engine",
    "negotiation_brief",
    "pack_context",
    "pareto_prune",
    "probe_own_asset",
    "read_business",
    "recovery_plan",
    "redact_summary",
    "restore",
    "run_arena",
    "scan_text",
    "snapshot",
    "spec_gate",
    "truth_report",
    "validate_demand_proof",
    "validate_experiment",
    "validate_paper_report",
    "verify_vault",
]
__version__ = "0.2.4"
