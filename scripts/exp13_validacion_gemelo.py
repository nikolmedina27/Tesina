"""Experimento 13 (plan docs/plan/11): simulación en el gemelo, escenarios E1-E4. TODO SIMULADO.

Trabaja sobre una COPIA de la base (data/steelser_validacion.db); la principal no se modifica.
Pasos:  --prep    copia la base, calibra el gemelo y regenera en la copia la historia con que aprende SteelPlan
        (corrida)  cotiza una vez, ajusta parámetros con semillas de ajuste (E1) y evalúa con semillas disjuntas.
Las cotizaciones se calculan al inicio de cada proyecto y no dependen de la réplica: la réplica cambia el mundo.

Uso: py scripts/exp13_validacion_gemelo.py --prep --workers 3
     py scripts/exp13_validacion_gemelo.py --reps 50 --workers 6 [--salida val]
"""
import bisect
import hashlib
import json
import shutil
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from dss import datos                                                          # noqa: E402
ORIGINAL = RAIZ / 'data' / 'steelser.db'
datos.DB = RAIZ / 'data' / 'steelser_validacion.db'            # los procesos hijos también pasan por aquí

from dss.c2_modelo import PhiEmpirico                                          # noqa: E402
from dss.c3_montecarlo import alpha_optimo                                     # noqa: E402
from dss.gemelo import exportar, generador                                     # noqa: E402
from dss.gemelo.calendario import fecha, LABORABLES                            # noqa: E402
from dss.gemelo.calibrar import calibrar_robusto, dias_lab, SEMILLAS_CALIB     # noqa: E402
from dss.gemelo.calibrar_dss import calibrar_crp, vector                       # noqa: E402
from dss.gemelo.motor import Gemelo, Politica                                  # noqa: E402
from dss.gemelo.politicas import Planificador, colchon_calibrado, _a_date      # noqa: E402

warnings.filterwarnings('ignore')
SEM_AJUSTE = tuple(range(7001, 7011))
SEM_EVAL0 = 100_001
REJILLA = {'SteelPlan': (0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 0.97),
           'Sin QRF': (0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 0.97),
           'Colchón fijo (L1)': (0, 2, 4, 6, 8, 10, 12),
           'Promedio histórico (L2)': (0, 4, 8, 12, 16, 20, 24)}
ESCENARIOS = {'E1 típico': {}, 'E2 carga 105 %': dict(carga=1.05),
              'E3 disponibilidad 70 %': dict(disp=0.70), 'E4 proveedores y deriva': dict(prov=2.0, deriva=1.20)}
META_OTD = 85.0
COLUMNAS = ['escenario', 'semilla', 'metodo', 'parametro', 'pid', 'compromiso', 'fin', 'tarde', 'plazo', 'plazo_cotizador']


class FechasFijas(Politica):
    def __init__(self, fechas):
        self.fechas, self.nombre = fechas, 'fechas fijas'

    def compromiso(self, sim, p):
        return self.fechas.get(p.pid, p.fp)


class Inicio:
    """Estado de la planta al cotizar un proyecto: nada avanzado."""
    paquetes = []

    def avance(self, pid):
        return np.zeros(13)


def mundo(semilla, esc):
    """Proyectos y paradas de una réplica, con los cambios del escenario (SteelPlan no los conoce)."""
    cfg = ESCENARIOS[esc]
    original = list(generador.MTBF_H)
    if 'disp' in cfg:                       # disponibilidad = MTBF / (MTBF + MTTR medio); lognormal: media = mediana·e^0.32
        a = cfg['disp']
        generador.MTBF_H[:] = [m * np.exp(0.32) * a / (1 - a) for m in generador.MTTR_H]
    con = datos.conectar()
    P, par = generador.generar(con, semilla)
    con.close()
    generador.MTBF_H[:] = original
    for p in P:
        k = cfg.get('carga', 1.0) * (cfg.get('deriva', 1.0) if p.ini.year >= 2024 else 1.0)
        if k != 1.0:
            p.hh = p.hh * k
            for c in p.conjuntos:
                c.hh = {o: h * k for o, h in c.hh.items()}
        s = cfg.get('prov')
        if s:                               # dispersión × s alrededor de la mediana (en logaritmos)
            amp = lambda d, med: float(med * (d / med) ** s)
            p.lead_compra = {i: amp(d, 6) for i, d in p.lead_compra.items()}
            p.lead_doblez = [amp(d, 4) for d in p.lead_doblez]
            p.lead_pintura = [amp(d, 7) for d in p.lead_pintura]
    return P, par


def correr(args):
    """Una réplica de un escenario: todas las alternativas de fecha sobre el MISMO mundo."""
    semilla, esc, alternativas, factores, orden = args
    filas = []
    for i in orden:
        metodo, par_m, fechas = alternativas[i]
        P, par = mundo(semilla, esc)
        r = Gemelo(P, par, FechasFijas(fechas), factores, registrar=False).correr()
        for p in P:
            if p.en_muestra:
                comp, fin = r.compromiso[p.pid], fecha(r.fin[p.pid])
                filas.append((esc, semilla, metodo, par_m, p.pid, str(comp), str(fin), max(0, (fin - comp).days),
                              (comp - p.ini).days + 1, (p.fp - p.ini).days + 1))
    return filas


