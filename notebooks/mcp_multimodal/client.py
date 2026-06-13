"""
mcp_multimodal/client.py

Connects to the MCP server over stdio, then:
  1. Lists resources, tools, and prompts (capability discovery).
  2. Calls search_images(query="a dog playing outside").
  3. Calls ask_about_image on the top result with two different questions.
Logs are saved to mcp_multimodal/session_log.txt.
"""

import asyncio, json, sys, os, textwrap
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER_SCRIPT = Path(__file__).parent / "server.py"
LOG_FILE = Path(__file__).parent / "session_log.txt"


def log(msg: str, fh):
    print(msg)
    fh.write(msg + "\n")


async def main():
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_SCRIPT)],
        env=os.environ.copy(),
    )
    with open(LOG_FILE, "w") as fh:
        log("=" * 60, fh)
        log("MCP Multimodal Client Session", fh)
        log("=" * 60, fh)

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                log("\n[Connected] Server initialized.\n", fh)

                # ── 1. Capability Discovery ──────────────────────────────
                resources = await session.list_resources()
                log("RESOURCES:", fh)
                for r in resources.resources:
                    log(f"  {r.uri}  — {r.description or r.name}", fh)

                tools = await session.list_tools()
                log("\nTOOLS:", fh)
                for t in tools.tools:
                    desc = textwrap.shorten(t.description or "", 80)
                    log(f"  {t.name}  — {desc}", fh)

                prompts = await session.list_prompts()
                log("\nPROMPTS:", fh)
                for p in prompts.prompts:
                    log(f"  {p.name}  — {p.description or ''}", fh)

                # ── 2. Semantic search ───────────────────────────────────
                QUERY = "a dog playing outside"
                log(f'\n[Tool] search_images(query="{QUERY}")', fh)
                search_result = await session.call_tool(
                    "search_images", {"query": QUERY, "top_k": 3}
                )
                raw = search_result.content[0].text
                hits = json.loads(raw)
                log("Results:", fh)
                for h in hits:
                    log(
                        f"  id={h['id']}  score={h['score']}  caption={h['caption']}",
                        fh,
                    )

                best_id = hits[0]["id"]

                # ── 3. VQA on top result ─────────────────────────────────
                for question in [
                    "What is the dog doing?",
                    "What is the background like?",
                ]:
                    log(
                        f'\n[Tool] ask_about_image(image_id="{best_id}", question="{question}")',
                        fh,
                    )
                    vqa_result = await session.call_tool(
                        "ask_about_image", {"image_id": best_id, "question": question}
                    )
                    vqa = json.loads(vqa_result.content[0].text)
                    log(f"  Answer: {vqa['answer']}", fh)

                # ── 4. Prompt template ────────────────────────────────────
                log('\n[Prompt] multimodal_query_template(topic="beach sunset")', fh)
                prompt_result = await session.get_prompt(
                    "multimodal_query_template", {"topic": "beach sunset"}
                )
                log(f"  {prompt_result.messages[0].content.text}", fh)

                log("\n[Session complete]", fh)
    print(f"\nLog saved to: {LOG_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
