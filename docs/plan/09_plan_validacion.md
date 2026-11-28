# 09 · Plan de validación del artefacto (Capítulo V)

> **Actualización 15/11/2026:** se corrigió `Gemelo.avance()` (la ingeniería figuraba terminada antes de empezar y la fecha del DSS salía sin esa espera) y se volvió a correr el exp. 6. Cifras vigentes: A0 70.4 % → D2 93.6 % (+23.2 pts, McNemar–Holm p < 0.001), +11 días (+16 %), penalidad 2.18 → 0.47 %; D1 84.8 % (+4.9 d); C1 92.8 %. Las cifras del exp. 6 que aparecen más abajo (+10.4 pts, p = 0.043, 80.8 %) son de la corrida anterior. Nuevo exp. 11 (12 proyectos nuevos): manual 68.3 % → SteelPlan 86.3 %.


> Plan completo para el Capítulo V (PIA1, Unidad II): demostrar con evidencia que SteelPlan resuelve el problema.
> **Nombres vigentes (decisión de las autoras, 15/11/2026).** **Simulación** = validación del artefacto: SteelPlan frente a la cotización manual en el gemelo (exp. 6, historia; exp. 11, 12 proyectos nuevos). **Comparación** = números internos (exp. 1, 3, 4 y 10: horas, calibración, contraste con fechas reales); lo que abajo se llama «experimentos numéricos» N1–N6 y R1 es *comparación*. **Experimentos numéricos** = comparar contra otras herramientas estadísticas; etapa posterior, aún no hecha. Así figura en el Word v5_3, la presentación v5 y la guía.

> Tipos de validación elegidos: **Simulación** y **Experimentos numéricos**, organizados como un **estudio retrospectivo
> simulado**: la historia real de Steelser (cómo lo hizo la empresa, sin el DSS) frente a lo que habría pasado con el DSS.
> Causas e indicadores en [10_causas_indicadores.md](10_causas_indicadores.md). Estado de la BD y del gemelo en
> [analisis/10](../analisis/10_bd_historica_y_retrospectivo.md) y [analisis/09](../analisis/09_resultados_gemelo.md).
> Fecha: 8/11/2026.

## Resumen en una página

| Sección del Cap. V | Qué se entrega | Evidencia (archivo) |
|---|---|---|
| 5.1 Selección | Simulación (gemelo de eventos discretos) + Experimentos numéricos (ablación, barridos, estrés, sensibilidad) + componente real (backtest con fechas reales y juicio experto) | este documento §1 |
| 5.2 Guía | 8 pasos con criterios, indicadores, instrumentos, condiciones y evidencias | §2 |
| 5.3 Plan | Alcance, 4 estrategias de comparación, 8 escenarios, recursos, contingencia | §3 |
| 5.4 Datos | Reales (38 proyectos), históricos construidos, sintéticos (gemelo M6, mundos M1–M5), literatura | §4 |
| 5.5 Ejecución | 11 experimentos, estadística pareada con números aleatorios comunes, resultados sin mejora incluidos | §5 |
| 5.6 Cierre | Criterios de veredicto fijados antes, fronteras de aplicación, escenarios no testeados | §6 |

**Tipos de validación (decisión del 15/11/2026).** Los dos tipos son **computacionales**: experimentos numéricos (principal) y simulación (complementaria). El contraste con las fechas históricas (R1) es un **experimento numérico retrospectivo**: usa fechas reales, pero el modelo de horas se entrena con horas simuladas; no es un «caso real». **No se ejecutó una validación real con la empresa** (juicio de expertos con SUS o piloto en modo sombra, R2): la regla mínima de la guía (un tipo computacional y uno real) queda pendiente y se declara como limitación en el Cap. V (5.6).

## 1. Selección del tipo de validación (5.1)

### 1.1 Por qué Simulación

El artefacto decide fechas bajo incertidumbre (horas, fallas, proveedores) y su efecto solo se observa al terminar cada proyecto. Steelser ejecuta unos 5 proyectos al año, así que una prueba de campo con poder estadístico tardaría años. La simulación permite reproducir la historia 2019–2026 con y sin el DSS sobre los **mismos** proyectos y el **mismo** azar.

