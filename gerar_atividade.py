#!/usr/bin/env python3
"""Gera assets/atividade.svg com o calendário de contribuições do GitHub.

Usa só a biblioteca padrão. Lê o calendário público do perfil
(https://github.com/users/<usuario>/contributions) e desenha o gráfico
com a paleta do README. Roda localmente ou pelo GitHub Actions.
"""
import datetime as dt
import html
import os
import re
import urllib.request

USUARIO = os.environ.get("GITHUB_USER", "rafaelsat0")
SAIDA = os.environ.get("SAIDA", "assets/atividade.svg")

CORES = ["#1b2321", "#174D38", "#23785a", "#3d9f76", "#7fd0a8"]  # nível 0..4
MESES = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]


def baixar(usuario):
    req = urllib.request.Request(
        f"https://github.com/users/{usuario}/contributions",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def ler_calendario(pagina):
    contagens = {}
    for cid, texto in re.findall(
        r'for="(contribution-day-component-\d+-\d+)"[^>]*>\s*([^<]+?)\s*</tool-tip>', pagina
    ):
        m = re.match(r"(\d+)\s+contribution", texto)
        contagens[cid] = int(m.group(1)) if m else 0

    dias = []
    for tag in re.findall(r"<td\b[^>]*ContributionCalendar-day[^>]*>", pagina):
        d = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        n = re.search(r'data-level="(\d)"', tag)
        i = re.search(r'id="(contribution-day-component-\d+-\d+)"', tag)
        if d and n:
            dias.append((dt.date.fromisoformat(d.group(1)), int(n.group(1)), contagens.get(i.group(1), 0) if i else 0))
    if not dias:
        raise SystemExit("Não encontrei o calendário de contribuições (o HTML do GitHub mudou?).")
    return sorted(dias)


def desenhar(dias):
    total = sum(c for _, _, c in dias)
    primeiro = dias[0][0]
    inicio = primeiro - dt.timedelta(days=(primeiro.weekday() + 1) % 7)  # domingo
    semanas = (dias[-1][0] - inicio).days // 7 + 1

    W, X0, XF, Y0 = 1100, 64, 1066, 92
    passo = min(18, (XF - X0) / semanas)
    cel = round(passo * 0.78)
    H = Y0 + 7 * passo + 62

    partes = []
    # rótulos dos meses
    ultimo_x, ultimo_mes = -999, None
    for col in range(semanas):
        dia = inicio + dt.timedelta(days=col * 7)
        if dia.month != ultimo_mes:
            x = X0 + col * passo
            if x - ultimo_x >= 44:
                partes.append(f'<text x="{x:.1f}" y="{Y0 - 10}" fill="#777f7c" font-size="11" letter-spacing="1">{MESES[dia.month - 1]}</text>')
                ultimo_x = x
            ultimo_mes = dia.month
    # dias da semana
    for linha, nome in ((1, "SEG"), (3, "QUA"), (5, "SEX")):
        partes.append(f'<text x="34" y="{Y0 + linha * passo + cel - 2:.1f}" fill="#777f7c" font-size="10" letter-spacing="1">{nome}</text>')
    # células
    for data, nivel, _ in dias:
        offset = (data - inicio).days
        col, linha = divmod(offset, 7)
        partes.append(f'<rect x="{X0 + col * passo:.1f}" y="{Y0 + linha * passo:.1f}" width="{cel}" height="{cel}" rx="3" fill="{CORES[nivel]}"/>')
    # legenda
    ly = Y0 + 7 * passo + 22
    legenda_x = XF - (5 * (cel + 4)) - 52 - 16
    partes.append(f'<text x="{legenda_x:.1f}" y="{ly + cel - 2:.1f}" fill="#777f7c" font-size="11" letter-spacing="1" text-anchor="end">MENOS</text>')
    for k, cor in enumerate(CORES):
        partes.append(f'<rect x="{legenda_x + 10 + k * (cel + 4):.1f}" y="{ly:.1f}" width="{cel}" height="{cel}" rx="3" fill="{cor}"/>')
    partes.append(f'<text x="{legenda_x + 10 + 5 * (cel + 4) + 6:.1f}" y="{ly + cel - 2:.1f}" fill="#777f7c" font-size="11" letter-spacing="1">MAIS</text>')

    atualizado = dt.datetime.now(dt.timezone.utc).strftime("%d/%m/%Y")
    titulo = f"{total} CONTRIBUIÇÕES NO ÚLTIMO ANO"
    corpo = "\n    ".join(partes)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H:.0f}" viewBox="0 0 {W} {H:.0f}">
  <defs>
    <linearGradient id="panel" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#121a18"/>
      <stop offset="1" stop-color="#101317"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2:.0f}" rx="16" fill="url(#panel)" stroke="#343b3a" stroke-width="2"/>
  <rect x="1" y="1" width="8" height="{H - 2:.0f}" rx="4" fill="#174D38"/>
  <g font-family="Arial, Helvetica, sans-serif">
    <text x="34" y="43" fill="#83b99c" font-size="17" font-weight="700" letter-spacing="2">{html.escape(titulo)}</text>
    <text x="1065" y="43" fill="#777f7c" font-size="12" text-anchor="end" letter-spacing="2">ATUALIZADO EM {atualizado}</text>
    {corpo}
  </g>
</svg>
'''


if __name__ == "__main__":
    dias = ler_calendario(baixar(USUARIO))
    os.makedirs(os.path.dirname(SAIDA) or ".", exist_ok=True)
    with open(SAIDA, "w", encoding="utf-8") as f:
        f.write(desenhar(dias))
    print(f"{SAIDA} gerado: {len(dias)} dias, {sum(c for _, _, c in dias)} contribuições")
