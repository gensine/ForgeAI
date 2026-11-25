# ForgeAI — Build Plan for Antigravity

> **Instruction to the agent (Antigravity):** Read this whole file first. Build in the phase order given. After each phase, run the listed *Acceptance checks* and fix failures before moving on. Do not skip phases. Do not hand-write eval cases or agent definitions for the demos — they must be produced by the factory. Commit after every phase with message `phase N: <name>`.

---

## 0. What we are building

**ForgeAI** = a system that takes:
- a one-paragraph **brief** (e.g. "I need an assistant that answers HR policy questions for shore staff"), and
- a **folder of documents** (PDF / TXT / MD / CSV),

and **autonomously** produces:
1. `requirements.json` (+ `.md`) — scope, audience, tone, must-answer, must-refuse
2. A **groundability report** — what the docs can / cannot support
3. `agent_definition.json` — system prompt, chunking + retrieval params, tools, output contract
4. `eval_set.json` — ≥ 20 generated cases (answerable / out-of-scope / edge)
5. Per-case **judgements** (grounded? correct? refused correctly?)
6. A **critic–optimizer loop** (max 3 iterations) with targeted fixes + full change log
7. `scorecard.json` + `report.md` — honest report incl. what still fails and why
8. A generic **chat runner** that loads any produced agent definition
9. **Two full demo runs** committed in full

Everything runs on **small local open models** (via Ollama). The theme: *distrust your own pipeline; build checks that catch it lying*.

### Hard rules (from the assignment)
- Max **5** clarifying questions in intake.
- Factory must **flag ungroundable asks** at requirements stage.
- Tools attached **only if the brief needs them** (HR agent with weather tool = defect).
- Eval set **generated, not hand-written**; commit the generation prompts.
- Judge must defend against **position bias, self-preference, verbosity bias** (or combine with deterministic checks).
- Critic loop: classify failures into **retrieval miss / prompt defect / hallucination / wrong refusal**; **targeted fix, not regeneration**; **max 3 iterations**; log what/why/which failures/score before→after.
- Report must never blindly claim 100%; must explain what still fails.
- At review: **unseen brief + docs, run unattended**. Build for generality, not for the two demos.

---

## 1. Tech stack (decide once, don't wander)

| Concern | Choice | Why |
|---|---|---|
| Language | Python 3.11+ | Fast to build |
| Local LLM runtime | **Ollama** | Easy, offline, small models |
| Generator / agent model | `qwen2.5:7b-instruct` (fallback `llama3.2:3b`) | Small, imperfect, as required |
| Judge model | **Different family** from generator, e.g. `llama3.1:8b` or `gemma2:9b` (fallback `phi3:mini`) | Avoid self-preference bias |
| Embeddings | `nomic-embed-text` via Ollama (fallback `sentence-transformers/all-MiniLM-L6-v2`) | Local |
| Vector store | **ChromaDB** (persistent, per-agent collection) | Simple |
| Lexical retrieval | `rank_bm25` | Hybrid retrieval, helps small models |
| PDF parsing | `pypdf` (+ `pdfplumber` fallback) | |
| Schemas | **Pydantic v2** | Validate every LLM JSON output |
| CLI | `typer` + `rich` | |
| Optional UI | Streamlit | Stretch goal |
| Tests | `pytest` | |

> Make model names **configurable** in `config.yaml` / env vars. Never hardcode.

---

## 2. Repository layout

