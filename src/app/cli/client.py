#!/usr/bin/env python3
"""CLI client for Albion Online agent."""

import os
import sys
import json
from typing import TypeAlias

import requests  # type: ignore[import-untyped]
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../.."))

from app.core.config.settings import API_URL

console = Console()

# Type for API responses
JsonScalar: TypeAlias = str | int | float | bool | None
JsonValue: TypeAlias = JsonScalar | list["JsonValue"] | dict[str, "JsonValue"]
ApiResponse: TypeAlias = dict[str, JsonValue]


def _parse_sse_line(raw_line: str) -> tuple[str | None, str | None]:
    """Parse a single SSE line into (field, value)."""
    if not raw_line or ":" not in raw_line:
        return None, None
    field, value = raw_line.split(":", 1)
    return field.strip(), value.lstrip()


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


def stream_query_agent(
    question: str, session_id: str | None = None
) -> tuple[ApiResponse, int]:
    """Send a query to the streaming endpoint and render tokens in real-time.

    Returns a terminal (response_like_dict, status_code) tuple to keep a
    single display path in the CLI loop.
    """
    payload: dict[str, str] = {"query": question}
    if session_id is not None:
        payload["session_id"] = session_id

    response = requests.post(
        f"{API_URL}/api/v1/query/stream",
        json=payload,
        timeout=120,
        stream=True,
    )

    if response.status_code != 200:
        try:
            return response.json(), response.status_code
        except ValueError:
            return {"detail": "Streaming request failed."}, response.status_code

    console.print("[bold green]Albion Online Advisor[/bold green]")

    current_event: str | None = None
    current_data: str | None = None
    final_meta: ApiResponse = {}

    for line in response.iter_lines(decode_unicode=True):
        if line is None:
            continue
        if isinstance(line, bytes):
            line = line.decode("utf-8")

        if line == "":
            if current_event == "token" and current_data:
                try:
                    payload = json.loads(current_data)
                except json.JSONDecodeError:
                    payload = {}
                token = payload.get("text") if isinstance(payload, dict) else None
                if isinstance(token, str) and token:
                    console.print(token, end="")
            elif current_event == "end" and current_data:
                try:
                    payload = json.loads(current_data)
                    if isinstance(payload, dict):
                        final_meta = payload  # type: ignore[assignment]
                except json.JSONDecodeError:
                    pass
            elif current_event == "error" and current_data:
                try:
                    payload = json.loads(current_data)
                except json.JSONDecodeError:
                    payload = {"message": "Unknown streaming error."}
                message = payload.get("message") if isinstance(payload, dict) else None
                console.print()
                return {
                    "detail": (
                        message
                        if isinstance(message, str)
                        else "Unknown streaming error."
                    )
                }, 500

            current_event = None
            current_data = None
            continue

        field, value = _parse_sse_line(line)
        if field == "event":
            current_event = value
        elif field == "data":
            current_data = value

    console.print()
    return final_meta, 200


def display_response(response: ApiResponse, status_code: int) -> None:
    """Display the agent's response with rich formatting."""
    # Streaming mode already prints tokens live and returns metadata only.
    if status_code == 200 and "answer" not in response:
        return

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

    session_id: str | None = None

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
            response, status_code = stream_query_agent(question, session_id)
            display_response(response, status_code)

            # Persist session_id for the next turn if the agent returned one.
            returned_id = response.get("session_id")
            if isinstance(returned_id, str) and returned_id:
                session_id = returned_id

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
