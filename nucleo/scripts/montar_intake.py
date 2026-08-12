#!/usr/bin/env python3
"""Monta os três artefatos de intake a partir dos YAML de perguntas.

    intake.html      → vira intake.pdf pelo Chrome headless
    roteiro-call.md  → mesmas perguntas em ordem de conversa, + as `so_call`
    whatsapp.txt     → versão copiável

Regras que o script impõe (não são sugestões ao modelo):

- `so_call: true` sai do PDF e entra só no roteiro. Pergunta que é história ou
  julgamento morre em formulário e rende em conversa.
- Pergunta com `pesquisavel: true` cujo id esteja em --respondidas sai do PDF e
  vai para o roteiro como confirmação rápida. Formulário curto é formulário
  respondido.
- Se o total no PDF passar de --teto, falha. Sem isso o teto é decorativo.

Uso:
    montar_intake.py --vertical verticais/seguros --cliente ~/agencia-clientes/planejo-seguros \
                     --nome "PLANEJO SEGUROS" [--respondidas e1,e2] [--marca nucleo/marca]
"""
import argparse
import html
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CSS = """
@page { size: A4; margin: 18mm 16mm 16mm; }
* { box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif;
       color: #1a1a1a; font-size: 10.5pt; line-height: 1.5; margin: 0; }
header { border-bottom: 2.5pt solid %(cor)s; padding-bottom: 4mm; margin-bottom: 7mm; }
h1 { font-size: 19pt; margin: 0 0 1.5mm; letter-spacing: -.01em; }
.sub { color: #666; font-size: 9.5pt; }
.intro { background: #f6f6f4; border-left: 2.5pt solid %(cor)s; padding: 4mm 5mm;
         margin-bottom: 7mm; font-size: 9.5pt; color: #333; }
h2 { font-size: 9.5pt; text-transform: uppercase; letter-spacing: .09em; color: #555;
     border-bottom: 1pt solid #ddd; padding-bottom: 1.5mm; margin: 8mm 0 4mm; }
h2 .n { color: %(cor)s; font-weight: 700; }
.q { margin-bottom: 5mm; page-break-inside: avoid; }
.q .txt { font-weight: 600; margin: 0 0 1mm; }
.q .aj { font-size: 8.5pt; color: #777; margin: 0 0 2mm; font-weight: 400; }
.passos { page-break-before: always; }
.passos h2 { margin-top: 0; }
.passos .intro { background: #f6f6f4; border-left: 2.5pt solid %(cor)s; padding: 4mm 5mm;
                 margin-bottom: 6mm; font-size: 9.5pt; color: #333; }
.passos h3 { font-size: 10pt; margin: 6mm 0 3mm; color: %(cor)s; }
.item { margin-bottom: 3.5mm; page-break-inside: avoid; }
.item .box { display: inline-block; width: 3.2mm; height: 3.2mm; border: .8pt solid #666;
             margin-right: 2.5mm; vertical-align: -0.2mm; }
.item .tx { font-weight: 600; }
.item .pq { font-size: 8.5pt; color: #777; margin: .8mm 0 0 5.7mm; }
.linha { border-bottom: .6pt solid #c4c4c4; height: 6.5mm; }
footer { margin-top: 9mm; padding-top: 3mm; border-top: .6pt solid #ddd;
         font-size: 8pt; color: #999; }
"""



# Marcas de texto gerado por IA. O cliente sente, mesmo sem saber nomear, e
# responde no mesmo registro. Travessão é o mais denunciante em português
# brasileiro informal: gente escreve com vírgula ou ponto.
SLOP = {
    "—": "travessão (use vírgula, ponto ou parênteses)",
    "–": "meia-risca",
    "não é apenas": "construção 'não é apenas X, é Y'",
    "não apenas": "construção 'não apenas X, mas Y'",
    "mais do que nunca": "clichê",
    "no mundo de hoje": "clichê",
    "é importante ressaltar": "encheção",
    "vale ressaltar": "encheção",
    "em suma": "encheção",
    "portanto,": "conectivo de redação escolar",
    "além disso,": "conectivo de redação escolar",
    "por fim,": "conectivo de redação escolar",
}


