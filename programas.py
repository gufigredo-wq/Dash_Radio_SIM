"""Programas das rádios da Rede Bahia (Bahia FM e GFM 90.1): audiência por programa, ranking do horário e flashview mensal.

A grade (programa, dias e horário) segue as planilhas "Análise dos Programas" do EasyMedia4 (Bahia FM e GFM 90,1).
Na DEMONSTRAÇÃO, todos os números são FICTÍCIOS, gerados a partir da ordem de grandeza dessas planilhas.

Tabelas (formato longo):
- ranking:  emissora_dona, programa, dias, horario, fim (banco), emissora, opm      (todas as emissoras no horário)
- flash:    emissora_dona, programa, dias, horario, mes, emissora, opm              (flashview mensal no horário)
- perfil:   emissora_dona, programa, dias, horario, AB, C, DE                        (classe social, %)
"""
import numpy as np
import pandas as pd

VERSAO_MODULO = "02/12/2026"

# dias que contam como "semana" e como "fim de semana" (uma grade com dias mistos fica onde tem mais dias)
SEMANA = ["SEG A SEX", "SEG A SÁB", "TODOS OS DIAS", "DOM A QUIN", "SEGUNDA", "TERÇA", "QUARTA", "QUINTA", "SEXTA"]
FIM_DE_SEMANA = ["SÁB E DOM", "SÁBADO", "DOMINGO", "SEX E SÁB"]
ROTULO_DIAS = {"SEG A SEX": "seg a sex", "SEG A SÁB": "seg a sáb", "TODOS OS DIAS": "todos os dias", "DOM A QUIN": "dom a qui",
               "SÁB E DOM": "sáb e dom", "SÁBADO": "sábado", "DOMINGO": "domingo", "SEX E SÁB": "sex e sáb"}

# grade das planilhas: (programa, dias, horário, OPM# de referência, % classe AB, C, DE). O OPM# é só a ordem de grandeza
# usada para criar os números fictícios.
GRADE = {
    "Bahia FM": [
        ("Minha Fé", "SEG A SEX", "05h–06h", 8700, 63, 23, 14),
        ("Manhã Total", "SEG A SEX", "06h–07h", 21800, 56, 31, 13),
        ("Resenha das 7", "SEG A SEX", "07h–08h", 33900, 64, 25, 11),
        ("Manhã Total", "SEG A SEX", "08h–09h", 30700, 51, 35, 14),
        ("Ligação 88", "SEG A SEX", "09h–12h", 34500, 47, 38, 15),
        ("Fuzuê", "SEG A SEX", "12h–13h", 24700, 56, 32, 12),
        ("Sucessos BAFM", "SEG A SEX", "13h–15h", 24000, 55, 33, 12),
        ("Tarde Legal", "SEG A SEX", "15h–18h", 21500, 55, 31, 14),
        ("Boa Noite Bahia", "SEG A SEX", "18h–19h", 16200, 47, 41, 12),
        ("Nosso Babá", "SEG A SEX", "19h–20h", 16100, 53, 31, 16),
        ("Toque Coração", "DOM A QUIN", "21h–00h", 7300, 59, 30, 11),
        ("Clube da Madrugada", "SEG A SEX", "00h–05h", 1600, 54, 45, 1),
        ("O Poder da Minha Fé", "DOMINGO", "05h–06h", 5400, 71, 29, 0),
        ("Estação BAFM", "SÁB E DOM", "06h–09h", 26400, 65, 26, 9),
        ("Arerê", "SÁB E DOM", "09h–12h", 38200, 43, 43, 14),
        ("Arerê Retrô", "SÁB E DOM", "12h–14h", 28300, 54, 40, 6),
        ("Arerê", "SÁB E DOM", "14h–18h", 22400, 53, 38, 9),
        ("Atitude", "SÁBADO", "18h–19h", 15400, 52, 48, 0),
        ("Especial BAFM", "DOMINGO", "18h–19h", 16700, 47, 51, 2),
        ("Ligadão", "SÁBADO", "19h–21h", 15000, 58, 42, 0),
        ("Di Noitinha", "DOMINGO", "19h–21h", 13700, 50, 42, 8),
        ("Batidão", "SEX E SÁB", "21h–00h", 9900, 39, 50, 11),
        ("Clube da Madrugada", "SÁB E DOM", "00h–06h", 5000, 75, 16, 9),
    ],
    "GFM": [
        ("Madrugada GFM", "TODOS OS DIAS", "02h–06h", 4900, 67, 21, 12),
        ("Programa das Sete", "SEG A SEX", "07h–09h", 45300, 64, 25, 11),
        ("60 Minutos", "SEG A SEX", "11h–12h", 46400, 51, 38, 11),
        ("Toque Brasileiro", "SEG A SÁB", "12h–13h", 30300, 51, 41, 8),
        ("60 Minutos", "SEG A SEX", "16h–17h", 31700, 51, 32, 17),
        ("Happy Hour", "SEG A SEX", "17h–20h", 24500, 57, 26, 17),
        ("On Line", "SEG A SEX", "20h–21h", 21600, 60, 31, 9),
        ("Free Sound", "SEG A SÁB", "22h–02h", 10500, 60, 31, 9),
        ("On Line", "DOMINGO", "11h–13h", 47500, 53, 33, 14),
        ("Especial GFM", "SÁBADO", "21h–22h", 19900, 63, 35, 2),
        ("Geração GFM", "DOMINGO", "20h–21h", 16100, 66, 24, 10),
        ("Free Sound", "DOMINGO", "21h–02h", 13200, 62, 24, 14),
    ],
}