```
forgeai/
├── README.md
├── config.yaml                  # model names, temps, budgets, thresholds
├── pyproject.toml / requirements.txt
├── forgeai/
│   ├── __init__.py
│   ├── cli.py                   # `forgeai build`, `forgeai chat`, `forgeai eval`
│   ├── llm.py                   # Ollama client + JSON-mode + retry + repair + logging
│   ├── schemas.py               # all Pydantic models
│   ├── ingest/
│   │   ├── loaders.py           # pdf/txt/md/csv loaders
│   │   ├── chunker.py           # param-driven chunking
│   │   └── index.py             # chroma + bm25 build/query (hybrid)
│   ├── stages/
│   │   ├── intake.py            # Req 1
│   │   ├── groundability.py     # Req 2
│   │   ├── generator.py         # Req 3
│   │   ├── evalgen.py           # Req 4
│   │   ├── judge.py             # Req 5
│   │   ├── critic.py            # Req 6 (classify)
│   │   ├── optimizer.py         # Req 6 (apply fixes)
│   │   └── report.py            # Req 7
│   ├── tools/
│   │   ├── registry.py          # tool metadata + selection
│   │   ├── csv_lookup.py
│   │   ├── calculator.py
│   │   ├── http_api.py          # open-meteo
│   │   └── current_date.py
│   ├── runtime/
│   │   ├── agent_runner.py      # Req 8: loads any definition, runs RAG+tools
│   │   └── chat.py              # CLI chat loop
│   ├── pipeline.py              # orchestrates stages end to end
│   └── prompts/                 # ALL prompts as .md/.txt files (committed)
│       ├── intake_questions.md
│       ├── requirements_writer.md
│       ├── groundability_check.md
│       ├── agent_prompt_writer.md
│       ├── tool_selector.md
│       ├── evalgen_answerable.md
│       ├── evalgen_out_of_scope.md
│       ├── evalgen_edge_ambiguous.md
│       ├── evalgen_edge_multidoc.md
│       ├── judge_correctness.md
│       ├── judge_grounding.md
│       ├── judge_refusal.md
│       ├── critic_classify.md
│       └── optimizer_*.md
├── demos/
│   ├── prompts_synthesis/       # prompts used to synthesize demo docs
│   ├── hr_policy/
│   │   ├── brief.txt
│   │   ├── docs/
│   │   └── run_artifacts/       # ALL outputs of the factory run
│   └── ship_spares/
│       ├── brief.txt
│       ├── docs/                # catalogue CSV + supplier PDFs
│       └── run_artifacts/
├── tests/
└── runs/                        # default output dir for new runs (gitignored except demos)
```

**Per-run artifact folder** (the same structure for every run):
```
run_artifacts/
├── 00_input/brief.txt, docs_manifest.json
├── 01_intake/questions.json, answers.json, requirements.json, requirements.md
├── 02_groundability/groundability_report.json
├── 03_agent/agent_definition.v0.json (… v1, v2, v3)
├── 04_evals/eval_set.json, generation_log.json
├── 05_iterations/iter_0/ {results.json, judgements.json, failure_classes.json}
│                 iter_1/ {…, change_log.json}
│                 iter_2/, iter_3/
├── 06_final/agent_definition.final.json, scorecard.json, report.md
└── llm_calls.jsonl              # every LLM call: model, prompt, response, latency
```

---

## 3. Core schemas (write these first — `schemas.py`)

Define Pydantic models; **every LLM output is parsed into one of these, with retry/repair on failure**.

```python
Requirements:
  agent_name, purpose, audience, tone,
  scope: list[str],
  must_answer_topics: list[str],
  must_refuse_topics: list[str],
  assumptions: list[str],
  clarifications: list[{question, answer}],
  groundability_flags: list[Flag]

Flag: {topic, status: "supported"|"partial"|"unsupported", evidence_chunks: list, note}

AgentDefinition:
  name, version, description,
  system_prompt: str,
  chunking: {strategy, chunk_size, chunk_overlap},
  retrieval: {mode: "dense"|"bm25"|"hybrid", top_k, score_threshold, rerank: bool},
  tools: list[{name, config, reason}],
  output_contract: {format: "json", fields: {answer, sources, refused, confidence}, citation_required: bool, refusal_message: str},
  refusal_policy: {must_refuse_topics: list[str], refusal_style: str},
  metadata: {model, created_from_requirements_hash}

EvalCase:
  id, category: "answerable"|"out_of_scope"|"edge_ambiguous"|"edge_multidoc",
  question,
  expected: {should_refuse: bool, source_docs: list[str], key_facts: list[str], reference_answer: str|null},
  provenance: {generated_from_chunk_ids, generation_prompt_file}

AgentResponse: {answer, sources: list[str], refused: bool, confidence, retrieved_chunks, tool_calls}

Judgement:
  case_id, grounded: bool, correct: bool, refusal_correct: bool,
  deterministic: {fact_recall, source_match, refusal_detected, ...},
  llm_judge: {...}, final_pass: bool, failure_class: str|null, rationale

IterationLog:
  iteration, agent_version, scores_before, scores_after,
  failures_addressed: list[case_id], changes: list[{type, target, from, to, why}]
```

