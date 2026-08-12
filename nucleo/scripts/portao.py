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

    # A fórmula de receita é OPCIONAL. O escopo é marketing, não consultoria: pedir
    # margem, comissão e taxa de aprovação a um cliente de R$ 500/mês é invasivo e não
    # é necessário para construir campanha.
    #
    # Mas a proteção contra desincronização continua valendo: SE houver fórmula, toda
    # variável dela precisa estar declarada como crítica ou como opcional. Foi a
    # divergência silenciosa entre fórmula e lista que produziu o bug original.
    receita = vertical["modelo_receita"]
    if "formula" in receita:
        criticas = set(receita.get("variaveis_criticas", []) or [])
        opcionais = set(receita.get("variaveis_opcionais", []) or [])
        orfas = [v for v in variaveis_livres(receita["formula"]) if v not in criticas | opcionais]
        if orfas:
            print(
                "ERRO: variáveis da fórmula não declaradas:\n"
                + "".join(f"  - {v}\n" for v in orfas)
                + "  Toda variável da fórmula precisa estar em variaveis_criticas (o portão\n"
                "  barra sem ela) ou em variaveis_opcionais (bom ter, não bloqueia).",
                file=sys.stderr,
            )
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
    """O que BARRA a síntese. Só o que o trabalho de marketing não faz sem."""
    return sorted(set(vertical["modelo_receita"].get("variaveis_criticas", []) or []))


def desejaveis(vertical: dict) -> list[str]:
    """Bom ter, não bloqueia. Ausência vira lacuna declarada no dossiê."""
    return sorted(set(vertical["modelo_receita"].get("variaveis_opcionais", []) or []))


def carregar_perguntas(base: Path, vertical_dir: Path, vertical: dict) -> list[dict]:
    """Mescla os blocos do núcleo com os da vertical."""
    blocos: list[dict] = []
    for caminho in (base, vertical_dir / vertical.get("blocos_intake", "perguntas.yaml")):
        if caminho.exists():
            dados = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}
            blocos.extend(dados.get("blocos", []))
    return sorted(blocos, key=lambda b: b.get("ordem", 99))


def validar_cobertura(vertical: dict, blocos: list[dict], lista: list[str]) -> None:
    """Toda variável que o portão exige precisa ter uma pergunta que a preencha.

    Sem esta checagem, o portão barraria por um dado que nenhuma pergunta pede — e o
    cliente nunca teria como respondê-lo. O fluxo travaria para sempre, sem que nada
    no sistema indicasse o motivo.
    """
    preenchidas = {
        p["preenche"]
        for bloco in blocos
        for p in bloco.get("perguntas", [])
        if p.get("preenche")
    }
    descobertas = [v for v in lista if v not in preenchidas]
    if descobertas:
        print(
            "ERRO: variáveis exigidas pelo portão que nenhuma pergunta preenche:\n"
            + "".join(f"  - {v}\n" for v in descobertas)
            + "  O portão barraria por dado que o cliente nunca teria como responder.\n"
            "  Corrija: acrescente a pergunta com 'preenche: <variavel>', ou remova a\n"
            "  variável da fórmula / de variaveis_criticas.",
            file=sys.stderr,
        )
        sys.exit(1)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--vertical", required=True, type=Path)
    p.add_argument("--respostas", type=Path, help="JSON normalizado pelo intake-parser")
    p.add_argument("--so-validar-contrato", action="store_true")
    args = p.parse_args()

    vertical = carregar_vertical(args.vertical)
    lista = exigidas(vertical)

    base = Path(__file__).resolve().parent.parent / "perguntas-base.yaml"
    blocos = carregar_perguntas(base, args.vertical.parent, vertical)
    validar_cobertura(vertical, blocos, lista)

    if args.so_validar_contrato:
        todas = [q for b in blocos for q in b.get("perguntas", [])]
        no_pdf = [q for q in todas if not q.get("so_call")]
        total = len(no_pdf)
        print(json.dumps(
            {
                "vertical": vertical["slug"],
                "exigidas": lista,
                "desejaveis": desejaveis(vertical),
                "blocos": [b["id"] for b in blocos],
                "perguntas_pdf": total,
                "perguntas_so_call": len(todas) - total,
                "pesquisaveis": sum(1 for q in no_pdf if q.get("pesquisavel")),
                "aviso_teto": None if total <= 20 else f"{total} perguntas — acima do teto de 20; a pesquisa precisa cortar pelo menos {total - 20}",
            },
            ensure_ascii=False, indent=2,
        ))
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
