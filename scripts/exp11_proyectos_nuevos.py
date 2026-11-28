"""Experimento 11: cartera de proyectos NUEVOS (SIMULADOS) cotizados a mano y con SteelPlan.

Pregunta: si Steelser recibiera desde octubre de 2026 una cartera de proyectos parecidos a los de su historia, ¿qué pasa
si sigue cotizando la fecha de entrega como hoy (a mano) frente a cotizarla con SteelPlan?

1. Proyectos nuevos por remuestreo (bootstrap) de los 25 proyectos de la muestra: se sortea un proyecto «padre» sin
   reemplazo y se copian su tipo, contratista y variables con ruido (toneladas × lognormal σ 0.25). Las horas reales,
   lotes, fallas y proveedores salen del mismo generador del gemelo (`dss.gemelo.generador.armar`).
2. Cotización manual (A0): el plazo que el cotizador habría dado, según su propia práctica histórica:
   log(días laborables cotizados) = a + b·log(t), ajustado en los 25 proyectos, más un residuo remuestreado.
3. Calibración del gemelo para la cartera (mismo método que la historia, `calibrar_robusto`): a cada proyecto nuevo se
   le sortea un desenlace «como lo haría Steelser» (a tiempo con prob. 26/38; si no, un atraso real de los 12 atrasados)
   y se ajusta su factor de ritmo para que, cotizado a mano, la MEDIANA de 5 semillas de calibración reproduzca ese
   desenlace. La evaluación usa otras 20 semillas (fuera de muestra).
4. Políticas sobre los MISMOS proyectos y el MISMO azar: A0 manual, C1 colchón fijo, D1 SteelPlan α = 0.80,
   D2 SteelPlan α*. SteelPlan está entrenado solo con la historia 2019–2026 (no ve el resultado de los nuevos).
5. Réplicas: el azar de ejecución (horas, fallas, proveedores) cambia con la semilla; la cartera y las cotizaciones
   manuales quedan fijas.
6. SteelPlan cotiza el día de la oferta SIN avance del proyecto (`FechaOferta`): en el gemelo, `avance()` antes de que
   arranque la ingeniería devuelve la ingeniería como terminada y acortaría la fecha (ver docs/analisis).

Nada se escribe en la base de datos: solo CSV en data/resultados/exp11_*.csv.
Uso: py scripts/exp11_proyectos_nuevos.py [--n 12] [--replicas 10] [--workers 4]
"""
import bisect
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dss.c3_montecarlo import Proyecto, alpha_optimo                          # noqa: E402
from dss.datos import conectar, ratio_vigente, modelo_cuadrilla, cuadrilla    # noqa: E402
from dss.gemelo.calendario import LABORABLES, a_fecha, fecha                  # noqa: E402
from dss.gemelo.calibrar import dias_lab, objetivo, SEMILLAS_CALIB, HOLGURA_ROBUSTA                                     # noqa: E402
from dss.gemelo.generador import ProyectoG, generar, armar, _phi, PRECIO_T, CONTRATISTAS, SEMILLA, generar_paradas  # noqa: E402
from dss.gemelo.motor import Gemelo                                           # noqa: E402
from dss.gemelo.politicas import Planificador, ComoSeHizo, ColchonFijo, FechaDSS, colchon_calibrado  # noqa: E402

warnings.filterwarnings('ignore')
DATA = Path(__file__).resolve().parent.parent / 'data' / 'resultados'
SEMILLA_CARTERA = 2711
PID0 = 9001
INICIO_CARTERA = date(2026, 10, 1)
CO_PCT_DIA = 100 * 0.005 * 0.16          # costo comercial por día de plazo extra (mismo supuesto del exp. 6)


def _laborable(d):
    i = bisect.bisect_left([x.toordinal() for x in LABORABLES], d.toordinal())
    return LABORABLES[i]


def _sumar_lab(ini, n):
    i = bisect.bisect_left([x.toordinal() for x in LABORABLES], ini.toordinal())
    return LABORABLES[i + max(int(round(n)) - 1, 0)]


