"""La línea base de la tesis (Tabla 14) se recalcula desde la BD."""
import sqlite3
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
DB = RAIZ / 'data' / 'steelser.db'
sys.path.insert(0, str(RAIZ / 'scripts'))


def _bd_con_muestra_tesis():
    if not DB.exists():
        return False
    con = sqlite3.connect(DB)
    try:
        return con.execute('SELECT SUM(en_muestra_tesis) FROM proyecto').fetchone()[0] == 25
    except sqlite3.OperationalError:
        return False
    finally:
        con.close()


@pytest.mark.skipif(not _bd_con_muestra_tesis(), reason='requiere la BD con en_muestra_tesis (py scripts/build_db.py)')
def test_linea_base_reproduce_la_tabla_14():
    from linea_base import linea_base
    con = sqlite3.connect(DB)
    lb = linea_base(con)
    todos = linea_base(con, todos=True)
    con.close()
    assert lb['proyectos'] == 25 and lb['cumplen'] == 19 and lb['OTD (%)'] == 76.0
    assert lb['retraso promedio (d)'] == 1.2 and lb['atrasados'] == 6
    assert lb['retraso promedio de atrasados (d)'] == 5.0 and lb['retraso máximo (d)'] == 8.0
    assert abs(lb['lead time cotizado (d hábiles L-S)'] - 56.1) <= 0.1
    assert todos['proyectos'] == 38 and todos['OTD (%)'] == 68.4
