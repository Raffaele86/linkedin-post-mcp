"""Client OAuth + Posts API per LinkedIn (member token).

Niente scraper: solo API ufficiali. Token salvato in TOKEN_PATH con:
  {access_token, expires_at (epoch), person_urn, obtained_at}
App self-serve NON ricevono refresh-token (solo partner MDP) → alla scadenza
(~60gg) serve un nuovo consenso: re-import del token. auth_status() lo segnala.
"""

import json
import logging
import os
import tempfile
import time
from urllib.parse import urlencode

import httpx

import config

log = logging.getLogger("linkedin-post.client")

# Access token LinkedIn member: 60 giorni.
DEFAULT_TTL = 60 * 24 * 3600


# ───── Token store ─────
def load_token() -> dict | None:
    try:
        with open(config.TOKEN_PATH) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _save_token(data: dict) -> None:
    os.makedirs(os.path.dirname(config.TOKEN_PATH), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(config.TOKEN_PATH), prefix=".tok-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f)
        os.chmod(tmp, 0o600)
        os.replace(tmp, config.TOKEN_PATH)
    except Exception:
        os.path.exists(tmp) and os.remove(tmp)
        raise


# ───── OAuth ─────
def build_auth_url(state: str = "linkedin-post") -> str:
    q = {
        "response_type": "code",
        "client_id": config.CLIENT_ID,
        "redirect_uri": config.REDIRECT_URI,
        "scope": config.SCOPES,
        "state": state,
    }
    return f"{config.AUTH_URL}?{urlencode(q)}"


def _fetch_person_urn(access_token: str) -> str:
    """person URN dal claim `sub` di /v2/userinfo (OpenID)."""
    r = httpx.get(
        config.USERINFO_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=20,
    )
    r.raise_for_status()
    sub = r.json().get("sub", "").strip()
    if not sub:
        raise RuntimeError("userinfo senza claim 'sub' — scope 'openid profile' mancanti?")
    return f"urn:li:person:{sub}"


def _persist_from_token(access_token: str, expires_in: int | None) -> dict:
    ttl = int(expires_in) if expires_in else DEFAULT_TTL
    now = int(time.time())
    data = {
        "access_token": access_token,
        "expires_at": now + ttl,
        "obtained_at": now,
        "person_urn": _fetch_person_urn(access_token),
    }
    _save_token(data)
    return data


def exchange_code(code: str) -> dict:
    """Scambia l'authorization code per un access token e salva."""
    r = httpx.post(
        config.TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": config.REDIRECT_URI,
            "client_id": config.CLIENT_ID,
            "client_secret": config.CLIENT_SECRET,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=20,
    )
    r.raise_for_status()
    j = r.json()
    return _persist_from_token(j["access_token"], j.get("expires_in"))


def import_token(access_token: str, expires_in: int | None = None) -> dict:
    """Importa un access token già generato (es. dal Token Generator del portale)."""
    return _persist_from_token(access_token.strip(), expires_in)


def token_status() -> dict:
    tok = load_token()
    if not tok:
        return {"authenticated": False, "reason": "nessun token — autorizza l'app"}
    secs = tok.get("expires_at", 0) - int(time.time())
    return {
        "authenticated": secs > 0,
        "days_left": round(secs / 86400, 1),
        "expired": secs <= 0,
        "near_expiry": 0 < secs <= 10 * 86400,
        "person_urn": tok.get("person_urn"),
    }


# ───── Posts API ─────
def create_post(text: str, visibility: str = "PUBLIC") -> dict:
    """Pubblica un post di testo sul profilo del membro autenticato.

    visibility: PUBLIC | CONNECTIONS. Un URL nel testo genera l'anteprima link.
    """
    tok = load_token()
    if not tok:
        raise RuntimeError("Non autenticato: nessun token. Esegui il consenso OAuth.")
    if tok.get("expires_at", 0) <= int(time.time()):
        raise RuntimeError("Token LinkedIn scaduto: ri-autorizza l'app (re-import token).")

    visibility = visibility.upper()
    if visibility not in ("PUBLIC", "CONNECTIONS"):
        raise ValueError("visibility deve essere PUBLIC o CONNECTIONS")

    payload = {
        "author": tok["person_urn"],
        "commentary": text,
        "visibility": visibility,
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": [],
        },
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }
    r = httpx.post(
        config.POSTS_URL,
        headers={
            "Authorization": f"Bearer {tok['access_token']}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
            "LinkedIn-Version": config.LINKEDIN_VERSION,
        },
        json=payload,
        timeout=30,
    )
    if r.status_code not in (200, 201):
        raise RuntimeError(f"Posts API {r.status_code}: {r.text[:400]}")
    post_urn = r.headers.get("x-restli-id") or r.headers.get("x-linkedin-id") or ""
    return {"ok": True, "post_urn": post_urn, "status": r.status_code}
