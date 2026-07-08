"""LinkedIn Post MCP — configurazione da ambiente / .env.

Pattern minimale stile ocr-mcp: FastMCP senza stack OAuth interno, transport
streamable HTTP su /sse, auth verso Claude gestita a monte dal mcp-gateway.
Qui l'OAuth è SOLO verso LinkedIn (member token), non verso Claude.
"""

import os

from dotenv import load_dotenv

load_dotenv()

# ───── Server ─────
BASE_URL = os.getenv("BASE_URL", "https://linkedin.your-domain.com").rstrip("/")
PORT = int(os.getenv("PORT", "8013"))  # 8013 verificata libera su server (8012=keyword-planner)

# ───── LinkedIn OAuth (member, 3-legged) ─────
CLIENT_ID = os.getenv("LINKEDIN_CLIENT_ID", "").strip()
CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET", "").strip()
# Deve combaciare ESATTAMENTE con un redirect URI registrato nell'app LinkedIn.
REDIRECT_URI = os.getenv("LINKEDIN_REDIRECT_URI", f"{BASE_URL}/oauth/callback").strip()
# openid+profile servono per userinfo (=> person URN via claim `sub`); w_member_social per postare.
SCOPES = os.getenv("LINKEDIN_SCOPES", "openid profile w_member_social").strip()

# Versione API LinkedIn (mensile YYYYMM). Se /rest/posts risponde 426/version errore, bumpare.
LINKEDIN_VERSION = os.getenv("LINKEDIN_VERSION", "202506").strip()

# ───── Token store (perm 600, NON in webroot) ─────
TOKEN_PATH = os.getenv("TOKEN_PATH", "/srv/linkedin-post/data/token.json")

# ───── Endpoint LinkedIn ─────
AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
USERINFO_URL = "https://api.linkedin.com/v2/userinfo"
POSTS_URL = "https://api.linkedin.com/rest/posts"
