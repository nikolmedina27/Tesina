"""Recalcula la línea base de la tesis (Tabla 14) desde data/steelser.db.

Uso:  py scripts/linea_base.py            (muestra de estudio de 25 proyectos, en_muestra_tesis = 1)
      py scripts/linea_base.py --todos    (los 38 proyectos)

Indicadores (docs/plan/10_causas_indicadores.md):
  OTD                    proyectos con retraso <= 0 / proyectos
  retraso promedio       media de max(retraso, 0) sobre todos los proyectos (días calendario)
  retraso de atrasados   media y máximo del retraso de los proyectos con retraso > 0
  penalidad de atrasados 1 % del presupuesto por día de retraso: igual al retraso en % del presupuesto
  lead time cotizado     días hábiles (lunes a sábado) entre el inicio y el fin programado
"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
DB = RAIZ / 'data' / 'steelser.db'
WEEKMASK = '1111110'                      # lunes a sábado (parámetro dias_laborables_semana = 6)
PENALIDAD_DIA = 0.01


def linea_base(con, todos=False):
    filtro = 'n_registro IS NOT NULL' if todos else 'en_muestra_tesis = 1'
    p = pd.read_sql(f'SELECT n_registro, fecha_inicio, fecha_fin_plan, dias_retraso FROM proyecto WHERE {filtro}', con)
    ini = np.array(p.fecha_inicio.tolist(), dtype='datetime64[D]')
    fin = np.array(p.fecha_fin_plan.tolist(), dtype='datetime64[D]')
    lead = np.busday_count(ini, fin, weekmask=WEEKMASK)
    atr = p.dias_retraso[p.dias_retraso > 0]
    return {
        'proyectos': len(p),
        'cumplen': int((p.dias_retraso <= 0).sum()),
        'OTD (%)': round(100 * float((p.dias_retraso <= 0).mean()), 1),
        'retraso promedio (d)': round(float(p.dias_retraso.clip(lower=0).mean()), 2),
        'atrasados': len(atr),
        'retraso promedio de atrasados (d)': round(float(atr.mean()), 2) if len(atr) else 0.0,
        'retraso máximo (d)': float(atr.max()) if len(atr) else 0.0,
        'penalidad promedio de atrasados (% presup.)': round(100 * PENALIDAD_DIA * float(atr.mean()), 2) if len(atr) else 0.0,
        'lead time cotizado (d hábiles L-S)': round(float(lead.mean()), 1),
    }


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    con = sqlite3.connect(DB)
    todos = '--todos' in sys.argv
    print('Línea base —', '38 proyectos' if todos else 'muestra de estudio de la tesis (en_muestra_tesis = 1)')
    for k, v in linea_base(con, todos).items():
        print(f'  {k:45} {v}')
    if not todos:
        prov = con.execute('SELECT n_registro FROM proyecto WHERE exclusion_confirmada = 0').fetchall()
        if prov:
            print(f'  ! criterio de exclusión propuesto, por confirmar con las autoras: {[r[0] for r in prov]}')
        print('  Tesis (Tabla 14): OTD 76.0 % (19/25), retraso 1.20 d, atrasados 5.0 d (máx. 8), penalidad 5.0 %, '
              'lead time 56.1 d hábiles')
