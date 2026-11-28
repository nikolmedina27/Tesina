# 09 · Histórico completado, qué se entrena y datos de mantenimiento

> Estado al 28/11/2026. Verificado leyendo el código y la base. **No incluye validación**: queda para el final.

## 1. Histórico completado en `data/steelser.db`

Los 13 proyectos fuera de la muestra tienen ahora ficha. Todo lo agregado es **imputado o simulado** (versión 1 del exp. 12).

| Dato | 25 de la muestra | 13 agregados |
|---|---|---|
| Fechas y retraso | Real | Real |
| Tipo de estructura | Excel de la empresa | Imputado (clasificado por el nombre) |
| Toneladas | 22 «Estimada», 3 «Dato real» | «Imputada»: plazo programado × t/día medio del tipo en las 22 estimadas, entre 25 y 200 t |
| 13 procesos (`proyecto_proceso`) | Construido | Imputado con reglas de los 25 (`fuente = 'Imputado exp12'`); `dias_real` vacío |
| Variables del plano (`sim_feature`) | Simulado | Simulado |
| `hh_real`, presupuesto, causa de atraso | Vacío | Vacío |

- La ficha no usa la fecha real ni el retraso.
- `sim_historico_completo` (494 filas, 38 proyectos): historia de horas por proceso del gemelo. **Ningún módulo la lee todavía.**
- `en_muestra` no cambió: la muestra de estudio sigue siendo de 25 (OTD 76.0 %).
- Rastro en la tabla `procedencia`.
- No comparables con la fabricación metálica o dudosos: obra civil, equipos especiales, plazo atípico, mudanza de sede, posible duplicado. Confirmar tipos con la empresa.

**Reproducir:** `py scripts/integrar_historico.py` (necesita `data/steelser_completa_v1.db`; guarda antes una copia en `.backup/`). `build_db.py` borra la integración. La copia `v1` se generó con una corrida que se detuvo antes de terminar: su ficha está completa, pero sus tablas `gem_*` no sirven como resultado.

## 2. Qué se entrena y qué no

| Pieza | ¿Se entrena? | Con qué | ¿Cambió con la integración? |
|---|---|---|---|
| **C2 · QRF + conformal en SteelPlan** | Sí, al arrancar el servidor (no se guarda en archivo; semilla fija) | Mundo simulado **M2**, 25 proyectos | No: M2 no tiene filas de los 13 |
| C2 en el gemelo (exp. 6 y 10) | Sí, con los proyectos terminados antes de cada decisión | Mundo 6 (gemelo) | No hasta volver a correr los experimentos |
| **C3 · Monte Carlo + CRP** | **No.** Es simulación y programación | Parámetros: φ del QRF, paradas, plazos externos, carga del taller | Ver «Efectos» |
| Solapes del CRP (`LAM_DEFECTO`) | Calibrado por grilla (no es aprendizaje) | Plazo planificado de los 25 | No |
| Ratio HH/t (`ratio_vigente`) | Tabla fija | 25 | No |
| Cuadrilla y plazo externo típicos | Ajuste log-log | Solo `en_muestra = 1` | No |
| MTBF del cotizador | Estimación | Paradas simuladas M2; paradas de `plataforma.db` tras 60 días de registro | No |
| **C4 · lazo de control** | Reentrena el QRF al pulsar el botón | M2 + proyectos entregados con tareo en `plataforma.db` | No |
| C1 · datos | No es un modelo | Formato único e importador | No |

**El QRF no se ha entrenado con horas reales**: no existen por proceso.

Flujo: C1 registra → C2 predice φ por proceso → C3 programa 1 000 réplicas y da la fecha → C4 compara con lo ejecutado y reentrena.

### Efectos de la integración
- **SteelPlan, lista de proyectos:** muestra tipo y toneladas de los 38 y marca los 13 con la etiqueta «imputado».
- **SteelPlan, detalle de los 13:** muestra el plan con el ratio vigente y los 13 procesos, con aviso de que son imputados. No muestra ejecución simulada (solo existe para los 25).
- **Carga del taller:** ahora usa el tipo y las toneladas imputados (antes 93 t y tipo nave). El servidor se reinició el 28/11; afecta a fechas de inicio que se solapen con esos proyectos.
- **Gemelo, exp. 6, 10 y 11:** el generador ahora lee tipo y cuadrillas de los 13, y las toneladas siguen sorteándose para ellos. Una nueva corrida puede dar cifras distintas a las publicadas.
- Las tablas `gem_*` y el gemelo 3D no se recalcularon.

## 3. Mantenimiento correctivo

| Fuente | Contenido | Uso |
|---|---|---|
| `parada_maquina` (steelser.db) | **Vacía**: destino de las paradas reales históricas | — |
| `gem_parada` | 1 425 eventos simulados 2019–2026: 881 correctivos y 544 preventivos, con máquina, inicio, fin, causa y horas | Gemelo y 3D |
| `sim_parada` | Paradas simuladas de los mundos 1–6 | MTBF y disponibilidad de C2/C3 |
| `parada`, `orden_mantenimiento` (plataforma.db) | Registro de la aplicación (hoy demo) | Vista Mantenimiento |

**Recomendación:** no inventar más filas. Ya hay historia correctiva simulada; le falta realismo en los parámetros: MTBF y MTTR son supuestos y la causa se sortea con igual probabilidad. Pedir al responsable de mantenimiento, por máquina:

1. Frecuencia aproximada de fallas.
2. Duración típica y peor caso de reparación.
3. Causas más comunes y su proporción.
4. Esperas por repuestos y quién repara.
5. Rutina preventiva real.
6. Cualquier cuaderno, orden o factura de reparaciones.

Con eso se recalibran `MTBF_H`, `MTTR_H` y las causas en `dss/gemelo/generador.py`. Los datos reales van a `parada_maquina`; lo estimado por entrevista, a una tabla `sim_*` registrada en `procedencia`.

## 4. Pendiente
1. Confirmar tipos y toneladas de los 13; revisar fechas dudosas.
2. Parámetros de mantenimiento.
3. **Validación (al final):** volver a correr los experimentos sobre la base nueva.
