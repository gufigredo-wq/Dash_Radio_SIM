"""Flashview mensal do EasyMedia (Rádio Flashview · uso interno).

Planilha que vem do EasyMedia4: título "Radio Flashview - Uso Interno", filtros (GRANDE SALVADOR, SEXO AMBOS, TODOS OS DIAS,
OPM#, 05:00 às 05:00) e uma tabela com a linha de cabeçalho "Agrupamento | SAL - JAN/2026 | SAL - FEV/2026 | …" e uma linha
por emissora ou total ("SAL - PIATA FM/WEB", "SAL - TOTAL FM"…). Os valores são OPM#; "NA" = sem dado; "#6.187" = amostra
pequena (vale o número, com aviso).

O flashview é um número MENSAL de uso interno: o dado oficial continua sendo o recall trimestral (bancos).
"""
import numpy as np
import pandas as pd

import modelos as M

VERSAO_MODULO = "02/12/2026"
COLUNAS = ["emissora", "mes", "opm", "amostra_baixa", "origem"]
MESES = {m: i + 1 for i, m in enumerate("JAN FEV MAR ABR MAI JUN JUL AGO SET OUT NOV DEZ".split())}


def _mes(txt):
    """'SAL - JAN/2026' -> 2026-01-01 (None se não for um mês)."""
    import re
    m = re.search(r"([A-ZÇ]{3})\s*/\s*(\d{4})", str(txt or "").upper())
    if not m or m[1] not in MESES:
        return None
    return pd.Timestamp(int(m[2]), MESES[m[1]], 1)


def eh_flashview(arq):
    """Reconhece a planilha pelo título ou pela linha de cabeçalho com meses (sem "A" de trimestre)."""
    try:
        import openpyxl
        wb = openpyxl.load_workbook(arq, read_only=True, data_only=True)
        ws = wb.worksheets[0]
        for r in ws.iter_rows(min_row=1, max_row=30, values_only=True):
            a = str(r[0] or "").upper()
            if "FLASHVIEW" in a:
                return True
            if a.strip() == "AGRUPAMENTO" and sum(_mes(c) is not None for c in r[1:]) >= 1 and \
                    not any(" A " in str(c or "").upper() for c in r[1:]):
                return True
        return False
    except Exception:
        return False
    finally:
        try:
            arq.seek(0)
        except Exception:
            pass


def ler(arq, origem=None):
    """Lê a exportação do flashview. Devolve uma linha por emissora e mês (formato longo)."""
    import openpyxl
    wb = openpyxl.load_workbook(arq, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    linhas = [list(r) for r in ws.iter_rows(values_only=True)]
    cab = next((i for i, r in enumerate(linhas) if str(r[0] or "").strip().upper() == "AGRUPAMENTO"), None)
    if cab is None:
        raise ValueError("Não encontrei a linha \"Agrupamento\" com os meses (SAL - JAN/2026, SAL - FEV/2026…).")
    meses = [_mes(c) for c in linhas[cab][1:]]
    if not any(meses):
        raise ValueError("A linha \"Agrupamento\" não tem meses no formato SAL - MMM/AAAA.")
    recs = []
    for r in linhas[cab + 1:]:
        a = str(r[0] or "").strip()
        if not a.upper().startswith(("SAL -", "SAL-")):
            if a.upper().startswith(("FONTE", "DADOS ANAL")):
                break
            continue
        nome = M.nome_emissora(a)
        if not nome:
            continue
        for m, c in zip(meses, r[1:]):
            if m is None:
                continue
            v, baixa = M._valor(c)
            if v is None:
                continue
            recs.append(dict(emissora=nome, mes=m, opm=v, amostra_baixa=bool(baixa), origem=origem or __import__("os").path.basename(str(getattr(arq, "name", "")))))
    if not recs:
        raise ValueError("A planilha não tem nenhum valor de OPM# por emissora.")
    return pd.DataFrame(recs, columns=COLUNAS)


def mesclar(base, novo):
    """O envio novo prevalece (mesma emissora e mês). Devolve (base mesclada, nº de linhas novas, nº substituídas)."""
    if base is None or base.empty:
        return novo.reset_index(drop=True), len(novo), 0
    chave = lambda d: d["emissora"].astype(str) + "|" + pd.to_datetime(d["mes"]).dt.strftime("%Y-%m")   # noqa: E731
    k_b, k_n = chave(base), chave(novo)
    subst = int(k_b.isin(set(k_n)).sum())
    junta = pd.concat([base[~k_b.isin(set(k_n))], novo], ignore_index=True)
    return junta.sort_values(["emissora", "mes"]).reset_index(drop=True), len(novo) - subst, subst


def ficticio(movel, ano=None, semente=7):
    """Flashview FICTÍCIO para a demonstração, coerente com os bancos fictícios: o mês oscila em torno do trimestre
    móvel que termina nele (o mensal é mais instável), com alguns "NA" e "#" para testar os avisos."""
    d = movel[["emissora", "fim", "opm"]].dropna()
    if d.empty:
        return pd.DataFrame(columns=COLUNAS)
    ult = pd.Timestamp(d["fim"].max())
    ano = ano or ult.year
    rng = np.random.default_rng(semente)
    recs = []
    for e, g in d.groupby("emissora"):
        s = g.set_index("fim")["opm"].sort_index()
        s = s[s.index.year == ano]
        for k, (m, v) in enumerate(s.items()):
            ruido = rng.normal(0, .07 if v > 8000 else .11)
            x = max(v * (1 + ruido), 50)
            if e.startswith("Total"):
                x = v * (1 + rng.normal(0, .025))
            if not e.startswith("Total") and v < 6000 and rng.random() < .12:     # mês sem dado ("NA")
                continue
            baixa = (not e.startswith("Total")) and x < 2500
            recs.append(dict(emissora=e, mes=pd.Timestamp(m), opm=round(x), amostra_baixa=baixa, origem="demonstração"))
    return pd.DataFrame(recs, columns=COLUNAS)


def modelo_xlsx():
    """Planilha modelo no mesmo layout da exportação do EasyMedia (para testar o envio)."""
    import io
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pesquisa 1"
    for t in ["Radio Flashview - Uso Interno", "", "EasyMedia4"]:
        ws.append([t])
    for t in ["GRANDE SALVADOR", "SAL - SEXO AMBOS", "TODOS OS DIAS", "OPM#", "DAS 05:00 AS 05:00 BL.24H"]:
        ws.append([None, t])
    ws.append(["Agrupamento", "SAL - JAN/2026", "SAL - FEV/2026", "SAL - MAR/2026"])
    ws.append(["SAL - TOTAL EMISSORAS", 220868, 216423, 209774])
    ws.append(["SAL - GFM 90.1 FM/WEB", 38077, 28446, 28012])
    ws.append(["SAL - BAHIA FM/WEB", 19843, 23271, 18884])
    ws.append(["SAL - BAND FM/WEB", "NA", "#6.187", "#6.864"])
    ws.append(["Fonte: IBOPE EasyMedia4"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
