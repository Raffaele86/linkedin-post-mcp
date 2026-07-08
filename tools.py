"""Tool MCP esposti al gateway. Solo azioni sul PROPRIO profilo (compliant)."""

import json
import logging

import linkedin_client as li

log = logging.getLogger("linkedin-post.tools")


def register_tools(mcp):
    @mcp.tool()
    def create_post(text: str, visibility: str = "PUBLIC") -> str:
        """Pubblica un post sul profilo LinkedIn dell'utente autenticato.

        text: testo del post (un URL al suo interno genera l'anteprima del link).
        visibility: 'PUBLIC' (default) o 'CONNECTIONS'.
        ⛔ Il chiamante DEVE garantire: nessun numero/metrica/claim non verificato
        via MCP (regola anti-bullshit). Annunci fattuali di artefatti reali.
        """
        try:
            return json.dumps(li.create_post(text, visibility), ensure_ascii=False)
        except Exception as e:
            return json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False)

    @mcp.tool()
    def auth_status() -> str:
        """Stato del token LinkedIn: autenticato, giorni alla scadenza, near_expiry.
        Usato dall'health-check settimanale per intercettare la scadenza a ~60gg."""
        return json.dumps(li.token_status(), ensure_ascii=False)

    @mcp.tool()
    def start_reauth() -> str:
        """Ritorna l'URL di consenso OAuth per (ri)autorizzare l'app LinkedIn.
        Aprire l'URL nel browser loggato, autorizzare, poi importare il token."""
        return json.dumps({"auth_url": li.build_auth_url()}, ensure_ascii=False)
