# 10 · Causas e indicadores para la validación (Capítulo V)

> Base de la comparación del Capítulo V ([09_plan_validacion.md](09_plan_validacion.md)). Responde dos preguntas:
> ¿qué causas del incumplimiento se representan en la simulación y cómo?, y ¿con qué indicadores se mide si el
> artefacto las resuelve? Cada indicador tiene fórmula, fuente en la BD, línea base, meta y el experimento que lo mide.

## 1. Modelo causal

### 1.1 Causas diagnosticadas (Anexo I de la tesis, Tabla 23)

| # | Causa (encuesta de 45 votos) | % | Componente que la ataca | Cómo se representa en la simulación | Política que la prueba |
|---|---|---|---|---|---|
| R1 | Ratios HH/t estáticos y desactualizados | 28.9 | C1 + C2 (QRF) | φ = HH_real / HH_ratio oculto en el gemelo: sesgo por proyecto, piezas/t, % planchas, contratista, aprendizaje, escala (`dss/gemelo/generador.py`) | D1/D2 frente a E1/E2 (con y sin QRF) |
| R2 | Disponibilidad de planta asumida al 100 % (sin TPM) | 24.4 | C3 (Dₖ, MTBF) | Fallas Weibull por máquina (MTBF 90/60/110/220 h), reparación lognormal, preventivos; la carga de otros proyectos ocupa las 4 máquinas | D1/D2 frente a A0; escenario de disponibilidad baja |
| R3 | La cotización no incorpora la información del taller (antes: «desconexión de datos comercial–taller»); indicador I23 | 24.4 | C1 + C4 | El DSS solo aprende de proyectos terminados con tareo; el lazo C4 reentrena con datos nuevos | D0 (alerta), D3/D4 (gestión), experimento de deriva |
| S1 | Reprogramaciones por descoordinación | 8.9 | C3 (programación de cartera) | Prioridad de proyectos en máquinas compartidas; re-pronóstico cada 12 días | D3/D4 |
| S2 | Gestión reactiva de compras | 6.7 | C3 (esperas aprendidas) | Plazo de proveedor por paquete (lognormal, mediana 6 d); espera de material antes del habilitado | Escenario de proveedores lentos |
| S3 | Falta de KPI en tiempo real | 4.4 | Tableros (artefacto) | No se simula (efecto organizacional) | Juicio experto |
| S4 | Almacenamiento no estandarizado (5S) | 2.2 | Fuera de alcance | No se simula | — |

Las tres causas raíz (77.8 % de los votos) se representan explícitamente. S3 y S4 quedan fuera de la simulación y se declaran como no testeadas (5.6).

### 1.2 Causas de atraso por proyecto (para atribuir en el retrospectivo)

El gemelo registra por qué se atrasa cada proyecto. Para compararlo con la realidad, la BD tiene `proyecto.causa_atraso` (hoy vacía; se pide a la empresa):

| Categoría (`causa_atraso`) | Mecanismo en el gemelo | Parámetro (supuesto) | Dato real que lo reemplaza |
|---|---|---|---|
| Pintura/granallado externo | Plazo por envío: lognormal (mediana 7 d, σ 0.35) + 12 % de probabilidad de 5–12 d extra | `lead_pintura` | Guías de salida y regreso (`fecha_salida_pintura`, `fecha_regreso_pintura`) |
| Material | Plazo de proveedor por paquete: lognormal (mediana 6 d, σ 0.35) | `lead_compra` | Órdenes de compra y guías (`fecha_llegada_material`) |
| Ingeniería/RFI | Paquetes de ingeniería; RFIs con espera lognormal (mediana 5 d) | `rfis` | Fecha de aprobación de planos (`fecha_aprob_planos`) |
| Capacidad de planta | Fallas y reparación de las 4 máquinas, grúas, mesas, carga de otros proyectos | `MTBF_H`, `MTTR_H` | Registro de paradas (formato único, C1) |
| Contratista | Habilidad por contratista (0.92–1.12), ausentismo 8 %/día | `CONTRATISTAS` | Pagos por kg ÷ tarifa ≈ HH; `contratista` |
| Cliente | Cambios de alcance | `cambios` | Actas y adendas |

Hallazgo que condiciona la validación: en el gemelo calibrado, los atrasos largos vienen sobre todo de la pintura externa y del material (`analisis/09`). Si la empresa confirma otra causa dominante, cambia qué palancas tienen sentido.

## 2. Indicadores

Notación: *p* = proyecto de la muestra de estudio (25), *s* = semilla (réplica), *k* = máquina, *j* = proceso. Retraso en días calendario: max(0, fin − fecha comprometida).

