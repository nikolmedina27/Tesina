"""V6 y V7 del plan 11: estadística de la simulación (exp13) y caso real simulado. Todo lo del DSS es SIMULADO.

La inferencia es POR PROYECTO (promedio de réplicas; n = 25). La variación entre réplicas se reporta aparte.
Uso: py scripts/exp15_analisis_validacion.py [--salida val]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

RAIZ = Path(__file__).resolve().parent.parent
COSTOS_DIA = (0.0, 0.04, 0.08, 0.16, 0.30, 0.50)       # % del presupuesto por día adicional de plazo (SUPUESTO)
COSTO_BASE = 0.08
REF = 'SteelPlan ajustado'
METRICAS = {'a_tiempo': 'Entregas a tiempo (%)', 'extra': 'Plazo adicional (%)', 'penalidad': 'Penalidad (% presupuesto)'}


def holm(p):
    p = np.asarray(p, float)
    orden = np.argsort(p)
    aj, previo = np.empty_like(p), 0.0
    for i, k in enumerate(orden):
        previo = max(previo, min(1.0, (len(p) - i) * p[k]))
        aj[k] = previo
    return aj


def ic_boot(d, B=5000, semilla=0):
    rng = np.random.default_rng(semilla)
    m = d[rng.integers(0, len(d), (B, len(d)))].mean(axis=1)
    return np.quantile(m, 0.025), np.quantile(m, 0.975)


def pareada(a, b):
    """a - b por proyecto: Shapiro, t pareada o Wilcoxon, tamaño del efecto e IC 95 %."""
    d = np.asarray(a, float) - np.asarray(b, float)
    lo, hi = ic_boot(d)
    out = dict(n=len(d), diferencia=d.mean(), ic_inf=lo, ic_sup=hi, mediana=np.median(d), minimo=d.min(), maximo=d.max())
    if np.allclose(d, 0):
        return dict(out, shapiro_p=np.nan, prueba='sin diferencias', p=1.0, efecto=0.0, tipo_efecto='—')
    sp = stats.shapiro(d).pvalue if np.ptp(d) > 0 else 0.0
    if sp >= 0.05:
        return dict(out, shapiro_p=sp, prueba='t pareada', p=stats.ttest_rel(a, b).pvalue,
                    efecto=d.mean() / d.std(ddof=1), tipo_efecto='d de Cohen (dz)')
    nz = d[d != 0]
    r = stats.rankdata(np.abs(nz))
    return dict(out, shapiro_p=sp, prueba='Wilcoxon', p=stats.wilcoxon(nz).pvalue,
                efecto=(r[nz > 0].sum() - r[nz < 0].sum()) / r.sum(), tipo_efecto='correlación biserial de rangos')


def etiquetar(df, meta):
    """Devuelve las filas de cada alternativa con su nombre (ajustada y nominales)."""
    a_star = round(meta['alpha_optimo'], 4)
    defs = {'Cotizador': ('Cotizador', 0.0), 'SteelPlan α=0.80': ('SteelPlan', 0.80), 'SteelPlan α*': ('SteelPlan', a_star),
            'Sin QRF α=0.80': ('Sin QRF', 0.80)}
    for m, v in meta['elegido'].items():
        defs[f'{m} ajustado'] = (m, v['parametro'])
    partes = [df[(df.metodo == m) & np.isclose(df.parametro, p)].assign(alternativa=n) for n, (m, p) in defs.items()]
    return pd.concat([x for x in partes if len(x)], ignore_index=True)


def main(salida='val'):
    res = RAIZ / 'data' / 'resultados' / salida
    meta = json.loads((res / 'meta.json').read_text(encoding='utf-8'))
    ev = etiquetar(pd.read_csv(res / 'evaluacion.csv'), meta)
    ev['a_tiempo'] = 100.0 * (ev.tarde == 0)
    ev['extra'] = 100.0 * (ev.plazo - ev.plazo_cotizador) / ev.plazo_cotizador
    ev['penalidad'] = ev.tarde.astype(float)                       # 1 % del presupuesto por día

    rep = ev.groupby(['escenario', 'alternativa', 'semilla'])[list(METRICAS)].mean()
    g = rep.groupby(['escenario', 'alternativa'])
    n = g.size()
    resumen = g.mean().add_suffix('_media').join(g.std().add_suffix('_sd')).assign(replicas=n)
    t = stats.t.ppf(0.975, np.maximum(n - 1, 1))
    for m in METRICAS:
        resumen[f'{m}_semiancho'] = t * resumen[f'{m}_sd'] / np.sqrt(n)
    resumen.round(3).to_csv(res / 'v6_resumen.csv')

    proy = ev.groupby(['escenario', 'alternativa', 'pid'])[list(METRICAS)].mean()
    filas, fried = [], []
    for esc in ev.escenario.unique():
        alts = [x for x in proy.loc[esc].index.get_level_values(0).unique()]
        for m in METRICAS:
            tabla = proy.loc[esc][m].unstack(0)
            if len(alts) >= 3:
                f = stats.friedmanchisquare(*[tabla[x] for x in alts])
                fried.append(dict(escenario=esc, metrica=m, k=len(alts), n=len(tabla), chi2=f.statistic, p=f.pvalue))
            bloque = [dict(escenario=esc, metrica=m, referencia=REF, contra=x, **pareada(tabla[REF], tabla[x]))
                      for x in alts if x != REF]
            for fila, pa in zip(bloque, holm([b['p'] for b in bloque])):
                fila['p_holm'] = pa
                mejor = fila['diferencia'] > 0 if m == 'a_tiempo' else fila['diferencia'] < 0
                fila['veredicto'] = ('empata' if fila['ic_inf'] <= 0 <= fila['ic_sup'] or pa >= 0.05
                                     else 'gana' if mejor else 'pierde')
            filas += bloque
    pr = pd.DataFrame(filas)
    pr.round(5).to_csv(res / 'v6_pruebas.csv', index=False)
    pd.DataFrame(fried).to_csv(res / 'v6_friedman.csv', index=False)

    # criterios del plan
    cot = pd.read_csv(res / 'cotizaciones.csv')
    e1 = [e for e in ev.escenario.unique() if e.startswith('E1')][0]
    r1 = resumen.loc[(e1, REF)]
    c1 = pr[(pr.escenario == e1) & (pr.metrica == 'a_tiempo') & (pr.contra == 'Cotizador')].iloc[0]
    dif_gem = abs(resumen.loc[(e1, 'Cotizador')].a_tiempo_media - 76.0)
    crit = [
        ('OTD de SteelPlan en E1 >= 85 %', r1.a_tiempo_media, r1.a_tiempo_media >= 85),
        ('Mejora frente al cotizador en E1 (p Holm < 0.05)', c1.p_holm, c1.diferencia > 0 and c1.p_holm < 0.05),
        ('Plazo adicional en E1 <= 5 %', r1.extra_media, r1.extra_media <= 5),
        ('Tiempo máximo por cotización <= 300 s', cot.segundos.max(), cot.segundos.max() <= 300),
        ('Diferencia de OTD gemelo-real <= 10 puntos', dif_gem, dif_gem <= 10),
        ('Semiancho IC 95 % del OTD entre réplicas <= 5 puntos (todas)', resumen.a_tiempo_semiancho.max(),
         resumen.a_tiempo_semiancho.max() <= 5)]
    for esc in ev.escenario.unique():
        if esc.startswith(('E2 ', 'E3')):
            d = resumen.loc[(esc, REF)].a_tiempo_media - resumen.loc[(esc, 'Cotizador')].a_tiempo_media
            crit.append((f'Robustez: SteelPlan - cotizador > 0 en {esc}', d, d > 0))
    crit = pd.DataFrame(crit, columns=['criterio', 'valor', 'cumple'])
    crit.to_csv(res / 'v6_criterios.csv', index=False)

    # V7: caso real simulado
    alfa = meta['elegido']['SteelPlan']['parametro']
    col = [c for c in cot.columns if c.startswith('a') and abs(float(c[1:]) - alfa) < 1e-6][0]
    s = cot[cot.metodo == 'SteelPlan'].reset_index(drop=True)
    fecha = {k: pd.to_datetime(s[k]) for k in ('inicio', 'fecha_cotizador', 'fin_real', col)}
    v1 = pd.DataFrame(dict(
        pid=s.pid, tarde_asis=(fecha['fin_real'] - fecha['fecha_cotizador']).dt.days.clip(lower=0),
        tarde_dss=(fecha['fin_real'] - fecha[col]).dt.days.clip(lower=0),
        dias_extra=(fecha[col] - fecha['fecha_cotizador']).dt.days))
    pe = proy.loc[e1]
    plazo = ev[ev.escenario == e1].groupby(['alternativa', 'pid']).plazo.mean()
    v2 = pd.DataFrame(dict(tarde_asis=pe.loc['Cotizador'].penalidad, tarde_dss=pe.loc[REF].penalidad,
                           dias_extra=plazo.loc[REF] - plazo.loc['Cotizador']))
    caso, sens = [], []
    for nombre, v, otd_a, otd_d in (
            ('Vista 1: fecha SteelPlan frente al fin real', v1, 100 * (v1.tarde_asis == 0).mean(), 100 * (v1.tarde_dss == 0).mean()),
            ('Vista 2: gemelo E1', v2, pe.loc['Cotizador'].a_tiempo.mean(), pe.loc[REF].a_tiempo.mean())):
        evit = (v.tarde_asis - v.tarde_dss).to_numpy(float)
        extra = v.dias_extra.to_numpy(float)
        caso.append(dict(vista=nombre, n=len(v), otd_asis=otd_a, otd_steelplan=otd_d, penalidad_asis=v.tarde_asis.mean(),
                         penalidad_steelplan=v.tarde_dss.mean(), penalidad_evitada=evit.mean(), dias_extra=extra.mean(),
                         costo_de_equilibrio_pct_dia=evit.mean() / extra.mean() if extra.mean() > 0 else np.nan))
        for c in COSTOS_DIA:
            b = evit - c * extra
            lo, hi = ic_boot(b)
            sens.append(dict(vista=nombre, costo_pct_dia=c, base=c == COSTO_BASE, beneficio=b.mean(), ic_inf=lo, ic_sup=hi))
    pd.DataFrame(caso).round(3).to_csv(res / 'v7_caso.csv', index=False)
    pd.DataFrame(sens).round(3).to_csv(res / 'v7_sensibilidad.csv', index=False)

    pd.set_option('display.width', 220)
    for titulo, d in (('Criterios', crit), ('Caso real simulado', pd.DataFrame(caso).T), ('Sensibilidad', pd.DataFrame(sens))):
        print(f'\n== {titulo} ==\n{d.to_string()}')
    print('\nParámetros elegidos:', json.dumps(meta['elegido'], ensure_ascii=False))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[a.index('--salida') + 1] if '--salida' in a else 'val')
