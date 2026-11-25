"""Interactive CLI Chat Loop for any generated agent (Requirement 8)."""

import json
from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.markdown import Markdown

from ..schemas import AgentDefinition
from ..ingest.loaders import load_directory
from .agent_runner import AgentRunner


def run_interactive_chat(agent_path: Path, docs_path: Path, model: Optional[str] = None):
    """Launch terminal chat session for an agent definition."""
    console = Console()
    
    if not agent_path.exists():
        console.print(f"[bold red]Agent definition file not found: {agent_path}[/bold red]")
        return
    if not docs_path.exists():
        console.print(f"[bold red]Document folder not found: {docs_path}[/bold red]")
        return

    agent_data = json.loads(agent_path.read_text(encoding="utf-8"))
    definition = AgentDefinition.model_validate(agent_data)
    
    console.print(Panel(
        f"[bold cyan]{definition.name}[/bold cyan] ({definition.version})\n"
        f"[italic]{definition.description}[/italic]\n\n"
        f"Tools: {', '.join([t.name for t in definition.tools]) or 'None'}\n"
        f"Type 'exit' or 'quit' to end chat.",
        title="ForgeAI Runtime Chat Runner",
        border_style="green"
    ))

    with console.status("[bold green]Loading documents and preparing hybrid index..."):
        docs = load_directory(docs_path)
        runner = AgentRunner(definition=definition, docs=docs)

    console.print(f"[green]✓ Ready! ({len(docs)} document(s) indexed)[/green]\n")

    while True:
        try:
            user_input = Prompt.ask("[bold blue]User[/bold blue]")
            if not user_input.strip():
                continue
            if user_input.strip().lower() in ["exit", "quit", "q"]:
                console.print("[dim]Goodbye![/dim]")
                break

            with console.status("[cyan]Retrieving & thinking..."):
                response = runner.ask(user_input, model=model)

            # Display response
            refused_badge = " [red][REFUSED][/red]" if response.refused else ""
            sources_badge = f"\n[dim]Sources: {', '.join(response.sources) if response.sources else 'None'}[/dim]"
            
            console.print(f"\n[bold magenta]{definition.name}[/bold magenta]{refused_badge}:")
            console.print(Markdown(response.answer))
            console.print(sources_badge)

            if response.tool_calls:
                t_names = [f"{tc.tool} -> {tc.result}" for tc in response.tool_calls]
                console.print(f"[dim]Tool Executions: {'; '.join(t_names)}[/dim]")
            console.print("")

        except KeyboardInterrupt:
            break
        except Exception as e:
            console.print(f"[bold red]Error: {str(e)}[/bold red]")
