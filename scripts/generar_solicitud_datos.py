"""Genera xtra/entregables/Solicitud_datos_Steelser.xlsx: hoja prellenada con los 38 proyectos para que la empresa
complete lo que falta para la validación (docs/plan/09_plan_validacion.md §4.3).

Uso:  py scripts/generar_solicitud_datos.py
Contiene datos de la empresa: el archivo queda en xtra/ (fuera de git).
"""
import sqlite3
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

RAIZ = Path(__file__).resolve().parent.parent
DB = RAIZ / 'data' / 'steelser.db'
SALIDA = RAIZ / 'xtra' / 'entregables' / 'Solicitud_datos_Steelser.xlsx'

CAUSAS = ['Pintura/granallado externo', 'Material', 'Ingeniería/RFI', 'Capacidad de planta', 'Contratista', 'Cliente', 'Otra']
CONOCIDO = ['N.°', 'Año', 'Cliente', 'Proyecto', 'Inicio', 'Fin programado', 'Fin real', 'Retraso (días)',
            'En muestra de 28', 'Criterio de exclusión (propuesto)', 'Toneladas en la BD', 'Fuente del tonelaje']
PEDIDO = ['¿Confirma la exclusión? (Sí/No)', 'Toneladas reales', 'Presupuesto (monto del contrato)', 'Moneda',
          'Fecha en que quedó LISTO para despacho', 'Causa principal del atraso', 'Detalle de la causa', 'Contratista',
          'Monto pagado al contratista por kg', 'Fecha de aprobación de planos', 'Fecha de llegada del material principal',
          'Fecha de salida a pintura/granallado', 'Fecha de regreso de pintura/granallado']
INSTRUCCIONES = [
    'Solicitud de datos para la validación de la tesis (Steelser S.A.C.)',
    '',
    'Columnas grises: lo que ya tenemos (revisar si algo está mal). Columnas amarillas: lo que pedimos completar.',
    'Si un dato no se conoce, dejarlo en blanco. Una estimación aproximada sirve si se marca como tal en «Detalle».',
    '',
    'Para qué sirve cada dato:',
    '• Fecha en que quedó LISTO para despacho (guía de remisión): separa «la empresa tenía holgura» de «la planta es menos variable».',
    '• Causa principal del atraso (solo proyectos con retraso > 0): confirma qué retrasa realmente (hoy es un supuesto).',
    '• Presupuesto: la penalidad es 1 % del presupuesto por día; sin él solo se puede expresar en porcentaje.',
    '• Monto pagado por kg al contratista: dividido entre la tarifa por hora, aproxima las horas-hombre reales.',
    '• Fechas de pintura, material y planos: miden los plazos de proveedores y de ingeniería.',
    '• Confirmar la exclusión: la tesis excluye 10 proyectos; los marcados como propuestos (14 y 36) deben confirmarse.',
    '',
    'Hoja «Costo del plazo»: una estimación de cuánto cuesta comercialmente ofrecer un plazo más largo.',
    'Datos confidenciales: se usan solo de forma agregada en la tesis (declaración jurada firmada).',
]


def main():
    con = sqlite3.connect(DB)
    filas = con.execute('''SELECT n_registro, anio, cliente, nombre, fecha_inicio, fecha_fin_plan, fecha_fin_real, dias_retraso,
                                  en_muestra_tesis, criterio_exclusion, exclusion_confirmada, toneladas, fuente_tonelaje
                           FROM proyecto WHERE n_registro IS NOT NULL ORDER BY n_registro''').fetchall()
    con.close()
    wb = Workbook()
    ins = wb.active
    ins.title = 'Instrucciones'
    for i, t in enumerate(INSTRUCCIONES, 1):
        ins.cell(i, 1, t).font = Font(bold=(i == 1), size=13 if i == 1 else 11)
    ins.column_dimensions['A'].width = 130

    ws = wb.create_sheet('Proyectos')
    gris, amarillo = PatternFill('solid', fgColor='E7E6E6'), PatternFill('solid', fgColor='FFF2CC')
    for j, h in enumerate(CONOCIDO + PEDIDO, 1):
        c = ws.cell(1, j, h)
        c.font = Font(bold=True)
        c.fill = gris if j <= len(CONOCIDO) else amarillo
        c.alignment = Alignment(wrap_text=True, vertical='top')
        ws.column_dimensions[c.column_letter].width = 34 if h == 'Proyecto' else 16
    for i, r in enumerate(filas, 2):
        n, anio, cli, nom, ini, fp, fr, ret, mt, crit, conf, ton, fuente = r
        crit_txt = (crit + ('' if conf else ' (POR CONFIRMAR)')) if crit else ''
        valores = [n, anio, cli, nom, ini, fp, fr, ret, 'Sí' if mt else 'No', crit_txt, ton, fuente]
        for j, v in enumerate(valores, 1):
            ws.cell(i, j, v).fill = gris
        for j in range(len(CONOCIDO) + 1, len(CONOCIDO) + len(PEDIDO) + 1):
            ws.cell(i, j).fill = amarillo
    ws.freeze_panes = 'E2'
    col_causa = len(CONOCIDO) + PEDIDO.index('Causa principal del atraso') + 1
    dv = DataValidation(type='list', formula1='"' + ','.join(CAUSAS) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    letra = ws.cell(1, col_causa).column_letter
    dv.add(f'{letra}2:{letra}{len(filas) + 1}')
    col_conf = len(CONOCIDO) + 1
    dv2 = DataValidation(type='list', formula1='"Sí,No"', allow_blank=True)
    ws.add_data_validation(dv2)
    l2 = ws.cell(1, col_conf).column_letter
    dv2.add(f'{l2}2:{l2}{len(filas) + 1}')

    cp = wb.create_sheet('Costo del plazo')
    preguntas = ['Si ofrecen 1 semana más de plazo que la competencia, ¿qué probabilidad hay de perder la obra? (%)',
                 '¿Algún cliente exige plazo fijo (no negociable)? ¿Cuáles?',
                 '¿Se han renegociado fechas durante la ejecución? ¿En qué proyectos?',
                 '¿Se cobró realmente la penalidad en los proyectos atrasados? ¿En cuáles y cuánto?']
    cp.cell(1, 1, 'Pregunta').font = Font(bold=True)
    cp.cell(1, 2, 'Respuesta').font = Font(bold=True)
    for i, q in enumerate(preguntas, 2):
        cp.cell(i, 1, q)
        cp.cell(i, 2).fill = amarillo
    cp.column_dimensions['A'].width = 100
    cp.column_dimensions['B'].width = 60
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    wb.save(SALIDA)
    print(f'OK -> {SALIDA} ({len(filas)} proyectos)')


if __name__ == '__main__':
    main()
