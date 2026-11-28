"""Integra en data/steelser.db la ficha de los 13 proyectos sin detalle (IMPUTADA / SIMULADA, exp. 12, versión 1).

Antes guarda una copia de la base en .backup/. Agrega, solo para esos 13: tipo, toneladas (fuente 'Imputada'), sus 13
procesos, variables del plano (sim_feature) y su rastro en `procedencia`. La historia simulada de los 38 se guarda
aparte, en `sim_historico_completo`, para no mezclarla con las tablas que usan los experimentos.
No cambia fechas, retrasos, la muestra (`en_muestra`) ni agrega HH reales.
`py scripts/build_db.py` recrea la base y borra esta integración: volver a correr este script.

Uso: py scripts/integrar_historico.py
"""
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DB = RAIZ / 'data' / 'steelser.db'
COMPLETA = RAIZ / 'data' / 'steelser_completa_v1.db'
BACKUP = RAIZ / '.backup'


def foto(con):
    """Lo que NO debe cambiar."""
    return (con.execute('SELECT id, fecha_inicio, fecha_fin_plan, fecha_fin_real, dias_retraso, en_muestra, en_muestra_tesis '
                        'FROM proyecto ORDER BY id').fetchall(),
            con.execute('SELECT * FROM proyecto WHERE en_muestra = 1 ORDER BY id').fetchall(),
            con.execute('SELECT pp.* FROM proyecto_proceso pp JOIN proyecto p ON p.id = pp.proyecto_id '
                        'WHERE p.en_muestra = 1 ORDER BY pp.id').fetchall())


def main():
    assert DB.exists() and COMPLETA.exists(), 'falta la base principal o la copia completada'
    con = sqlite3.connect(DB)
    if con.execute("SELECT COUNT(*) FROM proyecto WHERE fuente_tonelaje = 'Imputada'").fetchone()[0]:
        sys.exit('La base ya tiene la integración: no se hace nada.')
    BACKUP.mkdir(exist_ok=True)
    copia = BACKUP / f'steelser_antes_historico_{datetime.now():%Y%m%d_%H%M%S}.db'
    destino = sqlite3.connect(copia)
    con.backup(destino)
    assert destino.execute('PRAGMA integrity_check').fetchone()[0] == 'ok' and foto(destino) == foto(con)
    destino.close()
    print(f'Copia de seguridad: {copia}')

    antes = foto(con)
    con.execute('ATTACH DATABASE ? AS c', (str(COMPLETA),))
    ids = [r[0] for r in con.execute("SELECT id FROM c.proyecto WHERE fuente_tonelaje = 'Imputada' ORDER BY id")]
    m = ','.join('?' * len(ids))
    identidad = f'SELECT id, n_registro, nombre, fecha_inicio, fecha_fin_real FROM {{}}.proyecto WHERE id IN ({m}) ORDER BY id'
    assert len(ids) == 13 and con.execute(identidad.format('main'), ids).fetchall() == con.execute(identidad.format('c'), ids).fetchall()
    assert con.execute(f'SELECT COUNT(*) FROM proyecto_proceso WHERE proyecto_id IN ({m})', ids).fetchone()[0] == 0
    with con:                                                   # una sola transacción: todo o nada
        for pid in ids:
            con.execute('UPDATE proyecto SET (tipo_estructura_id, toneladas, fuente_tonelaje) = '
                        '(SELECT tipo_estructura_id, toneladas, fuente_tonelaje FROM c.proyecto WHERE id = ?) WHERE id = ?', (pid, pid))
        for tabla in ('proyecto_proceso', 'sim_feature', 'procedencia'):
            cols = ', '.join(r[1] for r in con.execute(f'PRAGMA table_info({tabla})') if r[1] != 'id')
            con.execute(f'INSERT INTO {tabla} ({cols}) SELECT {cols} FROM c.{tabla} WHERE proyecto_id IN ({m})', ids)
        con.execute('CREATE TABLE sim_historico_completo AS SELECT * FROM c.sim_proyecto_proceso WHERE mundo_id = 6')
        con.execute('INSERT INTO procedencia (tabla, columna, origen, regla, fuente) VALUES (?,?,?,?,?)',
                    ('sim_historico_completo', '*', 'Simulado', 'Historia del gemelo para los 38 proyectos (exp. 12, versión 1)',
                     'scripts/exp12_historico_completo.py'))
        assert foto(con) == antes, 'cambió algo que no debía'
    print('proyectos / con tipo / con toneladas:',
          con.execute('SELECT COUNT(*), COUNT(tipo_estructura_id), COUNT(toneladas) FROM proyecto').fetchone())
    print('fuente de toneladas:', con.execute('SELECT fuente_tonelaje, COUNT(*) FROM proyecto GROUP BY 1').fetchall())
    print('filas de proceso / proyectos:',
          con.execute('SELECT COUNT(*), COUNT(DISTINCT proyecto_id) FROM proyecto_proceso').fetchone())
    print('historia simulada (filas / proyectos):',
          con.execute('SELECT COUNT(*), COUNT(DISTINCT proyecto_id) FROM sim_historico_completo').fetchone())
    print('HH reales:', con.execute('SELECT COUNT(hh_real) FROM proyecto_proceso').fetchone()[0],
          '| integridad:', con.execute('PRAGMA integrity_check').fetchone()[0],
          '| claves foráneas con error:', len(con.execute('PRAGMA main.foreign_key_check').fetchall()))
    con.close()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