### 2.1 Indicadores del problema (Tabla 14 de la tesis)

| ID | Indicador | Fórmula | Línea base real (25) | Meta | Fuente |
|---|---|---|---|---|---|
| I1 | Cumplimiento de entregas (OTD) | #{retraso ≤ 0} / N | **76.0 %** (19/25) | ≥ 85 % | `proyecto`; `gem_resultado.tarde` |
| I2 | Retraso promedio | media de max(retraso, 0) | **1.20 d** | ≤ 0.5 d | ídem |
| I3 | Retraso de los atrasados | media (máx.) del retraso con retraso > 0 | **5.0 d** (8) | ≤ 3 d | ídem |
| I4 | Penalidad de los atrasados | 1 % × retraso, en % del presupuesto | **5.0 %** (8 %) | ≤ 3 % | ídem |
| I5 | Lead time cotizado | días hábiles L–S entre inicio y fecha comprometida; Δ% frente a A0 | **56.1 d** | ≤ +5 % | `gem_resultado.lead` |
| I6 | Costo total ajustado | penalidad + costo de palancas + costo comercial del plazo extra (% del presupuesto) | A0 del gemelo | menor que A0 | `exp6_resumen.csv` |

`py scripts/linea_base.py` recalcula I1–I5 desde la BD y reproduce la Tabla 14.

### 2.1b Indicador de integración de la causa R3 (propuesto el 28/11/2026)

**I23 · Cobertura de información del taller en la cotización (CIT)** = variables del taller usadas al cotizar ÷ variables necesarias × 100. Meta: 100 %.

| Variable | Cotización actual (**por confirmar** con gerente y jefe de producción) | SteelPlan | Origen del dato hoy |
|---|---|---|---|
| Carga por proyectos en curso | No | Sí | Calculada con fechas reales |
| Horas por proceso según el historial | No | Sí | Ratios construidos |
| Disponibilidad de máquinas | No | Sí | Supuesto |
| Plazos de servicios externos | No | Sí | Estimado o supuesto |
| CIT | 0 % (provisional) | 100 % | |

**Ficha para el árbol de problemas** (pasar al Word de la tesis):

- **Problema:** incumplimiento de las fechas de entrega (OTD 76.0 % en la muestra de 25; 68.4 % en los 38).
- **Causa raíz 3:** la cotización no incorpora la información del taller (24.4 % de la encuesta, obtenido con el nombre anterior).
- **Subcausas (por confirmar con la empresa):** no se consulta la carga en curso; no se usan las horas del historial; se asume disponibilidad total de máquinas; no se consideran los plazos de terceros.
- **Indicador:** CIT. Actual 0 % (provisional); meta 100 %.
- **Solución:** SteelPlan integra las cuatro variables al calcular la fecha.
- Las horas y la disponibilidad se cruzan con R1 y R2: esas causas tratan la calidad del dato; R3, si llega al cotizar.

- Es un indicador de **integración**: el 100 % se logra por diseño y no demuestra por sí solo menos atrasos. Se acompaña de I1.
- Demostración: cada variable entra en el cálculo y la fecha cambia al modificarla (**pendiente de ejecutar**).
- No usar como evidencia: con 38 y con 25 proyectos, la carga (proyectos en curso al inicio) no se asoció con atraso ni con plazo cotizado (Spearman, p > 0.28; cálculo exploratorio sin script guardado). En los experimentos numéricos, quitar la carga no cambió significativamente I1.

### 2.2 Indicadores de los componentes

| ID | Componente | Indicador | Fórmula | Meta | Experimento |
|---|---|---|---|---|---|
| I7 | C2 | Error de HH por proyecto | MAPE de Σⱼ HH predichas frente a Σⱼ HH reales (LOPO) | menor que el ratio | N2 |
| I8 | C2 | Cobertura P10–P90 (PICP) | #{HH real ∈ [P10, P90]} / n | 0.80 ± 0.05 | N2 |
| I9 | C2 | Ancho del intervalo (MPIW relativo) | media de (P90 − P10) / P50 | lo menor posible con PICP en meta | N2 |
| I10 | C1/C2 | Índice de obsolescencia del ratio (Io) | media de \|HH_ratio − HH_real\| / HH_real por proceso | reducción frente al ratio | N2 (simulado); real con tareo |
| I11 | C3 | Brecha de calibración de la fecha | OTD observado con fecha α − α | \|brecha\| ≤ 5 pts | S2, N3 |
| I12 | C3 | Brier de P(cumplir) | media de (P(cumplir) − cumplió)² | menor que la base histórica | S3 |
| I13 | C3 | Discriminación de la alerta temprana | AUC de P(atraso) por cuartil del plazo | > 0.70 | S3 |
| I14 | C3 | Frontera cumplimiento–plazo | plazo extra (%) necesario para OTD 80 % y 90 % | menor que el colchón fijo | N3 |
| I15 | C4 | Índice de deriva (Md) | error reciente / error inicial − 1 | alerta si > 0.30 | N6 |
| I16 | C4 | Retardo de detección | proyectos cerrados entre el inicio de la deriva y la alerta | ≤ 3 | N6 |
| I17 | C4 | Falsas alarmas | alertas sin deriva / proyectos | ≤ 10 % | N6 |

