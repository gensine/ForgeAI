"""ForgeAI Command Line Interface."""

import os
import typer
from pathlib import Path
from typing import Optional
from rich.console import Console

app = typer.Typer(help="ForgeAI - The Autonomous Agent Factory")
console = Console()


@app.command()
def build(
    brief: Path = typer.Option(..., "--brief", "-b", help="Path to brief.txt"),
    docs: Path = typer.Option(..., "--docs", "-d", help="Path to documents folder"),
    out: Path = typer.Option(Path("runs/run_01"), "--out", "-o", help="Output directory"),
    auto: bool = typer.Option(True, "--auto", help="Run unattended with auto-defaults"),
    force: bool = typer.Option(False, "--force", help="Force build even if groundability guard warns"),
    model: str = typer.Option("llama3:latest", "--model", "-m", help="Local LLM model name")
):
    """Autonomously construct, test, and optimize an agent from a brief and document folder."""
    from .pipeline import ForgeAIPipeline
    
    pipeline = ForgeAIPipeline(
        brief_path=brief,
        docs_dir=docs,
        output_dir=out,
        mode="auto" if auto else "interactive",
        force=force,
        model=model
    )
    result = pipeline.run()
    console.print(f"\n[bold green]✓ Pipeline completed successfully![/bold green]")
    console.print(f"Report: [cyan]{result['report_path']}[/cyan]")


@app.command()
def chat(
    agent: Path = typer.Option(..., "--agent", "-a", help="Path to agent_definition.json"),
    docs: Path = typer.Option(..., "--docs", "-d", help="Path to documents folder"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="LLM model override")
):
    """Launch interactive chat runner for any generated agent definition."""
    from .runtime.chat import run_interactive_chat
    run_interactive_chat(agent_path=agent, docs_path=docs, model=model)


@app.command()
def eval(
    agent: Path = typer.Option(..., "--agent", "-a", help="Path to agent_definition.json"),
    evals: Path = typer.Option(..., "--evals", "-e", help="Path to eval_set.json"),
    docs: Path = typer.Option(..., "--docs", "-d", help="Path to documents folder"),
    model: str = typer.Option("llama3:latest", "--model", "-m", help="Judge model")
):
    """Re-evaluate an agent against an eval set (Regression Mode)."""
    import json
    from .schemas import AgentDefinition, EvalSet
    from .ingest.loaders import load_directory
    from .runtime.agent_runner import AgentRunner
    from .stages.judge import judge_single_case

    definition = AgentDefinition.model_validate(json.loads(agent.read_text(encoding="utf-8")))
    eval_set = EvalSet.model_validate(json.loads(evals.read_text(encoding="utf-8")))
    loaded_docs = load_directory(docs)

    runner = AgentRunner(definition=definition, docs=loaded_docs)
    console.print(f"Evaluating {len(eval_set.cases)} cases for agent '{definition.name}'...")

    passed = 0
    for case in eval_set.cases:
        resp = runner.ask(case.question)
        j = judge_single_case(case, resp, judge_model=model)
        if j.final_pass:
            passed += 1
            console.print(f"  [green]✓ {case.id} ({case.category}) Passed[/green]")
        else:
            console.print(f"  [red]✗ {case.id} ({case.category}) Failed: {j.failure_class} - {j.rationale}[/red]")

    pass_rate = passed / max(1, len(eval_set.cases))
    console.print(f"\n[bold]Regression Score: {pass_rate * 100:.1f}% ({passed}/{len(eval_set.cases)})[/bold]")


@app.command()
def ui(
    port: Optional[int] = typer.Option(None, "--port", "-p", help="Port to run web UI server on")
):
    """Launch the modern ForgeAI Web UI studio."""
    import uvicorn
    effective_port = port if port is not None else int(os.getenv("PORT", "8000"))
    console.print(f"[bold green]Starting ForgeAI Studio Web UI at http://0.0.0.0:{effective_port}[/bold green]")
    uvicorn.run("forgeai.ui.server:app", host="0.0.0.0", port=effective_port, reload=False)


if __name__ == "__main__":
    app()
