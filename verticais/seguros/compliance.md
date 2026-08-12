# Compliance — publicidade de seguros no Brasil

Arquivo obrigatório do contrato de vertical. Carregado em **toda** geração de copy e
aplicado como checklist do plano de mídia.

Isto é **alerta operacional, não parecer jurídico.** Nada aqui substitui advogado, e a
redação vigente das normas citadas precisa ser verificada antes de subir campanha.

---

## 1. Proibições absolutas

Nenhuma peça sai com:

| Proibido | Motivo |
|---|---|
| "garantido", "aprovação garantida", "aprovação imediata" | promessa que a seguradora, não a corretora, decide |
| Preço sem "a partir de" e sem a condição que o produz | CDC art. 30 — a oferta **vincula**. O preço anunciado obriga |
| **Exploração de medo, tragédia, morte ou desamparo** | CDC art. 37 §2º — publicidade abusiva |
| **Testemunho fabricado** | ver §2, é o risco mais provável neste ambiente |
| "cobertura total", "cobre tudo" | nenhuma apólice cobre tudo; há exclusões sempre |
| Comparação direta com seguradora nomeada | risco de concorrência desleal |
| Prazo de indenização ou sinistro sem base na apólice | vincula e a corretora não controla |

### Sobre exploração de medo

Uma versão anterior desta spec usava *"medo de ficar desassistido"* como exemplo de
ângulo criativo. Foi removida. A fronteira prática:

- **Aceitável:** apresentar consequência factual e verificável ("sem seguro, o custo médio
  de um reparo X é R$ Y" — com fonte).
- **Abusivo:** encenar tragédia, usar imagem de família em desespero, sugerir culpa por
  não contratar, criar urgência artificial sobre risco de morte ou doença.

## 2. Testemunho sintético — proibição explícita

O ambiente tem ferramentas de geração de vídeo UGC e talking-head. **Nunca gerar pessoa
sintética apresentada como cliente real.**

Um avatar dizendo "economizei 40% no meu seguro" é **testemunho fabricado** — publicidade
enganosa sem defesa possível, e a exposição recai sobre a corretora, que é o ente
regulado.

Permitido: apresentador claramente identificado como institucional, ator declarado, ou
depoimento **real** com autorização de uso de imagem por escrito e o resultado sendo
verdadeiro e verificável.

## 3. Bloco de identificação obrigatório

Material publicitário de produto de seguro exige identificação. Campos que a peça ou a
landing page precisa carregar:

- Razão social e **registro SUSEP do corretor**
- **Seguradora** emissora do produto
- **Número do processo SUSEP** do produto anunciado
- Aviso de que a contratação está sujeita a análise e às condições gerais da apólice

> **Verificar antes de subir campanha:** a exigência formal e a redação vêm da Circular
> SUSEP 621/2021 e correlatas. O harness **não afirma a regra vigente** — ele exige que o
> campo exista e esteja preenchido pela corretora.

## 4. Aprovação antes de publicar

Toda peça é aprovada **por escrito pela corretora** antes de ir ao ar. Ela é o anunciante
e o ente regulado; a agência não pode aprovar em nome dela.

O registro fica em `manifest.json`, campos `aprovado_por` e `aprovado_em`. Sem registro
datado, é palavra contra palavra — e o cliente ganha.

## 5. Política de plataforma

Seguro cai na categoria de **serviços financeiros** da Meta.

- Verificação de negócio costuma ser **pré-requisito** e é fila: abrir cedo, nunca na
  véspera do lançamento.
- Público de seguro **saúde** ou **vida** pode esbarrar em restrição de dado sensível,
  o que muda a arquitetura de tracking (pixel/CAPI).
- Click-to-WhatsApp é o padrão do setor. Disparo fora de template aprovado, ou em número
  pessoal, derruba o número — e o número costuma ser o comercial da corretora.

> **Verificar antes de prometer data de lançamento:** se a política vigente da Meta ou do
> Google Ads exige comprovação de habilitação SUSEP para anunciar seguro no Brasil. Se
> exigir, é bloqueante e leva dias.

## 6. Checklist aplicado ao plano de mídia

- [ ] Nenhuma proibição do §1 presente em nenhuma peça
- [ ] Nenhum testemunho sintético (§2)
- [ ] Bloco de identificação presente na peça ou na landing (§3)
- [ ] Toda peça no ar tem `aprovado_por` e `aprovado_em` preenchidos (§4)
- [ ] Verificação de negócio na Meta iniciada ou concluída (§5)
- [ ] Se WhatsApp: número comercial, template aprovado
- [ ] Os dois pontos marcados "verificar" acima foram checados nesta campanha
