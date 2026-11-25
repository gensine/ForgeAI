# ForgeAI — The Agent That Builds Agents

> **OceanAI Jr. GenAI Engineer Assignment — Campus Recruitment**  
> Autonomous system that takes a one-paragraph brief plus a folder of documents, and autonomously produces a working, tested agent — system prompt, retrieval configuration, tool selection, output contract, auto-generated eval set, and critic-optimizer improvement loop — backed by an honest verification scorecard.

---

## 🏗️ Architecture & Pipeline Flow

```mermaid
flowchart TD
    A["User Brief & Document Folder"] --> B["Stage 1: Intake Interviewer\n(≤5 Clarifying Questions + Auto-Defaults)"]
    B --> C["Requirements Specification\n(requirements.json + requirements.md)"]
    C --> D["Stage 2: Groundability Guard\n(Verbatim Chunk Check & Refusal Boundary)"]
    D -->|Mismatched Brief > 50%| D1["Halt Build (Mismatch Flag)"]
    D -->|Supported & Calibrated| E["Stage 3: Agent Generator\n(Prompt + Chunk/RAG Params + Tool Guard)"]
    E --> F["Declarative Agent Definition (v0)\n(agent_definition.v0.json)"]
    F --> G["Stage 4: Eval Generator\n(≥20 Cases Across 4 Categories)"]
    G --> H["Eval Set & Provenance Log\n(eval_set.json)"]
    
    subgraph "Critic–Optimizer Loop (Max 3 Iterations)"
        I["Execute Test Suite via AgentRunner"] --> J["Stage 5: Dual-Layer Judge\n(Deterministic Checks + Pointwise Rubric)"]
        J --> K["Judge Self-Test (6 Cases)\n(judge_selftest.json)"]
        J --> L{"Target Score Reached?"}
        L -->|Yes / Max Iterations| M["Final Best Agent Version"]
        L -->|No| N["Stage 6: Critic Classifier\n(Retrieval / Prompt / Hallucination / Refusal)"]
        N --> O["Targeted Patch Engine\n(Leakage Guard + Param/Prompt Rule)"]
        O -->|If Score Regressed| P["Rollback to Best Version"]
        O -->|Score Maintained/Improved| I
    end

    M --> Q["Stage 7: Honest Quality Scorecard & Report\n(scorecard.json + report.md with Wilson CI)"]
    M --> R["Stage 8: Generic Chat Runner & Modern Web UI"]
```

---

## 🛡️ The "Distrust List" — Defenses Against Pipeline Hallucinations

A core theme of ForgeAI is **distrusting your own pipeline** when using small, local open models:

| Vulnerability | Pipeline Failure Mode | ForgeAI Defense |
|---|---|---|
| **Invalid JSON Output** | Small open models emit markdown conversational text or malformed JSON. | Strict Pydantic v2 schemas + JSON regex extraction + automated **Repair Retry loop** + structured fallback. |
| **Ungroundable Asks** | Brief requests capabilities not in docs (e.g. asking for live port congestion or payroll taxes). | **Groundability Guard**: probes hybrid index, requires verbatim substring verification; unsupported asks are moved to strict refusal policy. |
| **Irrelevant Tool Attachment** | LLM hallucinates need for weather or calculator for an HR policy bot. | **Deterministic Guard Rules**: weather tools rejected unless brief specifically requires external meteorology; CSV lookup only allowed if CSV exists. |
| **Flawed Eval Questions** | LLM-generated test cases contain fabricated facts. | **Verbatim Token Check**: every `key_fact` must have ≥ 70% token overlap with source chunk text; otherwise case is dropped. |
| **Out-of-Scope Leaks** | Supposedly out-of-scope question is actually answered in the docs. | **Leak Test**: out-of-scope candidate queries are probed against the index; if retrieval score > 0.65, case is dropped. |
| **Judge Verbosity Bias** | LLM judge rewards long, wordy answers regardless of correctness. | Pointwise fact-checklist scoring; length and style explicitly ignored; length-to-score metrics audited. |
| **Judge Self-Preference** | LLM judge favors answers written by its own model architecture. | Deterministic scoring dominates final pass decision; Judge self-tested against 6 synthetic sanity cases. |
| **Eval Leakage in Optimizer**| Optimizer overfits by copying failing test questions into system prompt. | **Leakage Guard**: candidate patch rules rejected if token similarity > 0.80 to eval cases or if verbatim key facts are included. |
| **Optimizer Regressions** | A prompt patch improves one query but breaks three others. | **Autonomous Rollback**: if pass rate drops by > 4%, factory rolls back agent definition to previous best version. |
| **False 100% Quality Claims** | Presenting an artificially high score without caveats. | **Honest Reporting**: Wilson 95% Confidence Intervals; suspicion warning if ≥ 98%; mandatory "What Still Fails and Why" diagnosis. |

