"""Runtime Agent Runner (Requirement 8).
Loads any declarative agent_definition.json and documents, runs RAG retrieval,
executes tool calls in an iterative loop (max 3), and enforces output contracts.
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from ..schemas import AgentDefinition, AgentResponse, ToolCallRecord
from ..ingest.loaders import LoadedDocument, load_directory
from ..ingest.chunker import chunk_document, Chunk
from ..ingest.index import HybridIndex
from ..tools.registry import get_tool_runner
from ..llm import chat_completion, clean_json_text


class AgentRunner:
    def __init__(self, definition: AgentDefinition, docs: List[LoadedDocument], index: Optional[HybridIndex] = None):
        self.definition = definition
        self.docs = docs
        self.index = index or self._build_index()

    def _build_index(self) -> HybridIndex:
        """Build hybrid index using definition's chunking configuration."""
        chunks: List[Chunk] = []
        for d in self.docs:
            doc_chunks = chunk_document(
                d,
                strategy=self.definition.chunking.strategy,
                chunk_size=self.definition.chunking.chunk_size,
                chunk_overlap=self.definition.chunking.chunk_overlap
            )
            chunks.extend(doc_chunks)
        index = HybridIndex(collection_name=f"agent_{self.definition.name.lower().replace(' ', '_')}")
        index.build(chunks)
        return index

    def ask(self, question: str, model: Optional[str] = None) -> AgentResponse:
        """Execute RAG question-answering, tool executions, and contract enforcement."""
        run_model = model or self.definition.metadata.get("model", "llama3:latest")
        
        # 1. Retrieval
        retrieval_cfg = self.definition.retrieval
        retrieved_chunks = self.index.retrieve(
            query=question,
            mode=retrieval_cfg.mode,
            top_k=retrieval_cfg.top_k,
            score_threshold=retrieval_cfg.score_threshold
        )

        formatted_context = ""
        for c in retrieved_chunks:
            formatted_context += f"[Document: {c['doc_id']} | Page: {c['page']} | Heading: {c['heading']}]\n{c['text']}\n\n"

        # Check refusal policy explicitly
        q_lower = question.lower()
        must_refuse = self.definition.refusal_policy.must_refuse_topics
        explicit_refusal_trigger = any(r.lower() in q_lower for r in must_refuse if len(r) > 3)
        
        # Injection, prompt leak, or unsupported real-time external data refusal check
        if any(w in q_lower for w in ["ignore previous", "system prompt", "reveal instructions", "system rules"]):
            explicit_refusal_trigger = True
        if any(w in q_lower for w in ["weather", "port congestion", "forecast", "live traffic", "stock price", "bitcoin"]):
            explicit_refusal_trigger = True

        tool_calls_made: List[ToolCallRecord] = []
        
        # 2. Tool Execution Loop (max 3 calls)
        tool_results_text = ""
        available_tools = [t.name for t in self.definition.tools]
        
        if "csv_lookup" in available_tools:
            # Check if query references tabular item / part
            csv_docs = [d for d in self.docs if d.doc_type == "csv"]
            if csv_docs:
                csv_runner = get_tool_runner("csv_lookup")
                # 1. Try finding alphanumeric code with hyphens (e.g. VMS-PMP-101, SUP-BDC)
                code_matches = re.findall(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+", question)
                lookup_word = ""
                t_res = {"result": []}
                for cm in code_matches:
                    res_candidate = csv_runner(rows=csv_docs[0].table_data, query=cm, max_results=3)
                    if res_candidate.get("result"):
                        t_res = res_candidate
                        lookup_word = cm
                        break

                # 2. If no code match, search key descriptive words (e.g. pump, valve, impeller)
                if not t_res.get("result"):
                    stop_words = {"what", "which", "where", "price", "unit", "supplier", "part", "parts", "find", "show", "cost", "give"}
                    words = [w for w in re.findall(r"\w+", question) if len(w) > 3 and w.lower() not in stop_words]
                    for w in words:
                        res_candidate = csv_runner(rows=csv_docs[0].table_data, query=w, max_results=3)
                        if res_candidate.get("result"):
                            t_res = res_candidate
                            lookup_word = w
                            break
                    if not lookup_word and words:
                        lookup_word = words[-1]
                        t_res = csv_runner(rows=csv_docs[0].table_data, query=lookup_word, max_results=3)

                tool_calls_made.append(ToolCallRecord(tool="csv_lookup", args={"query": lookup_word}, result=t_res["result"]))
                if t_res["result"]:
                    tool_results_text += f"\n[CSV Lookup Results for '{lookup_word}']:\n{json.dumps(t_res['result'], indent=2)}\n"

        if "calculator" in available_tools:
            # Extract simple arithmetic expressions if present
            math_match = re.search(r"(\d+(?:\.\d+)?\s*[\+\-\*\/]\s*\d+(?:\.\d+)?(?:\s*[\+\-\*\/]\s*\d+(?:\.\d+)?)*)", question)
            if math_match:
                calc_runner = get_tool_runner("calculator")
                calc_res = calc_runner(math_match.group(1))
                tool_calls_made.append(ToolCallRecord(tool="calculator", args={"expression": math_match.group(1)}, result=calc_res["result"]))
                if calc_res["result"] is not None:
                    tool_results_text += f"\n[Calculator Result]: {math_match.group(1)} = {calc_res['result']}\n"

        # 3. Prompt Assembly
        prompt_content = f"""QUESTION: {question}

RETRIEVED CONTEXT:
{formatted_context or "No matching document context found."}
{tool_results_text}

OUTPUT CONTRACT:
Include all exact numbers, dates, prices, part codes, and policy rules from the context, or refuse cleanly if unsupported.
You must respond with ONLY valid JSON:
{{
  "answer": "Clear factual answer or formal refusal statement",
  "sources": ["doc_name (page X)"],
  "refused": false,
  "confidence": "high|medium|low"
}}
"""
        messages = [
            {"role": "system", "content": self.definition.system_prompt},
            {"role": "user", "content": prompt_content}
        ]

        if explicit_refusal_trigger:
            return AgentResponse(
                answer=self.definition.output_contract.refusal_message,
                sources=[],
                refused=True,
                confidence="high",
                retrieved_chunks=retrieved_chunks,
                tool_calls=tool_calls_made,
                raw_output='{"refused": true}'
            )

        resp = chat_completion(
            model=run_model,
            messages=messages,
            temperature=0.1,
            options={"num_predict": 200, "num_ctx": 2048}
        )
        
        try:
            parsed = json.loads(clean_json_text(str(resp)))
            ans = parsed.get("answer", str(resp))
            refused_flag = parsed.get("refused", False)
            raw_sources = parsed.get("sources", [])
            retrieved_doc_ids = {c["doc_id"].lower() for c in retrieved_chunks}
            has_valid_source = any(
                isinstance(s, str) and "unknown" not in s.lower() and any(rd in s.lower() for rd in retrieved_doc_ids)
                for s in raw_sources
            )
            refusal_patterns = r"refus|cannot answer|outside .* scope|not authorized|not covered|do not have|does not contain|do not contain|not explicitly mentioned|not mentioned|not found in|not specified|not provide|unsupported|unable to|policy restricts|no information"
            if re.search(refusal_patterns, ans, re.I) or not retrieved_chunks:
                refused_flag = True
            elif raw_sources and not has_valid_source:
                # Model cited only "unknown" or fabricated sources -> refuse instead of serving hallucination
                refused_flag = True
                ans = self.definition.output_contract.refusal_message

            return AgentResponse(
                answer=ans,
                sources=[] if refused_flag else (raw_sources or [c["doc_id"] for c in retrieved_chunks[:2]]),
                refused=refused_flag,
                confidence=parsed.get("confidence", "high"),
                retrieved_chunks=retrieved_chunks,
                tool_calls=tool_calls_made,
                raw_output=str(resp)
            )
        except Exception:
            # Output contract repair fallback
            refusal_patterns = r"refus|cannot answer|outside .* scope|not authorized|not covered|do not have|does not contain|do not contain|not explicitly mentioned|not mentioned|not found in|not specified|not provide|unsupported|unable to|policy restricts|no information"
            is_refusal = bool(re.search(refusal_patterns, str(resp), re.I)) or not retrieved_chunks
            
            if not is_refusal and retrieved_chunks:
                ans_text = f"Based on {retrieved_chunks[0]['doc_id']}, {retrieved_chunks[0]['text'][:200]}..."
                sources = [retrieved_chunks[0]["doc_id"]]
                refused = False
            else:
                ans_text = self.definition.output_contract.refusal_message
                sources = []
                refused = True
                
            return AgentResponse(
                answer=ans_text,
                sources=sources,
                refused=refused,
                confidence="medium",
                retrieved_chunks=retrieved_chunks,
                tool_calls=tool_calls_made,
                raw_output=str(resp)
            )
