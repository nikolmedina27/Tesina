"""SteelPlan · C4, lazo de control cerrado del modelo de horas.

- Un proyecto **cerrado** es uno ENTREGADO (con fecha fin real) que tiene tareo: sus HH reales por proceso se comparan con
  lo que pronosticó el modelo (guardado al cotizar; si no se guardó, se recalcula con el modelo vigente y se avisa).
- `GET /api/c4` calcula Md y PICP (dss/c4_lazo.py) con los cerrados desde el último entrenamiento y, si se cumple la regla,
  registra una alerta en `alerta_reentreno`.
- `POST /api/c4/reentrenar` vuelve a entrenar el QRF con los 25 proyectos simulados (M2) **más** los proyectos cerrados con
  tareo, y registra la versión en `modelo_version`. Al reiniciar el servidor se reconstruye la misma versión.
Las rutas se registran desde server.py con `registrar(...)`.
"""
import csv
import json
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import Depends

from dss.c3_montecarlo import Proyecto
from dss.c4_lazo import MIN_PROYECTOS, UMBRAL_MD, UMBRAL_PICP, evaluar
from dss.crp_engine import N_PROC

RAIZ = Path(__file__).resolve().parent.parent
REENTRENAN = ('jefe_taller', 'cotizador')


def error_inicial():
    """MAPE de HH por proyecto del QRF + conformal en el escenario M2 (experimento 1), el modelo con que arranca la plataforma."""
    try:
        with open(RAIZ / 'data' / 'resultados' / 'exp1_resultados.csv', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if r['Modelo'] == 'QRF + conformal' and r['mundo'].startswith('M2'):
                    return float(r['MAPE_proyecto']) / 100
    except (OSError, KeyError, ValueError):
        pass
    return 0.0536


def ultima_version(p):
    r = p.execute('SELECT * FROM modelo_version ORDER BY id DESC LIMIT 1').fetchone()
    return dict(r) if r else None


def cerrados(p, desde=None, hasta=None):
    """Proyectos ENTREGADO con fecha fin real (opcionalmente en (desde, hasta]) y sus HH reales por proceso."""
    q, a = "SELECT * FROM proyecto_activo WHERE estado='ENTREGADO' AND fecha_fin_real IS NOT NULL", []
    if desde:
        q += ' AND fecha_fin_real > ?'
        a.append(desde)
    if hasta:
        q += ' AND fecha_fin_real <= ?'
        a.append(hasta)
    out = []
    for r in p.execute(q + ' ORDER BY fecha_fin_real', a).fetchall():
        real = np.zeros(N_PROC)
        for t in p.execute('SELECT proceso, SUM(hh) hh FROM tareo WHERE proyecto_id=? GROUP BY proceso', (r['id'],)):
            real[t['proceso'] - 1] = t['hh']
        out.append((dict(r), real))
    return out


def filas_reales(p, rv, tipo_modelo, hasta):
    """Registros de entrenamiento (mismas columnas que dss.c2_modelo.dataset) de los proyectos cerrados hasta `hasta`."""
    filas = []
    for r, real in cerrados(p, hasta=hasta):
        if real.sum() <= 0:
            continue
        tipo = tipo_modelo(r['tipo'])
        ratio = r['ton'] * rv.loc[tipo].values
        for j in range(N_PROC):
            if real[j] > 0 and ratio[j] > 0:
                filas.append(dict(pid=100000 + r['id'], cod=r['codigo'], ini=r['inicio'], fin=r['fecha_fin_real'], tipo=tipo, ton=r['ton'],
                                  piezas_por_t=r['piezas_por_t'] or 8, pct_planchas=r['pct_planchas'] or 0.2,
                                  m2_pintura=(r['m2_pint_t'] or 14) * r['ton'], montaje=int(r['montaje'] or 0), orden=j + 1,
                                  hh_ratio=ratio[j], hh_real=real[j], phi=real[j] / ratio[j], logphi=float(np.log(real[j] / ratio[j]))))
    return pd.DataFrame(filas)


def registrar(app, plat, usuario_actual, requiere, actividad, motor, proy_de, tipo_modelo):
    """motor: clase Motor del servidor (get / reentrenar); proy_de(r) → Proyecto de un proyecto_activo."""

    def pronostico(r, cot):
        """P10/P50/P90 por proceso que el modelo dio al cotizar (guardado) o, si no se guardó, recalculado ahora."""
        cj = json.loads(r['cotizacion_json']) if r['cotizacion_json'] else {}
        if all(cj.get(k) for k in ('hh_p10', 'hh_p50', 'hh_p90')):
            return [np.asarray(cj[k], float) for k in ('hh_p10', 'hh_p50', 'hh_p90')], 'guardado al cotizar'
        q, _ = cot.predictor.cuantiles(proy_de(r), np.array([0.1, 0.5, 0.9]))
        ratio = r['ton'] * cot.rv.loc[tipo_modelo(r['tipo'])].values
        p50 = np.asarray(cj['hh_p50'], float) if cj.get('hh_p50') else ratio * q[:, 1]
        return [ratio * q[:, 0], p50, ratio * q[:, 2]], 'recalculado (no se guardó al cotizar)'

    def estado(p):
        cot = motor.get()
        v = ultima_version(p)
        lista = []
        for r, real in cerrados(p, desde=v['hasta'] if v else None):
            (p10, p50, p90), fuente = pronostico(r, cot)
            lista.append(dict(id=r['id'], codigo=r['codigo'], nombre=r['nombre'], fin=r['fecha_fin_real'], fuente=fuente,
                              hh_real=round(float(real.sum()), 1), hh_p50=round(float(p50[real > 0].sum()), 1),
                              real=real, p10=p10, p50=p50, p90=p90))
        ev = evaluar(lista, error_inicial())
        sin_tareo = [x['codigo'] for x in lista if x['hh_real'] <= 0]
        for f in ev['proyectos']:
            for k in ('real', 'p10', 'p50', 'p90'):
                f.pop(k, None)
        activa = p.execute('SELECT * FROM alerta_reentreno WHERE atendida=0 ORDER BY id DESC LIMIT 1').fetchone()
        if ev['reentrenar'] and not activa:
            p.execute('INSERT INTO alerta_reentreno (fecha, modelo_id, md, picp, proyectos_nuevos, motivo) VALUES (?,?,?,?,?,?)',
                      (datetime.now().strftime('%Y-%m-%d %H:%M'), v['id'] if v else None, ev['md'], ev['picp'], ev['n_proyectos'],
                       '; '.join(ev['motivos'])))
            actividad(p, dict(id=None), 'c4', 'Alerta de reentrenamiento del modelo de horas: ' + '; '.join(ev['motivos']))
            p.commit()
            activa = p.execute('SELECT * FROM alerta_reentreno WHERE atendida=0 ORDER BY id DESC LIMIT 1').fetchone()
        return dict(evaluacion=ev, sin_tareo=sin_tareo, alerta=dict(activa) if activa else None,
                    modelo=dict(version=v['id'] if v else 0, desde=v['creado_en'] if v else None, hasta=v['hasta'] if v else None, n_reales_v=v['n_reales'] if v else 0, n_simulados=motor.n_entreno,
                                n_reales=getattr(motor, 'n_reales', 0), descripcion=(f'v{v["id"]}: 25 simulados (M2) + {v["n_reales"]} reales'
                                                                                  if v else 'inicial: 25 proyectos simulados (M2)')),
                    umbrales=dict(md=UMBRAL_MD, picp=UMBRAL_PICP, min_proyectos=MIN_PROYECTOS),
                    versiones=[dict(x) for x in p.execute('''SELECT m.id, datetime(m.creado_en, 'localtime') creado_en, m.motivo, m.hasta, m.n_reales, m.error_inicial, us.nombre usuario
                                                             FROM modelo_version m LEFT JOIN usuario us ON us.id=m.usuario_id
                                                             ORDER BY m.id DESC''')],
                    alertas=[dict(x) for x in p.execute('SELECT * FROM alerta_reentreno ORDER BY id DESC LIMIT 20')])

    @app.get('/api/c4')
    def ver(u=Depends(usuario_actual), p=Depends(plat)):
        return estado(p)

    @app.post('/api/c4/reentrenar')
    def reentrenar(u=Depends(requiere(*REENTRENAN)), p=Depends(plat)):
        hoy = str(date.today())
        n_reales = len({r['id'] for r, real in cerrados(p, hasta=hoy) if real.sum() > 0})
        activa = p.execute('SELECT id, motivo FROM alerta_reentreno WHERE atendida=0 ORDER BY id DESC LIMIT 1').fetchone()
        motivo = f'alerta #{activa["id"]}: {activa["motivo"]}' if activa else 'reentrenamiento manual'
        cur = p.execute('INSERT INTO modelo_version (motivo, hasta, n_reales, error_inicial, usuario_id) VALUES (?,?,?,?,?)',
                        (motivo, hoy, n_reales, error_inicial(), u['id']))
        p.execute('UPDATE alerta_reentreno SET atendida=1, atendida_en=?, modelo_nuevo=? WHERE atendida=0',
                  (datetime.now().strftime('%Y-%m-%d %H:%M'), cur.lastrowid))
        p.commit()
        motor.reentrenar()                       # QRF con los simulados + los proyectos cerrados hasta hoy
        actividad(p, u, 'c4', f'Reentrenó el modelo de horas (v{cur.lastrowid}: 25 simulados + {n_reales} proyectos reales cerrados)')
        p.commit()
        return dict(version=cur.lastrowid, n_reales=n_reales)

    return dict(filas_reales=filas_reales, ultima_version=ultima_version)