def cartera(con, n=12):
    """Atributos fijos de la cartera (no dependen de la réplica) y modelo del cotizador manual."""
    rng = np.random.default_rng(SEMILLA_CARTERA)
    M = pd.read_sql('''SELECT p.id pid, t.nombre tipo, p.toneladas ton, p.fecha_inicio ini, p.fecha_fin_plan fp,
                       f.piezas_por_t, f.pct_planchas, f.m2_pintura, f.montaje, f.contratista
                       FROM proyecto p JOIN tipo_estructura t ON t.id=p.tipo_estructura_id
                       JOIN sim_feature f ON f.proyecto_id=p.id WHERE p.en_muestra=1''', con)
    M['L'] = [dias_lab(a_fecha(a), a_fecha(b)) for a, b in zip(M.ini, M.fp)]
    b, a = np.polyfit(np.log(M.ton), np.log(M.L), 1)
    resid = np.log(M.L) - (a + b * np.log(M.ton))
    padres = rng.choice(len(M), n, replace=False)
    filas = []
    for k, j in enumerate(padres):
        m = M.iloc[j]
        ton = float(np.clip(m.ton * np.exp(rng.normal(0, 0.25)), 25, 250))
        ini = _laborable(INICIO_CARTERA + timedelta(days=int(k * 26 + rng.integers(0, 6))))
        L = float(np.exp(a + b * np.log(ton) + rng.choice(resid)))
        filas.append(dict(pid=PID0 + k, codigo=f'N{k + 1:02d}', padre=int(m.pid), tipo=m.tipo, ton=round(ton, 1), ini=ini,
                          fp=_sumar_lab(ini, L), dias_lab_manual=int(round(L)),
                          piezas_por_t=float(m.piezas_por_t * np.exp(rng.normal(0, 0.1))),
                          pct_planchas=float(np.clip(m.pct_planchas * np.exp(rng.normal(0, 0.1)), 0.02, 0.9)),
                          m2_pintura_t=float(m.m2_pintura / m.ton * np.exp(rng.normal(0, 0.1))), montaje=bool(m.montaje),
                          contratista=m.contratista if m.contratista in CONTRATISTAS else list(CONTRATISTAS)[k % 5],
                          factor=1.4))
    C = pd.DataFrame(filas)
    # desenlace objetivo «como Steelser» (para calibrar el gemelo, no lo ve SteelPlan)
    real = pd.read_sql('SELECT dias_retraso d FROM proyecto WHERE n_registro IS NOT NULL', con).d.values
    atr = real[real > 0]
    tarde = rng.random(n) < len(atr) / len(real)
    C['retraso_objetivo'] = np.where(tarde, rng.choice(atr, n), 0).astype(int)
    C['fr'] = [fp + timedelta(days=int(d)) for fp, d in zip(C.fp, C.retraso_objetivo)]
    return C, dict(a=float(a), b=float(b), sd_resid=float(resid.std()))


def proyectos_nuevos(con, C, semilla):
    """ProyectoG del gemelo para la cartera C, con el azar de ejecución de la réplica `semilla`."""
    rv = ratio_vigente(con)
    par = modelo_cuadrilla(con)
    out, cid = [], 10_000_000
    for r in C.itertuples():
        rng = np.random.default_rng([semilla, r.pid])
        feats = dict(piezas_por_t=r.piezas_por_t, pct_planchas=r.pct_planchas, m2_pintura=r.m2_pintura_t * r.ton,
                     montaje=r.montaje)
        hh_ratio = r.ton * rv.loc[r.tipo].values
        phi = _phi(rng, dict(ton=r.ton), None, r.contratista, r.ini.year, feats)
        p = ProyectoG(pid=r.pid, cod=None, nombre=r.codigo, tipo=r.tipo, ton=r.ton, ini=r.ini, fp=r.fp, fr=getattr(r, 'fr', r.fp),
                      en_muestra=True, presupuesto=float(r.ton * PRECIO_T * np.exp(rng.normal(0, .15))),
                      contratista=r.contratista, crew=np.maximum(cuadrilla(par, r.ton).astype(float), 1.0), feats=feats,
                      hh_ratio=hh_ratio, phi=phi, hh=hh_ratio * phi, semilla=int(rng.integers(1 << 30)))
        cid = armar(p, rng, cid)
        out.append(p)
    return out


class PlanNuevos(Planificador):
    """El mismo planificador del exp. 6; para un proyecto nuevo toma las variables del propio proyecto (no de la BD)."""

    def proyecto(self, p, inicio):
        if p.pid < PID0:
            return super().proyecto(p, inicio)
        return Proyecto(tipo=p.tipo, ton=p.ton, inicio=str(inicio), presupuesto=100.0, pct_planchas=p.feats['pct_planchas'],
                        piezas_por_t=p.feats['piezas_por_t'], m2_pintura_t=p.feats['m2_pintura'] / p.ton,
                        montaje=bool(p.feats['montaje']), id=p.pid, cuadrilla=p.crew, ext_dias=None)


def _fin_historia(con):
    r = pd.read_sql("SELECT pid, fin FROM gem_resultado WHERE politica LIKE 'A0%' AND replica=?", con, params=(SEMILLA,))
    return {int(a): a_fecha(b) for a, b in zip(r.pid, r.fin)}


class FechaOferta(FechaDSS):
    """La fecha de SteelPlan el día de la oferta: el proyecto aún no avanza (sin `sim`, igual que en la plataforma)."""

    def compromiso(self, sim, p):
        res = self.plan.cotizar(p, p.ini, self.alpha)
        f = pd.Timestamp(res.fecha_alpha(self.alpha)).date()
        self.p_cumplir[p.pid] = res.prob_cumplir(str(f))
        return f