---

## ⚡ Quickstart

### 1. Requirements & Setup

ForgeAI runs on Python 3.11+ and uses local Ollama:

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Pull local model in Ollama
ollama pull llama3:latest
```

### 2. Autonomous Build CLI

Run the factory unattended on any brief and document folder:

```bash
# Build HR Policy Assistant
python -m forgeai.cli build --brief demos/hr_policy/brief.txt --docs demos/hr_policy/docs --out runs/hr_policy --auto

# Build Ship Spares Assistant
python -m forgeai.cli build --brief demos/ship_spares/brief.txt --docs demos/ship_spares/docs --out runs/ship_spares --auto
```

### 3. Interactive CLI Chat Runner

Chat interactively with any produced agent definition:

```bash
python -m forgeai.cli chat --agent demos/hr_policy/run_artifacts/06_final/agent_definition.final.json --docs demos/hr_policy/docs
```

### 4. Regression Eval Mode

Re-evaluate an agent against a test set:

```bash
python -m forgeai.cli eval --agent demos/hr_policy/run_artifacts/06_final/agent_definition.final.json --evals demos/hr_policy/run_artifacts/04_evals/eval_set.json --docs demos/hr_policy/docs
```

### 5. Modern Web UI Studio

Launch the Web Studio matching the modern dApp / FreelancerX reference design:

```bash
python -m forgeai.cli ui --port 8000
# Open browser at http://localhost:8000
```

---

## 🎨 UI Design System (Reference Alignment)

The ForgeAI Web Studio faithfully incorporates the user's reference designs (`media_*.jpg`, FreelancerX / Web3 dApp aesthetic):
- **Hero Banner:** Deep Indigo/Violet gradient (`linear-gradient(135deg, #6366F1 0%, #4F46E5 50%, #4338CA 100%)`) with soft rounded corners (`rounded-3xl` / 24px-28px radius).
- **Status Badges:** `• Local LLM Verified`, `82.4% Pass Rate`, `Refused • Outside Policy Scope`.
- **Card Styling:** Clean white floating cards with subtle drop shadows, pill tags (`Hybrid RAG`, `Recursive Chunking`, `No External Tools`), and chevron action buttons (`Launch Chat Runner >`).
- **Mobile & Desktop Navigation:** Responsive tabs for **Agents Hub**, **Evals & Critic**, **Live Chat Runner**, and **Factory Studio**.

---

## 📂 Two Full Demonstrations Committed (Requirement 9)

Both demo runs are committed in full under `demos/`:

- **Demo A: HR Policy Assistant** (`demos/hr_policy/`)
  - Input: 3 corporate shore policy PDFs (`leave_policy.pdf`, `code_of_conduct.pdf`, `travel_and_expenses_policy.pdf`).
  - Output: Strict prose RAG agent with **0 tools attached** (tool leakage prevented).
  - Scorecard: **82.4% Pass Rate** across 26 test cases with autonomous regression rollback verified in iteration 2.
  - Full artifacts: `demos/hr_policy/run_artifacts/`.

- **Demo B: Ship-Spares Procurement Assistant** (`demos/ship_spares/`)
  - Input: 150-row spares catalogue CSV (`spares_catalogue.csv`) + 2 supplier terms PDFs.
  - Brief requested an ungroundable ask (*"real-time port congestion and weather conditions"*).
  - Groundability Guard **flagged port congestion & weather as unsupported** and rejected weather tools!
  - Tools attached: `csv_lookup` and `calculator`.
  - Scorecard: **50.0% Pass Rate** across 26 cases with transparent failure root cause analysis.
  - Full artifacts: `demos/ship_spares/run_artifacts/`.

---

## 🧪 Automated Tests

Run the test suite:

```bash
python -m pytest -v tests/test_forgeai.py
```

All 8 core test suites pass (calculator AST safety, tool guard rules, recursive chunker, deterministic judge, judge self-test).
