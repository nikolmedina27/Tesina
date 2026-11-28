"""Experimento 14 (plan docs/plan/11): experimentos numéricos. TODO SIMULADO salvo las fechas de los proyectos.

Escenarios: mundos M1-M5 (dss/simulador.py). Réplica: una realización nueva de las variables del plano y de las horas
«verdaderas» (condicionadas a la duración real), con su semilla. Orden temporal: cada proyecto se evalúa entrenando
solo con los proyectos terminados antes de su inicio (mínimo 6). Todos los métodos ven la misma réplica.
  Parte C2: error y cobertura de las horas (ratio, regresión, RF, GBM cuantílico, empírico, QRF, QRF + conformal).
  Parte C3: fecha cotizada frente a la real (cotizador, colchón, ablaciones del Monte Carlo).
Cada réplica se guarda al terminar; al relanzar se retoma.

Uso: py scripts/exp14_numericos.py --reps 30 --workers 4 [--salida num]
"""
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from dss import datos                                                          # noqa: E402
datos.DB = RAIZ / 'data' / 'steelser_validacion.db'

from dss import simulador as sm                                                # noqa: E402
from dss.c2_modelo import PhiQRF, PhiEmpirico, X_de                           # noqa: E402
from dss.c3_montecarlo import Cotizador, Proyecto                              # noqa: E402
from dss.crp_engine import WEEKMASK                                            # noqa: E402

warnings.filterwarnings('ignore')
SEMILLA0, MIN_HIST, R = 200_001, 6, 1000
ALFAS = (0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 0.97)
COLCHON = (0, 2, 4, 6, 8, 10, 12)
TAUS = np.array([0.1, 0.5, 0.9])


def mundo(con, m, semilla):
    """Datos de una réplica con la forma de `c2_modelo.dataset`."""
    P, X = sm.cargar_reales(con)
    feats = sm.generar_features(P, semilla)
    filas, _, _ = sm.simular_mundo(m, P, X, feats, con, semilla=semilla)
    s = pd.DataFrame([f[:5] for f in filas], columns=['mundo', 'pid', 'proceso_id', 'hh_real', 'phi'])
    p = P.assign(**{c: feats[c].values for c in ['piezas_por_t', 'pct_planchas', 'm2_pintura', 'montaje']})
    x = X.merge(P[['cod', 'pid']], on='cod')
    d = s.merge(x[['pid', 'proceso_id', 'orden', 'hh_ratio', 'n_personas', 'dias_plan']], on=['pid', 'proceso_id'])
    d = d.merge(p[['pid', 'cod', 'ini', 'fp', 'fr', 'tipo', 'ton', 'piezas_por_t', 'pct_planchas', 'm2_pintura', 'montaje']],
                on='pid').rename(columns={'fr': 'fin'}).sort_values(['ini', 'pid', 'orden']).reset_index(drop=True)
    d['montaje'] = d.montaje.astype(int)
    d['logphi'] = np.log(d.phi)
    return d


def proyecto(g):
    f = g.iloc[0]
    return Proyecto(tipo=f.tipo, ton=float(f.ton), inicio=f.ini, presupuesto=100.0, pct_planchas=float(f.pct_planchas),
                    piezas_por_t=float(f.piezas_por_t), m2_pintura_t=float(f.m2_pintura / f.ton), montaje=bool(f.montaje),
                    id=int(f.pid), cuadrilla=g.n_personas.values.astype(float), ext_dias=g.dias_plan.values[[6, 11]].astype(float))


def dias(a, b):
    return int((np.datetime64(b, 'D') - np.datetime64(a, 'D')).astype(int))


