import numpy as np
import pytest

from dss.c4_lazo import cobertura, error_proyecto, evaluar

P50 = np.full(13, 10.0)
P10, P90 = P50 * 0.8, P50 * 1.2


def proy(factor, n_proc=13):
    real = np.zeros(13)
    real[:n_proc] = 10.0 * factor
    return dict(codigo=f'X{factor}', real=real, p10=P10, p50=P50, p90=P90)


def test_error_y_cobertura():
    assert error_proyecto(np.full(13, 12.0), P50) == pytest.approx(2 / 12)
    assert error_proyecto(np.zeros(13), P50) is None                       # sin tareo no hay error que medir
    assert cobertura(np.full(13, 11.0), P10, P90) == (13, 13)
    real = np.zeros(13); real[:4] = [9, 13, 5, 10]                         # solo cuentan los procesos con tareo
    assert cobertura(real, P10, P90) == (2, 4)


def test_no_alerta_con_menos_de_tres_proyectos():
    r = evaluar([proy(1.5), proy(1.6)], error_inicial=0.0536)
    assert r['n_proyectos'] == 2 and r['faltan'] == 1 and not r['reentrenar'] and r['md'] > 0.30


def test_alerta_por_md_y_por_picp():
    r = evaluar([proy(1.5), proy(1.4), proy(1.6)], error_inicial=0.0536)    # errores de 29–38 %, fuera del intervalo
    assert r['reentrenar'] and len(r['motivos']) == 2 and r['picp'] == 0
    assert r['md'] == pytest.approx(np.mean([0.5 / 1.5, 0.4 / 1.4, 0.6 / 1.6]) / 0.0536 - 1, abs=1e-3)


def test_modelo_vigente_sin_alerta():
    r = evaluar([proy(1.02), proy(0.97), proy(1.04)], error_inicial=0.0536)   # errores de 2–4 %, dentro de P10–P90
    assert not r['reentrenar'] and r['picp'] == 1 and r['md'] < 0.30


def test_flujo_alerta_y_reentrenamiento():
    """3 proyectos cerrados con HH reales 50 % sobre lo pronosticado → alerta; Reentrenar crea la versión y la atiende."""
    import json
    import sqlite3
    import pandas as pd
    from fastapi import FastAPI
    from dss.c3_montecarlo import Proyecto
    from plataforma import c4, db_plataforma as dbp

    con = sqlite3.connect(':memory:', check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.executescript(dbp.ESQUEMA)
    dbp._migrar(con)
    dbp.crear_usuario(con, 'jt', 'Jefe', 'jefe_taller', clave='clave-de-prueba')
    for k in range(3):
        cj = json.dumps(dict(hh_p10=[8.0] * 13, hh_p50=[10.0] * 13, hh_p90=[12.0] * 13))
        pid = con.execute('''INSERT INTO proyecto_activo (codigo, nombre, tipo, ton, inicio, fecha_comprometida, estado, fecha_fin_real, cotizacion_json)
                             VALUES (?, 'P', 'Nave industrial / packing / cobertura', 10, '2026-01-05', '2026-03-01', 'ENTREGADO', ?, ?)''',
                          (f'OT-{k}', f'2026-0{k + 3}-01', cj)).lastrowid
        con.executemany('INSERT INTO tareo (fecha, proyecto_id, proceso, n_personas, horas_persona) VALUES (?,?,?,?,?)',
                        [('2026-02-01', pid, j, 1, 15.0) for j in range(1, 14)])          # 15 HH reales vs P50 de 10
    con.commit()

    class MotorPrueba:
        n_entreno, n_reales, reentrenos = 25, 0, 0

        @classmethod
        def get(cls):
            rv = pd.DataFrame([[1.0] * 13], index=['Nave industrial / packing / cobertura'])
            return type('C', (), {'rv': rv, 'predictor': None})()

        @classmethod
        def reentrenar(cls):
            cls.reentrenos += 1

    app = FastAPI()
    usuario = {'id': 1, 'rol': 'jefe_taller'}
    act = lambda c, u, t, d, *a: c.execute('INSERT INTO actividad (usuario_id, tipo, detalle) VALUES (?,?,?)', (u['id'], t, d))
    c4.registrar(app, lambda: (yield con), lambda: usuario, lambda *r: (lambda: usuario), act, MotorPrueba,
                 lambda r: Proyecto(r['tipo'], r['ton'], r['inicio']), lambda t: t)
    rutas = {(m, r.path): r.endpoint for r in app.routes for m in getattr(r, 'methods', ())}
    d = rutas[('GET', '/api/c4')](u=usuario, p=con)
    ev = d['evaluacion']
    assert ev['n_proyectos'] == 3 and ev['reentrenar'] and ev['picp'] == 0 and ev['md'] > 0.30
    assert d['alerta'] and con.execute('SELECT COUNT(*) FROM alerta_reentreno WHERE atendida=0').fetchone()[0] == 1
    rutas[('GET', '/api/c4')](u=usuario, p=con)                                          # no duplica la alerta
    assert con.execute('SELECT COUNT(*) FROM alerta_reentreno').fetchone()[0] == 1
    r = rutas[('POST', '/api/c4/reentrenar')](u=usuario, p=con)
    assert r['n_reales'] == 3 and MotorPrueba.reentrenos == 1
    assert con.execute('SELECT atendida, modelo_nuevo FROM alerta_reentreno').fetchone()[:] == (1, r['version'])
    d2 = rutas[('GET', '/api/c4')](u=usuario, p=con)                                     # tras reentrenar, el conteo vuelve a 0
    assert d2['evaluacion']['n_proyectos'] == 0 and d2['alerta'] is None and d2['modelo']['version'] == r['version']
    filas = c4.filas_reales(con, MotorPrueba.get().rv, lambda t: t, '2026-12-31')        # registros que entran al QRF
    assert filas.pid.nunique() == 3 and len(filas) == 39 and abs(filas.phi.iloc[0] - 1.5) < 1e-9
