"""Calibración del gemelo: un factor de ritmo por proyecto para que, con la política «como se hizo», el gemelo
reproduzca la historia real (Tabla 3).

Objetivo de cada proyecto (fecha en que queda listo para entregar):
  - si se atrasó: su fecha real de entrega;
  - si cumplió: su fecha planificada menos una holgura SIMULADA de 0 a 6 días laborables (no se sabe cuánto antes
    estuvo listo; la entrega real se pacta cerca de la fecha comprometida).
Así, con la fecha del cotizador, el gemelo da el mismo cumplimiento y los mismos atrasos que la realidad.

El factor escala las HH del proyecto y, con su raíz, los plazos de proveedores y servicios externos. Se itera porque
los proyectos comparten máquinas y grúas: cambiar uno mueve a los demás.

Dos variantes: `calibrar` (una semilla; reproduce la historia exacta con esa semilla, pero no generaliza a otro azar)
y `calibrar_robusto` (mediana sobre varias semillas; es la que usa exp6 por defecto desde el 8/11/2026).
"""
import bisect

import numpy as np

from .calendario import LABORABLES, fecha
from .motor import Gemelo

L = [d.toordinal() for d in LABORABLES]


def dias_lab(a, b):
    return bisect.bisect_right(L, b.toordinal()) - bisect.bisect_left(L, a.toordinal())


HOLGURA_MAX = 6          # días laborables máximos que un proyecto puntual quedó listo antes de su fecha (SUPUESTO)
# Holgura de la calibración robusta: elegida el 8/11/2026 como el valor (de 6, 12, 18, 24) con el que «como se hizo» iguala
# el OTD real (68.4 %) en las semillas de CALIBRACIÓN; se valida aparte con las réplicas de evaluación (docs/analisis/09).
HOLGURA_ROBUSTA = 18


def objetivo(p, semilla=2026, holgura_max=HOLGURA_MAX):
    """Fecha objetivo (ordinal de día laborable) del proyecto para la calibración. `holgura_max`: los proyectos que
    cumplieron quedaron listos entre 0 y `holgura_max` días laborables antes de su fecha (no hay dato real de cuándo)."""
    if p.fr > p.fp:
        return p.fr
    rng = np.random.default_rng([semilla, p.pid, 7])
    holgura = int(rng.integers(0, holgura_max + 1))
    i = bisect.bisect_right(L, p.fp.toordinal()) - 1 - holgura
    return LABORABLES[max(i, bisect.bisect_left(L, p.ini.toordinal()) + 5)]


SEMILLAS_CALIB = (1013, 3027, 4028, 5029, 6030)   # disjuntas de TODAS las de evaluación (2026 y 2026 + 101·k)
_MUNDOS = {}                                       # caché por proceso: semilla -> (proyectos, paradas)


def _mundo(semilla):
    if semilla not in _MUNDOS:
        from ..datos import conectar
        from .generador import generar
        con = conectar()
        _MUNDOS[semilla] = generar(con, semilla)
        con.close()
    return _MUNDOS[semilla]


def _correr_semilla(args):
    """Duración simulada (días laborables desde el inicio) de cada proyecto con una semilla y unos factores."""
    semilla, factores = args
    P, par = _mundo(semilla)
    r = Gemelo(P, par, eficiencia=factores, registrar=False).correr()
    return {p.pid: dias_lab(p.ini, fecha(r.fin[p.pid])) for p in P}


def calibrar_robusto(proyectos, semillas=SEMILLAS_CALIB, iteraciones=30, lim=(0.15, 10.0), workers=None, verbose=False,
                     holgura_max=HOLGURA_ROBUSTA):
    """Calibración ROBUSTA: un factor de ritmo por proyecto tal que la MEDIANA de su duración sobre varias realizaciones
    del azar (semillas) coincida con el objetivo histórico.

    La calibración simple (`calibrar`) ajusta cada factor con una sola semilla, y el factor termina absorbiendo la suerte
    de esa semilla: con otro azar, «como se hizo» da 41 % de OTD frente a 68 % real (docs/analisis/09). Aquí la suerte
    se promedia. Las semillas de calibración son distintas de las réplicas de evaluación de exp6, así que la validación
    con réplicas es fuera de muestra.

    Devuelve (factores, error medio absoluto de la mediana en días laborables, historial, errores por pid)."""
    from concurrent.futures import ProcessPoolExecutor
    f = {p.pid: 1.4 for p in proyectos}
    obj = {p.pid: dias_lab(p.ini, objetivo(p, holgura_max=holgura_max)) for p in proyectos}
    mejor = (1e9, dict(f), {})
    hist = []
    with ProcessPoolExecutor(max_workers=workers or min(len(semillas), 3)) as ex:    # 3: cabe en 8 GB de RAM
        for it in range(iteraciones):
            usado = dict(f)
            dur = list(ex.map(_correr_semilla, [(s, usado) for s in semillas]))
            err = {}
            paso = 1.0 if it < iteraciones // 2 else 0.6
            for p in proyectos:
                sim = float(np.median([d[p.pid] for d in dur]))
                err[p.pid] = sim - obj[p.pid]
                f[p.pid] = float(np.clip(f[p.pid] * (obj[p.pid] / max(sim, 1.0)) ** paso, *lim))
            mae = float(np.mean(np.abs(list(err.values()))))
            hist.append(mae)
            if mae < mejor[0]:
                mejor = (mae, usado, dict(err))
            if verbose:
                print(f'  iteración {it + 1}: error medio de la mediana {mae:.2f} d, máx {max(np.abs(list(err.values()))):.1f} d',
                      flush=True)
            if mae < 0.5:
                break
    return mejor[1], mejor[0], hist, mejor[2]


def calibrar(proyectos, paradas, iteraciones=30, lim=(0.15, 10.0), verbose=False):
    """Devuelve (factores {pid: f}, error medio absoluto en días laborables, historial, errores por pid)."""
    f = {p.pid: 1.4 for p in proyectos}
    obj = {p.pid: objetivo(p) for p in proyectos}
    mejor = (1e9, dict(f), {})
    hist = []
    for it in range(iteraciones):
        usado = dict(f)
        r = Gemelo(proyectos, paradas, eficiencia=usado).correr()
        err = {}
        for p in proyectos:
            meta = dias_lab(p.ini, obj[p.pid])
            sim = dias_lab(p.ini, fecha(r.fin[p.pid]))
            err[p.pid] = sim - meta
            paso = 1.0 if it < iteraciones // 2 else 0.6
            f[p.pid] = float(np.clip(f[p.pid] * (meta / max(sim, 1)) ** paso, *lim))
        mae = float(np.mean(np.abs(list(err.values()))))
        hist.append(mae)
        if mae < mejor[0]:
            mejor = (mae, usado, dict(err))
        if verbose:
            print(f'iteración {it + 1}: error medio {mae:.2f} d, máx {max(np.abs(list(err.values())))} d')
        if mae < 0.3:
            break
    return mejor[1], mejor[0], hist, mejor[2]
