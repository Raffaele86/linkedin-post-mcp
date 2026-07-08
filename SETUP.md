# LinkedIn Post MCP — Setup & Runbook

MCP ufficiale (OAuth, niente scraper) per pubblicare sul profilo personale di Raffaele.
Server: server `/srv/linkedin-post/`, port 8013, upstream gateway `linkedin-post` (tag `social`).
Tool: `create_post(text, visibility)`, `auth_status()`, `start_reauth()`.

## Setup one-time (utente — ~5 min, una volta + ogni ~60 giorni il solo punto 4)

1. **Crea l'app**: https://www.linkedin.com/developers/apps → *Create app*.
   - App name: `LinkedIn Poster` (o simile).
   - **LinkedIn Page**: obbligatoria. Se non ne hai una, creane una gratis (anche minimale) — i post andranno comunque sul tuo PROFILO, non sulla Page.
   - Accetta i termini → Create.
2. **Verifica l'app**: tab *Settings* → *Verify* → apri il link → conferma come admin della Page (istantaneo).
3. **Prodotti** (tab *Products*) → richiedi (self-serve, istantanei):
   - *Sign In with LinkedIn using OpenID Connect*
   - *Share on LinkedIn*
4. **Auth** (tab *Auth*):
   - Copia **Client ID** + **Primary Client Secret** → mandameli.
   - In *Authorized redirect URLs* aggiungi ESATTO: `https://linkedin.your-domain.com/oauth/callback`
   - **Genera il token**: sezione *OAuth 2.0 tools* → *Create token* → spunta gli scope `openid`, `profile`, `w_member_social` → *Request access token* → autorizza → **copia l'access token** → mandamelo.

Mandami quindi: **Client ID**, **Client Secret**, **access token**. Al resto penso io.

## Cosa fa Claude dopo aver ricevuto i 3 valori
```bash
# su server /srv/linkedin-post
# 1. scrive Client ID/Secret in .env (perm 600)
# 2. importa il token:
.venv/bin/python oauth_cli.py token "<ACCESS_TOKEN>"
# 3. verifica:
.venv/bin/python oauth_cli.py status      # authenticated:true, days_left ~60, person_urn
# 4. test post (prima CONNECTIONS, poi eliminabile a mano)
```

## Rinnovo (~ogni 60 giorni)
Le app self-serve LinkedIn NON ricevono refresh-token (solo partner MDP) → l'access token
scade a 60 giorni. L'health-check settimanale (ToDoMio) avvisa a `near_expiry` (≤10gg):
ripeti SOLO il punto 4 (genera nuovo token nel portale) e mandamelo, oppure
`oauth_cli.py url` → autorizzo → `oauth_cli.py code "<code>"`.

## Operativo
- **Posting auto**: task scheduler settimanale, contenuto = annuncio fattuale di artefatti REALI
  (nuovo calcolatore / nuovo post Substack). ⛔ MAI numeri/claim non verificati via MCP
  (regola anti-bullshit). Se serve una claim → bozza ToDoMio per OK, non auto-publish.
- **Messaggi**: NON automatizzabili gratis (API LinkedIn messaggi = solo partner enterprise).
  Si gestiscono a mano nell'app; Claude prepara bozze di risposta su richiesta.
- **Caveat onesti**: re-auth ~60gg; LinkedIn è nofollow (autorità/reach, non backlink SEO);
  Substack resta priorità dofollow del piano 90gg.
