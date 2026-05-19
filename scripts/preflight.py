#!/usr/bin/env python3
"""
preflight.py — harness routing + pre-send checklist + draft review.

This script is the friction-reduction layer for the `fin` harness. It does NOT
enforce anything from outside the LLM (that would require a CLI wrapper outside
this repo). What it does:

  1. `route <query>` — match the user's query against skills/agents/tools,
     print the matches + key rules + next-action hints, and write a run record
     to .cache/preflight/last_route.json. The LLM is instructed to call this
     as its first tool call every turn.

  2. `checklist <query> long|short` — read the last route record, verify it
     matches the current query, and emit a pre-send ledger skeleton with the
     route step pre-marked as verified (or missing). The LLM pastes the
     generated ledger at the end of long-form deliverables.

  3. `review long` — read a draft on stdin and run mechanical checks: uncited
     numeric claims, missing ledger, missing rubber-duck evidence.

  4. `list` — debug dump of all loaded skills and agents with their triggers.

Hand-rolled YAML frontmatter parser. Deliberately narrow — supports only the
shapes used in this repo. Warns on unsupported structures.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

REPO = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO / "skills"
AGENTS_DIR = REPO / "agents"
CACHE_DIR = REPO / ".cache" / "preflight"
ROUTE_RECORD = CACHE_DIR / "last_route.json"

# Skills that default to long-form (rubber-duck required).
LONG_FORM_SKILLS = {
    "initiating-coverage",
    "earnings-analysis",
    "sector-overview",
    "competitive-analysis",
    "dcf-model",
}

# Multilingual keyword aliases. Each entry maps a concept to substrings that
# might appear in a user query. Used to augment trigger matching when the
# explicit skill triggers fail.
ALIAS_TABLE: dict[str, dict[str, list[str]]] = {
    "portfolio": {
        "keywords": ["portfolio", "book", "holdings", "positions", "组合", "仓位", "持仓"],
        "suggest": ["fidelity-import", "portfolio-rebalance", "thesis-tracker"],
    },
    "rebalance": {
        "keywords": ["rebalance", "drift", "allocation", "trim", "add to", "再平衡", "调仓"],
        "suggest": ["portfolio-rebalance", "position-sizing"],
    },
    "earnings": {
        "keywords": ["earnings", "quarter", "q1", "q2", "q3", "q4", "财报", "业绩", "季报"],
        "suggest": ["earnings-preview", "earnings-analysis"],
    },
    "tlh": {
        "keywords": ["tax loss", "tlh", "harvest", "wash sale", "税损"],
        "suggest": ["tax-loss-harvesting"],
    },
    "valuation": {
        "keywords": ["dcf", "fair value", "intrinsic", "valuation", "估值", "现金流"],
        "suggest": ["dcf-model", "comps-analysis"],
    },
    "sector": {
        "keywords": ["sector", "theme", "industry", "primer", "行业", "板块", "主题"],
        "suggest": ["sector-overview", "competitive-analysis"],
    },
    "ideas": {
        "keywords": ["screen", "ideas", "find", "shortlist", "pitch", "想法", "找标的"],
        "suggest": ["idea-generation"],
    },
    "event_move": {
        "keywords": [
            "why did", "why is", "what happened", "moved", "moving", "selloff",
            "rally", "crash", "spike", "surge", "drop", "fell", "fall", "rallied",
            "为什么", "怎么了", "暴动", "暴涨", "暴跌", "异动", "深 v", "深v", "急跌", "急涨", "异常",
        ],
        "suggest": [],  # No skill covers this yet; preflight gives a generic fallback workflow.
    },
    "read_across": {
        "keywords": ["read-across", "read across", "implication", "意味着", "映射", "传导"],
        "suggest": [],
    },
    "trim_add": {
        "keywords": ["should i buy", "should i sell", "should i trim", "should i add",
                     "要不要加", "要不要减", "趁机", "现在能不能", "现在该不该"],
        "suggest": ["position-sizing"],
    },
}

# Trivial-query patterns. If the query matches any of these and nothing else,
# preflight returns TRIVIAL.
TRIVIAL_PATTERNS = [
    r"^\s*(hi|hello|hey|yo|sup|嗨|你好|哈喽)[\s!.?。！？]*$",
    r"^\s*(thanks|thank you|thx|ty|谢谢|多谢)[\s!.?。！？]*$",
    r"^\s*(ok|okay|got it|好的|收到|明白)[\s!.?。！？]*$",
]


# ---------- YAML frontmatter parser (narrow, hand-rolled) ----------

@dataclass
class Frontmatter:
    raw: dict = field(default_factory=dict)
    name: str = ""
    description: str = ""
    triggers: list[str] = field(default_factory=list)
    chains: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def parse_frontmatter(text: str, path: str = "<input>") -> Frontmatter:
    """Parse the YAML frontmatter at the top of a markdown file.

    Supports:
      - scalar `key: value`
      - block scalar `key: |` followed by indented lines
      - list `key:` followed by `  - item` lines, items may be quoted
      - UTF-8 throughout

    Anything else triggers a warning but is otherwise skipped.
    """
    fm = Frontmatter()
    if not text.startswith("---"):
        fm.warnings.append(f"{path}: no frontmatter")
        return fm
    end = text.find("\n---", 3)
    if end == -1:
        fm.warnings.append(f"{path}: unterminated frontmatter")
        return fm
    body = text[3:end].strip("\n")
    lines = body.split("\n")

    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue

        # Detect indented continuation that doesn't belong to a top-level key.
        if line.startswith(" ") or line.startswith("\t"):
            fm.warnings.append(f"{path}: stray indented line: {line!r}")
            i += 1
            continue

        m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
        if not m:
            fm.warnings.append(f"{path}: cannot parse line: {line!r}")
            i += 1
            continue

        key, rest = m.group(1), m.group(2)
        # Block scalar `|`
        if rest.strip() == "|":
            block = []
            i += 1
            while i < len(lines) and (lines[i].startswith(" ") or lines[i].startswith("\t") or not lines[i].strip()):
                if lines[i].strip():
                    # Strip the common indent (2 spaces typical).
                    block.append(lines[i].lstrip())
                i += 1
            fm.raw[key] = "\n".join(block).strip()
            continue

        # List
        if rest.strip() == "":
            items: list[str] = []
            i += 1
            while i < len(lines) and re.match(r"^\s*-\s+", lines[i]):
                item = re.sub(r"^\s*-\s+", "", lines[i]).strip()
                # Strip surrounding quotes if any.
                if (item.startswith('"') and item.endswith('"')) or (item.startswith("'") and item.endswith("'")):
                    item = item[1:-1]
                items.append(item)
                i += 1
            fm.raw[key] = items
            continue

        # Scalar
        val = rest.strip()
        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
            val = val[1:-1]
        fm.raw[key] = val
        i += 1

    fm.name = fm.raw.get("name", "") if isinstance(fm.raw.get("name"), str) else ""
    fm.description = fm.raw.get("description", "") if isinstance(fm.raw.get("description"), str) else ""
    fm.triggers = _normalize_triggers(fm.raw.get("triggers", []))
    fm.chains = fm.raw.get("chains", []) if isinstance(fm.raw.get("chains"), list) else []
    return fm


def _normalize_triggers(triggers) -> list[str]:
    """Trigger lines like `- earnings, quarterly results, Q1/Q2/Q3/Q4 results`
    are authored as a single string but represent multiple alternatives. Split
    them on commas (but NOT on slashes — slashes inside a single phrase are
    common, e.g. 'EV/EBITDA vs peers').
    """
    if not isinstance(triggers, list):
        return []
    out: list[str] = []
    for raw in triggers:
        if not isinstance(raw, str):
            continue
        # Split on commas, also handle Chinese comma.
        for part in re.split(r"[,，]", raw):
            p = part.strip().strip('"').strip("'")
            if p:
                out.append(p)
    return out


# ---------- Skill / agent discovery ----------

@dataclass
class Routable:
    kind: str  # "skill" or "agent"
    name: str
    path: Path
    description: str
    triggers: list[str]
    chains: list[str] = field(default_factory=list)


def load_skills() -> list[Routable]:
    out = []
    if not SKILLS_DIR.exists():
        return out
    for d in sorted(SKILLS_DIR.iterdir()):
        skill_md = d / "SKILL.md"
        if not skill_md.exists():
            continue
        fm = parse_frontmatter(skill_md.read_text(encoding="utf-8"), str(skill_md))
        out.append(Routable("skill", fm.name or d.name, skill_md, fm.description, fm.triggers))
    return out


def load_agents() -> list[Routable]:
    out = []
    if not AGENTS_DIR.exists():
        return out
    for f in sorted(AGENTS_DIR.glob("*.md")):
        if f.name.lower() == "readme.md":
            continue
        fm = parse_frontmatter(f.read_text(encoding="utf-8"), str(f))
        out.append(Routable("agent", fm.name or f.stem, f, fm.description, fm.triggers, fm.chains))
    return out


# ---------- Matching ----------

_PLACEHOLDER_RE = re.compile(r"<[^>]+>")


def _normalize_trigger_for_matching(t: str) -> str:
    """Strip <TICKER>/<SECTOR>/<X> style placeholders. 'value <TICKER>' -> 'value';
    'analyze <TICKER>\\'s latest quarter' -> 'analyze' + 's latest quarter'.
    We collapse to the longest remaining non-empty fragment so the match is
    meaningful but not spuriously short."""
    parts = [p.strip() for p in _PLACEHOLDER_RE.split(t)]
    parts = [p for p in parts if p]
    if not parts:
        return ""
    # Prefer the longest fragment as the matchable token.
    return max(parts, key=len)


def score_match(query: str, triggers: Iterable[str]) -> tuple[int, list[str]]:
    """Return (score, list of matched trigger phrases). Substring match,
    case-insensitive. Triggers containing <PLACEHOLDER> are reduced to their
    longest non-placeholder fragment for matching purposes; we still return
    the original trigger as the matched phrase."""
    q = query.lower()
    matched = []
    for t in triggers:
        if not t:
            continue
        candidate = _normalize_trigger_for_matching(t).lower() if "<" in t else t.lower()
        if candidate and candidate in q:
            matched.append(t)
    return len(matched), matched


def find_aliases(query: str) -> list[tuple[str, list[str]]]:
    """Return list of (concept, suggested_skill_names) for any alias concept
    whose keywords appear in the query."""
    q = query.lower()
    hits = []
    for concept, cfg in ALIAS_TABLE.items():
        for kw in cfg["keywords"]:
            if kw.lower() in q:
                hits.append((concept, cfg["suggest"]))
                break
    return hits


def is_trivial(query: str) -> bool:
    q = query.strip().lower()
    if not q:
        return True
    for pat in TRIVIAL_PATTERNS:
        if re.match(pat, q, flags=re.IGNORECASE):
            return True
    return False


def detect_long_form_signals(query: str) -> list[str]:
    """Heuristic signals that the answer is going to be long-form (and
    therefore should be checklisted as `long` regardless of skill default)."""
    q = query.lower()
    signals = []
    long_words = [
        ("full", "asks for 'full'"),
        ("deep dive", "asks for 'deep dive'"),
        ("note", "asks for a 'note'"),
        ("report", "asks for a 'report'"),
        ("analysis", "asks for an 'analysis'"),
        ("write-up", "asks for a 'write-up'"),
        ("primer", "asks for a 'primer'"),
        ("initiate", "asks for an 'initiation'"),
        ("review", "asks for a 'review'"),
        ("复盘", "中文 '复盘'"),
        ("评估", "中文 '评估'"),
        ("深度", "中文 '深度'"),
        ("分析", "中文 '分析'"),
        ("为什么", "中文 '为什么'(事件诊断常需深入)"),
    ]
    for w, why in long_words:
        if w in q:
            signals.append(why)
    return signals


# ---------- Route record I/O ----------

def write_route_record(query: str, matches: dict) -> str:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "-" + hashlib.sha1(query.encode("utf-8")).hexdigest()[:6]
    record = {
        "run_id": run_id,
        "ts": datetime.now(timezone.utc).isoformat(),
        "query": query,
        "query_hash": hashlib.sha1(query.encode("utf-8")).hexdigest()[:12],
        "matches": matches,
    }
    ROUTE_RECORD.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return run_id


def read_route_record() -> dict | None:
    if not ROUTE_RECORD.exists():
        return None
    try:
        return json.loads(ROUTE_RECORD.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def route_verification(query: str, max_age_minutes: int = 30) -> tuple[str, dict | None]:
    """Return ('verified'|'stale'|'mismatch'|'missing', record_or_none)."""
    rec = read_route_record()
    if not rec:
        return "missing", None
    try:
        ts = datetime.fromisoformat(rec["ts"])
    except (KeyError, ValueError):
        return "missing", None
    age = (datetime.now(timezone.utc) - ts).total_seconds() / 60.0
    if age > max_age_minutes:
        return "stale", rec
    qh = hashlib.sha1(query.encode("utf-8")).hexdigest()[:12]
    if rec.get("query_hash") != qh:
        return "mismatch", rec
    return "verified", rec


# ---------- Subcommands ----------

def cmd_route(args) -> int:
    query = args.query.strip()
    print(f"== Preflight route ==")
    print(f"query: {query!r}")
    print()

    if is_trivial(query):
        rec_id = write_route_record(query, {"trivial": True})
        print("RESULT: TRIVIAL / NO WORKFLOW")
        print("No skill, agent, citation, or checklist required.")
        print(f"(run_id: {rec_id})")
        return 0

    skills = load_skills()
    agents = load_agents()

    skill_matches = []
    for s in skills:
        score, hits = score_match(query, s.triggers)
        if score > 0:
            skill_matches.append((score, s, hits))
    skill_matches.sort(key=lambda x: -x[0])

    agent_matches = []
    for a in agents:
        score, hits = score_match(query, a.triggers)
        if score > 0:
            agent_matches.append((score, a, hits))
    agent_matches.sort(key=lambda x: -x[0])

    alias_hits = find_aliases(query)
    long_signals = detect_long_form_signals(query)

    # Print agents first (orchestration takes priority for end-to-end work)
    print("MATCHED AGENTS (end-to-end orchestration):")
    if agent_matches:
        for score, a, hits in agent_matches[:3]:
            print(f"  [{score}] {a.name}  triggers: {hits}")
            print(f"        chains: {a.chains}")
            print(f"        file:   {a.path.relative_to(REPO)}")
    else:
        print("  (none)")
    print()

    print("MATCHED SKILLS (single workflow):")
    if skill_matches:
        for score, s, hits in skill_matches[:5]:
            longtag = " [LONG-FORM: rubber-duck required]" if s.name in LONG_FORM_SKILLS else ""
            print(f"  [{score}] {s.name}{longtag}  triggers: {hits}")
            print(f"        file: {s.path.relative_to(REPO)}")
    else:
        print("  (none — no direct trigger match)")
    print()

    print("ALIAS HITS (multilingual keyword aliases):")
    if alias_hits:
        for concept, suggestions in alias_hits:
            if suggestions:
                print(f"  {concept} -> suggests: {', '.join(suggestions)}")
            else:
                print(f"  {concept} -> no registered skill; see NEXT-ACTION HINTS below")
    else:
        print("  (none)")
    print()

    # Event/move generic fallback workflow (the COHR case)
    has_event_move = any(c == "event_move" for c, _ in alias_hits)
    if has_event_move and not skill_matches and not agent_matches:
        print("NO REGISTERED SKILL FOR THIS QUERY TYPE.")
        print("Event/move question detected. Generic minimum workflow:")
        print("  1. Live quote (yfin.py quote <T>) + intraday history (yfin.py history <T> --interval 5m)")
        print("  2. Peer alignment: pull same-day intraday for sector peers; check if low/high times cluster")
        print("  3. News flow: yfinance.Ticker(<T>).news  — NOT registered in TOOLS.md; crystallize after use")
        print("  4. Recent filings: edgar.py filing <T> 8-K")
        print("  5. Macro context if relevant: SPY/QQQ intraday + FRED VIXCLS")
        print("  6. Cite every driver claimed (URL + as-of)")
        print("  7. Output is event-diagnosis: typically long-form → rubber-duck required")
        print()

    # Default checklist type
    has_long_signal = bool(long_signals)
    has_long_skill = any(s.name in LONG_FORM_SKILLS for _, s, _ in skill_matches[:1])
    is_event_diag = has_event_move and not skill_matches
    default_type = "long" if (has_long_signal or has_long_skill or is_event_diag) else "short"

    print(f"DEFAULT CHECKLIST TYPE: {default_type}")
    if long_signals:
        print(f"  long-form signals: {long_signals}")
    if has_long_skill:
        print(f"  matched skill is long-form")
    if is_event_diag:
        print(f"  event-diagnosis output is long-form by default")
    print(f"  (upgrade short -> long if answer grows beyond ~800 words OR includes thesis/valuation conclusion OR multi-name analysis)")
    print()

    print("CORE RULES TO APPLY THIS TURN:")
    print("  - Live prices for any current-$ figure; show as-of timestamp")
    print("  - Cite every quantitative claim inline (source URL + date)")
    print("  - No fabrication; mark [UNSOURCED] when data missing")
    print("  - Voice: direct, no disclaimers, no 'consult a professional'")
    print("  - Wash-sale across ALL accounts (incl. spouse/IRA) for TLH/rebalance")
    print("  - Output destination: chat unless user asked for file")
    print()

    print("BEFORE SENDING:")
    print(f"  python3 scripts/preflight.py checklist {default_type} \"{query}\"")
    if default_type == "long":
        print(f"  python3 scripts/preflight.py review long  < draft.md  (or pipe the draft)")
    print()

    # If route is being called and no skill matched, surface crystallization hint
    if not skill_matches and not agent_matches and not is_trivial(query):
        print("CRYSTALLIZATION HINT:")
        print("  No registered skill matched. If a workflow emerges that you'd want to reuse,")
        print("  add it under skills/<name>/SKILL.md (with triggers in frontmatter) after task_complete.")
        print()

    matches_record = {
        "agents": [(a.name, hits) for _, a, hits in agent_matches[:3]],
        "skills": [(s.name, hits) for _, s, hits in skill_matches[:5]],
        "aliases": [(c, sug) for c, sug in alias_hits],
        "default_checklist": default_type,
        "long_signals": long_signals,
        "is_event_diagnosis": is_event_diag,
    }
    run_id = write_route_record(query, matches_record)
    print(f"(run_id: {run_id})")
    return 0


def cmd_checklist(args) -> int:
    query = args.query.strip()
    type_ = args.type
    status, rec = route_verification(query)

    print(f"== Preflight checklist ({type_}) ==")
    print(f"query: {query!r}")
    print()

    if status == "missing":
        print("PREFLIGHT ROUTE: MISSING — you did not call `preflight route` for this turn.")
        print("Call it now before continuing.")
        # Still print the checklist so the user can see what was supposed to happen.
    elif status == "stale":
        age_min = (datetime.now(timezone.utc) - datetime.fromisoformat(rec["ts"])).total_seconds() / 60
        print(f"PREFLIGHT ROUTE: STALE — last route was {age_min:.1f} min ago. Re-run route for the current turn.")
    elif status == "mismatch":
        print(f"PREFLIGHT ROUTE: MISMATCH — last route was for a different query:")
        print(f"  recorded: {rec.get('query')!r}")
        print(f"  current:  {query!r}")
        print("  Re-run route for the current query.")
    else:
        print(f"PREFLIGHT ROUTE: verified (run_id {rec.get('run_id')}, ts {rec.get('ts')})")
    print()

    if type_ == "long":
        items = [
            ("preflight route", status == "verified", "called for this query"),
            ("citations", None, "every quantitative claim has inline source + as-of"),
            ("live prices", None, "current-$ figures use freshly-fetched quotes"),
            ("no fabrication", None, "[UNSOURCED] tagged where data missing; no estimated numbers presented as facts"),
            ("rubber-duck", None, "long-form deliverable reviewed via task rubber-duck agent; findings applied or justified"),
            ("state files", None, "data/theses/<T>.md, data/portfolio-state.json updated if applicable; else n/a"),
            ("wash-sale", None, "considered across all accounts if TLH/rebalance touched; else n/a"),
            ("voice", None, "direct, no disclaimers, no 'consult a professional'"),
            ("output destination", None, "chat unless user asked for a file"),
            ("crystallize", None, "any direct-API capability used not in TOOLS.md noted for post-task crystallization; else n/a"),
        ]
    else:
        items = [
            ("preflight route", status == "verified", "called for this query"),
            ("citations", None, "any quantitative claim has inline source"),
            ("live prices", None, "current-$ figures use freshly-fetched quotes (or n/a)"),
            ("no fabrication", None, "[UNSOURCED] tagged where data missing"),
            ("voice", None, "direct, no disclaimers"),
        ]

    print("CHECKLIST:")
    for name, verified, desc in items:
        if verified is True:
            mark = "[x]"
        elif verified is False:
            mark = "[!]"  # known failure
        else:
            mark = "[ ]"
        print(f"  {mark} {name}: {desc}")
    print()

    if type_ == "long":
        # Generate ledger skeleton. Items pre-marked where verifiable; self-attest where not.
        print("HARNESS LEDGER (paste at end of deliverable, fill the self-attest fields, do not invent):")
        print()
        print("── Harness ledger ──")
        if status == "verified":
            print(f"  preflight: ok (run_id {rec.get('run_id')})")
        else:
            print(f"  preflight: {status.upper()}")
        print("  citations: <ok | partial — gaps at lines X,Y | n/a>")
        print("  live-prices: <ok at <as-of timestamp> | n/a>")
        print("  rubber-duck: <ok — no blocking findings | ok — applied: A,B | skipped because: ...>")
        print("  state-files: <updated: <file>... | n/a>")
        print("  wash-sale: <checked | n/a>")
        print("  voice: <ok>")
        print("  output: <chat | file: <path>>")
        print("  crystallize: <none | TODO: add yfin.py news to TOOLS.md | ...>")
        print("────────────────────")
    else:
        print("(Short replies do not require a ledger; surface any uncited claim as [UNSOURCED] instead.)")

    return 0


# ---------- Review (mechanical draft inspection) ----------

# Numeric claim patterns. Conservative — false positives are noisier than misses.
NUMERIC_PATTERNS = [
    (r"\$\d[\d,]*(?:\.\d+)?[BMK]?\b", "dollar amount"),
    (r"\b\d+(?:\.\d+)?\s*%", "percentage"),
    (r"\b\d+(?:\.\d+)?\s*bps?\b", "basis points"),
    (r"\b\d+(?:\.\d+)?x\b", "multiple (e.g. 12x P/E)"),
    (r"\b\d+(?:\.\d+)?\s*(?:million|billion|亿|万)\b", "magnitude"),
]

CITATION_HINTS = [
    "http://", "https://",
    "EDGAR", "edgar.sec.gov", "sec.gov",
    "yfin.py", "edgar.py", "fred.py", "scripts/",
    "as of ", "as-of",
    "Barron", "Bloomberg", "Reuters", "WSJ", "Yahoo",
    "10-K", "10-Q", "8-K", "Form 4",
    "[", "(",  # bracketed/parenthesized sources are common
]


def has_nearby_citation(lines: list[str], i: int, window: int = 2) -> bool:
    """Check if there's a citation marker within `window` lines of line i."""
    lo = max(0, i - window)
    hi = min(len(lines), i + window + 1)
    for j in range(lo, hi):
        ln = lines[j]
        for h in CITATION_HINTS:
            if h.lower() in ln.lower():
                return True
    return False


