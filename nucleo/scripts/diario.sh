#!/usr/bin/env bash
# Append atômico no DIARIO.md.
#
# A spec dizia "usar flock". flock é utilitário Linux e NÃO existe no macOS —
# descoberto ao implementar. mkdir é atômico em qualquer filesystem POSIX e
# resolve o mesmo problema sem dependência.
#
# Uso: diario.sh <pasta-do-cliente> "<texto>" [--auto]
set -uo pipefail

CLIENTE="${1:?uso: diario.sh <pasta-do-cliente> \"<texto>\" [--auto]}"
TEXTO="${2:?texto obrigatório}"
MARCA=""
[[ "${3:-}" == "--auto" ]] && MARCA=" [auto]"

DIARIO="$CLIENTE/DIARIO.md"
LOCK="$CLIENTE/.diario.lock"

# Espera até 5s pelo lock; segue mesmo assim para nunca perder a entrada.
for _ in $(seq 1 50); do
  if mkdir "$LOCK" 2>/dev/null; then
    trap 'rmdir "$LOCK" 2>/dev/null || true' EXIT
    break
  fi
  sleep 0.1
done

[[ -f "$DIARIO" ]] || printf '# Diário\n\nAppend-only. Nunca editar entrada passada.\n' > "$DIARIO"
printf '\n## %s%s\n\n%s\n' "$(date '+%Y-%m-%d %H:%M')" "$MARCA" "$TEXTO" >> "$DIARIO"
echo "diário atualizado: $DIARIO"