def grupo(dias):
    return "Fim de semana" if str(dias).upper() in FIM_DE_SEMANA else "Semana"


def _hora_ini(h):
    try:
        return int(str(h)[:2])
    except ValueError:
        return 99


def grade(dona):
    """Programas de uma emissora, na ordem do dia (madrugada de 00h–05h no fim)."""
    g = pd.DataFrame(GRADE.get(dona, []), columns=["programa", "dias", "horario", "ref", "AB", "C", "DE"])
    g["grupo"] = g["dias"].map(grupo)
    g["ordem"] = g["horario"].map(lambda h: _hora_ini(h) + (24 if _hora_ini(h) < 5 else 0))
    return g.sort_values(["grupo", "ordem"]).reset_index(drop=True)


def ficticio(movel, semente=11):
    """Números FICTÍCIOS de ranking por horário (dois últimos bancos) e flashview mensal (4 últimos meses), coerentes com
    o tamanho de cada emissora no último banco da base fictícia."""
    rng = np.random.default_rng(semente)
    d = movel[["emissora", "fim", "opm"]].dropna()
    d = d[~d["emissora"].astype(str).str.startswith("Total")]
    fins = sorted(d["fim"].unique())[-2:]
    ult = d[d["fim"] == fins[-1]].set_index("emissora")["opm"]
    rk, fv, pf = [], [], []
    meses = pd.date_range(end=pd.Timestamp(fins[-1]), periods=4, freq="MS")
    for dona, linhas in GRADE.items():
        if dona not in ult.index:
            continue
        for prog, dias, hor, ref, ab, c, de in linhas:
            # força do programa em relação à emissora no dia todo; as concorrentes têm força própria no horário
            pf.append(dict(emissora_dona=dona, programa=prog, dias=dias, horario=hor, AB=ab, C=c, DE=de))
            topo = ult.max()
            for e, base in ult.items():
                # no horário, a emissora da casa fica perto do topo; as outras variam em torno do próprio tamanho
                if e == dona:
                    nivel = ref * (1 + rng.normal(0, .08))
                else:
                    nivel = min(ref * (base / topo) * rng.lognormal(0, .45) * 1.1, ref * 1.5)
                v_ant = nivel * (1 + rng.normal(0, .06))
                for fim, v in zip(fins, [v_ant, v_ant * (1 + rng.normal(0, .045))]):
                    rk.append(dict(emissora_dona=dona, programa=prog, dias=dias, horario=hor, fim=pd.Timestamp(fim), emissora=e,
                                   opm=round(max(v, 30))))
                for m in meses:
                    v = nivel * (1 + rng.normal(0, .12))
                    fv.append(dict(emissora_dona=dona, programa=prog, dias=dias, horario=hor, mes=m, emissora=e, opm=round(max(v, 30))))
    return pd.DataFrame(rk), pd.DataFrame(fv), pd.DataFrame(pf)