def preparar(workers, rehacer=False):
    t0 = time.time()
    if datos.DB.exists() and not rehacer:
        con = datos.conectar()
        listo = con.execute("SELECT 1 FROM sqlite_master WHERE name='gem_meta'").fetchone() and             con.execute("SELECT 1 FROM gem_meta WHERE clave='fin_base'").fetchone()
        con.close()
        if listo:
            print('La copia ya está preparada; se conserva (--rehacer para repetir)')
            return
    shutil.copyfile(ORIGINAL, datos.DB)
    con = datos.conectar()
    P, par = generador.generar(con, generador.SEMILLA)
    con.close()
    factores, mae, _, _ = calibrar_robusto(P, workers=workers, verbose=True)
    sim = Gemelo(P, par, None, factores)
    res = sim.correr()
    con = datos.conectar()
    exportar.guardar_base(con, P, par, factores, generador.SEMILLA)
    con.execute('INSERT INTO gem_meta VALUES (?,?)', ('calibracion', json.dumps(dict(modo='robusta', semillas=list(SEMILLAS_CALIB)))))
    exportar.guardar_mundo(con, sim, res)
    exportar.guardar_esperas(con, sim, res)
    v, _, _ = calibrar_crp(sim, res, [p.pid for p in P if not p.en_muestra])
    con.execute('INSERT INTO gem_meta VALUES (?,?)', ('lam_crp', json.dumps([float(x) for x in vector(v)])))
    con.execute('INSERT INTO gem_meta VALUES (?,?)', ('fin_base', json.dumps({p.pid: str(fecha(res.fin[p.pid])) for p in P})))
    con.commit()
    con.close()
    print(f'Preparado: error de calibración {mae:.2f} d; {time.time() - t0:.0f} s')


def cotizar():
    """Fechas de todas las alternativas. Devuelve (alternativas, factores, tabla de cotizaciones)."""
    con = datos.conectar()
    meta = dict(con.execute('SELECT clave, valor FROM gem_meta'))
    factores = {int(k): v for k, v in json.loads(meta['factores']).items()}
    fin_base = {int(k): _a_date(v) for k, v in json.loads(meta['fin_base']).items()}
    P, _ = generador.generar(con, generador.SEMILLA)
    muestra = [p for p in P if p.en_muestra]
    planes = {'SteelPlan': Planificador(con, fin_base), 'Sin QRF': Planificador(con, fin_base, predictor=PhiEmpirico)}
    ordinales = [d.toordinal() for d in LABORABLES]

    def sumar(base, n):
        i = bisect.bisect_right(ordinales, base.toordinal()) - 1
        return LABORABLES[min(max(i + int(n), 0), len(LABORABLES) - 1)]

    alts, tabla = [('Cotizador', 0.0, {})], []
    for nombre, plan in planes.items():
        niveles = sorted(set(REJILLA[nombre]) | {0.80, round(alpha_optimo(), 4)})
        fechas = {a: {} for a in niveles}
        for p in muestra:
            t0 = time.time()
            res = plan.cotizar(p, p.ini, 0.80, sim=Inicio())
            seg = time.time() - t0
            for a in niveles:
                fechas[a][p.pid] = _a_date(res.fecha_alpha(a))
            tabla.append(dict(metodo=nombre, pid=p.pid, cod=p.cod, inicio=str(p.ini), fecha_cotizador=str(p.fp),
                              fin_real=str(p.fr), p50=str(res.fecha_alpha(0.5)), p80=str(res.fecha_alpha(0.8)),
                              segundos=round(seg, 2), **{f'a{a}': str(fechas[a][p.pid]) for a in niveles}))
        alts += [(nombre, float(a), fechas[a]) for a in niveles]
        print(f'  cotizado: {nombre}', flush=True)
    con.close()
    for n in REJILLA['Colchón fijo (L1)']:
        alts.append(('Colchón fijo (L1)', float(n), {p.pid: sumar(p.fp, n) for p in muestra}))
    for n in REJILLA['Promedio histórico (L2)']:
        f = {}
        for p in muestra:
            prev = [q for q in muestra if q.fr < p.ini]
            if len(prev) < 6:
                f[p.pid] = p.fp                     # sin historia suficiente: la fecha del cotizador
            else:
                tasa = np.mean([dias_lab(q.ini, q.fr) / q.ton for q in prev])
                f[p.pid] = sumar(p.ini, round(tasa * p.ton) - 1 + n)
        alts.append(('Promedio histórico (L2)', float(n), f))
    return alts, factores, pd.DataFrame(tabla)


