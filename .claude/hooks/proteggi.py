"""Hook PreToolUse: Claude Code non può scrivere nel .env né nel materiale dei corsi.

Claude Code passa su stdin un JSON con lo strumento e i suoi argomenti.
Uscire con codice 2 BLOCCA l'azione, e il messaggio su stderr torna a Claude.
"""

import json
import sys

dati = json.load(sys.stdin)
percorso = str(dati.get("tool_input", {}).get("file_path", "")).replace("\\", "/").lower()

if percorso.endswith("/.env") or percorso == ".env":
    print("Bloccato dall'hook: il file .env contiene segreti, si modifica a mano.", file=sys.stderr)
    sys.exit(2)

if "skillup_ai_tutor_materiale" in percorso:
    print("Bloccato dall'hook: il materiale dei corsi è in sola lettura.", file=sys.stderr)
    sys.exit(2)

sys.exit(0)