#!/usr/bin/env bash
# Nenhuma sessão de cliente começa cega. Sai em silêncio se não for pasta de cliente.
set -uo pipefail
C="${1:-$PWD}"
[[ -f "$C/.agencia-cliente.json" ]] || exit 0
FASE=$(python3 -c "import json;print(json.load(open('$C/.agencia-cliente.json'))['fase'])" 2>/dev/null || echo "?")
NOME=$(python3 -c "import json;print(json.load(open('$C/.agencia-cliente.json'))['nome'])" 2>/dev/null || echo "?")
echo "== $NOME · fase: $FASE =="
[[ -f "$C/DIARIO.md" ]] && { echo "Últimas entradas do diário:"; grep '^## ' "$C/DIARIO.md" | tail -3; }
exit 0
