---
name: cliente-dossie
description: Transforma as respostas do intake em dossiê, economics, diagnóstico e plano de mídia. Use quando as respostas do cliente voltarem, em qualquer formato.
---

# Dossiê do cliente

Seja `$H` = `~/agencia-harness`, `$C` = `~/agencia-clientes/<slug>`.

## 1. Inventariar as fontes — antes de gastar qualquer coisa

Aceita três caminhos, combináveis: arquivos em `$C/00-intake/respostas/` (texto ou PDF
preenchido — PDF você lê por visão com a ferramenta Read), texto colado na conversa, e
transcrição via MCP `granola`.

**Nada encontrado → pare aqui.** Sem invocar subagent, sem gastar contexto. Diga o que
procurou e onde.

Liste o que achou e confirme antes de processar.

## 2. Normalizar com o `intake-parser` — isolado de verdade

```bash
python3 $H/nucleo/scripts/montar_payload.py --perfil intake-parser \
  --entrada $C/00-intake/respostas/consolidado.json --saida /tmp/payload-parser.json
```

O script projeta **apenas** perguntas e respostas cruas, e falha se detectar canário de
vazamento. Invoque o `intake-parser` passando esse payload **inline no prompt**.

**Não passe caminho de arquivo. Não mencione a pesquisa de desk.** O agent tem
`tools: []`, mas isolamento mediado por modelo não é isolamento — quem monta o payload é
o script, não você.

Se o retorno trouxer `vazamento_suspeito` não vazio, **pare e reporte**. O isolamento
falhou e o resultado não é confiável.

## 3. Portão de qualidade

```bash
python3 $H/nucleo/scripts/portao.py --vertical $H/verticais/<slug>/vertical.yaml \
  --respostas /tmp/parsed.json
```

As variáveis exigidas são **derivadas da fórmula** do `vertical.yaml`, unidas às
`variaveis_criticas`. Não existe lista escrita à mão — foi ela que produziu o bug em que
`taxa_renovacao` era exigida pela conta, não era cobrada pelo portão, e acabava inventada
pela síntese.

**Exit 2 → pare.** Mostre exatamente o que perguntar ao cliente. Não sintetize sobre dado
que a síntese teria de inventar: esse número viraria meta de CPL, viraria baseline de
julgamento de criativo, e ninguém perceberia por meses.

## 4. Sintetizar — no contexto principal

**Não delegue a agents genéricos de nome de cargo.** Verificado nos arquivos instalados:
`content-marketer`, `data-analyst` e `seo-specialist` estão fixados em `model: haiku`, o
`data-analyst` **não tem acesso à web**, e nenhum define formato de saída. Delegar o ICP
e o cálculo de CPL a eles rebaixa o modelo e tira contexto sem isolar nada.

Aqui, você tem tudo à vista. Leia `$H/verticais/<slug>/conhecimento/*.md` — conhecimento
de domínio é **arquivo**, não agent.

Produza:

- **Modelo de negócio e unit economics.** Avalie a fórmula por script, nunca de cabeça:
  ```bash
  python3 $H/nucleo/scripts/formula.py eval "<formula do vertical.yaml>" --valores '{...}'
  ```
  Grave o resultado **com os inputs usados**.
- **ICP, dores, objeções, ângulos** — respeitando `compliance.md`, que é obrigatório.
- **Metas derivadas:** CPL alvo, CAC máximo, com a conta à vista.
- **Estrutura de conta, verba e o checklist de compliance** aplicado.

`capacidade_atendimento` sempre sai como `[cliente-declarado]`, **nunca** como fato. A
declarada e a real divergem, e a diferença é a causa nº 1 de morte de campanha de seguros.
Só se confirma com lead real.

## 5. Escrever com proveniência estrutural

**O número vive no `01-dossie/economics.json`. A prosa é renderizada dele.**

```json
"premio_medio": {
  "valor": 1200, "origem": "cliente", "fonte": "pergunta A3",
  "data": "2026-08-12", "conta": null
}
```

`origem` ∈ `cliente | cliente-declarado | pesquisa | estimativa | calculado`.
**`estimativa` exige `conta`** com a aritmética explícita.

`dossie-interno.md` tem seção `## Lacunas` **obrigatória e não vazia**. Use a string
literal `NÃO INFORMADO`. Lacuna declarada vale mais que buraco preenchido com chute.

Escreva também `contrato-expectativa.json` com **`status: "proposto"`** e
`natureza: "meta_projetada_nao_garantida"`. Se houver gravação da call de venda, ingira a
proposta dela — o que vale é **o que o cliente ouviu na venda**, não o que você calculou
depois. Promover para `aceito` é ato explícito do Caetano, nunca seu.

## 6. Validar — o gate que impede o PDF

```bash
python3 $H/nucleo/scripts/validar_dossie.py --economics $C/01-dossie/economics.json \
  --dossie $C/01-dossie/dossie-interno.md --vertical $H/verticais/<slug>/vertical.yaml
```

**Exit ≠ 0 → não gere o PDF.** Corrija e rode de novo. Guard rail sem script é
preferência; este tem script.

## 7. Entregar

Renderize `diagnostico.pdf` (Chrome headless), escreva `plano-de-midia.md`, atualize
`CLAUDE.md` e a memória nativa, fase → `dossie-pronto`, registre no diário e commite.

Termine dizendo ao Caetano: o que ficou como lacuna, o que ficou contraditório e **quem
precisa decidir o quê**.

## Nunca

- Escolher entre versões contraditórias. Reporte as duas com a fonte.
- Emitir número sem origem e sem fonte.
- Gerar PDF com a validação reprovada.
- Marcar `contrato-expectativa` como `aceito` por conta própria.