Precedentes:
- Mundt & Lödding (2025) validan su método de fechas confiables solo con estudios de simulación (Plant Simulation) en tres estados: básico, cargas de 95/100/105 % y robustez frente a desviaciones.
- Woschank et al. (2024) usan simulación de eventos discretos alimentada con datos reales de la empresa y aplican aleatorización, replicación y bloqueo; señalan que los datos reales aumentan la validez externa de la simulación.
- Sultan et al. (2026) comparan contra el plan del practicante con réplicas estocásticas y calibran la probabilidad de riesgo (15 %) con registros históricos.
- Akpan & Etti (2025) describen el estudio de simulación como objetivos → flujo → réplicas múltiples → análisis estadístico.

Requisito clave: **la «verdad» no puede salir del mismo motor que usa el DSS**, porque sería circular. Por eso la verdad es el gemelo de eventos discretos (`dss/gemelo/`), que trabaja hora a hora y por lote, y no el motor CRP diario del DSS. El estudio anterior con el CRP como verdad (exp. 5) queda como antecedente.

### 1.2 Por qué Experimentos numéricos

La simulación responde «¿qué habría pasado con el DSS?». Los experimentos numéricos responden **por qué, cuánto aporta cada pieza y cuándo deja de funcionar**:
- variando factores controlados: α, costo del plazo, disponibilidad, carga, plazos de proveedores, cantidad de datos;
- aislando módulos: con y sin QRF, con y sin disponibilidad, con y sin carga del taller.

Precedentes:
- Alaoua et al. (2025): Monte Carlo con 1 000 réplicas por configuración sobre niveles de incertidumbre σ y umbrales.
- Ba et al. (2023): 19 instancias y 12 escenarios de falla de distinta severidad.
- Flores-Gómez & Dauzère-Pérès (2026): nivel de servicio del makespan estimado con escenarios Monte Carlo, equivalente a nuestra P(cumplir).
- Liang et al. (2025): experimentos numéricos con instancias basadas en el caso real, a pequeña y gran escala.
- Yu et al. (2025): números aleatorios comunes y prueba de Wilcoxon pareada.

### 1.3 Componente real (validez externa)

- **EXP-R1 Backtest con fechas reales.** Las fechas reales de los 38 proyectos son observaciones, no supuestos. Cotizando cada proyecto *ex ante*, solo con lo que se sabía antes de su inicio, se compara la fecha del DSS contra el fin real y contra la fecha del cotizador. Es la misma lógica de Roblek et al. (2024): plan humano frente a IA frente a lo realizado. También la de Rokoss et al. (2024): línea base = estimación histórica media. Y la de Reiners et al. (2025): origen de pronóstico rodante sobre datos históricos.
- **EXP-R2 Juicio experto.** Hollerweger et al. (2026) validan con un equipo multifuncional de expertos de la planta; Maierhofer et al. (2025) validan el modelo en una sesión con un jefe de producción. Aquí: 3 expertos de Steelser evalúan, a ciegas, la fecha del DSS frente a la real en 5 proyectos históricos, y la usabilidad (SUS).

## 2. Guía de implementación (5.2)

