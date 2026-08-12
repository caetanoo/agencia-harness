#!/usr/bin/env python3
"""Extrai variáveis livres de uma fórmula e a avalia deterministicamente.

Existe por causa do defeito central da v2 da spec: `variaveis_criticas` era uma
lista escrita à mão que desincronizou da fórmula. `taxa_renovacao` estava na
fórmula e fora da lista, então o portão aprovava, a síntese precisava do valor e
o inventava — e esse número virava meta de CPL e baseline de julgamento de
criativo.

Lista escrita à mão desincroniza. Lista derivada, não.

Uso:
    formula.py vars   "premio * pct * (1 + renov)"
    formula.py eval   "premio * pct" --valores '{"premio": 1200, "pct": 0.2}'
"""
import argparse
import ast
import json
import sys

# Só o necessário para aritmética. Nada de chamada de função, atributo ou índice.
NOS_PERMITIDOS = (
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Name, ast.Load,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub, ast.UAdd, ast.Mod,
)


def _arvore(formula: str) -> ast.Expression:
    try:
        arvore = ast.parse(formula, mode="eval")
    except SyntaxError as erro:
        sys.exit(f"ERRO: fórmula não é uma expressão válida: {erro}")
    for no in ast.walk(arvore):
        if not isinstance(no, NOS_PERMITIDOS):
            sys.exit(
                f"ERRO: construção não permitida na fórmula: {type(no).__name__}. "
                "Fórmula aceita apenas aritmética sobre variáveis."
            )
    return arvore


def variaveis_livres(formula: str) -> list[str]:
    """As variáveis que a fórmula exige. É esta lista que o portão usa."""
    return sorted({no.id for no in ast.walk(_arvore(formula)) if isinstance(no, ast.Name)})


def avaliar(formula: str, valores: dict) -> dict:
    exigidas = variaveis_livres(formula)
    faltando = [v for v in exigidas if v not in valores or valores[v] is None]
    if faltando:
        sys.exit(f"ERRO: faltam variáveis para avaliar a fórmula: {', '.join(faltando)}")

    nao_numericas = [v for v in exigidas if not isinstance(valores[v], (int, float))]
    if nao_numericas:
        sys.exit(f"ERRO: variáveis não numéricas: {', '.join(nao_numericas)}")

    try:
        resultado = eval(  # noqa: S307 - AST validado acima; sem builtins nem funções
            compile(_arvore(formula), "<formula>", "eval"),
            {"__builtins__": {}},
            {v: valores[v] for v in exigidas},
        )
    except ZeroDivisionError:
        sys.exit("ERRO: divisão por zero ao avaliar a fórmula")

    # Grava os inputs junto do resultado: sem isso não há como auditar o número depois.
    return {
        "formula": formula,
        "inputs": {v: valores[v] for v in exigidas},
        "resultado": round(float(resultado), 4),
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("acao", choices=["vars", "eval"])
    p.add_argument("formula")
    p.add_argument("--valores", default="{}", help="JSON com os valores das variáveis")
    args = p.parse_args()

    if args.acao == "vars":
        print(json.dumps(variaveis_livres(args.formula), ensure_ascii=False))
        return

    try:
        valores = json.loads(args.valores)
    except json.JSONDecodeError as erro:
        sys.exit(f"ERRO: --valores não é JSON válido: {erro}")
    print(json.dumps(avaliar(args.formula, valores), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
