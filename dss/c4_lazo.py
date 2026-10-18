"""C4 · Lazo de control cerrado: ¿el modelo de horas (C2) sigue siendo válido con los proyectos que se van cerrando?

Indicadores (capítulo III de la tesis, Ec. 14 y 15):
- Md = error reciente / error inicial − 1. El error es el de HH totales por proyecto,
  |HH_real − HH_P50| / HH_real, el mismo indicador con que se validó el modelo (MAPE_proyecto del experimento 1).
- PICP = fracción de (proyecto, proceso) con HH reales dentro del intervalo P10–P90 pronosticado.

Regla de reentrenamiento: Md > 0.30 o PICP < 0.70, siempre con al menos 3 proyectos cerrados desde el último
entrenamiento (la tesis lo exige para Md; se aplica también a PICP para no alertar por la variación de un solo proyecto).
Funciones puras: la plataforma les pasa los proyectos cerrados con sus horas reales y lo que el modelo pronosticó.
"""
import numpy as np

UMBRAL_MD = 0.30
UMBRAL_PICP = 0.70
MIN_PROYECTOS = 3


def error_proyecto(real, p50):
    """Error relativo de las HH totales del proyecto (procesos con tareo)."""
    real, p50 = np.asarray(real, float), np.asarray(p50, float)
    m = real > 0
    total = real[m].sum()
    return float(abs(total - p50[m].sum()) / total) if total > 0 else None


def cobertura(real, p10, p90):
    """(dentro, total) de procesos con HH reales dentro de [P10, P90]."""
    real, p10, p90 = (np.asarray(x, float) for x in (real, p10, p90))
    m = real > 0
    return int(((real >= p10) & (real <= p90) & m).sum()), int(m.sum())


def evaluar(proyectos, error_inicial):
    """proyectos: dicts con real, p10, p50, p90 (13,) de los proyectos cerrados desde el último entrenamiento.
    Devuelve los indicadores, si corresponde reentrenar y por qué."""
    filas = []
    for p in proyectos:
        e = error_proyecto(p['real'], p['p50'])
        if e is None:
            continue
        dentro, total = cobertura(p['real'], p['p10'], p['p90'])
        filas.append(dict(p, error=round(e, 4), dentro=dentro, procesos=total))
    n = len(filas)
    reciente = float(np.mean([f['error'] for f in filas])) if n else None
    md = reciente / error_inicial - 1 if n and error_inicial else None
    tot = sum(f['procesos'] for f in filas)
    picp = sum(f['dentro'] for f in filas) / tot if tot else None
    motivos = []
    if n >= MIN_PROYECTOS:
        if md is not None and md > UMBRAL_MD:
            motivos.append(f'Md = {md:.2f} > {UMBRAL_MD:.2f}: el error subió {100 * md:.0f} % frente al inicial')
        if picp is not None and picp < UMBRAL_PICP:
            motivos.append(f'PICP = {picp:.2f} < {UMBRAL_PICP:.2f}: el intervalo P10–P90 cubre menos de lo prometido')
    return dict(n_proyectos=n, error_reciente=None if reciente is None else round(reciente, 4), error_inicial=error_inicial,
                md=None if md is None else round(md, 3), picp=None if picp is None else round(picp, 3),
                faltan=max(0, MIN_PROYECTOS - n), reentrenar=bool(motivos), motivos=motivos, proyectos=filas)
