#!/usr/bin/env python3
"""CLI client for Albion Online agent."""

import os
import sys
from typing import TypeAlias

import requests
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../.."))

from app.core.config.settings import API_URL

console = Console()

# Type for API responses
ApiResponse: TypeAlias = dict[str, str | list[str] | None]


def query_agent(question: str) -> tuple[ApiResponse, int]:
    """Send a query to the Albion Online agent API.

    Returns (response_dict, status_code).
    """
    response = requests.post(
        f"{API_URL}/api/v1/query",
        json={"query": question},
        timeout=60,
    )
    return response.json(), response.status_code


def display_response(response: ApiResponse, status_code: int) -> None:
    """Display the agent's response with rich formatting."""
    if "answer" in response:
        answer_text = response["answer"]
        if isinstance(answer_text, str):
            console.print(
                Panel(
                    Markdown(answer_text),
                    title="Albion Online Advisor",
                    border_style="green",
                )
            )
    elif status_code == 422:
        # Guardrail block - display as soft message
        detail = response.get("detail", "This question cannot be answered.")
        if isinstance(detail, str):
            console.print(
                Panel(
                    detail,
                    title="Notice",
                    border_style="yellow",
                )
            )
    else:
        # Other errors - display as error
        detail = response.get("detail", "Unknown error")
        if isinstance(detail, str):
            console.print(
                Panel(
                    detail,
                    title="Error",
                    border_style="red",
                )
            )


def main() -> None:
    """Run the interactive CLI client."""
    console.print(
        Panel(
            "[bold green]Albion Online Agent CLI[/bold green]\n"
            "Ask questions about builds, market prices, biomes, and game mechanics.\n"
            "Type 'quit' or 'exit' to leave.",
            title="Welcome",
            border_style="blue",
        )
    )

    while True:
        try:
            question = Prompt.ask(
                "\n[bold cyan]Your question[/bold cyan]",
                default="",
                show_default=False,
            )

            if not question:
                continue

            if question.lower() in ("quit", "exit", "q"):
                console.print("[yellow]Goodbye![/yellow]")
                break

            console.print("[dim]Thinking...[/dim]")
            response, status_code = query_agent(question)
            display_response(response, status_code)

        except requests.exceptions.ConnectionError:
            console.print(
                Panel(
                    "[red]Could not connect to the API. "
                    "Make sure the server is running on http://localhost:8000[/red]",
                    title="Connection Error",
                    border_style="red",
                )
            )
        except requests.exceptions.Timeout:
            console.print(
                Panel(
                    "[red]Request timed out. Please try again.[/red]",
                    title="Timeout Error",
                    border_style="red",
                )
            )
        except KeyboardInterrupt:
            console.print("\n[yellow]Goodbye![/yellow]")
            break
        except Exception as e:
            console.print(
                Panel(
                    f"[red]An error occurred: {e}[/red]",
                    title="Error",
                    border_style="red",
                )
            )


if __name__ == "__main__":
    main()
