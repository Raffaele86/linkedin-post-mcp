#!/usr/bin/env python3
"""Helper CLI per il consenso OAuth LinkedIn (one-time + ogni ~60gg).

Uso:
  # 1) stampa l'URL di consenso da aprire nel browser loggato
  python oauth_cli.py url

  # 2a) flusso completo: dopo l'autorizzazione, passa il `code` (dalla URL di redirect)
  python oauth_cli.py code "AQT..."

  # 2b) scorciatoia: importa un access token già generato (Token Generator del portale)
  python oauth_cli.py token "AQV..."

  # 3) verifica stato
  python oauth_cli.py status
"""

import json
import sys

import linkedin_client as li


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "url":
        print(li.build_auth_url())
    elif cmd == "code":
        data = li.exchange_code(sys.argv[2])
        print(json.dumps({k: v for k, v in data.items() if k != "access_token"}, indent=2))
        print("OK: token salvato.")
    elif cmd == "token":
        data = li.import_token(sys.argv[2])
        print(json.dumps({k: v for k, v in data.items() if k != "access_token"}, indent=2))
        print("OK: token importato e salvato.")
    elif cmd == "status":
        print(json.dumps(li.token_status(), indent=2))
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
