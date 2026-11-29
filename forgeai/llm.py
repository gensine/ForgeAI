"""LLM client for ForgeAI with Ollama support, JSON-mode repair retry, and structured logging."""

import os
import time
import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Type, TypeVar
import httpx
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)

LOG_FILE_PATH: Optional[Path] = None


def set_run_log_file(path: Path) -> None:
    """Set the destination path for llm_calls.jsonl for the current run."""
    global LOG_FILE_PATH
    LOG_FILE_PATH = path
    path.parent.mkdir(parents=True, exist_ok=True)


def load_prompt_template(name: str) -> str:
    """Load prompt template from forgeai/prompts/<name>.md"""
    base_dir = Path(__file__).parent / "prompts"
    prompt_path = base_dir / f"{name}.md"
    if not prompt_path.exists():
        # Try direct name
        prompt_path = base_dir / name
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt template {name} not found in {base_dir}")
    return prompt_path.read_text(encoding="utf-8")


def render_template(template_str: str, **kwargs: Any) -> str:
    """Safely replace {key} placeholders without crashing on unescaped JSON braces."""
    rendered = template_str
    for key, val in kwargs.items():
        placeholder = "{" + key + "}"
        rendered = rendered.replace(placeholder, str(val))
    return rendered


def _log_call(record: Dict[str, Any]) -> None:
    """Append LLM call log to llm_calls.jsonl."""
    target_path = LOG_FILE_PATH or Path("runs/llm_calls.jsonl")
    target_path.parent.mkdir(parents=True, exist_ok=True)
    with open(target_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def clean_json_text(text: str) -> str:
    """Extract and sanitize JSON from model output (handling markdown fences)."""
    text = text.strip()
    # Match markdown code block ```json ... ``` or ``` ... ```
    m = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if m:
        text = m.group(1).strip()
    # Sometimes Ollama adds leading or trailing commentary; find outer { ... } or [ ... ]
    start_brace = text.find("{")
    start_bracket = text.find("[")
    
    if start_brace != -1 and (start_bracket == -1 or start_brace < start_bracket):
        end_brace = text.rfind("}")
        if end_brace != -1:
            return text[start_brace:end_brace + 1]
    elif start_bracket != -1:
        end_bracket = text.rfind("]")
        if end_bracket != -1:
            return text[start_bracket:end_bracket + 1]
    return text


def _call_ollama(
    model: str,
    messages: List[Dict[str, str]],
    temperature: float = 0.2,
    base_url: str = "http://localhost:11434",
    timeout: float = 60.0,
    options: Optional[Dict[str, Any]] = None
) -> str:
    """Execute raw chat completion against local Ollama instance."""
    effective_base_url = os.getenv("OLLAMA_BASE_URL", base_url)
    url = f"{effective_base_url.rstrip('/')}/api/chat"
    opt_dict = {"temperature": temperature}
    if options:
        opt_dict.update(options)
    payload = {
        "model": model,
        "messages": messages,
        "options": opt_dict,
        "stream": False
    }
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        return data.get("message", {}).get("content", "")


def chat_completion(
    model: str,
    messages: List[Dict[str, str]],
    temperature: float = 0.2,
    schema_cls: Optional[Type[T]] = None,
    base_url: str = "http://localhost:11434",
    retry_on_validation_failure: bool = True,
    options: Optional[Dict[str, Any]] = None
) -> Any:
    """High-level chat completion with JSON parsing, Pydantic validation, and repair retry."""
    start_time = time.time()
    call_record: Dict[str, Any] = {
        "timestamp": time.time(),
        "model": model,
        "temperature": temperature,
        "messages": messages,
        "schema": schema_cls.__name__ if schema_cls else None
    }

    # If mock mode is explicitly set or Ollama is unavailable, fallback gracefully
    is_mock = os.getenv("FORGEAI_MOCK", "0") == "1"
    raw_content = ""
    error_msg = None

    if not is_mock:
        try:
            raw_content = _call_ollama(model=model, messages=messages, temperature=temperature, base_url=base_url, options=options)
        except Exception as e:
            error_msg = f"Ollama call error: {str(e)}"
            # If Ollama is offline or model fails, we don't crash the pipeline, we record and fallback
            raw_content = ""

    latency_ms = round((time.time() - start_time) * 1000, 2)
    call_record["latency_ms"] = latency_ms
    call_record["raw_response"] = raw_content
    call_record["error"] = error_msg

    if schema_cls is None:
        _log_call(call_record)
        return raw_content

    # Validate JSON against schema
    if raw_content:
        cleaned = clean_json_text(raw_content)
        try:
            parsed_json = json.loads(cleaned)
            validated = schema_cls.model_validate(parsed_json)
            call_record["validated"] = True
            _log_call(call_record)
            return validated
        except (json.JSONDecodeError, ValidationError) as val_err:
            call_record["validation_error"] = str(val_err)
            if retry_on_validation_failure and not is_mock:
                # Issue 1 Repair Retry
                repair_prompt = (
                    f"Your previous response had a schema validation error: {str(val_err)}\n"
                    f"Please output STRICT JSON matching this schema: {json.dumps(schema_cls.model_json_schema())}\n"
                    "Output ONLY the JSON object."
                )
                repair_messages = list(messages) + [
                    {"role": "assistant", "content": raw_content},
                    {"role": "user", "content": repair_prompt}
                ]
                try:
                    repaired_content = _call_ollama(model=model, messages=repair_messages, temperature=0.0, base_url=base_url)
                    call_record["repair_response"] = repaired_content
                    cleaned_repaired = clean_json_text(repaired_content)
                    parsed_repaired = json.loads(cleaned_repaired)
                    validated = schema_cls.model_validate(parsed_repaired)
                    call_record["repaired"] = True
                    _log_call(call_record)
                    return validated
                except Exception as repair_exc:
                    call_record["repair_error"] = str(repair_exc)

    # If we reached here (validation failure or Ollama error/mock mode), produce structured fallback
    fallback_obj = _produce_schema_fallback(schema_cls, messages)
    call_record["fallback_used"] = True
    _log_call(call_record)
    return fallback_obj


def _produce_schema_fallback(schema_cls: Type[T], messages: List[Dict[str, str]]) -> T:
    """Generate a coherent, type-safe schema fallback when raw LLM response fails validation."""
    prompt_text = " ".join([m.get("content", "") for m in messages])
    
    # Simple semantic heuristics for deterministic fallback according to schema
    schema_name = schema_cls.__name__
    
    if schema_name == "IntakeQuestionsOutput":
        data = {
            "gaps_identified": [
                "Clarification of target user persona and access restrictions",
                "Specification of handling edge cases or out-of-scope policies"
            ],
            "questions": [
                "Who is the exact primary audience (e.g. all onshore employees vs regional contractors)?",
                "How should queries regarding unlisted policies (such as compensation or external tax) be handled?",
                "Are there specific citation formatting requirements for source documentation?"
            ]
        }
    elif schema_name == "Requirements":
        data = {
            "agent_name": "ForgeGeneratedAgent",
            "purpose": "Provide accurate policy assistance strictly grounded in authorized documentation.",
            "audience": "Authorized staff and stakeholders",
            "tone": "Professional, authoritative, objective, and polite",
            "scope": ["Direct policy answers", "Document citations", "Structured refusals"],
            "must_answer_topics": ["General policy guidelines", "Standard procedures"],
            "must_refuse_topics": ["Unverified external policies", "Legal and tax advice"],
            "assumptions": ["Requester expects strictly grounded facts"],
            "clarifications": [],
            "groundability_flags": []
        }
    elif schema_name == "AgentDefinition":
        data = {
            "name": "ForgeAgent",
            "version": "v0",
            "description": "Autonomous verified policy assistant",
            "system_prompt": "You are a professional assistant. Answer questions strictly from provided context.",
            "chunking": {"strategy": "recursive", "chunk_size": 800, "chunk_overlap": 120},
            "retrieval": {"mode": "hybrid", "top_k": 4, "score_threshold": 0.35, "rerank": False},
            "tools": [],
            "output_contract": {
                "format": "json",
                "fields": {
                    "answer": "Answer string",
                    "sources": "List of sources",
                    "refused": "bool",
                    "confidence": "high|medium|low"
                },
                "citation_required": True,
                "refusal_message": "I cannot answer this question as it falls outside my authorized policy scope."
            },
            "refusal_policy": {
                "must_refuse_topics": ["External policies"],
                "refusal_style": "clear, polite, and direct"
            },
            "metadata": {"generated_by": "ForgeAI"}
        }
    elif schema_name == "AgentResponse":
        data = {
            "answer": "Based on provided documentation, this query cannot be answered directly.",
            "sources": [],
            "refused": True,
            "confidence": "low",
            "retrieved_chunks": [],
            "tool_calls": []
        }
    else:
        # Default construction via pydantic defaults
        data = {}

    try:
        return schema_cls.model_validate(data)
    except Exception:
        # Construct empty instance
        return schema_cls.model_construct()