def checar_slop(caminho, texto):
    achados = []
    baixo = texto.lower()
    for marca, motivo in SLOP.items():
        n = baixo.count(marca.lower())
        if n:
            achados.append(f"  {caminho.name}: {n}x {marca!r} ({motivo})")
    return achados


def carregar_passos(vertical_dir: Path) -> dict:
    base = RAIZ / "proximos-passos.yaml"
    if not base.exists():
        return {}
    passos = yaml.safe_load(base.read_text(encoding="utf-8")) or {}
    extra = vertical_dir / "proximos-passos.yaml"
    if extra.exists():
        d = yaml.safe_load(extra.read_text(encoding="utf-8")) or {}
        passos.setdefault("grupos", []).extend(d.get("grupos", []))
    return passos


def carregar(vertical_dir: Path) -> list[dict]:
    blocos = []
    v = yaml.safe_load((vertical_dir / "vertical.yaml").read_text(encoding="utf-8"))
    for caminho in (RAIZ / "perguntas-base.yaml", vertical_dir / v.get("blocos_intake", "perguntas.yaml")):
        dados = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}
        blocos.extend(dados.get("blocos", []))
    return sorted(blocos, key=lambda b: b.get("ordem", 99))


def render_passos(passos, cor) -> str:
    if not passos:
        return ""
    out = ["<section class='passos'>",
           f"<h2><span class='n'>&#10003;</span> &nbsp;{html.escape(passos['titulo'])}</h2>",
           f"<div class='intro'>{html.escape(' '.join(passos['intro'].split()))}</div>"]
    for grupo in passos.get("grupos", []):
        out.append(f"<h3>{html.escape(grupo['titulo'])}</h3>")
        for item in grupo.get("itens", []):
            out.append("<div class='item'>")
            out.append(f"<span class='box'></span><span class='tx'>{html.escape(item['texto'])}</span>")
            if item.get("porque"):
                out.append(f"<div class='pq'>{html.escape(' '.join(item['porque'].split()))}</div>")
            out.append("</div>")
    out.append("</section>")
    return "\n".join(out)


def render_html(blocos, nome, cor, logo, passos=None) -> str:
    partes = [
        "<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'>",
        f"<style>{CSS % {'cor': cor}}</style></head><body>",
        "<header>",
    ]
    if logo:
        partes.append(f"<img src='{logo}' style='height:11mm;margin-bottom:3mm'>")
    partes += [
        f"<h1>{html.escape(nome)}</h1>",
        f"<div class='sub'>Perguntas para montar a campanha · "
        f"{date.today().strftime('%d/%m/%Y')}</div></header>",
    ]
    n = 0
    for bloco in blocos:
        perguntas = [q for q in bloco.get("perguntas", []) if not q.get("_fora")]
        if not perguntas:
            continue
        partes.append(f"<h2><span class='n'>{bloco['id']}</span> &nbsp;{html.escape(bloco['titulo'])}</h2>")
        for q in perguntas:
            n += 1
            partes.append("<div class='q'>")
            partes.append(f"<p class='txt'>{n}. {html.escape(q['texto'])}</p>")
            if q.get("ajuda"):
                partes.append(f"<p class='aj'>{html.escape(' '.join(q['ajuda'].split()))}</p>")
            partes.append("<div class='linha'></div>")
            if q.get("tipo") in ("texto", "lista"):
                partes.append("<div class='linha'></div>")
            partes.append("</div>")
    partes.append(render_passos(passos, cor))
    partes.append(
        "<footer>Pode pular o que não souber. O que ficar em branco eu trato como ponto em "
        "aberto e a gente resolve depois.</footer></body></html>"
    )
    return "\n".join(partes)


def render_roteiro(blocos, nome) -> str:
    linhas = [
        f"# Roteiro de call · {nome}", "",
        "Mesmas perguntas do PDF, em ordem de conversa. As marcadas **[call]** só existem",
        "aqui, porque são história ou julgamento e morrem em formulário.", "",
        "Grave com o Granola. Não leia como questionário. Pergunte e reperguente.", "",
    ]
    for bloco in blocos:
        perguntas = bloco.get("perguntas", [])
        if not perguntas:
            continue
        linhas += [f"## {bloco['id']} · {bloco['titulo']}", ""]
        for q in perguntas:
            marca = " **[call]**" if q.get("so_call") else ""
            if q.get("_fora") and not q.get("so_call"):
                if q.get("_origem_resposta"):
                    marca = f" *(já respondeu em {q['_origem_resposta']}, só confirmar)*"
                else:
                    marca = " *(a pesquisa já respondeu, só confirmar)*"
            linhas.append(f"- {q['texto']}{marca}")
            if q.get("ajuda"):
                linhas.append(f"  - _{' '.join(q['ajuda'].split())}_")
        linhas.append("")
    return "\n".join(linhas)


