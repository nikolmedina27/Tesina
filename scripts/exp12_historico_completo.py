"""Experimento 12: histórico COMPLETO (38 proyectos con la misma ficha, SIMULADA donde falta) y retrospectivo con SteelPlan.

1. Copia data/steelser.db -> data/steelser_completa_v{k}.db (la original no se modifica).
2. Completa los 13 proyectos sin detalle (tipo, toneladas, 13 procesos, variables del plano) SIN mirar su resultado:
   solo usa el nombre, el plazo programado (conocido al cotizar) y las reglas de los 25. Cada versión k sortea de nuevo
   (imputación múltiple). Las HH reales siguen vacías; las fechas y los retrasos no se tocan.
3. Calibra el gemelo (calibración robusta) y el CRP con los 13 originales fuera de la muestra, como en el exp. 6.
4. Corre las políticas en semillas distintas de las de calibración y hace el backtest ex ante contra las fechas reales.

Limitación declarada: el CRP y el colchón fijo se calibran con los 13 imputados; el resultado limpio es el de los 25.

Uso:  py scripts/exp12_historico_completo.py [--versiones 5] [--workers 2] [--prueba]
Salidas: data/resultados/exp12/ (fichas, gemelo, backtest por versión). Resumen: scripts/exp12_analisis.py
"""
import json
import os
import shutil
import sqlite3
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from dss import datos                                                          # noqa: E402

ORIGINAL = RAIZ / 'data' / 'steelser.db'
if os.environ.get('EXP12_DB'):                 # los procesos hijos heredan la variable y leen la copia de la versión
    datos.DB = Path(os.environ['EXP12_DB'])

from dss.c2_modelo import PhiEmpirico                                         # noqa: E402
from dss.gemelo import exportar                                               # noqa: E402
from dss.gemelo.calendario import fecha                                       # noqa: E402
from dss.gemelo.calibrar import calibrar_robusto, dias_lab                    # noqa: E402
from dss.gemelo.calibrar_dss import calibrar_crp, vector                      # noqa: E402
from dss.gemelo.generador import generar, SEMILLA                             # noqa: E402
from dss.gemelo.motor import Gemelo                                           # noqa: E402
from dss.gemelo.politicas import Planificador, politicas, _a_date             # noqa: E402
from dss.simulador import CONTRATISTAS                                        # noqa: E402

warnings.filterwarnings('ignore')
SALIDA = RAIZ / 'data' / 'resultados' / 'exp12'
SEMILLAS_EVAL = [SEMILLA + 101 * k for k in range(5)]
POLITICAS = ('A0', 'B1', 'C1', 'D1', 'D2', 'E2')

NAVE, PLANTA, EDIF, MEZZ = datos.TIPOS
# n_registro -> (tipo según el nombre, comparable con la fabricación metálica, observación)
CLASIFICACION = {
    1: (NAVE, 0, 'plazo mayor al doble de la mediana'), 2: (MEZZ, 0, 'mudanza de sede: alcance metálico por confirmar'),
    3: (PLANTA, 1, 'COVID'), 4: (NAVE, 1, 'COVID'), 5: (NAVE, 1, 'COVID'), 8: (NAVE, 1, ''),
    13: (EDIF, 0, 'obra civil'), 19: (PLANTA, 0, 'equipo especial'), 26: (NAVE, 1, 'tipo de baja certeza'),
    28: (EDIF, 0, 'obra civil'), 32: (PLANTA, 0, 'equipo especial'), 34: (MEZZ, 1, 'posible duplicado del 33'),
    35: (EDIF, 0, 'obra civil'),
}


