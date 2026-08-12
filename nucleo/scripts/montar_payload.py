#!/usr/bin/env python3
"""Monta o payload dos agents cegos projetando apenas os campos permitidos.

Existe porque isolamento mediado por modelo não é isolamento. Se quem decide o
que passar para o agent cego é o mesmo modelo já contaminado pela pesquisa, a
cegueira é decoração. Aqui a projeção é determinística: o modelo nunca escolhe.

Combina com `tools: []` no frontmatter do agent. Contexto isolado sem restrição
de ferramenta não é isolamento — subagente não herda a conversa, mas herda
ferramentas, e o arquivo proibido está a um Read de distância.

Uso:
    montar_payload.py --perfil intake-parser --entrada respostas.json
    montar_payload.py --perfil critico-performance --entrada manifest.json --metricas m.json
"""
import argparse
import json
import sys
from pathlib import Path

# Lista branca. O que não está aqui não chega ao agent cego.
PERFIS = {
    "intake-parser": {
        "permitido": ["perguntas", "respostas_cruas"],
        "cego_para": ["pesquisa-desk.md", "benchmarks", "concorrentes", "demanda"],
    },
    "critico-performance": {
        "permitido": ["id", "angulo", "hipotese", "esperado", "realizado"],
        "cego_para": ["DIARIO.md", "justificativa", "narrativa", "esforco"],
    },
}

# Se algum destes aparecer no payload, houve vazamento e o script falha.
CANARIOS = ["CANARIO-DESK", "CANARIO-DIARIO"]


def projetar(perfil: str, dados: dict) -> dict:
    permitido = PERFIS[perfil]["permitido"]
    if perfil == "critico-performance" and isinstance(dados.get("criativos"), list):
        return {"criativos": [{k: c.get(k) for k in permitido} for c in dados["criativos"]]}
    return {k: dados[k] for k in permitido if k in dados}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--perfil", required=True, choices=sorted(PERFIS))
    p.add_argument("--entrada", required=True, type=Path)
    p.add_argument("--saida", type=Path)
    args = p.parse_args()

    dados = json.loads(args.entrada.read_text(encoding="utf-8"))
    payload = projetar(args.perfil, dados)
    texto = json.dumps(payload, ensure_ascii=False, indent=2)

    # Verificação de vazamento no próprio ponto de saída.
    for canario in CANARIOS:
        if canario in texto:
            print(
                f"ERRO: canário {canario} presente no payload de {args.perfil}.\n"
                "  O isolamento vazou. Nada é enviado ao agent.",
                file=sys.stderr,
            )
            sys.exit(1)

    if args.saida:
        args.saida.write_text(texto, encoding="utf-8")
        print(f"payload de {args.perfil}: {args.saida} ({len(texto)} caracteres)")
    else:
        print(texto)


if __name__ == "__main__":
    main()
