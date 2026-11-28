# 11 · Plan de validación (prompt V2 del manual PIA1)

Fecha: 28/11/2026. **Reemplaza a [09_plan_validacion.md](09_plan_validacion.md)** como plan vigente. **Ejecutado el 28/11/2026, con desviaciones**; resultados, criterios y limitaciones en `docs/notas/validacion_V6_V7_V8_resultados.md`.

Decisión de las autoras: las dos validaciones son **computacionales**. No hay prueba en operación, juicio de experto, entrevista ni SUS, por costo y porque el seguimiento tomaría unos seis meses (las autoras indican que el profesor lo comentó; falta confirmación escrita). El manual PIA1 describe el caso real con aplicación en la empresa, responsable y SUS: esa diferencia se declara como limitación.

## 0. Las dos validaciones

| Validación | Tipo | Qué responde | Qué NO se podrá afirmar |
|---|---|---|---|
| **A. Artefacto** | Experimentos numéricos (principal) y simulación en el gemelo (complementaria) | ¿SteelPlan funciona, es estable y es competitivo? | Que φ corrige el ratio HH/t con horas medidas, ni que el desempeño se mantiene en otras plantas o fuera del rango de los 25 proyectos |
| **B. Caso real simulado** | Simulación retrospectiva de los 25 proyectos de Empresa A | ¿Qué habría pasado con SteelPlan en esos proyectos? | Que reducirá atraso o penalidad en operación, ni que el plazo adicional tenga un costo comercial concreto |

La independencia del gemelo frente a SteelPlan es **estructural, no de datos**: se calibra con los mismos tiempos y ratios. `exp12` no se usa: toma como verdad el mismo motor CRP del artefacto.

## 1. Alcance

| Componente | Propiedad | Condiciones |
|---|---|---|
| C2 (QRF + conformal) | Error y calibración de horas | Datos simulados, orden temporal |
| C3 (CRP + Monte Carlo) | Cumplimiento, plazo, calibración de la probabilidad, tiempo de cómputo | Gemelo y experimentos numéricos |
| Gemelo | Que se parezca a la historia | 25 proyectos |
| Caso de Empresa A | Penalidad evitada frente a plazo adicional | 25 proyectos, fechas reales |

**Trabajo futuro:** piloto en operación, horas reales por proceso, juicio de experto y usabilidad, C4 con deriva real, estimación del costo comercial, otras empresas.

Los 13 proyectos imputados no son evidencia: solo pueden intervenir en calibración o carga del taller, y se declara.

## 2. Estrategias de contrastación

| Estrategia | Aplicación |
|---|---|
| Métodos de la literatura | **L1:** colchón fijo, basado en Mundt & Lödding (2025). **L2:** fecha por promedio histórico, basada en la línea base de Rokoss et al. (2024). Ambos son adaptaciones con supuestos explícitos [VERIFICAR contra el PDF] |
| Línea base ingenua | Fecha comprometida del cotizador (única «estimación experta» disponible) |
| Disconfirmación | Escenarios extremo y patológico |
| Incremental (ablación) | Quitar una pieza cada vez: QRF, conformal, disponibilidad, carga del taller, correlación ρ |

Para C2 se comparan además: ratio vigente, regresión lineal, RF puntual y GBM cuantílico.

**Adaptaciones.** L1: plan determinista + N días laborables; N se ajusta con semillas de calibración. L2: duración media (días por tonelada) de los proyectos terminados antes del inicio; mínimo 6.

## 3. Escenarios de prueba

| Escenario | Cambio | Base empírica |
|---|---|---|
| **E1 Típico** | Gemelo calibrado | Historia de los 25 |
| **E2 Borde** | Carga del taller 105 % (control: 95 %) | Niveles de Mundt & Lödding (2025) |
| **E3 Extremo** | Disponibilidad de máquinas ≈ 70 % | Hollerweger et al. (2026), PDF p. 24: 54.3–77.8 % observado en otra planta (corregido 28/11; el rango 69–78 % no se localizó) |
| **E4 Patológico** | Dispersión de proveedores × 2 y deriva de +20 % en horas | **Supuesto propio**, sin base medida |

## 4. Indicadores y criterios de aceptación (fijados antes de ejecutar)

| Nivel | Indicador | Definición | Criterio |
|---|---|---|---|
| **Primario** | OTD | Proyectos con fin ≤ fecha cotizada / total | **≥ 85 % en E1** y mejora frente al cotizador con p ajustado < 0.05 |
| **Secundario** | Plazo adicional | (plazo del método − plazo del cotizador) / plazo del cotizador | ≤ 5 % |
| **Secundario** | Tiempo por cotización | Segundos de cómputo | ≤ 300 s |
| **Terciario** | Cobertura P10–P90 | Observados dentro del intervalo / total | 0.80 ± 0.05; reportar además el ancho medio |
| **Terciario** | Robustez | OTD de SteelPlan menos OTD del cotizador | > 0 en E2 y E3; en E4 se documenta la falla |
| Apoyo | Error de horas | MAE y pinball | Menor que el ratio vigente |
| Apoyo | Penalidad | 1 % del presupuesto × días de atraso | Se reporta en % del presupuesto (no hay montos) |
| Validez del gemelo | Diferencia de OTD | \|OTD gemelo − OTD real\| | ≤ 10 puntos |

**Competitividad:** frente a L1 y L2 se reporta gana, empata o pierde, comparando a **igual OTD** el plazo adicional. «Gana» exige menos plazo con un intervalo del 95 % que no cruce 0.