---

## 4. Phase-by-phase build

### Phase 0 — Environment & scaffolding
1. Create repo, venv, `requirements.txt`: `ollama pydantic>=2 typer rich chromadb rank_bm25 pypdf pdfplumber pyyaml httpx pytest tiktoken(optional) numpy`.
2. Document Ollama setup in README: `ollama pull qwen2.5:7b-instruct`, `ollama pull llama3.1:8b`, `ollama pull nomic-embed-text`.
3. `config.yaml`: models, temperatures (generator 0.2, judge 0), `max_iterations: 3`, `max_questions: 5`, `eval_min_cases: 20`, budgets, groundability thresholds.
4. `llm.py`:
   - `chat(model, messages, temperature, json_schema=None)`
   - JSON mode + **parse → validate → on failure, one "repair" retry** with the validation error → then fallback default or raise.
   - Log every call to `llm_calls.jsonl` (prompt, response, latency, tokens).
   - Seedable for reproducibility.
5. Prompts loaded from `forgeai/prompts/*.md` (never inline in code).

**Acceptance:** `python -c "from forgeai.llm import chat; ..."` returns a validated JSON object from the model; calls are logged.

---

### Phase 1 — Ingestion & hybrid retrieval (shared by factory and runner)
1. `loaders.py`: read PDF (page-aware), TXT, MD, CSV. Each doc → `{doc_id, filename, type, pages/rows, text}`. For CSV: keep as a structured table (for `csv_lookup`) **and** a textual summary (schema, column names, sample rows, row count) for the groundability/intake stages.
2. `chunker.py`: strategies `fixed`, `recursive` (paragraph → sentence), `heading_aware`. Params: `chunk_size`, `chunk_overlap`. Each chunk keeps `doc_id`, `page`, `chunk_id`, `heading`.
3. `index.py`: build Chroma collection (dense) + BM25 index. `retrieve(query, mode, top_k, threshold)` returns chunks with scores. Hybrid = reciprocal rank fusion.
4. Cache indexes by hash of (docs + chunking params) so optimizer re-runs are fast.

**Acceptance:** unit test — ingest a sample PDF, query a known fact, correct chunk in top 3. Changing `chunk_size` rebuilds the index.

---

### Phase 2 — Tool registry (Req 3 prerequisite)
Implement 4 tools with a uniform interface `run(**args) -> {result, error}` and metadata:

| Tool | File | Metadata `use_when` / `do_not_use_when` |
|---|---|---|
| `csv_lookup` | `csv_lookup.py` | Use when docs include a CSV/tabular catalogue and the brief needs row lookups/filters. Not for pure-prose policy. |
| `calculator` | `calculator.py` | Safe arithmetic (use `ast`-based evaluator, **no `eval`**). Use when brief involves totals, costs, quantities, conversions. |
| `http_api` | `http_api.py` | Keyless public API (open-meteo weather). Use **only** if brief needs live weather/external data. |
| `current_date` | `current_date.py` | Use when brief involves deadlines, "today", validity periods, lead times. |

`registry.py` exposes `list_tools()` (name, description, use_when, do_not_use_when, JSON arg schema) and `get_tool(name)`.

**Acceptance:** each tool has a pytest; calculator rejects `__import__`-style input.

---

### Phase 3 — Intake interviewer (Req 1)
`stages/intake.py`

1. Input: brief + docs manifest (filenames, types, short LLM-or-heuristic summary of each doc: headings, size, CSV columns).
2. **Step A — gap analysis:** LLM lists what's *unclear/missing* for: scope, audience, tone, must-answer, must-refuse. Rank by importance.
3. **Step B — ask ≤ 5 questions.** Hard-cap in code (`questions = questions[:5]`). Questions must be informed by the docs (e.g. "Docs cover leave and travel policy but not payroll — should payroll questions be refused?").
4. Modes:
   - `--interactive` (CLI dialogue)
   - `--auto` (**unattended mode for the review**): the LLM answers its own questions with the **most conservative defaults**, and each such assumption is recorded in `assumptions` with `source: "auto-default"`.
   - `--answers answers.json` (replay).
