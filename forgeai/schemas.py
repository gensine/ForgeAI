"""Core Pydantic schemas for ForgeAI pipeline.
Every LLM output in ForgeAI is strongly validated through these schemas.
"""

from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field


class Flag(BaseModel):
    """Groundability finding for a topic."""
    topic: str
    status: Literal["supported", "partial", "unsupported"]
    evidence_chunks: List[str] = Field(default_factory=list)
    note: str = ""
    verbatim_quote: Optional[str] = None


class ClarificationQA(BaseModel):
    """Intake clarification question and answer."""
    question: str
    answer: str
    source: Literal["user", "auto-default", "replay"] = "auto-default"


class IntakeQuestionsOutput(BaseModel):
    """Structured questions output from Intake stage."""
    gaps_identified: List[str] = Field(default_factory=list)
    questions: List[str] = Field(default_factory=list, description="At most 5 clarifying questions")


class Requirements(BaseModel):
    """Structured requirements produced by Intake and Guard stages."""
    agent_name: str
    purpose: str
    audience: str
    tone: str
    scope: List[str] = Field(default_factory=list)
    must_answer_topics: List[str] = Field(default_factory=list)
    must_refuse_topics: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    clarifications: List[ClarificationQA] = Field(default_factory=list)
    groundability_flags: List[Flag] = Field(default_factory=list)


class GroundabilityReport(BaseModel):
    """Comprehensive groundability scan report."""
    overall_support_rate: float
    total_topics_checked: int
    supported_topics: List[str] = Field(default_factory=list)
    partial_topics: List[str] = Field(default_factory=list)
    unsupported_topics: List[str] = Field(default_factory=list)
    flags: List[Flag] = Field(default_factory=list)
    halt_triggered: bool = False
    halt_reason: Optional[str] = None


class ToolConfig(BaseModel):
    """Declared tool for the agent definition."""
    name: str
    config: Dict[str, Any] = Field(default_factory=dict)
    reason: str


class ChunkingConfig(BaseModel):
    strategy: Literal["fixed", "recursive", "heading_aware"] = "recursive"
    chunk_size: int = 800
    chunk_overlap: int = 120


class RetrievalConfig(BaseModel):
    mode: Literal["dense", "bm25", "hybrid"] = "hybrid"
    top_k: int = 4
    score_threshold: float = 0.35
    rerank: bool = False


class OutputContract(BaseModel):
    format: str = "json"
    fields: Dict[str, str] = Field(
        default_factory=lambda: {
            "answer": "Primary response string",
            "sources": "List of cited filenames with page or row",
            "refused": "Boolean flag indicating whether query was refused",
            "confidence": "Estimated confidence: high | medium | low"
        }
    )
    citation_required: bool = True
    refusal_message: str = "I cannot answer this question as it falls outside my authorized policy scope."


class RefusalPolicy(BaseModel):
    must_refuse_topics: List[str] = Field(default_factory=list)
    refusal_style: str = "polite, clear, and direct without hallucinating details"


class AgentDefinition(BaseModel):
    """Complete declarative agent definition produced by ForgeAI."""
    name: str
    version: str = "v0"
    description: str
    system_prompt: str
    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    tools: List[ToolConfig] = Field(default_factory=list)
    output_contract: OutputContract = Field(default_factory=OutputContract)
    refusal_policy: RefusalPolicy = Field(default_factory=RefusalPolicy)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class EvalExpected(BaseModel):
    should_refuse: bool = False
    source_docs: List[str] = Field(default_factory=list)
    key_facts: List[str] = Field(default_factory=list)
    reference_answer: Optional[str] = None


class EvalProvenance(BaseModel):
    generated_from_chunk_ids: List[str] = Field(default_factory=list)
    generation_prompt_file: str = ""


class EvalCase(BaseModel):
    """Individual test case in auto-generated eval set."""
    id: str
    category: Literal["answerable", "out_of_scope", "edge_ambiguous", "edge_multidoc"]
    question: str
    expected: EvalExpected
    provenance: EvalProvenance


class EvalSet(BaseModel):
    cases: List[EvalCase] = Field(default_factory=list)
    generation_log: List[Dict[str, Any]] = Field(default_factory=list)
    total_cases: int = 0
    categories_breakdown: Dict[str, int] = Field(default_factory=dict)


class ToolCallRecord(BaseModel):
    tool: str
    args: Dict[str, Any]
    result: Any
    error: Optional[str] = None


class AgentResponse(BaseModel):
    """Runtime response produced by the generated agent."""
    answer: str
    sources: List[str] = Field(default_factory=list)
    refused: bool = False
    confidence: str = "medium"
    retrieved_chunks: List[Dict[str, Any]] = Field(default_factory=list)
    tool_calls: List[ToolCallRecord] = Field(default_factory=list)
    raw_output: Optional[str] = None


class DeterministicJudgement(BaseModel):
    fact_recall: float = 0.0
    source_match: bool = False
    refusal_detected: bool = False
    refusal_match: bool = False
    grounding_support: float = 0.0
    citations_valid: bool = True


class LLMJudgement(BaseModel):
    facts_present: List[bool] = Field(default_factory=list)
    grounded: bool = True
    hallucinated_claims: List[str] = Field(default_factory=list)
    refused: bool = False
    reasoning: str = ""


class Judgement(BaseModel):
    """Combined judgement per eval case."""
    case_id: str
    category: str
    grounded: bool
    correct: bool
    refusal_correct: bool
    deterministic: DeterministicJudgement
    llm_judge: LLMJudgement
    final_pass: bool
    failure_class: Optional[Literal["retrieval_miss", "prompt_defect", "hallucination", "wrong_refusal"]] = None
    rationale: str = ""


class ChangeRecord(BaseModel):
    type: str # e.g. "param_patch", "prompt_rule", "tool_config"
    target_field: str
    old_value: Any
    new_value: Any
    why: str
    failure_ids_addressed: List[str] = Field(default_factory=list)
    failure_class: str


class IterationLog(BaseModel):
    """Tracked metrics and changes for an iteration of the critic loop."""
    iteration: int
    agent_version: str
    score_before: float
    score_after: float
    category_scores: Dict[str, float] = Field(default_factory=dict)
    failures_addressed: List[str] = Field(default_factory=list)
    changes: List[ChangeRecord] = Field(default_factory=list)
    rolled_back: bool = False
    rollback_reason: Optional[str] = None


class Scorecard(BaseModel):
    """Final honest metrics scorecard across all iterations."""
    agent_name: str
    iterations_run: int
    initial_pass_rate: float
    final_pass_rate: float
    wilson_ci_95: Dict[str, float] = Field(default_factory=dict)
    per_category_pass_rates: Dict[str, float] = Field(default_factory=dict)
    metric_averages: Dict[str, float] = Field(default_factory=dict)
    remaining_failures: List[Dict[str, Any]] = Field(default_factory=list)
    suspicion_flag: bool = False
    verdict: Literal["ready", "ready_with_caveats", "not_ready"]
