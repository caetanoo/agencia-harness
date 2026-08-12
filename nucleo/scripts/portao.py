#!/usr/bin/env python3
"""Portão de qualidade: barra a síntese quando falta dado que ela precisaria inventar.

As variáveis exigidas são DERIVADAS:

    exigidas = variaveis_livres(vertical.formula) ∪ vertical.variaveis_criticas

O primeiro termo é o que corrige o defeito da v2. O segundo permite exigir dado
que não entra na fórmula mas sem o qual o plano de mídia não se sustenta (por
exemplo capacidade de atendimento).

Uso:
    portao.py --vertical verticais/seguros/vertical.yaml --respostas parsed.json
    portao.py --vertical verticais/seguros/vertical.yaml --so-validar-contrato

Saída: exit 0 se pode seguir; exit 2 se falta dado; exit 1 se o contrato da
vertical está incompleto (falha cedo, antes de criar qualquer coisa).
"""
import argparse
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
from formula import variaveis_livres  # noqa: E402

CAMPOS_OBRIGATORIOS = ["slug", "nome", "modelo_receita", "compliance", "conhecimento"]


def carregar_vertical(caminho: Path) -> dict:
    """Valida o contrato da vertical. Falha cedo e nomeia o que falta."""
    if not caminho.exists():
        print(f"ERRO: vertical não encontrada: {caminho}", file=sys.stderr)
        sys.exit(1)

    vertical = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}

    faltando = [c for c in CAMPOS_OBRIGATORIOS if c not in vertical]
    if faltando:
        print(
            "ERRO: contrato da vertical incompleto.\n"
            f"  arquivo: {caminho}\n"
            f"  campos ausentes: {', '.join(faltando)}\n"
            "  ver verticais/CONTRATO.md",
            file=sys.stderr,
        )
        sys.exit(1)

    receita = vertical["modelo_receita"]
    if "formula" not in receita:
        print("ERRO: modelo_receita.formula ausente", file=sys.stderr)
        sys.exit(1)

    compliance = Path(caminho).parent / vertical["compliance"]
    if not compliance.exists():
        print(
            f"ERRO: compliance obrigatório e ausente: {compliance}\n"
            "  Nenhuma vertical roda sem regra de publicidade declarada.",
            file=sys.stderr,
        )
        sys.exit(1)

    return vertical


def exigidas(vertical: dict) -> list[str]:
    formula = vertical["modelo_receita"]["formula"]
    extras = vertical["modelo_receita"].get("variaveis_criticas", []) or []
    return sorted(set(variaveis_livres(formula)) | set(extras))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--vertical", required=True, type=Path)
    p.add_argument("--respostas", type=Path, help="JSON normalizado pelo intake-parser")
    p.add_argument("--so-validar-contrato", action="store_true")
    args = p.parse_args()

    vertical = carregar_vertical(args.vertical)
    lista = exigidas(vertical)

    if args.so_validar_contrato:
        print(json.dumps({"vertical": vertical["slug"], "exigidas": lista}, ensure_ascii=False))
        sys.exit(0)

    if not args.respostas or not args.respostas.exists():
        print("ERRO: --respostas ausente", file=sys.stderr)
        sys.exit(2)

    respostas = json.loads(args.respostas.read_text(encoding="utf-8"))
    campos = respostas.get("campos", {})

    ausentes, contraditorios = [], []
    for var in lista:
        campo = campos.get(var)
        if campo is None or campo.get("status") in (None, "ausente"):
            ausentes.append(var)
        elif campo.get("status") == "contradicao":
            contraditorios.append(var)

    if ausentes or contraditorios:
        print("PORTÃO BARROU — a síntese não roda sobre dado que ela teria de inventar.\n")
        if ausentes:
            print("Faltando (pergunte ao cliente):")
            for v in ausentes:
                print(f"  - {v}")
        if contraditorios:
            print("\nContraditório (você decide, não o modelo):")
            for v in contraditorios:
                versoes = campos[v].get("versoes", [])
                print(f"  - {v}: " + " | ".join(f"{x.get('valor')} ({x.get('fonte')})" for x in versoes))
        sys.exit(2)

    print(json.dumps({"ok": True, "exigidas": lista}, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    main()