| Paso | Qué se hace | Criterio de éxito | Indicadores | Instrumento | Evidencia |
|---|---|---|---|---|---|
| 1. Fijar la muestra y la línea base | Muestra de 25 (`en_muestra_tesis`), línea base real de la Tabla 14 | `scripts/linea_base.py` reproduce la Tabla 14 | I1–I5 | BD + script | salida del script |
| 2. Preparar la BD retrospectiva | Procedencia, contexto, imputaciones declaradas, datos pedidos a la empresa | Cada valor no medido con su regla en `procedencia` | — | `sql/schema.sql`, `build_db.py` | tabla `procedencia` |
| 3. Calibrar el gemelo | Factor de ritmo por proyecto, mediana de 5 semillas de calibración, holgura elegida con regla fija | V1 ≤ 1 d | V1, V6 | `calibrar_robusto` | `gem_meta`, log |
| 4. Validar el gemelo (validez operacional) | Réplicas con semillas distintas de las de calibración; comparar forma de retrasos con la real | V2, V3 ≤ 10 pts; V4 ≤ 5 %; V5 ≤ 2× | V2–V7 | `exp6_gemelo.py` | `exp6_validacion.csv` |
| 5. Correr políticas (simulación) | A0, B1, C1, D0–D4, E1–E2 con números aleatorios comunes | Ver criterios de §6 | I1–I6, I11–I13 | `exp6_gemelo.py` | `exp6_resumen.csv`, `exp6_gemelo.csv` |
| 6. Experimentos numéricos | Ablación, frontera y α, estrés y disconfirmación, sensibilidad global, C2, C4 | Ver §5 | I7–I17 | `exp1`, `exp4`, `exp7`–`exp9` | CSV en `data/resultados/` |
| 7. Validez externa | Backtest con fechas reales y juicio experto | Cobertura de la fecha P80 en el real ≥ 0.75; acuerdo de expertos ≥ 3.5/5 | I11 (real), SUS | `exp10_backtest_real.py`, formulario | CSV y actas |
| 8. Análisis y cierre | Pruebas pareadas, tamaño del efecto, IC, resultados sin mejora | Veredicto según §6 | todos | `scripts/analisis_validacion.py` | tablas y figuras del Cap. V |

**Condiciones de prueba (todas las corridas):**
- versiones fijadas (`requirements.txt`) y registradas (`exp6_versiones.csv`);
- semilla guardada;
- el DSS solo usa información anterior a la fecha de cada decisión (origen rodante);
- validación del QRF agrupada por proyecto (LOPO);
- semillas de calibración ≠ semillas de evaluación.

## 3. Plan de validación (5.3)

### 3.1 Alcance

**Se valida:**
- la fecha que cotiza el DSS (C2 + C3), su probabilidad de cumplimiento y su penalidad esperada;
- el aporte de cada componente;
- la alerta temprana;
- la gestión con re-pronóstico (D3/D4);
- el lazo C4 (con deriva simulada);
- la usabilidad de la interfaz (juicio experto).

**Queda fuera:**
- el impacto organizacional de los tableros y las 5S (S3, S4);
- la valorización económica completa de la oferta;
- la programación por orden de fabricación;
- la precisión real del QRF, porque no hay HH reales por proceso: se valida sobre datos simulados y se declara;
- el montaje en obra.

### 3.2 Estrategias de comparación

| Estrategia (guía) | Cómo se aplica | Experimentos |
|---|---|---|
| **Línea base** | A0 «como se hizo» (real y en el gemelo); ratio vigente para C2; fecha del cotizador | S1, S2, N2, R1 |
| **Benchmarking** | Colchón fijo (C1, estilo Mundt & Lödding 2025) y regla del jefe de taller (B1) como comparadores prácticos; GBM cuantílico y RF puntual para C2 (Mehdiyev 2025, Wei 2024); cifras de la literatura: cumplimiento 97–99 % con fechas basadas en carga (Mundt & Lödding), disponibilidad real 69–78 % (Hollerweger 2026), planificación humana como base fuerte (Rokoss 2024, Roblek 2024) | S2, N2, N3 |
| **Disconfirmación** | Escenarios donde el DSS debería fallar: disponibilidad 70 %, sobrecarga 105 %, proveedores lentos, deriva, pocos datos, sin anclaje al cotizador | N4, N6 |
| **Validación incremental** | Ablación módulo por módulo: sin QRF (E1/E2), sin disponibilidad, sin carga del taller, sin conformal, ρ = 0, sin gestión | N1 |

### 3.3 Escenarios de prueba