def _politicas(plan, muestra, n_colchon):
    return [ComoSeHizo(), ColchonFijo(n_colchon), FechaOferta(plan, muestra, 0.80, 'D1 SteelPlan α=0.80'),
            FechaOferta(plan, muestra, alpha_optimo(), 'D2 SteelPlan α*')]


def _duracion(args):
    semilla, C, factores = args
    con = conectar()
    P = proyectos_nuevos(con, C, semilla)
    con.close()
    r = Gemelo(P, generar_paradas(semilla), None, factores, registrar=False).correr()
    return {p.pid: dias_lab(p.ini, fecha(r.fin[p.pid])) for p in P}


def calibrar_cartera(C, iteraciones=30, lim=(0.15, 10.0), workers=3):
    """Igual que `calibrar_robusto`, sobre la cartera nueva: factor por proyecto tal que la mediana de su duración en las 5
    semillas de calibración coincida con su desenlace objetivo (cotización manual)."""
    con = conectar()
    P = proyectos_nuevos(con, C, SEMILLA)
    con.close()
    obj = {p.pid: dias_lab(p.ini, objetivo(p, holgura_max=HOLGURA_ROBUSTA)) for p in P}
    f = {p.pid: 1.4 for p in P}
    mejor = (1e9, dict(f))
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for it in range(iteraciones):
            usado = dict(f)
            dur = list(ex.map(_duracion, [(s, C, usado) for s in SEMILLAS_CALIB]))
            err = []
            paso = 1.0 if it < iteraciones // 2 else 0.6
            for pid in f:
                sim = float(np.median([d[pid] for d in dur]))
                err.append(sim - obj[pid])
                f[pid] = float(np.clip(f[pid] * (obj[pid] / max(sim, 1.0)) ** paso, *lim))
            mae = float(np.mean(np.abs(err)))
            if mae < mejor[0]:
                mejor = (mae, usado)
            if mae < 0.5:
                break
    return mejor[1], mejor[0]


def correr(args):
    semilla, i_pol, C, n_colchon = args
    warnings.filterwarnings('ignore')
    con = conectar()
    P = proyectos_nuevos(con, C, semilla)
    plan = PlanNuevos(con, _fin_historia(con))
    pol = _politicas(plan, [p.pid for p in P], n_colchon)[i_pol]
    pol.nombre = pol.nombre.replace('A0 como se hizo', 'A0 cotización manual')
    t0 = time.time()
    sim = Gemelo(P, generar_paradas(semilla), pol, dict(zip(C.pid, C.factor)), registrar=False)
    res = sim.correr()
    filas = []
    for p in P:
        comp = res.compromiso[p.pid]
        fin = fecha(res.fin[p.pid])
        tarde = max(0, (fin - comp).days)
        filas.append(dict(semilla=semilla, politica=pol.nombre, pid=p.pid, codigo=p.nombre, compromiso=str(comp), fin=str(fin),
                          tarde=tarde, penalidad=float(tarde), lead=(comp - p.ini).days + 1,
                          p_cumplir=getattr(pol, 'p_cumplir', {}).get(p.pid, np.nan)))
    con.close()
    return filas, time.time() - t0


def cotizaciones(con, C):
    """Lo que vería el cotizador en la plataforma el día de la oferta (réplica base): su fecha manual con la probabilidad y la
    penalidad esperada que le asigna SteelPlan, y la fecha que recomienda SteelPlan."""
    P = proyectos_nuevos(con, C, SEMILLA + 101)
    plan = PlanNuevos(con, _fin_historia(con))
    a_star = alpha_optimo()
    filas = []
    for p, r in zip(P, C.itertuples()):
        res = plan.cotizar(p, p.ini, a_star)
        f_dss = pd.Timestamp(res.fecha_alpha(a_star)).date()
        filas.append(dict(codigo=r.codigo, tipo=r.tipo, ton=r.ton, inicio=str(p.ini), fecha_manual=str(p.fp),
                          plazo_manual=(p.fp - p.ini).days + 1, p_manual=round(res.prob_cumplir(str(p.fp)), 3),
                          penalidad_esp_manual=round(res.penalidad_esperada(str(p.fp)), 2),
                          fecha_steelplan=str(f_dss), plazo_steelplan=(f_dss - p.ini).days + 1,
                          p_steelplan=round(res.prob_cumplir(str(f_dss)), 3),
                          penalidad_esp_steelplan=round(res.penalidad_esperada(str(f_dss)), 2),
                          fecha_p50=str(pd.Timestamp(res.fecha_alpha(0.5)).date())))
    return pd.DataFrame(filas)


