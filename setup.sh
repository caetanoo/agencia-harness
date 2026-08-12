#!/usr/bin/env bash
# Setup do harness. Idempotente: rodar de novo não duplica nada.
#
# Encolheu para quase nada depois do spike de 2026-08-12: como os hooks e as
# skills vivem dentro da pasta de CADA cliente (por symlink para este
# repositório), não há nada a instalar em ~/.claude/ e nada a mesclar em
# ~/.claude/settings.json — que é reescrito pelo próprio Claude Code e já foi
# corrompido nesta máquina antes.
set -euo pipefail

H="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
C="${AGENCIA_CLIENTES:-$HOME/agencia-clientes}"

echo "harness:  $H"
echo "clientes: $C"
echo

falhas=0
ok()   { printf '  \033[32m✓\033[0m %s\n' "$1"; }
nao()  { printf '  \033[31m✗\033[0m %s\n' "$1"; falhas=$((falhas+1)); }

echo "Dependências:"
[[ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]] \
  && ok "Chrome (HTML→PDF)" || nao "Chrome ausente — PDF não será gerado"
command -v pdftotext >/dev/null && ok "pdftotext (aceite do PDF)" \
  || nao "pdftotext ausente — 'brew install poppler'"
command -v python3 >/dev/null && ok "python3" || nao "python3 ausente"
python3 -c 'import yaml' 2>/dev/null && ok "pyyaml" || nao "pyyaml ausente — 'pip3 install pyyaml'"
# flock é utilitário Linux e não existe no macOS. diario.sh usa mkdir, que é
# atômico em qualquer filesystem POSIX. Registrado aqui para não ser "corrigido".
ok "lock por mkdir (flock não existe no macOS — por isso não é usado)"

echo
echo "Estrutura:"
mkdir -p "$C"
[[ -d "$C/.git" ]] || { git -C "$C" init -q; ok "repositório de clientes criado"; }
[[ -d "$C/.git" ]] && ok "repositório de clientes"

if [[ ! -f "$C/.gitignore" ]]; then
  cat > "$C/.gitignore" <<'IGN'
# Segredos
.env
.env.*
*.key
*.pem
credenciais*

# Dado pessoal identificável — git é append-only; exclusão sob LGPD (art. 18, VI)
# exigiria reescrever histórico em todos os clones.
respostas/
transcricoes/
leads/

.DS_Store
.diario.lock
IGN
  ok ".gitignore de clientes criado"
else
  ok ".gitignore de clientes"
fi

[[ -f "$C/.agencia-root.json" ]] || printf '{"tipo":"raiz-agencia"}\n' > "$C/.agencia-root.json"
ok "marcador de raiz"

chmod +x "$H"/nucleo/scripts/*.py "$H"/nucleo/scripts/*.sh 2>/dev/null || true
ok "scripts executáveis"

echo
echo "Verticais:"
for v in "$H"/verticais/*/vertical.yaml; do
  [[ -e "$v" ]] || continue
  slug="$(basename "$(dirname "$v")")"
  if python3 "$H/nucleo/scripts/portao.py" --vertical "$v" --so-validar-contrato >/dev/null 2>&1; then
    ok "$slug — contrato válido"
  else
    nao "$slug — contrato INVÁLIDO"
    python3 "$H/nucleo/scripts/portao.py" --vertical "$v" --so-validar-contrato 2>&1 | sed 's/^/      /'
  fi
done

echo
echo "Fiação dos clientes:"
# .claude/ de cada cliente é DERIVADO, não versionado: os symlinks e os caminhos
# dos hooks são absolutos e específicos desta máquina. Versioná-los quebraria o
# clone em outro computador — que é justamente o cenário que o repositório existe
# para atender. Reconstruído aqui, de forma idempotente.
for marcador in "$C"/*/.agencia-cliente.json; do
  [[ -e "$marcador" ]] || continue
  cli="$(dirname "$marcador")"
  slug="$(basename "$cli")"
  mkdir -p "$cli/.claude"
  ln -sfn "$H/.claude/skills" "$cli/.claude/skills"
  ln -sfn "$H/.claude/agents" "$cli/.claude/agents"
  cat > "$cli/.claude/settings.json" <<JSON
{ "hooks": { "SessionStart": [ { "hooks": [ { "type": "command",
  "command": "'$H/nucleo/scripts/session-start.sh' '$cli'" } ] } ] } }
JSON
  ok "$slug — skills, agents e hooks religados"
done

echo
if [[ -z "$(git -C "$H" remote 2>/dev/null)" ]]; then
  nao "harness sem remote — o repositório existe só neste disco, sem cópia"
fi
if [[ -z "$(git -C "$C" remote 2>/dev/null)" ]]; then
  nao "clientes sem remote — memória de cliente sem backup"
fi

echo
if (( falhas )); then
  echo "Setup terminou com $falhas pendência(s)."
  exit 1
fi
echo "Setup OK."