def completar(db, version):
    """Escribe en la copia la ficha de los 13 proyectos. No lee fecha_fin_real ni dias_retraso."""
    con = sqlite3.connect(db)
    rng = np.random.default_rng(7000 + version)
    base = pd.read_sql('''SELECT p.id pid, t.nombre tipo, p.toneladas ton, p.fuente_tonelaje fuente,
                          julianday(p.fecha_fin_plan) - julianday(p.fecha_inicio) plazo FROM proyecto p
                          JOIN tipo_estructura t ON t.id = p.tipo_estructura_id WHERE p.en_muestra = 1''', con)
    est = base[base.fuente == 'Estimada']
    t_dia = (est.ton / est.plazo).groupby(est.tipo).mean()                  # toneladas por día de plazo programado, por tipo
    sd = float(np.std(np.log(est.ton / est.plazo / est.tipo.map(t_dia)), ddof=1))     # dispersión relativa (log)
    rv = datos.ratio_vigente(con)
    cuad = datos.modelo_cuadrilla(con)                      # solo con los 25 originales
    ext = datos.modelo_dias_externos(con)
    reparto = pd.read_sql('''SELECT pr.orden o, AVG(pp.dias_plan / (julianday(p.fecha_fin_plan) - julianday(p.fecha_inicio))) f
                             FROM proyecto_proceso pp JOIN proyecto p ON p.id = pp.proyecto_id
                             JOIN proceso pr ON pr.id = pp.proceso_id WHERE p.en_muestra = 1 GROUP BY pr.orden''', con).set_index('o').f
    proc = dict(con.execute('SELECT orden, id FROM proceso'))
    tipo_id = dict(con.execute('SELECT nombre, id FROM tipo_estructura'))
    faltan = pd.read_sql('''SELECT id pid, n_registro n, julianday(fecha_fin_plan) - julianday(fecha_inicio) plazo
                            FROM proyecto WHERE en_muestra = 0 AND n_registro IS NOT NULL ORDER BY n_registro''', con)
    fichas = []
    for r in faltan.itertuples():
        tipo, comparable, nota = CLASIFICACION[r.n]
        ruido = float(rng.normal(0, sd))                      # la versión 1 es la estimación central (sin ruido)
        crudo = float(r.plazo * t_dia[tipo] * np.exp(ruido if version > 1 else 0.0))
        ton = float(np.round(np.clip(crudo, 25, 200)))
        crew = datos.cuadrilla(cuad, ton)
        for j in (7, 8, 9):                                  # armado, soldeo, limpieza: variación de cuadrilla
            crew[j] = max(1, crew[j] + int(rng.integers(-1, 2)))
        dext = datos.dias_externos(ext, ton)
        feats = dict(piezas_por_t=float(np.exp(rng.normal(np.log(8), 0.5))), pct_planchas=float(rng.beta(2, 8)),
                     m2_pintura=float(np.round(np.exp(rng.normal(np.log(14), 0.3)) * ton, 1)),
                     montaje=int(rng.random() < .35), contratista=str(rng.choice(CONTRATISTAS, p=[.3, .25, .2, .15, .1])))
        con.execute('''UPDATE proyecto SET tipo_estructura_id=?, toneladas=?, fuente_tonelaje='Imputada', codigo_muestra=?
                       WHERE id=?''', (tipo_id[tipo], ton, 100 + r.n, r.pid))
        for o in range(1, 14):
            dias = dext[0] if o == 7 else dext[1] if o == 12 else reparto[o] * r.plazo
            con.execute('''INSERT INTO proyecto_proceso (proyecto_id, proceso_id, n_personas, dias_plan, hh_ratio_vigente, fuente)
                           VALUES (?,?,?,?,?,?)''', (r.pid, proc[o], int(crew[o - 1]), float(max(1, round(dias))),
                                                    float(ton * rv.loc[tipo].values[o - 1]), 'Imputado exp12'))
        con.execute('INSERT INTO sim_feature (proyecto_id, n_piezas, piezas_por_t, pct_planchas, m2_pintura, montaje, contratista) '
                    'VALUES (?,?,?,?,?,?,?)', (r.pid, int(round(feats['piezas_por_t'] * ton)), feats['piezas_por_t'],
                                               feats['pct_planchas'], feats['m2_pintura'], feats['montaje'], feats['contratista']))
        for col, origen, regla in (('tipo_estructura_id', 'Imputado', 'clasificado por el nombre'),
                                   ('toneladas', 'Imputado', 'plazo programado × t/día medio del tipo (22 estimadas); versiones 2+ con ruido lognormal'),
                                   ('proyecto_proceso', 'Imputado', 'reglas de los 25 (cuadrilla, días, ratio)'),
                                   ('sim_feature', 'Simulado', 'mismas distribuciones que los 25')):
            con.execute('INSERT INTO procedencia (tabla, columna, proyecto_id, origen, regla, fuente) VALUES (?,?,?,?,?,?)',
                        ('proyecto', col, r.pid, origen, f'{regla}; versión {version}', 'scripts/exp12_historico_completo.py'))
        fichas.append(dict(version=version, pid=r.pid, n_registro=r.n, tipo=tipo, toneladas=ton, toneladas_recortada=ton != round(crudo),
                           comparable=comparable, nota=nota, **feats))
    originales13 = [int(x) for x in faltan.pid]
    con.execute('UPDATE proyecto SET en_muestra = 1 WHERE n_registro IS NOT NULL')   # en la copia: los 38 tienen ficha
    con.commit()
    con.close()
    return originales13, pd.DataFrame(fichas), dict(t_por_dia={k: float(v) for k, v in t_dia.items()}, sd_log=sd)