### 2.3 Indicadores operativos (en la simulación y en la plataforma)

| ID | Indicador | Fórmula | Meta | Fuente |
|---|---|---|---|---|
| I18 | Disponibilidad por máquina (Dₖ) | 1 − horas de parada / horas programadas | ≥ 90 % | `gem_parada`; `v_disponibilidad` |
| I19 | MTBF / MTTR | horas de trabajo entre fallas / horas de reparación por falla | — | `gem_parada`; `dss/mantenimiento.py` |
| I20 | Utilización de máquinas | horas ocupadas / horas disponibles | — | `gem_op` |
| I21 | Proyectos simultáneos (WIP) | proyectos activos por día | — | `v_proyecto_contexto` |
| I22 | Intervenciones de gestión | palancas aplicadas por proyecto y su costo | — | `gem_palanca` |

### 2.4 Indicadores de validez del modelo de simulación

Miden si el gemelo representa lo bastante bien a Steelser como para comparar políticas (validez operacional). Se fijan **antes** de correr las políticas:

| ID | Indicador | Criterio de aceptación | Valor actual (8/11/2026) |
|---|---|---|---|
| V1 | Error de calibración (mediana de 5 semillas) | ≤ 1 día laborable | 0.61 d ✅ |
| V2 | OTD de «como se hizo» con semillas de evaluación frente al real | \|diferencia\| ≤ 10 pts | 59 % frente a 68 % (−9) ✅ al límite |
| V3 | Proporción de atrasos ≥ 4 d frente a la real | \|diferencia\| ≤ 10 pts | 31 % frente a 32 % ✅ |
| V4 | Proporción de atrasos de 1–3 d (real: 0 %) | ≤ 5 % | 10 % ❌ |
| V5 | Retraso medio de A0 frente al real | ≤ 2× el real | 6.3 frente a 2.3 d ❌ |
| V6 | Factores de ritmo en el límite | ≤ 2 de 38 | 2 ✅ |
| V7 | Sesgo del planificador CRP en los proyectos de calibración | \|sesgo\| ≤ 3 d | +1.3 d ✅ |

V4 y V5 no se cumplen: hay que corregirlos (plan 09, fase 1) o declararlos como límites.

## 3. Muestra de estudio y datos de cada indicador

**Muestra.** La tesis (versión del 8/11/2026) usa los **25 proyectos** con detalle por proceso (`en_muestra` = `en_muestra_tesis`) y excluye 13 por cinco criterios: obra civil predominante (3), equipos especiales (2), COVID-19 (3), plazo mayor al doble de la mediana (1) y registros duplicados, incompletos o inconsistentes (4). La tesis da los conteos, no la lista: en la BD (`criterio_exclusion`, `exclusion_confirmada`) 5 asignaciones son evidentes por el proyecto (1, 13, 19, 28, 32) y 8 son propuestas que cuadran con los conteos (2, 3, 4, 5, 8, 26, 34, 35). **Confirmar con las autoras.** Una versión anterior de la tesis usaba 28 proyectos; quedó descartada.

| Indicador | Real hoy | Simulado | Por recolectar |
|---|---|---|---|
| I1–I4 | ✅ 38 proyectos | gemelo | — |
| I5 | ✅ fechas programadas | gemelo | — |
| I6 | penalidad sí; presupuesto **no** | supuesto S/ 10 500/t | presupuesto por proyecto |
| I7–I10 | ❌ (solo 4 OT con HH) | mundos M1–M6 | tareo o pagos a contratistas |
| I11–I14 | parcial (fechas reales para backtest) | gemelo | — |
| I15–I17 | ❌ | mundo M4 (deriva) | proyectos cerrados con tareo |
| I18–I19 | ❌ | gemelo | registro de paradas |
| V1–V7 | fechas reales | gemelo | fecha de «listo para despacho» (mejora V2, V4, V5) |
