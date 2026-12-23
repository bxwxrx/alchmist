"""Benchmark reproduzível: python3 examples/benchmark.py"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from alchmist import Arena, Candidate, audit_package, pack_context
from alchmist.forge import forge_pipeline, forge_variants


def bench(fn, repeats=5):
    best = min(_time(fn) for _ in range(repeats))
    return round(best * 1000, 2)


def _time(fn):
    start = time.perf_counter()
    fn()
    return time.perf_counter() - start


def main():
    cands = [Candidate(f"c{i}", f"Ideia {i}",
                       f"Oferta {i} margem {40 + i}% [P] teste em 7 dias [C] "
                       f"custo {100 + i} [B].") for i in range(16)]
    arena_ms = bench(lambda: Arena("bench").run(cands))

    seed = Candidate("s", "Semente",
                     "Oferta margem 60% [P], teste barato [P], canal direto [B].")
    variants = [seed] + forge_variants(seed)
    seeds = [Candidate(f"s{i}", f"Semente {i}", seed.text + f" Nicho {i} [P].")
             for i in range(8)]
    many = seeds + [v for s in seeds for v in forge_variants(s)]
    pipe = forge_pipeline(many, judge_budget=12)

    log = "\n".join([f"INFO ok linha {i % 7}" for i in range(800)]
                    + ["ERROR falha decisiva 42% [F:log]"])
    packed = pack_context(log)

    root = Path(__file__).resolve().parents[1]
    audit_ms = bench(lambda: audit_package(root), repeats=3)
    audit = audit_package(root)

    print(json.dumps({
        "arena_16_candidates_3_judges_ms": arena_ms,
        "forge_generated": pipe["generated"],
        "forge_finalists": len(pipe["finalists"]),
        "judge_calls_saved": pipe["judge_calls_saved"],
        "judge_saving_frac": pipe["saving_frac"],
        "pack_tokens_before": packed["tokens_before"],
        "pack_tokens_after": packed["tokens_after"],
        "pack_reduction": packed["reduction"],
        "audit_package_ms": audit_ms,
        "audit_files": audit["files_scanned"],
        "audit_clean": audit["clean"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