def resumen(df):
    base = df[df.politica.str.startswith('A0')].set_index(['semilla', 'pid']).lead
    df = df.copy()
    df['plazo_extra'] = df.lead.values - base.reindex(list(zip(df.semilla, df.pid))).values
    df['total_ajustado'] = df.penalidad + CO_PCT_DIA * df.plazo_extra
    g = df.groupby('politica', sort=False)
    t = g.agg(OTD=('tarde', lambda s: 100 * (s == 0).mean()), retraso_dias=('tarde', 'mean'),
              atrasados_4d_o_mas=('tarde', lambda s: 100 * (s >= 4).mean()), penalidad=('penalidad', 'mean'),
              plazo=('lead', 'mean'), plazo_extra=('plazo_extra', 'mean'), total_ajustado=('total_ajustado', 'mean'),
              p_cumplir_prometida=('p_cumplir', 'mean')).round(2)
    t['OTD_sd_replicas'] = df.groupby(['politica', 'semilla']).tarde.apply(lambda s: 100 * (s == 0).mean()) \
                             .groupby('politica').std().reindex(t.index).round(1)
    a0 = df[df.politica.str.startswith('A0')].set_index(['semilla', 'pid'])
    pruebas = []
    rng = np.random.default_rng(0)
    for pol in t.index[1:]:
        x = df[df.politica == pol].set_index(['semilla', 'pid']).reindex(a0.index)
        gana = int(((x.tarde == 0) & (a0.tarde > 0)).sum())
        pierde = int(((x.tarde > 0) & (a0.tarde == 0)).sum())
        p = binomtest(gana, gana + pierde, 0.5).pvalue if gana + pierde else 1.0
        # bootstrap por proyecto (las réplicas de un mismo proyecto no son independientes)
        d = (x.tarde.values - a0.tarde.values).reshape(-1)
        dpp = pd.Series(d, index=a0.index).groupby(level='pid').mean().values
        bs = np.array([dpp[rng.integers(0, len(dpp), len(dpp))].mean() for _ in range(4000)])
        pruebas.append(dict(politica=pol, mejora_OTD_pts=round(t.loc[pol, 'OTD'] - t.iloc[0].OTD, 1), gana=gana, pierde=pierde,
                            p_mcnemar=round(p, 4), dif_retraso_dias=round(d.mean(), 2),
                            ic95_lo=round(np.quantile(bs, .025), 2), ic95_hi=round(np.quantile(bs, .975), 2)))
    return t, pd.DataFrame(pruebas)


def main(n=12, replicas=10, workers=4):
    t0 = time.time()
    con = conectar()
    C, cot_manual = cartera(con, n)
    P_hist, _ = generar(con, SEMILLA)
    n_colchon = colchon_calibrado(P_hist)
    print(f'Cartera de {n} proyectos nuevos; cotizador manual: log L = {cot_manual["a"]:.2f} + {cot_manual["b"]:.2f}·log t '
          f'(σ residual {cot_manual["sd_resid"]:.2f}); colchón C1 = +{n_colchon} d lab.')
    factores, mae = calibrar_cartera(C)
    C['factor'] = C.pid.map(factores)
    print(f'Gemelo calibrado para la cartera: error medio de la mediana {mae:.2f} días laborables')
    C.assign(ini=C.ini.astype(str), fp=C.fp.astype(str), fr=C.fr.astype(str)).to_csv(DATA / 'exp11_cartera.csv', index=False)
    cot = cotizaciones(con, C)
    cot.to_csv(DATA / 'exp11_cotizaciones.csv', index=False)
    con.close()
    print(cot.to_string(index=False))
    semillas = [SEMILLA + 101 * k for k in range(1, replicas + 1)]   # fuera de las semillas de calibración
    tareas = [(s, i, C, n_colchon) for s in semillas for i in range(4)]
    filas = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for f, seg in ex.map(correr, tareas):
            filas += f
            print(f'  {f[0]["politica"]:28} semilla {f[0]["semilla"]}: {seg:.0f} s', flush=True)
    df = pd.DataFrame(filas)
    df.to_csv(DATA / 'exp11_resultados.csv', index=False)
    t, pr = resumen(df)
    t.to_csv(DATA / 'exp11_resumen.csv')
    pr.to_csv(DATA / 'exp11_pruebas.csv', index=False)
    pd.set_option('display.width', 250)
    print(t.to_string())
    print(pr.to_string(index=False))
    print(f'Listo en {time.time() - t0:.0f} s')


if __name__ == '__main__':
    a = sys.argv[1:]
    main(int(a[a.index('--n') + 1]) if '--n' in a else 12, int(a[a.index('--replicas') + 1]) if '--replicas' in a else 10,
         int(a[a.index('--workers') + 1]) if '--workers' in a else 4)
