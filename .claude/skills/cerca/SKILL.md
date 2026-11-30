---
name: cerca
description: Cerca nel materiale dei corsi SkillUp tramite il server MCP «skillup» e risponde citando pagina e link. Usala quando l'utente scrive /cerca o fa una domanda sui corsi (Docker, Python, agenti, RAG, Claude Code).
---

# /cerca — studiare dal terminale

1. Chiama lo strumento MCP `cerca_nei_corsi` passando la domanda dell'utente.
   Se l'utente nomina un corso, passa anche `corso_id` (es. `02_docker-devops`).
2. Riporta la `risposta` così com'è, poi l'elenco delle `fonti` come link markdown:
   `[pagina](link)`.
3. Se `non_lo_so` è `true`, dillo chiaramente e NON completare con conoscenze tue:
   il valore di questo strumento è che risponde solo dal materiale dei corsi.