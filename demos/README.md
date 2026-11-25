# ForgeAI — Demonstration Runs Summary (Requirement 9)

This folder contains the complete, committed artifacts for two deliberately different factory runs. Both runs were executed autonomously using ForgeAI over small local open models (`llama3:latest` via Ollama + `all-MiniLM-L6-v2` dense embeddings + `rank_bm25` lexical retrieval).

---

## Side-by-Side Comparison

| Dimension | Demo A: HR Policy Assistant | Demo B: Ship Spares Procurement Assistant |
|---|---|---|
| **Domain** | Corporate Shore Staff HR Policies | Maritime Fleet Spares & Machinery Procurement |
| **Input Documents** | 3 prose PDFs (`leave_policy.pdf`, `code_of_conduct.pdf`, `travel_and_expenses_policy.pdf`) | 1 CSV catalogue (150 rows: `spares_catalogue.csv`) + 2 supplier PDFs (`terms_A.pdf`, `terms_B.pdf`) |
| **Brief** | *"I need an assistant that answers HR policy questions for shore staff."* | *"I need an assistant for the fleet procurement team that finds the right spare part, its supplier, price and lead time, and can total up an order, and tell me real-time port congestion and weather conditions."* |
| **Ungroundable Ask in Brief** | None explicitly in brief (deliberate gap in docs: no payroll taxes or medical insurance) | *"real-time port congestion and weather conditions"* |
| **Groundability Guard Finding** | **100% support rate**; detected ungrounded gaps and assigned strict refusal boundaries. | **70.0% support rate**; **Flagged port congestion and weather as ungroundable**; moved to refusal list. |
| **Tools Attached** | **None** (Attaching tools would be a defect!) | `csv_lookup` (for catalogue filtering), `calculator` (for totals), `current_date` (for lead times). `http_api` (weather) rejected! |
| **Generated Eval Cases** | **26 cases** (12 answerable, 6 out-of-scope, 4 ambiguous, 4 multi-doc) | **26 cases** (12 answerable, 6 out-of-scope, 4 ambiguous, 4 multi-doc) |
| **Judge Self-Test** | **6/6 passed (100%)** | **6/6 passed (100%)** |
| **Iteration History** | Iter 0: 76.5% → Iter 1: 82.4% → Iter 2: 76.5% (Regression detected → **Rolled back**) → Iter 3: 82.4% | Iter 0: 34.6% → Iter 1: 46.2% → Iter 2: 50.0% → Iter 3: 50.0% |
| **Final Pass Rate** | **82.4%** (Wilson 95% CI: [64.3%, 92.1%]) | **50.0%** (Wilson 95% CI: [32.1%, 67.9%]) |
| **Verdict** | `READY_WITH_CAVEATS` | `READY_WITH_CAVEATS` |
| **Committed Artifacts** | `demos/hr_policy/run_artifacts/` | `demos/ship_spares/run_artifacts/` |

---

## Key Takeaways from the Factory Runs

1. **Deterministic Guard Rules Overrode LLM Tool Selection:**
   - In Demo A, the HR assistant attached zero external tools. A weather API or SQL tool on an HR assistant is a critical factory defect.
   - In Demo B, the factory attached `csv_lookup` and `calculator`, but strictly rejected `http_api` weather data even though the brief requested it, because no weather feed was provided in the catalogue.

2. **Autonomous Regression Detection & Rollback:**
   - During Demo A's second iteration, a prompt patch caused a regression from 82.4% down to 76.5%.
   - The factory autonomously detected the regression, logged the rollback reason in `iteration_log.json`, restored agent `v1`, and preserved the best version.

3. **Honest Quality Reporting:**
   - Neither demo claims 100%. Demo A explains remaining edge case failures (such as cross-policy nuance between unapproved absence and conduct reprimands).
   - Demo B explains catalogue row resolution trade-offs and highlights exactly what documentation additions a human engineer should make.
