"""V6 de los experimentos numéricos (exp14), plan 11. TODO SIMULADO salvo las fechas de los proyectos.

Inferencia POR PROYECTO dentro de cada mundo (promedio de réplicas). El parámetro de cada variante (α o colchón) se
ajusta con las primeras N_AJUSTE semillas y se evalúa con las demás (misma regla para todas: menor plazo con
OTD >= 85 %). Con --parcial lee las partes ya guardadas, usa 1 semilla de ajuste y NO sirve para citar.

Uso: py scripts/exp16_analisis_numericos.py [--salida num] [--parcial]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'scripts'))
from exp15_analisis_validacion import holm, pareada                            # noqa: E402

N_AJUSTE, META_OTD = 10, 85.0
REF_C2, REF_C3 = 'QRF + conformal', 'SteelPlan completo'


def comparar(tabla, ref, menor_es_mejor, **etiquetas):
    """tabla: proyectos x método. Referencia contra cada método, con Holm dentro del bloque."""
    bloque = [dict(etiquetas, referencia=ref, contra=x, **pareada(tabla[ref], tabla[x])) for x in tabla.columns if x != ref]
    for fila, pa in zip(bloque, holm([b['p'] for b in bloque])):
        fila['p_holm'] = pa
        mejor = fila['diferencia'] < 0 if menor_es_mejor else fila['diferencia'] > 0
        fila['veredicto'] = ('empata' if fila['ic_inf'] <= 0 <= fila['ic_sup'] or pa >= 0.05
                             else 'gana' if mejor else 'pierde')
    return bloque


def main(salida='num', parcial=False):
    res = RAIZ / 'data' / 'resultados' / salida
    if parcial:
        c2, c3 = (pd.concat([pd.read_csv(f) for f in sorted((res / 'partes').glob(f'{k}_*.csv'))], ignore_index=True)
                  for k in ('c2', 'c3'))
        destino, n_aj = res.parent / f'{salida}_prueba', 1
        destino.mkdir(exist_ok=True)
    else:
        c2, c3 = pd.read_csv(res / 'c2.csv'), pd.read_csv(res / 'c3.csv')
        destino, n_aj = res, N_AJUSTE

    # ------------------------------------------------------------ C2: horas
    m2 = ['mae_hh', 'ape_proyecto', 'mae_logphi', 'cobertura', 'ancho', 'pinball']
    proy2 = c2.groupby(['mundo', 'metodo', 'pid'])[m2].mean()
    r2 = proy2.groupby(['mundo', 'metodo']).mean()
    r2.round(4).to_csv(destino / 'v6_c2_resumen.csv')
    p2 = []
    for mundo in c2.mundo.unique():
        for m in ('mae_hh', 'pinball'):
            tabla = proy2.loc[mundo][m].unstack(0).dropna(axis=1)
            p2 += comparar(tabla, REF_C2, True, mundo=mundo, metrica=m)
    pd.DataFrame(p2).round(5).to_csv(destino / 'v6_c2_pruebas.csv', index=False)

    # ------------------------------------------------------------ C3: fechas
    c3['a_tiempo'] = 100.0 * (c3.tarde == 0)
    c3['extra'] = 100.0 * (c3.plazo - c3.plazo_cotizador) / c3.plazo_cotizador
    semillas = np.sort(c3.semilla.unique())
    aj, ev = c3[c3.semilla.isin(semillas[:n_aj])], c3[c3.semilla.isin(semillas[n_aj:])]
    g = aj.groupby(['mundo', 'variante', 'parametro'])[['a_tiempo', 'extra']].mean().reset_index()
    elegidos = []
    for (mundo, var), x in g.groupby(['mundo', 'variante']):
        ok = x[x.a_tiempo >= META_OTD]
        f = ok.loc[ok.extra.idxmin()] if len(ok) else x.loc[x.parametro.idxmax()]
        elegidos.append(dict(mundo=mundo, variante=var, parametro=f.parametro, otd_ajuste=f.a_tiempo, cumple=len(ok) > 0,
                             en_borde=x.parametro.nunique() > 1 and f.parametro in (x.parametro.min(), x.parametro.max())))
    el = pd.DataFrame(elegidos)
    el.to_csv(destino / 'v6_c3_parametros.csv', index=False)

    m3 = ['a_tiempo', 'extra', 'tarde']
    r3, p3 = [], []
    nominal = pd.concat([ev[(ev.variante == 'Cotizador')],
                         ev[~ev.variante.isin(['Cotizador', 'Colchón fijo (L1)']) & np.isclose(ev.parametro, 0.80)]])
    ajustado = pd.concat([ev.merge(el[['mundo', 'variante', 'parametro']], on=['mundo', 'variante', 'parametro'])])
    for modo, d in (('ajustado', ajustado), ('alfa 0.80', nominal)):
        proy3 = d.groupby(['mundo', 'variante', 'pid'])[m3].mean()
        r3.append(proy3.groupby(['mundo', 'variante']).mean().assign(modo=modo))
        for mundo in d.mundo.unique():
            for m in m3:
                tabla = proy3.loc[mundo][m].unstack(0)
                p3 += comparar(tabla, REF_C3, m != 'a_tiempo', modo=modo, mundo=mundo, metrica=m)
    r3 = pd.concat(r3)
    r3.round(3).to_csv(destino / 'v6_c3_resumen.csv')
    pd.DataFrame(p3).round(5).to_csv(destino / 'v6_c3_pruebas.csv', index=False)

    # ------------------------------------------------------------ criterios
    crit = []
    for mundo in c2.mundo.unique():
        q, ratio = r2.loc[(mundo, REF_C2)], r2.loc[(mundo, 'Ratio vigente')]
        crit.append((mundo, 'MAE de horas menor que el ratio vigente', q.mae_hh - ratio.mae_hh, q.mae_hh < ratio.mae_hh))
        crit.append((mundo, 'Cobertura P10-P90 en 0.80 ± 0.05', q.cobertura, 0.75 <= q.cobertura <= 0.85))
    seg = c3.segundos.max()
    crit.append(('todos', 'Tiempo máximo por cotización <= 300 s', seg, seg <= 300))
    crit = pd.DataFrame(crit, columns=['mundo', 'criterio', 'valor', 'cumple'])
    crit.to_csv(destino / 'v6_num_criterios.csv', index=False)

    pd.set_option('display.width', 220)
    print(f'{c2.semilla.nunique()} semillas ({n_aj} de ajuste), {c2.pid.nunique()} proyectos'
          + (' — PARCIAL, no citar' if parcial else ''))
    print(crit.to_string(index=False))
    print(r3.round(2).to_string())


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[a.index('--salida') + 1] if '--salida' in a else 'num', '--parcial' in a)
