"""Experimento 10 (validez externa, plan 09 · R1): backtest ex ante de las fechas del DSS contra las fechas REALES.

Para cada proyecto de la muestra (25), el DSS cotiza el día en que el proyecto empezó, solo con lo que se sabía ese día
(entrena con los proyectos terminados antes; origen rodante) y se compara con lo que realmente pasó:
  - ¿el fin real quedó antes de la fecha P50 / P80 del DSS? (cobertura; ideal ≈ 0.50 / 0.80)
  - error de la fecha P50 frente al fin real, comparado con el error de la fecha del cotizador
  - P(cumplir la fecha comprometida) frente a si se cumplió de verdad: Brier y AUC, contra la base
    «tasa histórica de atraso de los proyectos ya terminados»

Las fechas reales son observaciones; las horas con que se entrena el DSS son SIMULADAS (mundo 6, gemelo). Declararlo.
Uso:  py scripts/exp10_backtest_real.py        (≈ 3 min)
Salida: data/resultados/exp10_backtest_real.csv (por proyecto) y exp10_resumen.csv
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dss.datos import conectar                                     # noqa: E402
from dss.gemelo.calibrar import dias_lab                           # noqa: E402
from dss.gemelo.generador import generar, SEMILLA                  # noqa: E402
from dss.gemelo.politicas import Planificador, _a_date             # noqa: E402

warnings.filterwarnings('ignore')
DATA = Path(__file__).resolve().parent.parent / 'data' / 'resultados'


def auc(y, p):
    y, p = np.asarray(y, bool), np.asarray(p, float)
    if y.sum() == 0 or (~y).sum() == 0:
        return np.nan
    pos, neg = p[y], p[~y]
    return float(((pos[:, None] > neg[None, :]).mean() + 0.5 * (pos[:, None] == neg[None, :]).mean()))


def main(R=1000):
    con = conectar()
    P, _ = generar(con, SEMILLA)
    fin_real = {p.pid: p.fr for p in P}
    plan = Planificador(con, fin_real)
    filas = []
    for p in sorted([p for p in P if p.en_muestra], key=lambda x: x.ini):
        res = plan.cotizar(p, p.ini, 0.80, R=R)
        p50, p80 = _a_date(res.fecha_alpha(0.5)), _a_date(res.fecha_alpha(0.8))
        previos = [q for q in P if q.fr < p.ini]
        tasa = np.mean([q.fr > q.fp for q in previos]) if len(previos) >= 3 else np.nan
        filas.append(dict(pid=p.pid, cod=p.cod, inicio=str(p.ini), fecha_cotizador=str(p.fp), fin_real=str(p.fr),
                          p50=str(p50), p80=str(p80), atrasado=bool(p.fr > p.fp),
                          real_antes_p50=bool(p.fr <= p50), real_antes_p80=bool(p.fr <= p80),
                          err_p50_dlab=dias_lab(p.ini, p.fr) - dias_lab(p.ini, p50),
                          err_cotizador_dlab=dias_lab(p.ini, p.fr) - dias_lab(p.ini, p.fp),
                          p_cumplir_fecha_cotizador=float(res.prob_cumplir(str(p.fp))),
                          p_atraso_base=float(tasa), entrenado_con=len({q.pid for q in previos})))
        print(f'  {p.cod:>3} inicio {p.ini}: P(cumplir)={filas[-1]["p_cumplir_fecha_cotizador"]:.2f}, '
              f'real {"atrasado" if p.fr > p.fp else "a tiempo"}', flush=True)
    con.close()
    d = pd.DataFrame(filas)
    d.to_csv(DATA / 'exp10_backtest_real.csv', index=False)
    y = d.atrasado.values
    p_atr = 1.0 - d.p_cumplir_fecha_cotizador.values
    base = d.p_atraso_base.fillna(d.atrasado.mean()).values
    resumen = pd.DataFrame([
        ('proyectos', len(d)), ('atrasados reales', int(y.sum())),
        ('cobertura del fin real por P50 (ideal 0.50)', round(d.real_antes_p50.mean(), 3)),
        ('cobertura del fin real por P80 (ideal 0.80)', round(d.real_antes_p80.mean(), 3)),
        ('MAE fecha P50 del DSS (días lab.)', round(d.err_p50_dlab.abs().mean(), 2)),
        ('sesgo fecha P50 del DSS (días lab., + = real más tarde)', round(d.err_p50_dlab.mean(), 2)),
        ('MAE fecha del cotizador (días lab.)', round(d.err_cotizador_dlab.abs().mean(), 2)),
        ('Brier P(atraso) del DSS', round(float(((p_atr - y) ** 2).mean()), 3)),
        ('Brier de la base (tasa histórica de atraso)', round(float(((base - y) ** 2).mean()), 3)),
        ('AUC P(atraso) del DSS', round(auc(y, p_atr), 3)),
        ('P(cumplir) media en los puntuales', round(float(d.p_cumplir_fecha_cotizador[~d.atrasado].mean()), 3)),
        ('P(cumplir) media en los atrasados', round(float(d.p_cumplir_fecha_cotizador[d.atrasado].mean()), 3)),
    ], columns=['indicador', 'valor'])
    resumen.to_csv(DATA / 'exp10_resumen.csv', index=False)
    print(resumen.to_string(index=False))
    return d, resumen


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
