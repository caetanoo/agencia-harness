# agencia-harness

Ambiente de trabalho para Claude Code que apoia a operação de uma agência de marketing e
tráfego pago: onboarding de cliente, memória durável e produção de diagnóstico e plano de
mídia.

Um núcleo genérico + **pacotes por vertical**. O núcleo nunca sabe em que segmento o
cliente está; o pacote é que carrega o vocabulário, o modelo de receita e as regras de
publicidade do setor.

> **Estado: parcial.** Os alicerces estão prontos e testados; falta o preenchimento. Veja
> [Status](#status) antes de confiar em qualquer coisa aqui.

---

## Índice

- [Como funciona](#como-funciona)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Uso](#uso)
- [Estrutura](#estrutura)
- [Decisões de arquitetura](#decisões-de-arquitetura-e-por-quê)
- [Adicionar uma vertical](#adicionar-uma-vertical)
- [Scripts](#scripts)
- [Status](#status)

---

## Como funciona

Dois repositórios, com papéis distintos:

| Repositório | Contém | Regime |
|---|---|---|
| **`agencia-harness`** (este) | código, skills, agents, verticais | read-only em operação; atualizado por `git pull` |
| **`agencia-clientes`** | uma pasta por cliente: memória, dossiê, entregáveis | commit automático a cada comando |

Estão separados por um motivo concreto. Se o código e os dados vivos compartilhassem a
mesma árvore de trabalho, um `git pull` para atualizar o harness colidiria com arquivos de
cliente escritos e não commitados — e a saída natural sob pressão (`git stash`,
`git checkout --`) apagaria memória de cliente.

O ciclo de um cliente:

```
/cliente-novo     →  pesquisa de desk  →  intake.pdf calibrado pela pesquisa
                                              ↓
                                        [ você envia ]
                                              ↓
                        respostas: texto colado · PDF preenchido · transcrição
                                              ↓
/cliente-dossie   →  parser isolado  →  portão de qualidade  →  síntese
                                              ↓
                     dossiê · economics.json · diagnóstico.pdf · plano de mídia
                                              ↓
/cliente-review   →  reconcilia a memória quente com o diário, a cada ~4 semanas
/cliente-encerrar →  revoga acessos, colhe benchmarks, arquiva
```

## Requisitos

| | Para quê | Se faltar |
|---|---|---|
| macOS | os scripts assumem macOS | — |
| Google Chrome | renderizar HTML → PDF | entrega o `.html` para impressão manual |
| `pdftotext` (`brew install poppler`) | invariantes de aceite do PDF | os testes de PDF não rodam |
| Python 3 + `pyyaml` | scripts determinísticos | nada roda |
| Claude Code | executar as skills | — |

`setup.sh` verifica tudo e reporta o que falta.

**`flock` não é usado**, e isso é intencional: é utilitário Linux e não existe no macOS. O
lock do diário usa `mkdir`, que é atômico em qualquer filesystem POSIX.

## Instalação

```bash
git clone git@github.com:caetanoo/agencia-harness.git   ~/agencia-harness
git clone git@github.com:caetanoo/agencia-clientes.git  ~/agencia-clientes

cd ~/agencia-harness && ./setup.sh
```

`setup.sh` é **idempotente** — rodar de novo não duplica nada. Ele:

1. verifica as dependências;
2. inicializa o repositório de clientes e seu `.gitignore`;
3. valida o contrato de **cada** vertical instalada;
4. **reconstrói a fiação `.claude/` de cada cliente** (symlinks + hooks);
5. avisa se algum dos dois repositórios estiver sem remote.

O passo 4 é o que torna o clone em máquina nova viável: os symlinks e os comandos de hook
usam caminho absoluto, específico da máquina, então **não são versionados** — são
derivados. Para conferir, apague o `.claude/` de um cliente e rode o setup de novo.

**Nada é instalado em `~/.claude/`.** Sem hook global, sem escrita em
`~/.claude/settings.json`. Ver [Decisões](#1-hooks-e-skills-vivem-na-pasta-do-cliente).

## Uso

Abra o Claude Code **dentro da pasta do cliente** — é isso que dá a memória isolada e
carrega os hooks daquele cliente.

```bash
cd ~/agencia-clientes/planejo-seguros && claude
```

| Comando | Quando | Produz |
|---|---|---|
| `/cliente-novo <nome> --vertical <slug>` | ao fechar um cliente | pasta, memória, pesquisa, `intake.pdf`, roteiro de call |
| `/cliente-dossie <nome>` | quando as respostas voltam | dossiê, `economics.json`, `diagnostico.pdf`, plano de mídia |
| `/cliente-review [nome]` | a cada ~4 semanas | reconcilia memória; colhe benchmarks |
| `/cliente-encerrar <nome>` | na saída do cliente | revoga acessos, colhe aprendizado, arquiva |

`/cliente-novo` aceita o mínimo: **nome + site ou @instagram + vertical.**

## Estrutura

```
agencia-harness/
├── setup.sh
├── CLAUDE.md                    memória da agência ⚠️ AINDA NÃO ESCRITO
├── .claude/
│   ├── skills/                  cliente-novo · cliente-dossie · (+2 pendentes)
│   └── agents/                  intake-parser
├── nucleo/
│   ├── scripts/                 os guard rails executáveis
│   ├── templates/               ⚠️ pendente
│   ├── schemas/                 ⚠️ pendente
│   ├── perguntas-base.yaml      ⚠️ pendente
│   └── marca/                   logo e cores da agência (opcional)
├── verticais/
│   └── seguros/
│       ├── vertical.yaml        fórmula de receita, variáveis críticas
│       ├── compliance.md        regras de publicidade — OBRIGATÓRIO
│       ├── conhecimento/*.md    domínio do setor (arquivos, não agents)
│       └── perguntas.yaml       ⚠️ pendente
├── dados/schema.sql             ⚠️ pendente — schema futuro, nada provisionado
└── testes/fixturas/             entradas congeladas
```

## Decisões de arquitetura, e por quê

Estas foram caras de descobrir. Estão aqui para não serem "consertadas" de volta.

### 1. Hooks e skills vivem na pasta do cliente

Testado em 2026-08-12, com caminho contendo espaço para replicar o ambiente real:

| Hipótese | Resultado |
|---|---|
| `.claude/settings.json` na raiz dispara em sessão aberta na raiz | ✅ |
| ...e é **herdado** por sessão aberta em subpasta | ❌ **não** |
| `.claude/settings.json` **na pasta do cliente** dispara | ✅ |
| `.claude/skills` como **symlink** para o harness é descoberta e invocável | ✅ |

Daí: cada cliente tem seu `.claude/` com symlinks para este repositório. Consequências —
nenhum hook global (os outros projetos da máquina ficam intocados), nunca se escreve em
`~/.claude/settings.json` (que é reescrito pelo próprio Claude Code e propenso a
lost-update), e `git pull` aqui propaga melhoria para todos os clientes na hora.

Segurança vira estrutural: **hook que não existe não dispara.**

### 2. O portão de qualidade deriva as variáveis da fórmula

Este é o bug que motivou reescrever o design duas vezes.

Uma versão anterior tinha `formula` e uma lista `variaveis_criticas` escrita à mão. Elas
desincronizaram: `taxa_renovacao` estava na fórmula e fora da lista. O portão aprovava, a
síntese precisava do valor, e **inventava** — e aquele número virava CAC máximo, meta de
campanha e baseline para julgar criativo. Erro silencioso, precoce e amplificado por todo
o resto.

Agora:

```
exigidas = variaveis_livres(formula) ∪ variaveis_criticas
```

`formula.py` extrai as variáveis livres da própria fórmula, via AST. **Lista escrita à
mão desincroniza; lista derivada, não.** A fórmula também rejeita chamada de função, então
`vertical.yaml` não vira vetor de execução.

### 3. Proveniência é estrutural, não textual

Pedir ao modelo que marque todo número com `[cliente]`/`[pesquisa]`/`[estimativa]` é
auto-declaração: o rótulo sai da mesma passada que gerou o número, então um número
alucinado sai rotulado com a mesma naturalidade. E a obediência decai com o comprimento —
na primeira página tudo vem marcado, na quarta não.

Aqui o número vive no `economics.json` com `origem`, `fonte` e `data`; a prosa é
**renderizada** dele; e `validar_dossie.py` retorna exit ≠ 0 se algum número aparecer sem
marcação ou se alguma `estimativa` estiver sem a `conta` aritmética. **Exit ≠ 0 impede a
geração do PDF.**

Guard rail sem script é preferência, não regra.

### 4. Um agent só, e ele é cego de verdade

Um agent só se paga por **ablação de entrada**, **contenção de contexto** ou
**paralelismo**. Conhecimento de domínio **não** é motivo: conhecimento é texto, e como
arquivo ele entra na análise enxergando tudo, enquanto como agent entra atrás de uma
parede.

O `intake-parser` existe pela primeira razão: um número concreto na janela tem
probabilidade alta de ser copiado para um campo vazio. Isso não se instrui, se ablaciona.

Cegueira exige duas coisas juntas:

- **`tools: []`** no frontmatter — subagente não herda a conversa, mas **herda
  ferramentas**, e o arquivo proibido está a um `Read` de distância;
- **payload montado por `montar_payload.py`** — se quem decide o que passar é o modelo já
  contaminado, a cegueira é decoração.

### 5. Nenhum banco de dados

`dados/schema.sql` descreve as tabelas futuras e nada é provisionado. Com zero campanha e
zero lead, um Postgres é superfície de manutenção sem retorno. A costura barata é o
`economics.json` já nascer com a forma que o import vai querer.

### 6. Nada é enviado ao cliente automaticamente

O harness produz; **você envia**. Vale para intake, diagnóstico, relatório e alerta de
risco.

## Adicionar uma vertical

Crie `verticais/<slug>/` com:

```yaml
# vertical.yaml
slug: clinica
nome: Clínica odontológica
modelo_receita:
  formula: "ticket_procedimento * procedimentos_mes"   # o portão deriva daqui
  variaveis_criticas: [capacidade_agenda]              # exigidas ALÉM da fórmula
compliance: compliance.md      # obrigatório — nenhuma vertical roda sem
conhecimento: [conhecimento/dominio.md]
benchmarks: {}                 # vazio é válido: vira lacuna declarada, nunca chute
blocos_intake: perguntas.yaml
```

Mais `compliance.md`, `perguntas.yaml` e os arquivos de `conhecimento/`. Valide:

```bash
python3 nucleo/scripts/portao.py --vertical verticais/clinica/vertical.yaml --so-validar-contrato
```

O núcleo não é tocado. Se você precisou editar algo em `nucleo/` para a vertical nova
funcionar, é sinal de vazamento de acoplamento — corrija no núcleo, não na vertical.

## Scripts

Todos em `nucleo/scripts/`, todos com exit code útil.

| Script | Faz | Exit |
|---|---|---|
| `formula.py vars \| eval` | deriva variáveis livres; avalia com os inputs registrados | 0 / 1 |
| `portao.py` | valida contrato da vertical; barra a síntese se faltar dado exigido | 0 ok · 1 contrato · 2 falta dado |
| `validar_dossie.py` | exige origem e fonte por número; `estimativa` exige `conta` | 0 / 1 |
| `montar_payload.py` | projeta o payload do agent cego; detecta canário de vazamento | 0 / 1 |
| `diario.sh` | append atômico no `DIARIO.md` (lock por `mkdir`) | 0 |
| `session-start.sh` | injeta fase e diário; silencioso fora de pasta de cliente | 0 |

```bash
# exemplos
python3 nucleo/scripts/formula.py vars "premio_medio * pct_comissao * (1 + taxa_renovacao)"
python3 nucleo/scripts/portao.py --vertical verticais/seguros/vertical.yaml --respostas parsed.json
nucleo/scripts/diario.sh ~/agencia-clientes/planejo-seguros "Campanha pausada: verba do mês esgotada."
```

## Status

### Pronto e verificado por execução

- Os dois repositórios, privados, com `setup.sh` idempotente
- `formula.py`, `portao.py`, `validar_dossie.py`, `montar_payload.py`, `diario.sh`,
  `session-start.sh`
- Agent `intake-parser` com `tools: []`
- Skills `cliente-novo` e `cliente-dossie`
- Vertical `seguros` com `compliance.md` e conhecimento (esqueleto marcado a verificar)
- Fixtura `seguros-lacuna-critica`, que reproduz o bug do portão e comprova que ele barra

### Ainda não existe

- `CLAUDE.md` da agência — **o mais importante que falta**: tabela de preço, critério para
  aceitar cliente, o que a agência se recusa a prometer
- Skills `cliente-review` e `cliente-encerrar`
- `nucleo/templates/`, `perguntas-base.yaml`, `verticais/seguros/perguntas.yaml` — sem
  eles o `/cliente-novo` **não roda de ponta a ponta**
- `nucleo/schemas/`, `auditar-entrega.py`, `dados/schema.sql`
- `testes/verificar.sh` e as outras 6 fixturas
- Spikes de isolamento de memória entre clientes e de escrita concorrente no diário

### Sabido e não resolvido

- **Sem secret scanning.** GitHub retorna `HTTP 422` para repositório privado sem Advanced
  Security. A defesa contra vazar segredo é o `.gitignore` — conferir antes de commitar.
- **Abstração validada com uma vertical só.** O critério de aceite pede duas verticais
  fictícias com fórmulas de aridade diferente; ainda não rodou. Até lá, a separação núcleo
  × vertical é hipótese.
- **A ordem de construção é contestada.** Uma auditoria de produto argumentou que este
  harness é sofisticação prematura enquanto o primeiro cliente não tem campanha no ar —
  ele só se paga a partir do segundo cliente, que só chega com o case do primeiro. O
  argumento foi registrado e a decisão de seguir foi consciente.

## Licença

Privado. Uso interno.