def guardar(df, ruta):
    """Escritura atómica: un corte de luz no deja un archivo a medias."""
    tmp = ruta.with_suffix('.tmp')
    df.to_csv(tmp, index=False)
    tmp.replace(ruta)


def simular(ex, semillas, escenarios, alts, factores, carpeta):
    """Cada réplica-escenario se guarda al terminar en `carpeta`; al relanzar, las ya guardadas no se repiten.
    La subcarpeta lleva la huella de fechas y factores: si cambian, no se mezclan resultados."""
    huella = hashlib.sha1(repr((sorted((m, p, sorted((k, str(v)) for k, v in f.items())) for m, p, f in alts),
                                sorted(factores.items()), sorted(ESCENARIOS.items()))).encode()).hexdigest()[:10]
    carpeta = carpeta / huella
    carpeta.mkdir(parents=True, exist_ok=True)
    partes, pendientes = [], {}
    for e, esc in enumerate(escenarios):
        for s in semillas:
            ruta = carpeta / f'{esc.split()[0]}_{s}.csv'
            partes.append(ruta)
            if not ruta.exists():
                orden = np.random.default_rng([s, e]).permutation(len(alts))      # orden aleatorio por réplica
                pendientes[ruta] = (s, esc, alts, factores, [int(i) for i in orden])
    print(f'  {len(partes) - len(pendientes)} ya guardadas, {len(pendientes)} por correr en {carpeta}', flush=True)
    t0 = time.time()
    futuros = {ex.submit(correr, t): ruta for ruta, t in pendientes.items()}
    for k, fut in enumerate(as_completed(futuros), 1):
        guardar(pd.DataFrame(fut.result(), columns=COLUMNAS), futuros[fut])
        print(f'  {k}/{len(pendientes)} réplicas-escenario ({time.time() - t0:.0f} s)', flush=True)
    return pd.concat([pd.read_csv(r) for r in partes], ignore_index=True)


def elegir(cal):
    """Misma regla para todos: el parámetro de menor plazo medio con OTD >= 85 % en ajuste; si ninguno, el mayor."""
    out = {}
    for m, rej in REJILLA.items():
        g = cal[(cal.metodo == m) & cal.parametro.isin([float(x) for x in rej])].groupby('parametro')
        t = pd.DataFrame(dict(otd=g.tarde.apply(lambda s: 100 * (s == 0).mean()), plazo=g.plazo.mean()))
        ok = t[t.otd >= META_OTD]
        x = float(ok.plazo.idxmin()) if len(ok) else float(max(rej))
        out[m] = dict(parametro=x, otd_ajuste=float(t.otd[x]), cumple=bool(len(ok)), en_borde=x in (min(rej), max(rej)))
    return out


def main(reps, workers, salida, n_ajuste):
    res = RAIZ / 'data' / 'resultados' / salida
    res.mkdir(parents=True, exist_ok=True)
    alts, factores, tabla = cotizar()
    tabla.to_csv(res / 'cotizaciones.csv', index=False)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        cal = simular(ex, SEM_AJUSTE[:n_ajuste], ['E1 típico'], alts, factores, res / 'partes_ajuste')
        cal.to_csv(res / 'ajuste.csv', index=False)
        elegido = elegir(cal)
        print(json.dumps(elegido, ensure_ascii=False, indent=1))
        nominal = {('Cotizador', 0.0), ('SteelPlan', 0.80), ('SteelPlan', round(alpha_optimo(), 4)), ('Sin QRF', 0.80)}
        usar = nominal | {(m, v['parametro']) for m, v in elegido.items()}
        finales = [a for a in alts if (a[0], a[1]) in usar]
        sem = [SEM_EVAL0 + i for i in range(reps)]
        ev = simular(ex, sem, list(ESCENARIOS), finales, factores, res / 'partes_eval')
    ev.to_csv(res / 'evaluacion.csv', index=False)
    import importlib.metadata as md
    (res / 'meta.json').write_text(json.dumps(dict(
        elegido=elegido, semillas_calibracion=list(SEMILLAS_CALIB), semillas_ajuste=list(SEM_AJUSTE[:n_ajuste]),
        semillas_evaluacion=sem, alpha_optimo=alpha_optimo(),
        versiones={x: md.version(x) for x in ['numpy', 'pandas', 'scikit-learn', 'quantile-forest']}),
        ensure_ascii=False, indent=1), encoding='utf-8')
    g = ev.groupby(['escenario', 'metodo', 'parametro'])
    print(pd.DataFrame(dict(OTD=g.tarde.apply(lambda s: 100 * (s == 0).mean()), plazo=g.plazo.mean())).round(1).to_string())


if __name__ == '__main__':
    a = sys.argv[1:]
    val = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
    if '--prep' in a:
        preparar(val('--workers', 3), '--rehacer' in a)
    else:
        main(val('--reps', 50), val('--workers', 6), val('--salida', 'val'), val('--ajuste', 10))
