"""FastAPI backend server for ForgeAI UI."""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from ..schemas import AgentDefinition
from ..ingest.loaders import load_directory
from ..runtime.agent_runner import AgentRunner
from ..pipeline import ForgeAIPipeline

app = FastAPI(title="ForgeAI Studio", version="0.1.0")

STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

RUNNERS_CACHE: Dict[str, AgentRunner] = {}


class ChatRequest(BaseModel):
    demo_id: str # "hr_policy" or "ship_spares" or custom path
    question: str


class BuildRequest(BaseModel):
    brief: str
    docs_folder: str
    run_name: str
    auto: bool = True
    force: bool = False


@app.get("/", response_class=HTMLResponse)
def index_page():
    html_file = STATIC_DIR / "index.html"
    if html_file.exists():
        return html_file.read_text(encoding="utf-8")
    return "<h1>ForgeAI UI Server Running</h1>"


@app.get("/api/demos")
def get_demos():
    """Retrieve full artifact suites for Demo A and Demo B."""
    demos = []
    demo_dirs = [
        {"id": "hr_policy", "name": "Nordic Marine Logistics — HR Policy", "path": Path("demos/hr_policy")},
        {"id": "ship_spares", "name": "Vanguard Fleet — Spares & Procurement", "path": Path("demos/ship_spares")},
        {"id": "it_policy", "name": "Zephyr Cyber Defense — IT Security & VPN", "path": Path("demos/it_policy")}
    ]

    for d in demo_dirs:
        artifacts_dir = d["path"] / "run_artifacts"
        if not artifacts_dir.exists():
            continue

        brief_text = ""
        brief_file = d["path"] / "brief.txt"
        if brief_file.exists():
            brief_text = brief_file.read_text(encoding="utf-8")

        # Load requirements
        req_file = artifacts_dir / "01_intake" / "requirements.json"
        requirements = json.loads(req_file.read_text(encoding="utf-8")) if req_file.exists() else {}

        # Load groundability report
        ground_file = artifacts_dir / "02_groundability" / "groundability_report.json"
        groundability = json.loads(ground_file.read_text(encoding="utf-8")) if ground_file.exists() else {}

        # Load final agent definition
        agent_file = artifacts_dir / "06_final" / "agent_definition.final.json"
        agent_def = json.loads(agent_file.read_text(encoding="utf-8")) if agent_file.exists() else {}

        # Load scorecard
        scorecard_file = artifacts_dir / "06_final" / "scorecard.json"
        scorecard = json.loads(scorecard_file.read_text(encoding="utf-8")) if scorecard_file.exists() else {}

        # Load report markdown
        report_file = artifacts_dir / "06_final" / "report.md"
        report_md = report_file.read_text(encoding="utf-8") if report_file.exists() else ""

        # Load eval set
        eval_file = artifacts_dir / "04_evals" / "eval_set.json"
        eval_set = json.loads(eval_file.read_text(encoding="utf-8")) if eval_file.exists() else {}

        # Load iterations
        iterations_dir = artifacts_dir / "05_iterations"
        iterations_data = []
        if iterations_dir.exists():
            for it_dir in sorted(iterations_dir.iterdir()):
                if it_dir.is_dir():
                    it_log_file = it_dir / "iteration_log.json"
                    j_file = it_dir / "judgements.json"
                    cl_file = it_dir / "change_log.json"
                    fc_file = it_dir / "failure_classes.json"
                    
                    it_log = json.loads(it_log_file.read_text(encoding="utf-8")) if it_log_file.exists() else {}
                    judgements = json.loads(j_file.read_text(encoding="utf-8")) if j_file.exists() else []
                    changes = json.loads(cl_file.read_text(encoding="utf-8")) if cl_file.exists() else []
                    failure_classes = json.loads(fc_file.read_text(encoding="utf-8")) if fc_file.exists() else {}

                    iterations_data.append({
                        "iteration_name": it_dir.name,
                        "log": it_log,
                        "total_judgements": len(judgements),
                        "passed_count": sum(1 for j in judgements if j.get("final_pass")),
                        "changes": changes,
                        "failure_classes": failure_classes
                    })

        demos.append({
            "id": d["id"],
            "name": d["name"],
            "brief": brief_text,
            "requirements": requirements,
            "groundability": groundability,
            "agent_definition": agent_def,
            "scorecard": scorecard,
            "report_md": report_md,
            "eval_set": eval_set,
            "iterations": iterations_data
        })

    return demos


@app.post("/api/chat")
def chat_with_agent(req: ChatRequest):
    """Interactive chat with a generated agent definition."""
    cache_key = req.demo_id
    if cache_key not in RUNNERS_CACHE:
        # Resolve paths
        if req.demo_id == "hr_policy":
            agent_path = Path("demos/hr_policy/run_artifacts/06_final/agent_definition.final.json")
            docs_path = Path("demos/hr_policy/docs")
        elif req.demo_id == "ship_spares":
            agent_path = Path("demos/ship_spares/run_artifacts/06_final/agent_definition.final.json")
            docs_path = Path("demos/ship_spares/docs")
        else:
            raise HTTPException(status_code=400, detail="Unknown demo agent ID")

        if not agent_path.exists():
            raise HTTPException(status_code=404, detail="Agent definition not found.")
        
        agent_data = json.loads(agent_path.read_text(encoding="utf-8"))
        agent_def = AgentDefinition.model_validate(agent_data)
        loaded_docs = load_directory(docs_path)
        RUNNERS_CACHE[cache_key] = AgentRunner(definition=agent_def, docs=loaded_docs)

    runner = RUNNERS_CACHE[cache_key]
    response = runner.ask(req.question)
    return response.model_dump()


@app.post("/api/build")
def trigger_build(req: BuildRequest):
    """Trigger a new autonomous build."""
    out_dir = Path("runs") / req.run_name
    brief_file = out_dir / "brief.txt"
    out_dir.mkdir(parents=True, exist_ok=True)
    brief_file.write_text(req.brief, encoding="utf-8")

    pipeline = ForgeAIPipeline(
        brief_path=brief_file,
        docs_dir=Path(req.docs_folder),
        output_dir=out_dir,
        mode="auto" if req.auto else "interactive",
        force=req.force
    )
    result = pipeline.run()
    return {
        "status": "completed",
        "scorecard": result["scorecard"].model_dump(),
        "report_path": str(result["report_path"])
    }


def start_server(port: int = 8000):
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=port)


if __name__ == "__main__":
    start_server()