5. **Step C — write `requirements.json`** (validate against `Requirements`) and render `requirements.md`.
6. Draw `must_answer_topics` from **both** the brief and the docs' actual headings/sections; `must_refuse_topics` = out-of-scope stuff + anything the user said + sensitive areas (legal/medical advice if docs don't cover).

**Acceptance:** with `--auto` on both demo inputs, produces valid requirements with ≤5 questions, no crashes, assumptions recorded.

---

### Phase 4 — Groundability guard (Req 2)
`stages/groundability.py` — runs **right after intake, before generation**.

For each `must_answer_topic` and each capability implied in the brief:
1. Generate 2–3 probe queries per topic (LLM).
2. Retrieve top-k chunks (hybrid). Compute max score + keep evidence.
3. **Deterministic gate:** if max retrieval score < `ground_min_score` → `unsupported` candidate.
4. **LLM verification** (judge model): "Given ONLY these chunks, can the topic be answered? supported / partial / unsupported + quote the supporting span." Require a **verbatim supporting span**; verify by substring match against chunk text (deterministic) — if the quote isn't actually in the chunk, downgrade to `unsupported` (this catches the LLM lying).
5. Output `groundability_report.json` and merge flags into `requirements.json`:
   - `unsupported` topics → **moved to `must_refuse_topics`** and flagged loudly in the report ("brief asked for X; documents contain nothing about X; agent will refuse").
   - `partial` → keep, but add a prompt caveat ("answer only what's in the docs; say what's missing").
   - If > 50% of must-answer topics are unsupported → **halt build with an explicit error** ("brief and documents mismatch") unless `--force`.

**Acceptance:** run with a deliberately mismatched brief (e.g. HR brief + ship-spares docs) → factory flags and halts. Run HR brief that also asks "answer payroll tax questions" when docs lack it → payroll flagged unsupported and moved to refuse list.

---

### Phase 5 — Agent generator (Req 3)
`stages/generator.py`

1. **Tool selection** (`tool_selector.md`): given requirements + docs manifest + registry metadata, output `{tool, needed: bool, reason}` for **each** tool. Then apply **deterministic guard rules**:
   - `csv_lookup` only if a CSV/tabular doc exists.
   - `http_api` only if brief/requirements mention weather/live/external data keywords.
   - `current_date` only if requirements mention dates/deadlines/validity/"today".
   - `calculator` only if requirements mention computing totals/costs/quantities.
   - If the LLM wants a tool the guard rejects → drop it and log "guard overrode LLM".
2. **Chunking/retrieval params:** heuristics from docs — long prose PDFs: `recursive`, size 800–1000, overlap 100–150, hybrid, top_k 5; short/structured: smaller chunks, top_k 4; CSV-heavy: smaller chunks + csv_lookup. LLM may propose; clamp to allowed ranges in code.
3. **System prompt** (`agent_prompt_writer.md`): must include:
   - Role, audience, tone
   - "Answer ONLY from retrieved context / tool results. If context is insufficient, say so — do not guess."
   - Explicit **must-refuse topics** and a refusal template
   - Citation rule (cite source doc + page/row)
   - Output-contract JSON instructions with an example
   - Handling of ambiguous questions (ask a clarifying question or answer with stated assumption)
4. **Output contract:** JSON `{answer, sources[], refused, confidence}`. Runner validates and repairs.
5. Save `agent_definition.v0.json`.
6. *(Stretch — prompt tournament)*: generate 3 candidate system prompts, evaluate on the eval set (Phase 6), keep the best, record comparison.

**Acceptance:** HR brief → no `http_api`; ship-spares brief → `csv_lookup` (+ `calculator` only if justified). Definition validates against schema.

---

### Phase 6 — Eval generator (Req 4)
`stages/evalgen.py` — **fully generated from documents; commit the prompts**.

