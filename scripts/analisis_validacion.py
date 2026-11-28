"""Pruebas estadísticas del Capítulo V sobre los resultados del gemelo (exp. 6) y del banco de C2 (exp. 1).

Comparaciones pareadas de cada política frente a A0 (mismo proyecto, mismo azar):
  - costo (penalidad + palancas + costo comercial del plazo): diferencia media con IC 95 % bootstrap sobre proyectos,
    prueba de Wilcoxon de rangos con signo (dos colas) sobre la diferencia por proyecto promediada en semillas,
    corrección de Holm y delta de Cliff;
  - cumplimiento (binario pareado proyecto × semilla): prueba exacta de McNemar con corrección de Holm.
Además: aporte del QRF (D1 − E1, D2 − E2) y del Monte Carlo (E1 − A0, E2 − A0).

Uso:  py scripts/analisis_validacion.py
Salida: data/resultados/validacion_pruebas.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest, wilcoxon

DATA = Path(__file__).resolve().parent.parent / 'data' / 'resultados'
CO_PCT_DIA = 100 * 0.005 * 0.16            # costo comercial por día de plazo extra (mismo supuesto que exp6)


def cliff(x, y):
    x, y = np.asarray(x), np.asarray(y)
    return float(((x[:, None] > y[None, :]).sum() - (x[:, None] < y[None, :]).sum()) / (len(x) * len(y)))


def holm(p):
    p = np.asarray(p, float)
    orden = np.argsort(p)
    aj = np.empty_like(p)
    m = len(p)
    acc = 0.0
    for k, i in enumerate(orden):
        acc = max(acc, min(1.0, (m - k) * p[i]))
        aj[i] = acc
    return aj


def preparar():
    df = pd.read_csv(DATA / 'exp6_gemelo.csv')
    m = df[df.en_muestra].copy()
    base = m[m.politica.str.startswith('A0')].set_index(['semilla', 'pid']).lead
    m['plazo_extra'] = m.lead.values - base.reindex(list(zip(m.semilla, m.pid))).values
    m['total_aj'] = m.penalidad + m.costo + CO_PCT_DIA * m.plazo_extra
    m['cumple'] = (m.tarde == 0).astype(int)
    m['clave'] = m.politica.str[:2]
    return m


def comparar(m, a, b, B=4000, semilla=0):
    x = m[m.clave == a].set_index(['semilla', 'pid']).sort_index()
    y = m[m.clave == b].set_index(['semilla', 'pid']).sort_index().reindex(x.index)
    d = (x.total_aj - y.total_aj)
    por_proy = d.groupby(level='pid').mean()
    rng = np.random.default_rng(semilla)
    pids = por_proy.index.values
    boot = [por_proy.loc[rng.choice(pids, len(pids))].mean() for _ in range(B)]
    try:
        p_w = float(wilcoxon(por_proy.values, alternative='two-sided', zero_method='zsplit').pvalue)
    except ValueError:
        p_w = 1.0
    gana = int(((x.cumple == 1) & (y.cumple == 0)).sum())
    pierde = int(((x.cumple == 0) & (y.cumple == 1)).sum())
    p_mc = float(binomtest(gana, gana + pierde, 0.5).pvalue) if gana + pierde else 1.0
    return dict(comparacion=f'{a} − {b}', dif_costo=round(float(d.mean()), 3),
                ic95_lo=round(float(np.quantile(boot, .025)), 3), ic95_hi=round(float(np.quantile(boot, .975)), 3),
                p_wilcoxon=p_w, delta_cliff=round(cliff(x.groupby(level='pid').total_aj.mean(), y.groupby(level='pid').total_aj.mean()), 3),
                dif_OTD_pts=round(100 * float(x.cumple.mean() - y.cumple.mean()), 1), mcnemar_gana=gana, mcnemar_pierde=pierde,
                p_mcnemar=p_mc, dif_plazo_d=round(float((x.lead - y.lead).mean()), 2))


def main():
    m = preparar()
    frente_a0 = [comparar(m, k, 'A0') for k in ['B1', 'C1', 'D1', 'D2', 'D3', 'D4', 'E1', 'E2']]
    t = pd.DataFrame(frente_a0)
    t['p_wilcoxon_holm'] = holm(t.p_wilcoxon).round(4)
    t['p_mcnemar_holm'] = holm(t.p_mcnemar).round(4)
    t['grupo'] = 'frente a A0'
    abl = pd.DataFrame([comparar(m, 'D1', 'E1'), comparar(m, 'D2', 'E2'), comparar(m, 'D2', 'C1')])
    abl['p_wilcoxon_holm'] = holm(abl.p_wilcoxon).round(4)
    abl['p_mcnemar_holm'] = holm(abl.p_mcnemar).round(4)
    abl['grupo'] = 'ablación y competidor'
    out = pd.concat([t, abl], ignore_index=True)
    out['p_wilcoxon'] = out.p_wilcoxon.round(4)
    out['p_mcnemar'] = out.p_mcnemar.round(4)
    out.to_csv(DATA / 'validacion_pruebas.csv', index=False)
    pd.set_option('display.width', 250)
    print(out.to_string(index=False))
    print(f'\nproyectos = {m.pid.nunique()}, semillas = {m.semilla.nunique()}')
    return out


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