| Escenario | Qué cambia | Niveles | Fuente del nivel |
|---|---|---|---|
| S0 Base histórica | Gemelo calibrado | — | historia real |
| S1 Disponibilidad baja | MTBF de las 4 máquinas | Dₖ ≈ 92 / 80 / 70 % | Hollerweger 2026 (69–78 %) |
| S2 Carga del taller | Proyectos simultáneos | 95 / 100 / 105 % de la carga histórica | Mundt & Lödding 2025 |
| S3 Proveedores lentos | Plazo de pintura y material | σ × 1 / 1.5 / 2; cola de pintura 12 → 25 % | supuesto; se reemplaza con guías |
| S4 Deriva | Ritmo del taller cambia a mitad de la historia | +0 / +10 / +20 % de HH | mundo M4 |
| S5 Datos escasos | Proyectos de entrenamiento | 5 / 10 / 15 / 25 | Urban 2024 (pymes con pocos datos) |
| S6 Holgura | Holgura de los proyectos puntuales en la calibración | 6 / 12 / 18 / 24 d | sin dato real; dato pedido |
| S7 Costo del plazo | Costo comercial de cada día extra | 0 / 0.04 / 0.08 / 0.16 / 0.3 / 0.5 % por día | supuesto; se pide a gerencia |

### 3.4 Recursos

| Tipo | Recurso | Uso estimado |
|---|---|---|
| Cómputo | PC de Shirley (6 núcleos, Windows, Python 3.12.10) | ~30 min por corrida completa del gemelo (10 políticas × 5 semillas); ~8 h en total para todos los experimentos |
| Software | Python, SQLite, scikit-learn, quantile-forest; código del repo | ya disponible |
| Datos | `data/steelser.db` (38 proyectos), solicitud a Steelser (§4.3) | 1 reunión + 1–2 semanas de respuesta |
| Personas | Autoras (ejecución), asesor (revisión de criterios), 3 expertos de Steelser (R2, ~1 h cada uno) | — |
| Tiempo | 7 semanas (§7) | — |

### 3.5 Contingencia

| Riesgo | Señal | Plan B |
|---|---|---|
| El gemelo no pasa V2–V5 tras la corrección de la forma | V4 > 5 % o V2 > 10 pts | Reportar las políticas solo en orden (no en magnitud), ampliar la sensibilidad (N5) y apoyar la conclusión en el backtest real (R1) |
| La empresa no entrega los datos pedidos | Sin respuesta en 2 semanas | Imputaciones declaradas (presupuesto S/ 10 500/t, toneladas por tipo) y el escenario S6 cubre la holgura |
| Los expertos no están disponibles | Sin agenda | Juicio experto con el asesor y 2 profesionales externos del sector (Maierhofer 2025: un experto) |
| El tiempo de cómputo no alcanza | Más de 1 h por corrida | Reducir R en el Monte Carlo del DSS (1 000 → 400), correr D3/D4 solo en el escenario base |
| Resultados no significativos | IC que cruzan 0 | Se reportan igual (5.5); se calcula cuántos proyectos haría falta para detectar el efecto (potencia) |

## 4. Datos para la validación (5.4)

### 4.1 Datos por tipo

| Tipo (guía) | Dato | Origen | Uso |
|---|---|---|---|
| Real | 38 proyectos: fechas de inicio, programada y real; retraso | Tabla 21 (`proyecto`) | Línea base, calibración del gemelo, backtest R1 |
| Real | 4 OT con HH reales (29–121 HH/t) | `ot_hh_real` | Verificar la dispersión de φ del gemelo |
| Histórico construido | HH por ratio, días por proceso, toneladas estimadas | `proyecto_proceso` (ver `procedencia`) | Entradas del cotizador; no como verdad |
| Sintético | Gemelo M6 (lotes, fallas, proveedores, tareo), mundos M1–M5 | `gem_*`, `sim_*` | Simulación y experimentos numéricos |
| Benchmarking | Cifras de la literatura (§3.2) | papers | Comparación externa |
| Empresa (real, por pedir) | §4.3 | Steelser | Reemplazar supuestos, validar el gemelo |

Los sintéticos complementan pero **no sustituyen** las mediciones reales (5.4). Todo resultado sobre ellos se declara como simulado.

### 4.2 Mejoras de la base histórica para la validación