Los resultados de corridas anteriores ya se conocen (por ejemplo, +16 % de plazo con α óptimo): estos umbrales vienen de las metas de la tesis y **no se ajustan** después. Un incumplimiento se reporta.

## 5. Control de condiciones

- Misma computadora, versiones registradas y mismos límites para todos los métodos.
- Mismas semillas y **números aleatorios comunes**.
- Réplicas: **30 por escenario** en experimentos numéricos y **50 por escenario** en simulación.
- Semillas de calibración disjuntas de las de evaluación; lista guardada.
- Ajuste igual para todos: misma rejilla de tamaño comparable y la misma regla (menor plazo con OTD ≥ 85 % en calibración). Si el mejor valor queda en el borde, se amplía.
- Orden de métodos aleatorizado por réplica.
- Cada cotización usa solo proyectos terminados antes de su inicio.
- Resultados brutos en CSV: una fila por escenario, réplica, proyecto y método.

**Estadística:** Shapiro-Wilk; t pareada o Wilcoxon (Friedman para 3 o más); Holm; d de Cohen o correlación biserial de rangos; IC 95 %. La inferencia principal es **por proyecto** (promedio de réplicas, remuestreo de proyectos); la variación entre réplicas se reporta aparte. McNemar solo con un par por proyecto. Se verifica que las réplicas sean estables y se documenta el tratamiento del calentamiento.

## 6. Contingencia

| Situación | Umbral | Acción |
|---|---|---|
| Tiempo excesivo | Corrida > 2 × lo medido en la prueba corta | Bajar el Monte Carlo de 1 000 a 400, igual para todos, y declararlo |
| Método de la literatura no reproducible | 2 días sin lograrlo | Dejar un método y declarar la limitación |
| p ambiguo | 0.05 ≤ p < 0.10 | Una sola ampliación a 80 réplicas; reportar antes y después |
| Falla del artefacto | Error o criterio incumplido | Corregir solo errores de código (documentados) y repetir todo; un criterio incumplido se reporta |
| Gemelo no representa la historia | Diferencia de OTD > 10 puntos | Reportar solo el orden entre métodos, no magnitudes |

## 7. Suficiencia y saturación

La validación termina cuando:
1. Los 4 escenarios tienen todas sus réplicas.
2. Cada indicador tiene veredicto frente a su criterio.
3. Las comparaciones con L1, L2, línea base y ablaciones tienen prueba, tamaño del efecto e IC.
4. El semiancho del IC 95 % del OTD entre réplicas es ≤ 5 puntos.
5. Existe la tabla de dominio de validez y la lista de limitaciones.

No se agregan escenarios después de ver resultados, salvo como exploratorios y rotulados así.

## Validación B · Caso real simulado

| Paso | Contenido |
|---|---|
| AS-IS (datos de la empresa) | OTD 76.0 % (19 de 25); atraso y penalidad calculados con `scripts/linea_base.py` |
| Con SteelPlan, vista 1 | Cotizar cada proyecto en su fecha de inicio y comparar con su **fin real** (supone que la ejecución no cambia) |
| Con SteelPlan, vista 2 | En el gemelo: «como se hizo» frente a la fecha de SteelPlan |
| Referencia | **Meta del proyecto: OTD ≥ 85 %.** Solo se llamará TO-BE si se verifica una cifra publicada comparable |
| Beneficio | Penalidad evitada − costo comercial × días adicionales |
| Sensibilidad | Costo comercial supuesto: 0, 0.04, 0.08, 0.16, 0.30 y 0.50 % del presupuesto por día |
| Cotizaciones perdidas | Solo contexto: sin plazo ni motivo, no permiten estimar el costo |

Criterio: beneficio > 0 con el costo base de 0.08 %/día; se informa desde qué costo deja de serlo.

Ambas vistas usan horas simuladas para entrenar C2, y parte de los datos de entrada es estimada (22 tonelajes) o construida.

## 8. Cronograma (5 semanas, fechas por confirmar con el oficial)

| Semana | Fechas | Actividad | Meta verificable |
|---|---|---|---|
| 1 | 30/11–06/12 | Plan, ficha de datos y escenarios; prueba corta y medición de tiempos | Plan aprobado, escenarios E1–E4 corriendo con 2 réplicas, tiempos anotados |
| 2 | 07/12–13/12 | Experimentos numéricos (C2, comparadores, ablación) | CSV con 30 réplicas |
| 3 | 14/12–20/12 | Simulación en el gemelo E1–E4 | CSV con 50 réplicas por escenario |
| 4 | 21/12–27/12 | Estadística y caso real simulado | Tablas con IC, dominio de validez y sensibilidad |
| 5 | 28/12–03/01 | Cierre y redacción del Capítulo V | Veredicto por criterio y borrador |

La estimación previa (unas 5 horas por escenario del gemelo con 50 réplicas) sale de corridas anteriores y se confirma en la semana 1.

## Código

| Archivo | Trabajo |
|---|---|
| `scripts/exp1_prediccion.py`, `exp4_ablacion.py` | Adaptar a 30 réplicas y a L2 |
| `scripts/exp6_gemelo.py` | Escenarios E1–E4, 50 réplicas, L2 y ablaciones |
| `scripts/exp10_backtest_real.py` | Penalidad evitada y sensibilidad |
| `scripts/analisis_validacion.py` | Estadística por proyecto y pruebas de §5 |

## Pendiente de verificar
- Confirmación escrita del profesor sobre el caso real simulado.
- Fechas oficiales de las cinco semanas.
- Cifras y métodos de la literatura contra los PDF.
- Registrar el prompt V2 y esta respuesta en la trazabilidad (P01 / T01).