def preparar_politicas(P, originales13, plan, sin_qrf):
    muestra = [p.pid for p in P]                             # las políticas se aplican a los 38
    for p in P:
        p.en_muestra = p.pid not in originales13             # el colchón se calibra con los 13 originales
    return politicas(plan, muestra, P, sin_qrf)


def correr(args):
    semilla, nombre, factores, fin_base, originales13 = args
    warnings.filterwarnings('ignore')
    con = datos.conectar()
    P, par = generar(con, semilla)
    plan = Planificador(con, fin_base)
    sin_qrf = Planificador(con, fin_base, predictor=PhiEmpirico) if nombre.startswith('E') else object()
    pol = next(x for x in preparar_politicas(P, originales13, plan, sin_qrf) if x.nombre.startswith(nombre))
    res = Gemelo(P, par, pol, factores, registrar=False).correr()
    costo = {}
    for pid, _t, _pal, c in res.palancas:
        costo[pid] = costo.get(pid, 0.0) + c
    filas = []
    for p in P:
        comp, fin = res.compromiso[p.pid], fecha(res.fin[p.pid])
        tarde = max(0, (fin - comp).days)
        filas.append(dict(semilla=semilla, politica=pol.nombre, pid=p.pid, original25=p.pid not in originales13,
                          compromiso=str(comp), fin=str(fin), tarde=tarde, penalidad=float(tarde), costo=costo.get(p.pid, 0.0),
                          lead=(comp - p.ini).days + 1, p_inicio=getattr(pol, 'p_cumplir', {}).get(p.pid, np.nan)))
    con.close()
    return filas


def backtest(P, plan, originales13, R):
    filas = []
    for p in sorted(P, key=lambda x: x.ini):
        res = plan.cotizar(p, p.ini, 0.80, R=R)
        p50, p80 = _a_date(res.fecha_alpha(0.5)), _a_date(res.fecha_alpha(0.8))
        previos = [q for q in P if q.fr < p.ini]
        filas.append(dict(pid=p.pid, original25=p.pid not in originales13, inicio=str(p.ini), fecha_cotizador=str(p.fp),
                          fin_real=str(p.fr), p50=str(p50), p80=str(p80), atrasado=bool(p.fr > p.fp),
                          real_antes_p50=bool(p.fr <= p50), real_antes_p80=bool(p.fr <= p80),
                          err_p50_dlab=dias_lab(p.ini, p.fr) - dias_lab(p.ini, p50),
                          err_cotizador_dlab=dias_lab(p.ini, p.fr) - dias_lab(p.ini, p.fp),
                          p_atraso=1.0 - float(res.prob_cumplir(str(p.fp))),
                          p_atraso_base=float(np.mean([q.fr > q.fp for q in previos])) if len(previos) >= 3 else np.nan,
                          entrenado_con=len(previos)))
    return pd.DataFrame(filas)


