# Compliance — publicidade de crédito no Brasil

Obrigatório do contrato de vertical. Carregado em toda geração de copy.
**Alerta operacional, não parecer jurídico.** Verificar a redação vigente das normas.

## 1. Proibições absolutas

| Proibido | Motivo |
|---|---|
| Taxa de juros divulgada sem o **CET** (Custo Efetivo Total) | anunciar só a taxa nominal esconde o custo real |
| "Sem consulta ao SPC/Serasa", "aprovação garantida", "dinheiro na hora" | quem aprova é o banco; a promessa não é da corretora |
| "Crédito liberado" / valor específico como se já concedido | CDC art. 30 — a oferta vincula |
| Cobrança de qualquer valor antecipado ao cliente | é o padrão do golpe de falso empréstimo; anúncio que sugira isso queima a marca |
| **Testemunho fabricado** (avatar sintético como cliente real) | publicidade enganosa; ver §2 |
| Exploração de desespero financeiro, endividamento ou urgência artificial | CDC art. 37 §2º — publicidade abusiva |
| Uso de marca de banco parceiro sem autorização escrita | o parceiro é quem autoriza |

## 2. Testemunho sintético — proibição explícita

O ambiente tem ferramentas de vídeo UGC e talking-head. **Nunca gerar pessoa sintética
apresentada como cliente real.** Um avatar dizendo "consegui R$ 200 mil em 3 dias" é
testemunho fabricado — enganoso e sem defesa. Público endividado é público vulnerável, o
que agrava.

Permitido: apresentador identificado como institucional, ator declarado, ou depoimento
real com autorização escrita de uso de imagem e resultado verdadeiro.

## 3. Identificação obrigatória

Material de crédito precisa carregar:

- Razão social e CNPJ do correspondente
- **Instituição financeira** que concede o crédito
- **CET** e prazo, sempre que houver menção a taxa, parcela ou valor
- Que a concessão está sujeita a análise e aprovação

> **Verificar antes de subir campanha:** exigências vigentes de publicidade de crédito por
> correspondente bancário (Resolução CMN 4.935/2021 e correlatas) e as regras de
> transparência de custo. O harness exige o campo; não afirma a redação da norma.

## 4. Aprovação antes de publicar

Toda peça aprovada **por escrito pelo cliente** antes de ir ao ar. Registro em
`manifest.json`: `aprovado_por` e `aprovado_em`.

## 5. Plataforma

Crédito cai em **serviços financeiros** na Meta. Verificação de negócio costuma ser
pré-requisito e é **fila** — abrir cedo.

**Base de clientes existente:** subir lista de contatos para público personalizado exige
base legal e consentimento documentado. Base de clientes de banco parceiro **não** é da
corretora para esse uso. Verificar antes, não depois.

## 6. Checklist do plano de mídia

- [ ] Nenhuma proibição do §1 em nenhuma peça
- [ ] Nenhum testemunho sintético
- [ ] Identificação e CET presentes onde há menção a valor ou taxa
- [ ] `aprovado_por` e `aprovado_em` preenchidos em toda peça no ar
- [ ] Verificação de negócio na plataforma iniciada
- [ ] Se houver upload de base: consentimento documentado e titularidade confirmada
