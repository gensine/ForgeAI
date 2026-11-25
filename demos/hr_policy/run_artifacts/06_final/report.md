# ForgeAI Honest Quality & Verification Report
**Agent Target:** `HR Policy Assistant`  
**Pipeline Verdict:** `READY_WITH_CAVEATS`  
**Final Evaluated Pass Rate:** `82.4%` (95% CI: [59.0%, 93.8%])  

---

## 1. Executive Summary & Brief Requirements
- **Purpose:** To provide accurate and informative answers to HR policy questions for shore staff
- **Audience:** Shore staff
- **Tone:** Formal and informative
- **Scope Items (3):** Code of Conduct, Leave Policy, Travel and Expenses Policy
- **Must-Answer Topics (3):** Code of Conduct, Leave Policy, Travel and Expenses Policy
- **Must-Refuse Topics (1):** Any topics or policies not explicitly covered in the provided documents

## 2. Groundability Guard Findings
- **Overall Support Rate:** 100.0%
- **Supported Topics:** 3
- **Partial Topics:** 0
- **Unsupported Topics (moved to refusal):** 0

## 3. Declarative Agent Architecture & Tool Selection
- **Agent Version:** `v3`
- **Chunking:** strategy=`recursive`, size=800, overlap=120
- **Retrieval:** mode=`hybrid`, top_k=4, threshold=0.3
- **Attached Tools (with Guard Audit):**
  - *No external tools attached (strictly verified prose assistant).*

## 4. Critic–Optimizer Iteration Log
| Iteration | Agent Version | Score Before | Score After | Changes Applied | Status |
|---|---|---|---|---|---|
| 0 | v0 | 76.5% | 76.5% | Initial run | Accepted |
| 1 | v1 | 76.5% | 82.4% | 1 patch(es) | Accepted |
| 2 | v1 | 82.4% | 76.5% | 1 patch(es) | Rolled Back |
| 3 | v3 | 76.5% | 82.4% | 1 patch(es) | Accepted |

## 5. Performance Scorecard & Category Breakdown
- **Overall Accuracy:** 82.4%
- **Average Fact Recall:** 91.2%
- **Grounding Support Rate:** 100.0%
- **Refusal Accuracy:** 88.2%

| Category | Total Cases | Passed Cases | Pass Rate |
|---|---|---|---|
| `answerable` | 12 | 9 | 75.0% |
| `edge_ambiguous` | 4 | 4 | 100.0% |
| `edge_multidoc` | 1 | 1 | 100.0% |

## 6. Transparent Failure Analysis (What Still Fails and Why)
The factory identified 3 remaining failure(s):
- **Case `eval_ans_01` (answerable)**: Failure Class `prompt_defect`
  - *Diagnosis:* Chunks were retrieved but key facts were omitted from answer.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_ans_05` (answerable)**: Failure Class `prompt_defect`
  - *Diagnosis:* Chunks were retrieved but key facts were omitted from answer.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_ans_09` (answerable)**: Failure Class `prompt_defect`
  - *Diagnosis:* Chunks were retrieved but key facts were omitted from answer.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.

## 7. Methodological Caveats & Bias Defenses
- **Synthetic Eval Generation Bias:** The test set was generated from the same documents. While quality controls (verbatim check, leak test, deduplication) mitigate bias, real-world user queries may exhibit phrasing drift.
- **Judge Self-Test Result:** Passed 6/6 self-tests (accuracy: 100.0%).
- **Verbosity Defense:** Pointwise checklist scoring prevents favoring longer answers over concise factual answers.
- **Position & Self-Preference:** Deterministic checks dominate scoring; LLM judge uses strict JSON schemas.