def version_k(k, workers, prueba):
    t0 = time.time()
    db = RAIZ / 'data' / f'steelser_completa_v{k}.db'
    shutil.copyfile(ORIGINAL, db)
    originales13, fichas, regla = completar(db, k)
    os.environ['EXP12_DB'] = str(db)
    datos.DB = db
    fichas.to_csv(SALIDA / f'fichas_v{k}.csv', index=False)
    con = datos.conectar()
    P, par = generar(con, SEMILLA)
    assert len(P) == 38
    factores, mae, _, _ = calibrar_robusto(P, workers=workers, iteraciones=2 if prueba else 30)
    print(f'[v{k}] calibración: error medio {mae:.2f} d ({time.time() - t0:.0f} s)', flush=True)
    sim0 = Gemelo(P, par, None, factores)
    res0 = sim0.correr()
    exportar.guardar_base(con, P, par, factores, SEMILLA)
    exportar.guardar_mundo(con, sim0, res0)
    exportar.guardar_esperas(con, sim0, res0)
    v, antes, despues = calibrar_crp(sim0, res0, originales13)
    con.execute('INSERT INTO gem_meta VALUES (?,?)', ('lam_crp', json.dumps([float(x) for x in vector(v)])))
    con.commit()
    fin_base = {pid: fecha(t) for pid, t in res0.fin.items()}
    con.close()
    print(f'[v{k}] CRP: sesgo {antes.mean():+.1f} -> {despues.mean():+.1f} d', flush=True)
    semillas = SEMILLAS_EVAL[:1] if prueba else SEMILLAS_EVAL
    pols = ('A0', 'C1', 'D2') if prueba else POLITICAS
    filas = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for f in ex.map(correr, [(s, n, factores, fin_base, originales13) for s in semillas for n in pols]):
            filas += f
            otd = 100 * np.mean([x['tarde'] == 0 for x in f])
            print(f'[v{k}] {f[0]["politica"]:34} semilla {f[0]["semilla"]}: OTD {otd:.0f} % ({time.time() - t0:.0f} s)', flush=True)
    con = datos.conectar()
    P, _ = generar(con, SEMILLA)
    bt = backtest(P, Planificador(con, {p.pid: p.fr for p in P}), originales13, 200 if prueba else 1000)
    con.close()
    bt.assign(version=k).to_csv(SALIDA / f'backtest_v{k}.csv', index=False)
    pd.DataFrame(filas).assign(version=k).to_csv(SALIDA / f'gemelo_v{k}.csv', index=False)     # se escribe al final: marca de completa
    (SALIDA / f'meta_v{k}.json').write_text(json.dumps(dict(
        version=k, calibracion_mae=mae, crp_sesgo=float(despues.mean()), regla_toneladas=regla,
        factores_en_limite=int(sum(f <= 0.1501 or f >= 9.99 for f in factores.values())), prueba=prueba), indent=1), encoding='utf-8')
    print(f'[v{k}] lista en {time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    arg = lambda n, d: int(a[a.index(n) + 1]) if n in a else d
    prueba = '--prueba' in a
    if prueba:
        SALIDA = SALIDA / 'prueba'
    SALIDA.mkdir(parents=True, exist_ok=True)
    for k in range(1, (1 if prueba else arg('--versiones', 5)) + 1):
        if (SALIDA / f'gemelo_v{k}.csv').exists() and not prueba:
            print(f'[v{k}] ya existe, se omite', flush=True)
            continue
        version_k(k, arg('--workers', 2), prueba)