def render_whatsapp(blocos, nome, contexto="") -> str:
    """WhatsApp não é PDF. Bloco único de 20 perguntas não é respondido — é ignorado.

    Sai fatiado: uma mensagem por bloco, com separador explícito, para o Caetano
    copiar e colar uma de cada vez e o cliente responder em pedaços.
    """
    def sep(titulo):
        return f"\n{'─' * 12} {titulo} {'─' * 12}\n"

    partes = [sep("MENSAGEM 1 · abertura")]
    partes.append(
        (contexto + "\n\n" if contexto else "")
        + "Montei umas perguntas pra eu entender como vocês vendem hoje, antes "
        "de escrever qualquer anúncio. Assim a campanha sai com a linguagem de "
        "vocês.\n\n"
        "São 20, separadas em blocos. *Pode responder por áudio*, que é melhor e "
        "mais rápido. E pode ir respondendo um bloco por vez, no seu ritmo.\n\n"
        "*Nada aqui é sobre o financeiro de vocês.* Não preciso de faturamento, "
        "margem nem comissão. É sobre o que vocês vendem, pra quem, e por que as "
        "pessoas escolhem vocês.\n\n"
        "Se não souber alguma, pula tranquilo. O que ficar em branco a gente "
        "resolve depois.\n\n"
        "Vou mandando os blocos aqui embaixo."
    )

    n = 0
    m = 1
    for bloco in blocos:
        perguntas = [q for q in bloco.get("perguntas", []) if not q.get("_fora")]
        if not perguntas:
            continue
        m += 1
        partes.append(sep(f"MENSAGEM {m} · {bloco['titulo']}"))
        linhas = [f"*{bloco['titulo']}*", ""]
        for q in perguntas:
            n += 1
            linhas.append(f"{n}. {' '.join(q['texto'].split())}")
        partes.append("\n".join(linhas))

    partes.append(sep(f"MENSAGEM {m + 1} · fechamento"))
    partes.append(
        "É isso. Se preferir, a gente marca 30 minutinhos e eu faço essas "
        "perguntas por chamada. Conversando costuma render bem mais.\n\n"
        "Qualquer dúvida em alguma pergunta é só me chamar."
    )
    return "\n".join(partes) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--vertical", required=True, type=Path)
    p.add_argument("--cliente", required=True, type=Path)
    p.add_argument("--nome", required=True)
    p.add_argument("--respondidas", default="", help="ids respondidos pela PESQUISA de mercado")
    p.add_argument("--respondidas-cliente", default="", help="ids que o PRÓPRIO cliente já respondeu")
    p.add_argument("--fonte-cliente", default="", help="de onde veio (ex.: transcricao-reuniao-2026-08-11)")
    p.add_argument("--marca", type=Path)
    p.add_argument("--teto", type=int, default=20)
    p.add_argument("--contexto", default="", help="primeira linha da abertura, referenciando o combinado")
    args = p.parse_args()

    respondidas = {x.strip() for x in args.respondidas.split(",") if x.strip()}
    pelo_cliente = {x.strip() for x in args.respondidas_cliente.split(",") if x.strip()}
    blocos = carregar(args.vertical)

    # Duas fontes, dois regimes — e a distinção importa:
    #
    # --respondidas          pesquisa de MERCADO. Nunca pode responder por número do
    #                        negócio do cliente. Só corta pergunta `pesquisavel: true`.
    # --respondidas-cliente  o PRÓPRIO cliente já disse, em reunião ou mensagem. Pode
    #                        cortar qualquer pergunta, inclusive número — é a mesma fonte
    #                        que o formulário teria. Exige registrar a origem.
    fora_por_pesquisa, fora_pelo_cliente = [], []
    for bloco in blocos:
        for q in bloco.get("perguntas", []):
            if q.get("so_call"):
                q["_fora"] = True
            elif q["id"] in pelo_cliente:
                q["_fora"] = True
                q["_origem_resposta"] = args.fonte_cliente or "cliente (fonte não informada)"
                fora_pelo_cliente.append(q["id"])
            elif q["id"] in respondidas:
                if not q.get("pesquisavel"):
                    sys.exit(
                        f"ERRO: '{q['id']}' foi marcada como respondida pela PESQUISA, mas tem "
                        "pesquisavel: false.\n"
                        "  Número do negócio do cliente não vem de pesquisa de mercado.\n"
                        "  Se foi o próprio cliente que disse, use --respondidas-cliente."
                    )
                q["_fora"] = True
                fora_por_pesquisa.append(q["id"])

    if fora_pelo_cliente and not args.fonte_cliente:
        sys.exit(
            "ERRO: --respondidas-cliente exige --fonte-cliente.\n"
            "  Sem registrar de onde veio, a resposta vira dado órfão e o dossiê não\n"
            "  consegue marcar a origem depois."
        )

    no_pdf = sum(1 for b in blocos for q in b.get("perguntas", []) if not q.get("_fora"))
    if no_pdf > args.teto:
        sys.exit(f"ERRO: {no_pdf} perguntas no PDF, teto é {args.teto}. Corte antes de gerar.")

    cor = "#1a1a1a"
    logo = None
    marca_ausente = True
    if args.marca and (args.marca / "cores.json").exists():
        cor = json.loads((args.marca / "cores.json").read_text(encoding="utf-8")).get("primaria", cor)
        marca_ausente = False
    if args.marca and (args.marca / "logo.png").exists():
        logo = (args.marca / "logo.png").resolve().as_uri()
        marca_ausente = False

    saida = args.cliente / "00-intake"
    saida.mkdir(parents=True, exist_ok=True)
    passos = carregar_passos(args.vertical)
    (saida / "intake.html").write_text(render_html(blocos, args.nome, cor, logo, passos), encoding="utf-8")
    roteiro = render_roteiro(blocos, args.nome)
    if passos:
        roteiro += "\n## " + passos["titulo"] + "\n\n"
        for g in passos.get("grupos", []):
            roteiro += f"**{g['titulo']}**\n\n"
            for i in g.get("itens", []):
                roteiro += f"- [ ] {i['texto']}\n"
            roteiro += "\n"
    (saida / "roteiro-call.md").write_text(roteiro, encoding="utf-8")
    (saida / "whatsapp.txt").write_text(render_whatsapp(blocos, args.nome, args.contexto), encoding="utf-8")

    slop = []
    for arq in ("intake.html", "roteiro-call.md", "whatsapp.txt"):
        slop += checar_slop(saida / arq, (saida / arq).read_text(encoding="utf-8"))
    if slop:
        print("TEXTO COM CARA DE IA. Corrija antes de mandar ao cliente:\n"
              + "\n".join(slop), file=sys.stderr)
        sys.exit(1)

    pdf_ok = False
    if Path(CHROME).exists():
        r = subprocess.run(
            [CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
             f"--print-to-pdf={saida / 'intake.pdf'}", str(saida / "intake.html")],
            capture_output=True,
        )
        pdf_ok = r.returncode == 0 and (saida / "intake.pdf").exists()

    print(json.dumps({
        "perguntas_pdf": no_pdf,
        "itens_proximos_passos": sum(len(g.get("itens", [])) for g in passos.get("grupos", [])),
        "so_call": sum(1 for b in blocos for q in b.get("perguntas", []) if q.get("so_call")),
        "cortadas_pela_pesquisa": fora_por_pesquisa,
        "cortadas_pelo_cliente": fora_pelo_cliente,
        "fonte_cliente": args.fonte_cliente or None,
        "pdf": str(saida / "intake.pdf") if pdf_ok else None,
        "html": str(saida / "intake.html"),
        "marca_ausente": marca_ausente,
        "aviso": None if pdf_ok else "Chrome falhou ou ausente — use o .html e imprima pelo navegador",
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