| Mejora | Estado | Para qué |
|---|---|---|
| Muestra de 25 (`en_muestra_tesis`) con criterio de exclusión de los 13 restantes | ✅ hecho (8 asignaciones por confirmar) | Que la validación use la misma muestra que la tesis |
| Línea base recalculable (`scripts/linea_base.py`, vista `v_linea_base_tesis`) | ✅ hecho | Tabla 14 desde la BD |
| Procedencia de cada columna | ✅ hecho | Declarar lo construido y lo simulado |
| Contexto: solapes, cliente recurrente (`v_proyecto_contexto`) | ✅ hecho | Variables de carga para el análisis |
| Columnas para la causa de atraso, hitos, contratista, presupuesto | ✅ creadas, vacías | Recibir los datos de la empresa |
| Corregir la forma de los retrasos (V4, V5) | pendiente | Validez operacional |

### 4.3 Solicitud de datos a Steelser (una reunión)

Hoja lista: `py scripts/generar_solicitud_datos.py` genera `xtra/entregables/Solicitud_datos_Steelser.xlsx` (38 proyectos prellenados, columnas por completar, lista cerrada de causas y hoja de costo del plazo).

Por cada uno de los 38 proyectos, en una hoja ya prellenada desde la BD:
1. Toneladas reales y presupuesto (monto del contrato).
2. **Fecha en que la estructura quedó lista para despacho** (guía de remisión). Resuelve la holgura (S6) y mejora V2, V4 y V5.
3. Causa principal del atraso, para los 12 atrasados (lista cerrada de la §1.2 de [10](10_causas_indicadores.md)).
4. Fechas de salida y regreso de pintura/granallado; fecha de llegada del material principal.
5. Contratista y monto pagado por kg (≈ HH reales de armado, soldeo y limpieza).
6. Confirmar los 10 proyectos excluidos de la muestra (en particular 14 y 36).
7. Costo comercial de ofrecer un plazo más largo, aunque sea un orden de magnitud (S7).

## 5. Ejecución y análisis (5.5)

### 5.1 Experimentos

| ID | Tipo | Pregunta | Diseño | Indicadores | Estado |
|---|---|---|---|---|---|
| **S1** | Simulación | ¿El gemelo representa a Steelser? | Calibración en 5 semillas, validación en 4 distintas | V1–V7 | ✅ corrido; V4–V5 pendientes |
| **S2** | Simulación | ¿Qué habría pasado con el DSS? | 10 políticas × 5 semillas, números aleatorios comunes, muestra de estudio | I1–I6, I11 | ✅ corrido (25); repetir con 28 |
| **S3** | Simulación | ¿El DSS avisa a tiempo? | Re-pronóstico cada 12 días sin actuar (D0) | I12, I13 | ✅ corrido |
| **N1** | Exp. numérico (incremental) | ¿Cuánto aporta cada módulo? | E1/E2 (sin QRF) en el gemelo; sin Dₖ, sin carga, sin conformal, ρ = 0 (exp. 4) | ΔI1, ΔI6, ΔI14 | ✅ parcial (E1/E2); llevar el resto al gemelo |
| **N2** | Exp. numérico (benchmarking) | ¿El QRF estima mejor las horas? | LOPO en M1–M6 frente a ratio, regresión lineal, RF puntual, GBM cuantílico | I7–I10 | ✅ en M1–M5 (exp. 1); agregar M6 y prueba de Friedman–Nemenyi |
| **N3** | Exp. numérico | ¿Qué α y qué costo del plazo? ¿Cuándo gana el DSS al colchón? | α ∈ {0.5, …, 0.95}, colchón N ∈ {0, …, 12} d, costo S7; frontera y punto de quiebre | I5, I6, I11, I14 | pendiente (`exp7_frontera_gemelo.py`) |
| **N4** | Exp. numérico (disconfirmación) | ¿Dónde deja de funcionar? | Escenarios S1–S5 × políticas A0, C1, D2, E2 | I1, I6, I11 | pendiente (`exp8_estres.py`) |
| **N5** | Exp. numérico (sensibilidad) | ¿Qué supuesto domina la conclusión? | Método de Morris sobre 8 parámetros del gemelo (pintura, material, MTBF, MTTR, ausentismo, holgura, κ, costo) | efecto elemental sobre ΔI6 (D2 − A0) | pendiente (`exp9_morris.py`) |
| **N6** | Exp. numérico | ¿El lazo C4 detecta la deriva? | Mundo M4 con deriva conocida; reglas Md > 0.30 y PICP < 0.70 | I15–I17 | pendiente |
| **R1** | Exp. numérico (contraste retrospectivo con fechas históricas) | ¿Las fechas del DSS se cumplen en la realidad? | Backtest *ex ante* en 25 proyectos, origen rodante | cobertura de P50/P80 en el fin real, error de fecha frente al cotizador, Brier y AUC | ✅ `exp10_backtest_real.py`: P80 cubre 92 %, P50 optimista (−2.5 d), AUC 0.57, Brier = base |
| **R2** | Real (juicio experto, pendiente) | ¿Los usuarios lo consideran útil y creíble? | 3 expertos, 5 casos a ciegas, escala 1–5 + SUS | acuerdo, SUS | pendiente |

