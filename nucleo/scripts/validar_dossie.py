#!/usr/bin/env python3
"""Validador de proveniência. Exit != 0 impede a geração do PDF.

Existe porque a marcação [cliente]/[pesquisa]/[estimativa] escrita em prosa é
auto-declaração: o rótulo sai da mesma passada que gerou o número, então um
número alucinado sai rotulado com a mesma naturalidade. E instrução sem
verificação decai com o comprimento da saída — na primeira página tudo vem
marcado, na quarta não.

Regra: o número vive no economics.json com fonte; a prosa é renderizada dele.
Este script é o que torna a regra executável em vez de preferência.

Uso:
    validar_dossie.py --economics 01-dossie/economics.json \
                      --dossie 01-dossie/dossie-interno.md \
                      --vertical verticais/seguros/vertical.yaml
"""
import argparse
import json
import re
import sys
from pathlib import Path

import yaml

ORIGENS = {"cliente", "cliente-declarado", "pesquisa", "estimativa", "calculado", "plataforma"}
MARCADOR = re.compile(r"\[(cliente|cliente-declarado|pesquisa|estimativa|calculado|plataforma)\]")
# Ignora datas, numeração de item e referências de seção.
NUMERO = re.compile(r"(?<![\w/.-])(?:R\$\s*)?\d[\d.,]*(?:%|\s*(?:mil|k))?(?![\w/.-])")
LINHA_IGNORADA = re.compile(r"^\s*(?:#{1,6}\s|\||-{3,}|\d+\.\s|\[|\!)|^\s*$")


def erro(lista: list[str], msg: str) -> None:
    lista.append(msg)


def validar_economics(caminho: Path, chaves_validas: set[str] | None, falhas: list[str]) -> None:
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    for chave, campo in dados.items():
        if chave.startswith("_"):
            continue
        if not isinstance(campo, dict):
            erro(falhas, f"economics.{chave}: deve ser objeto com valor/origem/fonte, não valor cru")
            continue

        origem = campo.get("origem")
        if origem not in ORIGENS:
            erro(falhas, f"economics.{chave}: origem inválida ou ausente ({origem!r})")
        if campo.get("valor") is not None and not campo.get("fonte"):
            erro(falhas, f"economics.{chave}: tem valor e não tem fonte")
        # A regra que impede estimativa sem conta à vista.
        if origem == "estimativa" and not campo.get("conta"):
            erro(falhas, f"economics.{chave}: origem=estimativa exige 'conta' com a aritmética explícita")
        if chaves_validas is not None and chave not in chaves_validas:
            erro(falhas, f"economics.{chave}: chave não declarada no vertical.yaml")


def validar_prosa(caminho: Path, falhas: list[str]) -> None:
    texto = caminho.read_text(encoding="utf-8")

    if "## Lacunas" not in texto:
        erro(falhas, "dossiê: seção obrigatória '## Lacunas' ausente")
    else:
        corpo = texto.split("## Lacunas", 1)[1].split("\n## ", 1)[0].strip()
        if not corpo:
            erro(falhas, "dossiê: seção 'Lacunas' está vazia. Lacuna é entregável.")

    for n, linha in enumerate(texto.splitlines(), 1):
        if LINHA_IGNORADA.match(linha):
            continue
        for achado in NUMERO.finditer(linha):
            janela = linha[achado.end(): achado.end() + 40]
            if not MARCADOR.search(janela):
                erro(falhas, f"dossiê linha {n}: número {achado.group().strip()!r} sem marcação de origem em até 40 caracteres")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--economics", required=True, type=Path)
    p.add_argument("--dossie", required=True, type=Path)
    p.add_argument("--vertical", type=Path)
    args = p.parse_args()

    falhas: list[str] = []

    chaves_validas = None
    if args.vertical and args.vertical.exists():
        vertical = yaml.safe_load(args.vertical.read_text(encoding="utf-8")) or {}
        declaradas = vertical.get("modelo_receita", {})
        chaves_validas = set(declaradas.get("variaveis_criticas", []) or [])
        sys.path.insert(0, str(Path(__file__).parent))
        from formula import variaveis_livres
        chaves_validas |= set(variaveis_livres(declaradas.get("formula", "0")))
        chaves_validas |= set(vertical.get("campos_extras", []) or [])

    if args.economics.exists():
        validar_economics(args.economics, chaves_validas, falhas)
    else:
        erro(falhas, f"economics.json ausente: {args.economics}")

    if args.dossie.exists():
        validar_prosa(args.dossie, falhas)
    else:
        erro(falhas, f"dossiê ausente: {args.dossie}")

    if falhas:
        print(f"VALIDAÇÃO REPROVOU — {len(falhas)} problema(s). PDF não será gerado.\n")
        for f in falhas:
            print(f"  ✗ {f}")
        sys.exit(1)

    print("Validação de proveniência: OK")
    sys.exit(0)


if __name__ == "__main__":
    main()
