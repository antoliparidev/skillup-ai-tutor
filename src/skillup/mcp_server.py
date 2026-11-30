"""Server MCP: apre il RAG ad altri agenti (Claude Code, OpenCode).

Avvio (stdio): uv run python -m skillup.mcp_server
Attenzione: in stdio lo standard output è il canale del protocollo, quindi niente print().
"""

from typing import Any

from fastmcp import FastMCP

from skillup.db import Sessione
from skillup.rag import rispondi

mcp = FastMCP("skillup-tutorYoda")


@mcp.tool
async def cerca_nei_corsi(domanda: str, corso_id: str | None = None) -> dict[str, Any]:
    """Risponde a una domanda sui corsi SkillUp citando pagina e link. Sola lettura.

    corso_id (facoltativo) limita la ricerca a un corso, es. "02_docker-devops".
    Se il campo non_lo_so è true, il materiale non contiene la risposta: non inventarla.
    """
    async with Sessione() as s:
        r = await rispondi(s, domanda, corso_id)
    return r.model_dump(exclude={"recuperati", "ms"})


if __name__ == "__main__":
    mcp.run()
