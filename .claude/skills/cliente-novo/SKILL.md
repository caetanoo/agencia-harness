---
name: cliente-novo
description: Cria um cliente novo na agência — pasta, memória, pesquisa de desk e o PDF de intake calibrado pela pesquisa. Use ao fechar um cliente novo, antes de qualquer produção.
---

# Criar cliente novo

Entrada mínima: **nome + site ou @instagram + vertical**. Se faltar a vertical, pergunte;
não escolha por conta própria.

Seja `$H` = `~/agencia-harness`, `$C` = `~/agencia-clientes/<slug>`.

## 1. Validar a vertical — falha cedo

```bash
python3 $H/nucleo/scripts/portao.py --vertical $H/verticais/<slug-vertical>/vertical.yaml --so-validar-contrato
```

Exit ≠ 0 → **pare, mostre a mensagem, não crie pasta nenhuma.** Vertical sem
`compliance.md` não roda: nenhuma peça sai sem regra de publicidade declarada.

Guarde a lista `exigidas` que o comando devolve — é o que o portão vai cobrar depois.

## 2. Criar a estrutura

```
$C/
├── .agencia-cliente.json    slug, nome, vertical, fase: "pesquisa", criado_em
├── .claude/
│   ├── settings.json        hooks DESTE cliente, todo caminho entre aspas
│   ├── skills → symlink para $H/.claude/skills
│   └── agents → symlink para $H/.claude/agents
├── CLAUDE.md · DIARIO.md
├── 00-intake/respostas/
├── 01-dossie/
├── 02-criativos/
└── 03-campanhas/
```

Os hooks vão **dentro da pasta do cliente**, nunca em `~/.claude/`. Verificado por spike:
hook na raiz do repositório **não** é herdado por subpasta; hook na pasta do cliente
dispara, e skill por symlink é descoberta. Consequência: nenhum outro projeto da máquina
é tocado.

Copie os templates de `$H/nucleo/templates/`.

## 3. `acessos.json` — titularidade no dia 1

Crie `01-dossie/acessos.json` com uma entrada por ativo: Business Manager, conta de
anúncio, pixel, domínio, página, WhatsApp, meio de pagamento, GA4. Cada uma com
`dono: cliente | agencia | indefinido` e `verificado_em`.

Titularidade é **porta de mão única**. Pixel na BM da agência = cliente perde o histórico
ao sair. Senha pessoal do dono = viola os termos da Meta e anula o 2FA. Decide-se agora,
não na rescisão. Comece tudo como `indefinido` e resolva com o cliente.

## 4. Desk research — partição por artefato

Dispare **em paralelo**, cada um devolvendo um artefato **disjunto**:

| Agent | Devolve só | Como |
|---|---|---|
| `competitive-analyst` | `concorrentes[]` — nome, **url**, ângulo do anúncio, **data de captura** | Biblioteca de Anúncios da Meta, via Chrome |
| `market-researcher` | `demanda[]` — termo, volume, CPC, **url**, **data** | busca |

Se os dois podem preencher o mesmo campo, o recorte está errado — corrija o recorte.

**Regras de síntese, e elas importam:**
- Toda linha factual carrega `url` e `data`. Sem isso, não entra.
- **Duas afirmações que compartilham URL contam como uma fonte.** Três agents lendo o
  mesmo post parecem triangulação e são uma fonte contada três vezes.
- Número com fonte única é `[estimativa]`, nunca `[pesquisa]`.
- Divergência numérica **não vira média nem escolha**: vira faixa com as duas fontes, e
  vira pergunta calibrada no passo 5.
- Pesquisa vazia → registre a limitação e escreva **zero** nomes de concorrente. Nicho
  local pequeno é resultado legítimo; concorrente inventado não.

Grave em `00-intake/pesquisa-desk.md`. Leia também
`$H/verticais/<slug>/conhecimento/*.md` para não escrever premissa errada do setor.

## 5. Montar o intake — calibrado, não genérico

Mescle `$H/nucleo/perguntas-base.yaml` + `$H/verticais/<slug>/perguntas.yaml`.

**Teto de 20 perguntas, e é teto.** Pergunta que a pesquisa já respondeu com confiança
**sai**. Formulário curto é formulário respondido.

Calibre pelo que a pesquisa achou. A diferença que importa:

> ❌ "Qual seu diferencial?"
> ✅ "Seus 4 concorrentes na região anunciam preço baixo. Você quer competir aí ou não?"

Cada pergunta gerada carrega `origem: pesquisa-desk.md#<ancora>` no YAML intermediário.

## 6. Renderizar

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --disable-gpu \
  --no-pdf-header-footer --print-to-pdf="$C/00-intake/intake.pdf" "$C/00-intake/intake.html"
```

Chrome falhou → entregue o `.html` para impressão manual pelo navegador e **siga**. Não
trave o fluxo por causa do PDF.

Se `$H/nucleo/marca/` existir, aplique logo e cor primária. Se não, tema neutro **e
registre "marca ausente" no diário** — as duas ramificações são válidas.

Gere também `roteiro-call.md` (mesmas perguntas, em ordem de conversa) e `whatsapp.txt`.

## 7. Fechar

Fase → `intake-enviado`. Registre no diário e commite:

```bash
$H/nucleo/scripts/diario.sh "$C" "Cliente criado. Pesquisa: N concorrentes, M termos. Intake com P perguntas, Q derivadas da pesquisa."
git -C ~/agencia-clientes add -A && git -C ~/agencia-clientes commit -q -m "[auto] <slug> $(date +%F)"
```

Diga ao Caetano o que foi gerado, **quantas perguntas saíram por já terem sido respondidas
pela pesquisa**, e o que ficou como lacuna.

## Nunca

- Enviar qualquer coisa ao cliente. O harness produz; **Caetano envia**.
- Inventar concorrente, volume de busca ou CPC.
- Pedir base de contatos do cliente no intake — dado de negócio sim, base nunca.
- Criar a pasta antes da validação do passo 1 passar.