def correr(args):
    mundo_id, semilla = args
    m = [x for x in sm.MUNDOS if x.id == mundo_id][0]
    con = datos.conectar()
    df = mundo(con, m, semilla)
    X = X_de(df)
    cen = dict(con.execute('SELECT nombre, id FROM centro_trabajo'))
    centros = [cen[n] for n in sm.MAQ_NOMBRE]
    cot = Cotizador(con, None)
    c2, c3 = [], []
    rng = np.random.default_rng([semilla, mundo_id])
    for pid, g in df.groupby('pid', sort=False):
        ini, fp, fr = g.ini.iloc[0], g.fp.iloc[0], g.fin.iloc[0]
        tr = (df.fin < ini).values
        if df.pid[tr].nunique() < MIN_HIST:
            continue
        te = (df.pid == pid).values
        p = proyecto(df[te])
        y, ytr = df.logphi[te].values, df.logphi[tr].values
        qrf = PhiQRF(conformal=True, semilla=0).fit(df[tr])
        sin_conf = PhiQRF(conformal=False, semilla=0).fit(df[tr])
        emp = PhiEmpirico().fit(df[tr])

        def gbm():
            q = np.column_stack([GradientBoostingRegressor(loss='quantile', alpha=a, n_estimators=150, max_depth=3,
                                                           learning_rate=0.05, min_samples_leaf=5, random_state=0)
                                 .fit(X[tr], ytr).predict(X[te]) for a in TAUS])
            return np.sort(q, axis=1)

        def de(modelo):
            return lambda: np.log(modelo.cuantiles(p, TAUS)[0])

        metodos = {
            'Ratio vigente': lambda: np.zeros((13, 1)),
            'Regresión lineal': lambda: LinearRegression().fit(X[tr], ytr).predict(X[te])[:, None],
            'RF puntual': lambda: RandomForestRegressor(n_estimators=200, min_samples_leaf=4, max_features=0.6,
                                                        random_state=0).fit(X[tr], ytr).predict(X[te])[:, None],
            'GBM cuantílico': gbm, 'Empírico': de(emp), 'QRF': de(sin_conf), 'QRF + conformal': de(qrf)}
        hh_r, real = df.hh_ratio[te].values, df.hh_real[te].values
        for k in rng.permutation(list(metodos)):                        # orden aleatorio
            q = metodos[k]()
            intervalo = q.shape[1] == 3
            punto = q[:, 1] if intervalo else q[:, 0]
            est = hh_r * np.exp(punto)
            fila = dict(mundo=m.nombre, semilla=semilla, pid=pid, metodo=k, mae_hh=np.abs(est - real).mean(),
                        ape_proyecto=100 * abs(est.sum() - real.sum()) / real.sum(), mae_logphi=np.abs(punto - y).mean())
            if intervalo:
                d = np.stack([y - q[:, j] for j in range(3)], axis=1)
                fila.update(cobertura=((y >= q[:, 0]) & (y <= q[:, 2])).mean(),
                            ancho=(np.exp(q[:, 2]) - np.exp(q[:, 0])).mean(),
                            pinball=np.maximum(TAUS * d, (TAUS - 1) * d).mean())
            c2.append(fila)

        mtbf = datos.mtbf_estimado(con, m.id, centros, ini)

        def anotar(variante, param, fecha, seg):
            c3.append(dict(mundo=m.nombre, semilla=semilla, pid=pid, variante=variante, parametro=param,
                           tarde=max(dias(fecha, fr), 0), plazo=dias(ini, fecha) + 1, plazo_cotizador=dias(ini, fp) + 1,
                           segundos=seg))

        anotar('Cotizador', 0, fp, 0.0)
        cot.predictor = qrf
        n_det, ini_d = cot.fecha_con_colchon(p, mtbf=mtbf, semilla=int(pid) + semilla)
        for b in COLCHON:
            anotar('Colchón fijo (L1)', b, str(np.busday_offset(ini_d, n_det - 1 + b, weekmask=WEEKMASK)), 0.0)
        variantes = {'SteelPlan completo': (qrf, {}), 'Sin conformal': (sin_conf, {}), 'Sin QRF': (emp, {}),
                     'Sin disponibilidad': (qrf, dict(sin_disponibilidad=True)),
                     'Sin carga del taller': (qrf, dict(sin_carga=True)), 'Sin correlación (rho=0)': (qrf, dict(rho=0.0))}
        for k in rng.permutation(list(variantes)):
            pred, kw = variantes[k]
            cot.predictor = pred
            t0 = time.time()
            res = cot.cotizar(p, R=R, mtbf=mtbf, semilla=int(pid) + semilla, **kw)   # mismos números aleatorios
            seg = time.time() - t0
            for a in ALFAS:
                anotar(k, a, str(res.fecha_alpha(a)), seg)
    con.close()
    return pd.DataFrame(c2), pd.DataFrame(c3)


def main(reps, workers, salida):
    res = RAIZ / 'data' / 'resultados' / salida
    partes = res / 'partes'
    partes.mkdir(parents=True, exist_ok=True)
    tareas = [(m.id, SEMILLA0 + i) for i in range(reps) for m in sm.MUNDOS]
    ruta = lambda t, k: partes / f'{k}_M{t[0]}_{t[1]}.csv'
    pendientes = [t for t in tareas if not (ruta(t, 'c2').exists() and ruta(t, 'c3').exists())]
    print(f'{len(tareas) - len(pendientes)} ya guardadas, {len(pendientes)} por correr', flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futuros = {ex.submit(correr, t): t for t in pendientes}
        for n, fut in enumerate(as_completed(futuros), 1):
            for k, d in zip(('c2', 'c3'), fut.result()):
                tmp = ruta(futuros[fut], k).with_suffix('.tmp')
                d.to_csv(tmp, index=False)
                tmp.replace(ruta(futuros[fut], k))
            print(f'  {n}/{len(pendientes)} ({time.time() - t0:.0f} s)', flush=True)
    for k in ('c2', 'c3'):
        pd.concat([pd.read_csv(ruta(t, k)) for t in tareas], ignore_index=True).to_csv(res / f'{k}.csv', index=False)
    print('Listo')


if __name__ == '__main__':
    a = sys.argv[1:]
    val = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
    main(val('--reps', 30), val('--workers', 4), val('--salida', 'num'))
