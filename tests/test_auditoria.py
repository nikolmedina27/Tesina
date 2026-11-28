"""Pruebas de la auditoría (fase 2): cada una falla con el código anterior y pasa con la corrección."""
import shutil
import sqlite3

import numpy as np
import pandas as pd

from dss.datos import DB, CargaTaller, modelo_cuadrilla, modelo_dias_externos
from dss.crp_engine import dias_laborables


def _copia(tmp_path):
    f = tmp_path / 'copia.db'
    shutil.copy(DB, f)
    return sqlite3.connect(f)


def test_C2_carga_no_usa_fin_real(tmp_path):
    """La carga que ve una cotización no puede depender de la fecha de fin REAL de proyectos aún en curso."""
    con = _copia(tmp_path)
    dias = dias_laborables('2019-01-01', 3200)
    u0 = CargaTaller(con, dias).u('2023-09-01')
    con.execute("UPDATE proyecto SET fecha_fin_real = date(fecha_fin_real, '+120 day')")
    u1 = CargaTaller(con, dias).u('2023-09-01')
    assert np.allclose(u0, u1)


def test_C3_referencias_con_corte(tmp_path):
    """Cuadrilla y plazo externo ajustados solo con proyectos terminados antes del corte."""
    con = _copia(tmp_path)
    corte = '2023-01-01'
    a = modelo_cuadrilla(con, hasta=corte), modelo_dias_externos(con, hasta=corte)
    con.execute("UPDATE proyecto_proceso SET n_personas = n_personas * 5, dias_plan = dias_plan * 5 "
                "WHERE proyecto_id IN (SELECT id FROM proyecto WHERE fecha_fin_real >= ?)", (corte,))
    b = modelo_cuadrilla(con, hasta=corte), modelo_dias_externos(con, hasta=corte)
    assert a == b


def test_C1_exp1_rolling_origin():
    """exp1 entrena solo con proyectos terminados antes del inicio del evaluado."""
    from scripts.exp1_prediccion import particiones
    df = pd.DataFrame(dict(pid=[1, 2, 3, 4], ini=['2021-01-01', '2021-06-01', '2022-01-01', '2022-02-01'],
                           fin=['2021-03-01', '2021-08-01', '2022-03-01', '2022-04-01']))
    for p, tr in particiones(df, minimo=1):
        ini = df.loc[df.pid == p, 'ini'].iloc[0]
        assert (df.fin[tr] < ini).all()
    assert [p for p, _ in particiones(df, minimo=1)] == [2, 3, 4]


def test_I3_semillas_calibracion_disjuntas():
    from dss.gemelo.calibrar import SEMILLAS_CALIB
    from dss.gemelo.generador import SEMILLA
    evaluacion = {SEMILLA} | {SEMILLA + 101 * k for k in range(1, 200)}
    assert not set(SEMILLAS_CALIB) & evaluacion


def test_I4_colchon_independiente_del_predictor():
    """El colchón fijo planifica con φ = 1 (ratio vigente), no con la mediana del predictor que se evalúa."""
    from dss.c3_montecarlo import Cotizador, Proyecto, TAUS

    class Phi:
        def __init__(self, k):
            self.k = k

        def cuantiles(self, proy, taus):
            return np.full((13, len(taus)), self.k), 0.3

    con = sqlite3.connect(DB)
    p = Proyecto(tipo='Nave industrial / packing / cobertura', ton=90, inicio='2024-03-01')
    a = Cotizador(con, Phi(1.0)).fecha_con_colchon(p)
    b = Cotizador(con, Phi(2.0)).fecha_con_colchon(p)
    assert a == b