### 5.2 Análisis estadístico

- **Unidad de análisis:** proyecto × semilla, pareado entre políticas. Mismo proyecto, mismo azar: números aleatorios comunes.
- **Diferencias de costo y retraso:** media pareada con IC 95 % por bootstrap sobre proyectos (se remuestrea el proyecto, conservando sus semillas). Prueba de **Wilcoxon de rangos con signo** de dos colas sobre la diferencia por proyecto promediada en semillas (Yu 2025; Barros 2023).
- **OTD (binario pareado):** prueba de **McNemar** por política frente a A0.
- **Varias políticas:** corrección de **Holm** sobre las comparaciones frente a A0.
- **Tamaño del efecto:** estimador de Hodges–Lehmann y delta de Cliff, además del valor p.
- **Modelos de C2:** prueba de **Friedman con post hoc de Nemenyi** entre modelos (Mehdiyev 2025); PICP y MPIW (Mehdiyev 2025; Song 2024).
- **Calibración:** diagrama de confiabilidad y Brier frente a la base histórica.
- **Réplicas suficientes:** subir el número de semillas hasta que el semiancho del IC del OTD sea ≤ 5 puntos.
- **Potencia:** para efectos no significativos, cuántos proyectos haría falta para detectarlos.
- **Se reportan todos los resultados**, también los que no muestran mejora: el colchón fijo gana en costo, la gestión con palancas no se paga, y con α = 0.80 el DSS es optimista.

Script común: `scripts/analisis_validacion.py` (pendiente), que lee `data/resultados/*.csv` y genera las tablas y figuras del capítulo.

### 5.3 Resultados disponibles a hoy (simulados, muestra de 25)

| Política | OTD | Δ costo frente a A0 (IC 95 %) | Plazo |
|---|---|---|---|
| A0 Como se hizo (gemelo) | 70.4 % | — | 66.6 d |
| C1 Colchón fijo +7 d | 92.8 % | −0.87 [−1.35, −0.41] | +12 % |
| D2 DSS α\* | 80.8 % | −0.41 [−0.83, −0.00] | +6 % |
| D1 DSS α = 0.80 | 72.0 % | +0.24 [−0.10, +0.59] | −2 % |
| Aporte del QRF (D2 − E2) | +1.6 pts | −0.04 [−0.25, +0.13] (no significativo) | +1.2 d |

Frente a las metas de la tesis: OTD ≥ 85 % **no se alcanza** con el DSS (81 %); el lead time sube 6 % (meta ≤ 5 %). Esto se debe reportar tal cual y reformular la meta como frontera cumplimiento–plazo (N3).

## 6. Cierre e interpretación (5.6)

### 6.1 Criterios de veredicto (fijados antes de correr)

