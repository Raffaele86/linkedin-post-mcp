"""LinkedIn Post MCP — pubblica sul profilo personale via API ufficiale.

Pattern minimale (stile ocr-mcp): FastMCP, transport streamable HTTP su /sse,
homepage di health su /. L'auth verso Claude è gestita a monte dal mcp-gateway.
"""

import logging

from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import HTMLResponse
from starlette.routing import Route

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

import config
import linkedin_client as li
from tools import register_tools

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("linkedin-post")


mcp_server = FastMCP(
    "LinkedIn Post MCP",
    streamable_http_path="/sse",
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)

register_tools(mcp_server)


async def homepage(request: Request) -> HTMLResponse:
    st = li.token_status()
    badge = "✅ autenticato" if st.get("authenticated") else "❌ non autenticato"
    days = st.get("days_left", "—")
    return HTMLResponse(f"""
    <html><head><title>LinkedIn Post MCP</title></head>
    <body style="font-family: system-ui; max-width:600px; margin:40px auto; padding:0 20px;">
        <h1>LinkedIn Post MCP</h1>
        <p>Server attivo sulla porta {config.PORT}.</p>
        <ul>
            <li>Stato token: {badge} (giorni alla scadenza: {days})</li>
            <li>Client ID: {"impostato" if config.CLIENT_ID else "MANCANTE"}</li>
            <li>Redirect URI: <code>{config.REDIRECT_URI}</code></li>
            <li>Scopes: <code>{config.SCOPES}</code></li>
            <li>SSE endpoint: <code>/sse</code></li>
        </ul>
    </body></html>
    """)


async def oauth_callback(request: Request) -> HTMLResponse:
    """Callback OAuth: cattura il code, scambia per token, salva. Re-auth = un tap."""
    err = request.query_params.get("error")
    if err:
        desc = request.query_params.get("error_description", "")
        return HTMLResponse(f"<h1>❌ Errore OAuth: {err}</h1><p>{desc}</p>", status_code=400)
    code = request.query_params.get("code")
    if not code:
        return HTMLResponse("<h1>❌ Manca il parametro 'code'</h1>", status_code=400)
    try:
        data = li.exchange_code(code)
        return HTMLResponse(
            f"<html><body style='font-family:system-ui;max-width:600px;margin:40px auto'>"
            f"<h1>✅ LinkedIn autenticato</h1>"
            f"<p>Profilo: <code>{data['person_urn']}</code></p>"
            f"<p>Token valido ~60 giorni. Puoi chiudere questa pagina.</p></body></html>"
        )
    except Exception as e:
        return HTMLResponse(f"<h1>❌ Scambio token fallito</h1><pre>{str(e)[:600]}</pre>", status_code=500)


starlette_app = mcp_server.streamable_http_app()
starlette_app.routes.insert(0, Route("/", homepage))
starlette_app.routes.insert(0, Route("/oauth/callback", oauth_callback))

app = CORSMiddleware(
    starlette_app,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "OPTIONS", "DELETE"],
    allow_headers=["*"],
    allow_credentials=False,
    expose_headers=["mcp-session-id"],
)


if __name__ == "__main__":
    import uvicorn

    log.info("Avvio LinkedIn Post MCP sulla porta %s", config.PORT)
    uvicorn.run(app, host="0.0.0.0", port=config.PORT)
