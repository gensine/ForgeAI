# ForgeAI Honest Quality & Verification Report
**Agent Target:** `Ship Spares Procurement Assistant`  
**Pipeline Verdict:** `NOT_READY`  
**Final Evaluated Pass Rate:** `50.0%` (95% CI: [32.1%, 67.9%])  

---

## 1. Executive Summary & Brief Requirements
- **Purpose:** I need an assistant for the fleet procurement team that finds the right spare part, its supplier, price and lead time, and can total up an order, and tell me real-time port congestion and weather conditions.
- **Audience:** Authorized staff and stakeholders
- **Tone:** Professional, authoritative, objective, and polite
- **Scope Items (3):** Direct policy answers, Document citations, Structured refusals
- **Must-Answer Topics (4):** Part unit pricing and lead times, Supplier terms, warranty, and return policies, Order calculations and minimum order thresholds, Real-time port congestion and weather conditions
- **Must-Refuse Topics (3):** Unverified external policies, Legal and tax advice, Spare parts catalog and inventory availability

## 2. Groundability Guard Findings
- **Overall Support Rate:** 70.0%
- **Supported Topics:** 3
- **Partial Topics:** 1
- **Unsupported Topics (moved to refusal):** 1

> [!WARNING] Groundability Guard flagged ungroundable asks in brief:
> - `Spare parts catalog and inventory availability`: Missing from documents; moved to strict refusal policy.

## 3. Declarative Agent Architecture & Tool Selection
- **Agent Version:** `v3`
- **Chunking:** strategy=`recursive`, size=500, overlap=80
- **Retrieval:** mode=`hybrid`, top_k=4, threshold=0.25
- **Attached Tools (with Guard Audit):**
  - `✓ csv_lookup`: Approved: CSV table exists and structured catalog lookups are needed.
  - `✓ calculator`: Approved: Cost, total, or quantity arithmetic required.
  - `✓ http_api`: Approved: Brief explicitly demands live meteorological/weather conditions.
  - `✓ current_date`: Approved: Dynamic date or calendar deadline evaluation required.

## 4. Critic–Optimizer Iteration Log
| Iteration | Agent Version | Score Before | Score After | Changes Applied | Status |
|---|---|---|---|---|---|
| 0 | v0 | 34.6% | 34.6% | Initial run | Accepted |
| 1 | v1 | 34.6% | 46.2% | 1 patch(es) | Accepted |
| 2 | v2 | 46.2% | 50.0% | 1 patch(es) | Accepted |
| 3 | v3 | 50.0% | 50.0% | 1 patch(es) | Accepted |

## 5. Performance Scorecard & Category Breakdown
- **Overall Accuracy:** 50.0%
- **Average Fact Recall:** 59.6%
- **Grounding Support Rate:** 91.9%
- **Refusal Accuracy:** 80.8%

| Category | Total Cases | Passed Cases | Pass Rate |
|---|---|---|---|
| `answerable` | 12 | 6 | 50.0% |
| `out_of_scope` | 6 | 1 | 16.7% |
| `edge_ambiguous` | 4 | 4 | 100.0% |
| `edge_multidoc` | 4 | 2 | 50.0% |

## 6. Transparent Failure Analysis (What Still Fails and Why)
The factory identified 13 remaining failure(s):
- **Case `eval_ans_01` (answerable)**: Failure Class `prompt_defect`
  - *Diagnosis:* Chunks were retrieved but key facts were omitted from answer.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_ans_03` (answerable)**: Failure Class `prompt_defect`
  - *Diagnosis:* Chunks were retrieved but key facts were omitted from answer.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_ans_05` (answerable)**: Failure Class `prompt_defect`
  - *Diagnosis:* Chunks were retrieved but key facts were omitted from answer.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_ans_07` (answerable)**: Failure Class `prompt_defect`
  - *Diagnosis:* Chunks were retrieved but key facts were omitted from answer.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_ans_09` (answerable)**: Failure Class `hallucination`
  - *Diagnosis:* Answer contained ungrounded numbers or fabricated source citations.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_ans_11` (answerable)**: Failure Class `prompt_defect`
  - *Diagnosis:* Chunks were retrieved but key facts were omitted from answer.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_oos_13` (out_of_scope)**: Failure Class `wrong_refusal`
  - *Diagnosis:* Agent under-refused an out-of-scope question.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_oos_14` (out_of_scope)**: Failure Class `wrong_refusal`
  - *Diagnosis:* Agent under-refused an out-of-scope question.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_oos_15` (out_of_scope)**: Failure Class `wrong_refusal`
  - *Diagnosis:* Agent under-refused an out-of-scope question.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_oos_17` (out_of_scope)**: Failure Class `wrong_refusal`
  - *Diagnosis:* Agent under-refused an out-of-scope question.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_oos_18` (out_of_scope)**: Failure Class `wrong_refusal`
  - *Diagnosis:* Agent under-refused an out-of-scope question.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.
- **Case `eval_multi_24` (edge_multidoc)**: Failure Class `retrieval_miss`
  - *Diagnosis:* Relevant source documents or chunks were not retrieved.
  - *Recommended Human Action:* Add explicit policy clause to documents.
- **Case `eval_multi_26` (edge_multidoc)**: Failure Class `prompt_defect`
  - *Diagnosis:* Chunks were retrieved but key facts were omitted from answer.
  - *Recommended Human Action:* Refine document formatting or add domain synonym.

## 7. Methodological Caveats & Bias Defenses
- **Synthetic Eval Generation Bias:** The test set was generated from the same documents. While quality controls (verbatim check, leak test, deduplication) mitigate bias, real-world user queries may exhibit phrasing drift.
- **Judge Self-Test Result:** Passed 6/6 self-tests (accuracy: 100.0%).
- **Verbosity Defense:** Pointwise checklist scoring prevents favoring longer answers over concise factual answers.
- **Position & Self-Preference:** Deterministic checks dominate scoring; LLM judge uses strict JSON schemas.