| Afirmación | Se sostiene si… |
|---|---|
| El gemelo es válido para comparar políticas | V1, V2, V3, V6, V7 se cumplen, y V4–V5 se cumplen o se declaran como límite |
| El DSS mejora el cumplimiento frente a cómo lo hizo la empresa | D2 − A0: ΔOTD > 0 con McNemar–Holm p < 0.05 **y** costo total menor (IC por debajo de 0) |
| Cumple la meta de la tesis | OTD de D2 ≥ 85 % con lead time ≤ +5 % (hoy: no) |
| Cada componente aporta | N1: el IC de la diferencia con y sin el módulo excluye 0 |
| La probabilidad que entrega es confiable | \|brecha de calibración\| ≤ 5 pts (simulación) y cobertura de P80 ≥ 0.75 en el real (R1) |
| Es robusto | En N4, D2 no queda peor que A0 en S1–S3; N5 identifica qué supuestos invierten la conclusión |
| Es útil para la empresa | R2: acuerdo ≥ 3.5/5 y SUS ≥ 68 |

### 6.2 Fronteras de aplicación (a explicitar)

- Pyme MTO/ETO de estructuras metálicas con 13 procesos, 4 máquinas, contratistas por kg y servicios externos.
- Resultado sobre horas simuladas: la precisión real del QRF queda sin probar hasta tener tareo.
- N = 25 proyectos: los IC son amplios y la conclusión es direccional.
- El resultado depende de supuestos: holgura, costo comercial del plazo, plazos de pintura y material. N5 dice cuáles.

### 6.3 Escenarios no testeados

- Prueba de campo prospectiva (piloto).
- Impacto organizacional (KPI en tiempo real, 5S).
- Otras empresas.
- Montaje en obra.
- Reacción del cliente a plazos más largos (costo comercial medido).

## 7. Cronograma propuesto (7 semanas)

| Semana | Trabajo | Entregable |
|---|---|---|
| 1 | Confirmar los criterios de exclusión propuestos; enviar la solicitud de datos | BD lista |
| 2 | Corregir la forma de los retrasos (V4, V5); recorrer S1–S3 | `exp6_validacion.csv` que cumpla V1–V7 |
| 3 | N3 (frontera, α, costo del plazo) y N1 completo en el gemelo | `exp7_*.csv` |
| 4 | N4 (estrés y disconfirmación) y N6 (C4) | `exp8_*.csv` |
| 5 | N5 (Morris) y N2 con M6 | `exp9_*.csv`, `exp1` actualizado |
| 6 | R1 (backtest real) y R2 (juicio experto); cargar los datos de la empresa si llegaron y recorrer | `exp10_*.csv`, actas |
| 7 | `analisis_validacion.py`, redacción de 5.1–5.6, revisión con el asesor | Capítulo V en `.md` y en el Word |

## 8. Secciones 5.7–5.9 (PIA2)

La plantilla marca 5.7–5.9 como PIA2. Quedan para después, pero el plan ya produce sus insumos:
- penalidad esperada evitada y costo de palancas (5.8);
- sensibilidad económica, con el costo del plazo y el presupuesto (5.8);
- impactos no económicos: usabilidad, carga de registro en planta y protección de datos según la Ley 29733 (5.9).

## 9. Código por construir

| Archivo | Qué hace |
|---|---|
| `dss/gemelo/` | Regla de cierre para la forma de los retrasos (recuperación de atrasos cortos), para V4 |
| `scripts/exp7_frontera_gemelo.py` | N3: barrido de α, colchón y costo del plazo sobre el gemelo |
| `scripts/exp8_estres.py` | N4: escenarios S1–S5 |
| `scripts/exp9_morris.py` | N5: sensibilidad global |
| `scripts/exp10_backtest_real.py` | ✅ R1: backtest *ex ante* con fechas reales |
| `scripts/analisis_validacion.py` | ✅ Pruebas del Cap. V (Wilcoxon, McNemar, Holm, delta de Cliff); pendiente Friedman–Nemenyi para C2 |
| `scripts/generar_solicitud_datos.py` | ✅ Hoja prellenada para Steelser (§4.3) → `xtra/entregables/Solicitud_datos_Steelser.xlsx` |
