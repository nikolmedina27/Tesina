"""Corre sin supervisión las etapas largas de la validación (plan 11), una tras otra y con un proceso.

Orden: espera la prueba corta -> estadística de prueba -> gemelo 50 réplicas -> estadística y caso (V6, V7)
-> experimentos numéricos 30 réplicas. Si una etapa se cae, la reintenta (los scripts retoman lo guardado).
Registro: data/resultados/val/noche.log (estado) y noche_<etapa>.log (salida de cada etapa).
Uso: py scripts/lanzar_validacion_noche.py [--esperar PID]
"""
import ctypes
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LOGS = RAIZ / 'data' / 'resultados' / 'val'
INTENTOS = 3
ETAPAS = [                                   # (nombre, argumentos, la necesita: etapa previa)
    ('prueba_estadistica', ['scripts/exp15_analisis_validacion.py', '--salida', 'val_prueba'], None),
    ('gemelo', ['scripts/exp13_validacion_gemelo.py', '--reps', '50', '--workers', '1', '--salida', 'val'], None),
    ('estadistica', ['scripts/exp15_analisis_validacion.py', '--salida', 'val'], 'gemelo'),
    ('numericos', ['scripts/exp14_numericos.py', '--reps', '30', '--workers', '1', '--salida', 'num'], None),
]


def anotar(texto):
    with open(LOGS / 'noche.log', 'a', encoding='utf-8') as f:
        f.write(f'{datetime.now():%d/%m %H:%M:%S}  {texto}\n')


def vivo(pid):
    r = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True, text=True, errors='ignore')
    return str(pid) in r.stdout


def main():
    # impide que Windows se suspenda mientras este proceso viva (no cambia ninguna configuración)
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    a = sys.argv[1:]
    if '--esperar' in a:
        pid = int(a[a.index('--esperar') + 1])
        anotar(f'esperando que termine el proceso {pid}')
        while vivo(pid):
            time.sleep(30)
    bien = set()
    for nombre, args, requiere in ETAPAS:
        if requiere and requiere not in bien:
            anotar(f'{nombre}: omitida porque falló {requiere}')
            continue
        for intento in range(1, INTENTOS + 1):
            anotar(f'{nombre}: inicio (intento {intento})')
            with open(LOGS / f'noche_{nombre}.log', 'a', encoding='utf-8') as sal:
                r = subprocess.run([sys.executable, '-u', *args], cwd=RAIZ, stdout=sal, stderr=subprocess.STDOUT,
                                   env=dict(os.environ, PYTHONIOENCODING='utf-8'))
            anotar(f'{nombre}: código de salida {r.returncode}')
            if r.returncode == 0:
                bien.add(nombre)
                break
            time.sleep(60)
    anotar(f'FIN. Etapas correctas: {sorted(bien)} de {len(ETAPAS)}')


if __name__ == '__main__':
    main()