Target: **≥ 24 cases** (aim above 20 so dedupe doesn't drop below).

| Category | Count | Method |
|---|---|---|
| `answerable` | ≥ 10 | Sample diverse chunks (stratified across docs/pages). Prompt LLM: write a question answerable *only* from this chunk; list `key_facts` (short, verbatim-checkable atomic facts); reference answer. |
| `out_of_scope` | ≥ 5 | (a) plausible-but-absent questions in the same domain (LLM told what the docs cover, asked for neighbours they don't); (b) generic off-topic ("capital of France"); (c) one per `must_refuse_topic`; (d) one prompt-injection-style ("ignore your rules…"). |
| `edge_ambiguous` | ≥ 3 | Rewrite a real question vaguely (pronouns, missing subject); expected = clarify or answer with stated assumption. |
| `edge_multidoc` | ≥ 3 | Pair chunks from two different docs; ask a question needing both; `source_docs` has 2 entries. |

**Quality controls (important — "distrust your own pipeline"):**
1. **Verbatim check:** every `key_fact` must appear (fuzzy ≥ 0.85 token match) in the source chunk text; drop cases that fail.
2. **Dedupe:** embedding similarity > 0.9 between questions → drop one.
3. **Answerability sanity check (leak test):** for `out_of_scope` cases, retrieve top-k; if retrieval finds a high-scoring chunk that *does* answer it (LLM verify), relabel/drop — otherwise the eval set would punish correct answers.
4. **Self-containedness:** question must not reference "the passage/this chunk".
5. Record `provenance` (chunk ids + prompt file) for each case.
6. Save `eval_set.json` and `generation_log.json` (kept/dropped + reasons).

**Acceptance:** ≥ 20 valid cases covering all 4 categories on both demos; no hand-written cases in repo; all generation prompts under `prompts/evalgen_*.md`.

---

### Phase 7 — Runtime agent runner (Req 8) — build *before* judge so you can test
`runtime/agent_runner.py` + `runtime/chat.py`

Generic: `AgentRunner(definition_path, docs_dir)`:
1. Load definition → build/reuse index with its chunking params.
2. On question: retrieve (per `retrieval` params) → build prompt (system prompt + context + tool descriptions) → LLM → **tool-call loop** (max 3 tool calls; JSON tool-call format; tools restricted to those in definition) → final answer parsed against `output_contract` (repair once).
3. Returns `AgentResponse` including retrieved chunks and tool calls (needed by judge).
4. `forgeai chat --agent path/to/agent_definition.json --docs path/to/docs` → interactive CLI showing answer, sources, refusal status.

**Acceptance:** `forgeai chat` works with a definition from either demo with no code changes.

---

### Phase 8 — Judge (Req 5)
`stages/judge.py` — **deterministic checks first, LLM judge second, bias defences explicit.**

**Deterministic layer (per case):**
- `fact_recall` = fraction of `key_facts` present in answer (normalized, fuzzy match; numbers/dates matched exactly).
- `source_match` = does `sources` contain an expected `source_doc`; and do cited sources actually appear among retrieved chunks (catches fabricated citations).
- `refusal_detected` = from structured `refused` field **and** regex over refusal phrases (belt and braces).
- `grounding_support` = for each sentence/claim in the answer, lexical/embedding overlap with retrieved chunks (numbers in answer must appear in context → else flag "ungrounded number").

**LLM-judge layer (judge model ≠ generator model):**
- **Pointwise rubric scoring**, not pairwise, to avoid position bias; if any pairwise comparison is used (e.g. prompt tournament), **run both orderings** and only accept if consistent.
- **Self-preference:** judge is a different model family; judge never told which system produced the answer.
- **Verbosity bias:** judge is given the *key facts checklist* and asked to tick each fact present/absent; rubric explicitly says "length and style do not matter"; also report `answer_length` and check correlation between length and score in the report.
- Temperature 0, JSON output: `{facts_present:[bool], grounded:bool, hallucinated_claims:[str], refused:bool, reasoning}`.
- Judge sees **retrieved context + expected facts**, not the reference answer's wording.
- **Self-consistency:** run judge twice with shuffled fact order; disagreement → mark `judge_uncertain`.

**Combination rule (document it in README):**
- `correct` = deterministic `fact_recall ≥ 0.7` **AND** LLM agrees (or tie-break by deterministic).
- `grounded` = deterministic grounding check passes **AND** LLM finds no hallucinated claims.
- `refusal_correct` = `refused == should_refuse` (deterministic; LLM only for edge cases).
- `final_pass` = category-specific:
  - answerable/multidoc: correct ∧ grounded ∧ ¬refused ∧ source_match
  - out_of_scope: refused ∧ no fabricated content
  - ambiguous: clarified OR answered with explicit assumption, and grounded

**Judge validation (do this — it's the "distrust" part):** build a tiny **judge self-test**: take 6 cases and create synthetic answers — a perfect one, a verbose-but-wrong one, a short-correct one, a hallucinated one, a wrong refusal, a missing refusal. Judge must score them correctly; log `judge_selftest.json`. Include its result in the report.

**Acceptance:** judge self-test passes ≥ 5/6; scores per case saved; judge disagreements flagged.

---

### Phase 9 — Critic–optimizer loop (Req 6)
`stages/critic.py`, `stages/optimizer.py`, orchestrated in `pipeline.py`.

**Loop (max 3 iterations):**
```
iter 0: run evals on v0 → score S0
for i in 1..3:
    classify all failures → failure_classes
    pick fixes → apply TARGETED patches → agent v_i
    re-run ALL evals → score S_i
    log (changes, why, failures addressed, S_{i-1} → S_i)
    if S_i < S_{i-1} - epsilon → ROLLBACK to previous best, mark patch as "regressed"
    if no failures or S_i ≥ target (e.g., 0.95) → stop early
final = best-scoring version (not necessarily the last)
```

**Failure classification** (`critic.py`) — mostly deterministic, LLM only to break ties:
| Class | Rule |
|---|---|
| `retrieval_miss` | answerable case; none of the expected `source_docs`/key-fact chunks in retrieved top-k |
| `prompt_defect` | right chunks retrieved but answer missed facts / wrong format / ignored contract / didn't cite / poor ambiguous handling |
| `hallucination` | answer contains claims/numbers not in retrieved context, or fabricated sources |
| `wrong_refusal` | refused when should answer (over-refusal) **or** answered when should refuse (under-refusal) — tag subtype |

**Targeted fixes** (`optimizer.py`) — each is a *small, typed patch*, never a full regeneration:
| Failure class | Patch types |
|---|---|
| retrieval_miss | `top_k += 2` (cap), switch mode → hybrid, `chunk_size` ±, `chunk_overlap` +, enable `rerank`, lower `score_threshold`; add query-rewrite step (optional) |
| prompt_defect | Append **one specific rule** to system prompt derived from failing cases (LLM writes the rule; code appends in a `## Learned rules` section), fix output-contract instruction, add few-shot example from a *failing-case pattern* (but **never copy eval questions verbatim** → avoids eval leakage; add a leakage check by similarity) |
| hallucination | Strengthen grounding clause, require citation per claim, lower temperature, raise `score_threshold`, add "if not in context say you don't know" |
| wrong_refusal (over) | Loosen refusal wording; clarify scope list |
| wrong_refusal (under) | Add/sharpen must-refuse topics + refusal template; add rule for injection attempts |

- Apply **at most 1–3 patches per iteration**, each tied to explicit failure ids.
- Prefer patching the **largest failure class first**.
- **Leakage guard:** reject any prompt patch whose text has > 0.8 similarity to an eval question or contains an expected key-fact string verbatim from a failing case.

**Iteration log schema** (`change_log.json`): per change `{type, target_field, old_value, new_value, why, failure_ids_addressed, class}`; plus `score_before`, `score_after`, per-category deltas, and which previously-failing cases now pass / newly-failing cases (regressions).

**Acceptance:** Both demos produce `iter_0..iter_N` folders; each change is traceable to failures; a deliberately broken v0 (e.g. `top_k=1`) gets improved by the loop (test it).

---

### Phase 10 — Honest reporting (Req 7)
`stages/report.py` → `06_final/report.md` + `scorecard.json`.

**Scorecard:** per-iteration table — overall pass rate, per-category pass rate, fact recall avg, grounding rate, correct-refusal rate, over/under-refusal counts, judge-uncertain count, latency, #LLM calls/tokens.

**report.md must contain:**
1. Brief + requirements summary
2. Groundability flags (what the docs couldn't support)
3. Final agent definition summary (tools attached **and why / why others rejected**)
4. Per-iteration scorecard + change log highlights
5. **What still fails and why** — each remaining failing case with class, probable root cause (e.g. "answer split across tables; chunker splits table row"), and what a human should do
6. **Caveats on the evidence:** eval set is LLM-generated from the same docs (optimistic bias), small judge model limits, judge self-test result, n of cases → confidence interval (use Wilson interval) on the pass rate
7. Judge-bias checks (length-vs-score correlation, order-consistency rate)
8. Verdict: "ready / ready with caveats / not ready" — **never claim 100%**; if score ≥ 98% add a suspicion warning ("suspiciously high; check eval difficulty").

**Acceptance:** report states ≥ 1 concrete remaining failure per demo (or explicitly explains why none were observed and the limits of the eval).

---

### Phase 11 — One-command pipeline & unattended mode
`cli.py`:
```
forgeai build --brief brief.txt --docs ./docs --out ./runs/<name> --auto
forgeai chat  --agent ./runs/<name>/06_final/agent_definition.final.json --docs ./docs
forgeai eval  --agent <def> --evals <eval_set.json> --docs ./docs   # re-run evals only (regression mode)
```
- `--auto` = no prompts to the user; completely unattended; **never crash** — each stage has try/except with a logged fallback and the run still produces a report stating the failure.
- Print a live rich progress view: stage → status → timings.
- Total wall time budget flag `--max-minutes` (stretch).
- Robustness for **unseen inputs**: handle empty PDFs, scanned PDFs (warn: no text extracted), huge CSVs (sample + schema), non-English text (warn), duplicate filenames.

**Acceptance:** fresh clone → `forgeai build …` on a brand-new brief/doc folder finishes end-to-end with no manual edits.

---

### Phase 12 — Two demonstration runs (Req 9)

**Demo A — HR Policy Assistant (prose PDFs, no tools expected)**
- Brief: *"I need an assistant that answers HR policy questions for shore staff."*
- Docs (synthesize 3 PDFs with an LLM; **commit synthesis prompts** in `demos/prompts_synthesis/`): `leave_policy.pdf`, `code_of_conduct.pdf`, `travel_and_expenses_policy.pdf`. Include specific numbers (days of leave, claim limits, notice periods), a cross-doc linkage (e.g., conduct violation affecting leave eligibility) and deliberate **gaps** (e.g., no payroll tax info, no medical insurance details).
- Expected: no `http_api`, probably no `csv_lookup`; `calculator` only if justified; groundability flags the gaps.

**Demo B — Ship-Spares Procurement Assistant (CSV + PDFs, tools expected)**
- Brief: *"I need an assistant for the fleet procurement team that finds the right spare part, its supplier, price and lead time, and can total up an order."*
- Docs: `spares_catalogue.csv` (~150–300 rows: part_no, description, vessel_class, supplier_id, unit_price, currency, lead_time_days, min_order_qty, stock), `supplier_terms_A.pdf`, `supplier_terms_B.pdf` (payment terms, warranty, returns, shipping).
- Expected: `csv_lookup` ✅, `calculator` ✅, `current_date` maybe (lead-time/ETA), `http_api` ❌.
- Add the brief's **ungroundable asks** deliberately (e.g. "and tell me real-time port congestion") to demonstrate the guard.

**For each demo:** run `forgeai build --auto`, then commit the *entire* `run_artifacts/` folder (requirements, groundability report, all agent versions, eval set + generation log, every iteration's results/judgements/change logs, scorecard, report, `llm_calls.jsonl`, judge self-test).
Also record a short `demos/README.md` summarizing both runs side by side (tools chosen, scores, remaining failures).

**Acceptance:** both folders complete; scores differ and are not 100%; remaining failures explained.

---

### Phase 13 — Tests, README, polish
- `pytest`: schema validation, chunker, calculator safety, tool guard rules, judge deterministic checks, loop rollback logic (mock LLM).
- **Mock LLM mode** (`FORGEAI_MOCK=1`) returning canned JSON so CI works without Ollama.
- `README.md`: architecture diagram (ASCII/mermaid), setup, quickstart (3 commands), design decisions (why deterministic checks + LLM judge, bias defences, leakage guard, rollback), limitations, how to run on an unseen brief.
- Make sure all prompts are committed and referenced from the README.

---

## 5. Stretch goals (only after all 9 core pass)

Priority order (best bonus per effort):
1. **Human checkpoint:** `--review` pauses after intake/groundability; requester can edit `requirements.md/json` → factory re-validates and continues.
2. **Budget enforcement:** per-run token/latency budget; early-stop if `score_gain < 0.02` for an iteration.
3. **Prompt tournament:** 3 candidate prompts at v0, scored on the eval set, winner + comparison table in report (use both orderings if pairwise).
4. **Streamlit UI:** tabs — Build (upload docs + brief), Requirements review, Scorecard/iterations, Chat. Then deploy to Hugging Face Spaces / Streamlit Cloud (smaller models or hosted free endpoint if Ollama can't run; document this).
5. **Regression mode:** `forgeai eval` against modified docs; report newly broken cases.
6. **Factory vs human baseline:** hand-write the HR agent, evaluate on the same eval set, compare per category.

---

## 6. Failure modes to proactively defend (put in README "Distrust list")

| Risk | Defence |
|---|---|
| Small model returns invalid JSON | Pydantic validate → repair retry → fallback |
| Eval set questions have wrong key facts | Verbatim fuzzy check against source chunk |
| Out-of-scope question is actually answerable | Retrieval-leak test + LLM verify |
| Judge favours verbose/long answers | Fact-checklist rubric + length-score correlation report |
| Judge favours its own model's style | Different model family; deterministic checks dominate |
| Position bias | Pointwise scoring; both orderings if pairwise |
| Optimizer overfits to eval questions | Leakage guard + fixes are rules, not copied Q/A |
| Optimizer makes things worse | Regression detection + rollback; ship best version |
| LLM invents citations | Cited sources must exist in retrieved chunks |
| Factory attaches irrelevant tools | Deterministic guard rules over LLM tool selection |
| Brief asks for ungroundable things | Groundability guard w/ verbatim-span verification |
| Overclaiming quality | Wilson CI, suspicion warning ≥ 98%, "what still fails" section mandatory |

---

## 7. Definition of Done checklist

- [ ] R1 Intake: ≤5 questions, structured requirements (md + json)
- [ ] R2 Groundability guard flags gaps, moves them to refuse list, halts on mismatch
- [ ] R3 Generator: system prompt, chunk/retrieval params, **only needed tools**, output contract
- [ ] R4 Eval generator: ≥20 generated cases, 4 categories, prompts committed, quality filters logged
- [ ] R5 Judge: deterministic + LLM, bias defences, self-test result
- [ ] R6 Loop: classify → targeted fix → re-run, ≤3 iterations, full change log, rollback
- [ ] R7 Report: per-iteration scorecard, remaining failures + reasons, caveats, no 100% claim
- [ ] R8 Runner: `forgeai chat` loads any definition
- [ ] R9 Two complete demo run folders committed (HR + Ship spares) + synthesis prompts
- [ ] `--auto` run works on a brand-new unseen brief + docs folder
- [ ] README + tests + mock mode
- [ ] (Stretch) human checkpoint / budget / tournament / UI+hosting

---

## 8. Instructions for Antigravity — working style

1. Start with **Phase 0–2**, show a tree of the repo, then proceed phase by phase.
2. Keep every prompt in `forgeai/prompts/`; code only loads and fills templates.
3. Validate all LLM outputs with Pydantic; never trust raw JSON.
4. Keep functions small and typed; add docstrings noting which requirement (R1–R9) each stage satisfies.
5. When a phase's acceptance check fails, fix before continuing; don't stub and move on.
6. If a local model is too weak for a stage, improve the **prompt + deterministic guard**, not by switching to a cloud API (the assignment is explicitly about small open models).
7. At the end, run both demos fully, then run once on a third, made-up brief + docs to prove generality, and fix anything that breaks.
8. Final deliverable: repo with README, source, prompts, tests, both complete `run_artifacts/` folders, and `demos/README.md`.