def cmd_review(args) -> int:
    type_ = args.type
    draft = sys.stdin.read()
    print(f"== Preflight review ({type_}) ==")
    if not draft.strip():
        print("ERROR: no draft on stdin. Pipe the draft: `cat draft.md | preflight.py review long`")
        return 2
    lines = draft.split("\n")

    findings: list[str] = []

    # 1. Uncited numeric claims
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("|") and stripped.endswith("|"):
            # tables and headings often have numbers in cells; skip the strictest check
            continue
        for pat, label in NUMERIC_PATTERNS:
            for m in re.finditer(pat, line):
                if not has_nearby_citation(lines, i):
                    # Allow if the line itself contains [UNSOURCED]
                    if "[UNSOURCED]" in line:
                        continue
                    findings.append(f"line {i+1}: uncited {label} {m.group(0)!r}  »  {stripped[:100]}")
                    break  # one finding per line is enough

    # 2. Ledger presence (long only)
    if type_ == "long":
        if "Harness ledger" not in draft and "harness ledger" not in draft.lower():
            findings.append("missing 'Harness ledger' section at end of deliverable")
        else:
            # Check ledger contents
            ledger_idx = draft.lower().rfind("harness ledger")
            ledger_text = draft[ledger_idx:]
            required = ["preflight:", "citations:", "rubber-duck:", "voice:"]
            for req in required:
                if req not in ledger_text.lower():
                    findings.append(f"ledger missing field: {req}")

            # Rubber-duck evidence check
            rd_match = re.search(r"rubber[- ]duck\s*:\s*([^\n]*)", ledger_text, re.IGNORECASE)
            if rd_match:
                rd_value = rd_match.group(1).strip().lower()
                if rd_value in ("ok", "yes", "done", "[x]", "x", ""):
                    findings.append("rubber-duck: ledger entry lacks evidence (need 'ok — no blocking findings' or 'applied: ...')")
                if "skip" in rd_value and "because" not in rd_value:
                    findings.append("rubber-duck: ledger says skipped but no reason given")

    # 3. Disclaimer language (voice check)
    disclaimer_patterns = [
        r"not investment advice",
        r"consult\s+(?:a|your)\s+(?:financial|tax|legal)\s+(?:advisor|professional)",
        r"do your own research",
        r"this is not a recommendation",
    ]
    for pat in disclaimer_patterns:
        if re.search(pat, draft, flags=re.IGNORECASE):
            findings.append(f"voice: disclaimer language detected ({pat!r}) — remove per harness voice rule")

    # 4. Stale price hint (very rough)
    if re.search(r"current\s+(?:price|value)", draft, re.IGNORECASE) and not re.search(r"as[\s-]of", draft, re.IGNORECASE):
        findings.append("possible stale-price issue: 'current price/value' mentioned without 'as-of' timestamp")

    if not findings:
        print("PASS — no mechanical issues detected.")
        print("(This does not validate analytical correctness. Rubber-duck still required for long-form.)")
        return 0

    print(f"FOUND {len(findings)} issue(s):")
    for f in findings:
        print(f"  - {f}")
    print()
    print("Address these before sending, or document any intentional skip in the ledger.")
    return 1


def cmd_list(args) -> int:
    skills = load_skills()
    agents = load_agents()
    print("== Skills ==")
    for s in skills:
        long_tag = " [long-form]" if s.name in LONG_FORM_SKILLS else ""
        print(f"  {s.name}{long_tag}")
        print(f"    triggers: {s.triggers}")
    print()
    print("== Agents ==")
    for a in agents:
        print(f"  {a.name}")
        print(f"    triggers: {a.triggers}")
        print(f"    chains:   {a.chains}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="preflight.py", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("route", help="match query against skills/agents/tools; first call of every turn")
    r.add_argument("query", help="the user's query verbatim")
    r.set_defaults(func=cmd_route)

    c = sub.add_parser("checklist", help="pre-send checklist + ledger skeleton")
    c.add_argument("type", choices=["short", "long"], help="deliverable type")
    c.add_argument("query", help="the current user query (used to verify route record)")
    c.set_defaults(func=cmd_checklist)

    v = sub.add_parser("review", help="mechanical draft review (stdin)")
    v.add_argument("type", choices=["short", "long"], default="long", nargs="?")
    v.set_defaults(func=cmd_review)

    l = sub.add_parser("list", help="dump all loaded skills/agents")
    l.set_defaults(func=cmd_list)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
