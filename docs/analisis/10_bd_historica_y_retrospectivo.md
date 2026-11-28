# 10 · La BD histórica a detalle y cómo convertirla en una base retrospectiva sólida

> Cifras recalculadas el 8/11/2026 sobre `data/steelser.db` (consultas al final). Este documento responde tres preguntas:
> ¿qué tiene realmente la BD histórica?, ¿cómo hacerla más realista sin contaminar lo real? y ¿cómo diseñar el estudio
> retrospectivo «cómo lo hizo la empresa» frente a «qué habría pasado con el DSS» para que resista una revisión de revista?

> **Actualización 28/11/2026:** los 13 proyectos fuera de la muestra se completaron con datos **imputados**. El diagnóstico de abajo describe la base **antes** de ese cambio. Ver [diseno/09](../diseno/09_historico_y_entrenamiento.md).

## 1. Qué hay hoy: diagnóstico

### 1.1 Lo real (resultados)

| Dato | Valor | Comentario |
|---|---|---|
| Proyectos | **38** (2019–2026), 29 clientes, máx. 4 por cliente | Lista completa de la Tabla 3 de la tesis |
| Fechas | inicio, fin planificado y fin real en los 38 | La serie más valiosa de la BD |
| OTD | **68.4 %** (26/38) | Por año: 100 % (2019, n = 1), 50, 75, 60, **89** (2023, n = 9), 67, 50, 67 % |
| Retraso | bimodal: 26 proyectos entre −3 y 0 días; 12 entre **+4 y +18** días | No hay atrasos de 1–3 días: o se cumple o se falla por casi una semana. Sugiere una causa discreta (proveedor, pintura), no una deriva gradual |
| Muestra (25) frente a fuera de muestra (13) | 6/25 atrasados (retraso medio 0.6 d, plazo 66 d) frente a **6/13** (3.8 d, plazo 79 d) | **Sesgo de selección fuerte**: la muestra con detalle por proceso es la de proyectos «buenos» |
| Tamaño | 39–200 t (media 100 t) en la muestra | Dentro de la muestra el retraso **no crece con las toneladas** |
| Tipo de estructura | 4 tipos; naves industriales = 12 de 25 | Con 3–5 proyectos por tipo no se puede estimar un efecto por tipo |
| HH reales | **4 OT** (0.5–7 t) con 29, 43, 64 y **121 HH/t** | Los ratios vigentes son 28–37 HH/t. Es la única evidencia directa de que el ratio subestima trabajos chicos o especiales |
| Avance por pieza | 77 piezas, 53 t, 5 contratistas, desde 09/2024 | Sin fechas de despacho. Sirve de plantilla de estructura de pieza, no de serie histórica |
| Cotización | 1 (ST087) con su ACU de 30 líneas | Ejemplo para el formato de cotización |

### 1.2 Lo que parece dato pero no lo es

| Campo | Problema |
|---|---|
| `proyecto_proceso.hh_ratio_vigente` (325) | Es toneladas × ratio(tipo, proceso), no horas medidas. Usarlo como objetivo del QRF es fuga de información |
| `proyecto_proceso.dias_plan` / `dias_real` | Reparto construido: `dias_real` ≈ `dias_plan` ± 1 día, y la suma reproduce el retraso del proyecto. No dice qué proceso causó el atraso |
| `proyecto.toneladas` | **22 de 25 «Estimada»**, solo 3 «Dato real». Los 13 de fuera de la muestra no tienen toneladas ni tipo |
| `proyecto.presupuesto` | **Vacío en los 38**. La penalidad (1 %/día) solo se puede expresar en % del presupuesto; el gemelo supone S/ 10 500 por tonelada |
| `proyecto.motivo_exclusion` | Vacío: no está documentado por qué 13 proyectos quedaron fuera de la muestra |
| `proceso` | Los procesos 3 y 4 se llaman igual («Habilitado de perfiles»): uno es sierra y otro cizalla-punzonadora. Renombrar |
| Tablas operativas | `tareo`, `parada_maquina`, `servicio_externo_plazo`, `estudio_tiempos`, `calendario_planta`: **vacías** |

### 1.3 Lo simulado que ya existe

| Capa | Tablas | Para qué herramienta | Calidad |
|---|---|---|---|
| Mundos M1–M5 (`dss/simulador.py`) | `sim_*` (≈ 75 mil filas) | **QRF (C2)**: φ por proyecto × proceso con sesgo, no linealidad, deriva y disponibilidad; condicionado por ABC a la duración real | Buena para C2. El «mundo» se genera con el mismo motor CRP que usa el DSS (circular para C3) |
| Gemelo M6 (`dss/gemelo/`) | `gem_*` (≈ 800 mil filas) | **Monte Carlo (C3)** y retrospectivo: lotes, máquinas, grúas, cuadrillas, proveedores, pintura, RFIs; modelo oculto de φ | La verdad es independiente del DSS. Calibrado a las fechas reales (72 % frente a 76 %) |

**Conclusión del diagnóstico.** La BD real tiene buenos **resultados** (fechas, cumplimiento) y casi nada del
**proceso** (horas, paradas, proveedores, causas). El volumen simulado ya es grande. Lo que limita el paper no es la
cantidad de filas, sino: (1) N = 25 con sesgo de selección, (2) contexto faltante en los 13 proyectos atrasados, y
(3) que las conclusiones dependen de supuestos del simulador que aún no tienen análisis de sensibilidad.

## 2. ¿Más proyectos o más contexto? Recomendación

**Más contexto real primero; más proyectos simulados solo como estudio aparte y declarado.**

### 2.1 Por qué no mezclar proyectos inventados con la historia

Agregar 100 proyectos sintéticos a `proyecto` no aumenta la evidencia: salen de los mismos supuestos y hacen que los
intervalos de confianza se estrechen artificialmente. Un revisor lo detecta y descalifica el estudio. La historia real
sigue siendo de 38 proyectos.

### 2.2 Dónde sí sirve generar más proyectos

Como **estudio de simulación separado** (población sintética, p. ej. 500 proyectos muestreados de distribuciones
ajustadas a los 38), para responder preguntas que N = 25 no puede:

- **Curva de aprendizaje del QRF**: ¿con cuántos proyectos cerrados el QRF supera al ratio? (N = 10, 25, 50, 100, 200).
  Es un resultado útil para la empresa y para el paper («a partir de N ≈ X proyectos con tareo vale la pena»).
- **Potencia estadística**: ¿con cuántos proyectos piloto se distinguiría una mejora de 10 puntos de OTD?
- **Robustez**: frontera cumplimiento-plazo bajo distintos supuestos (proveedor, pintura, disponibilidad).

Va en tablas propias (`syn_*` o mundo 7), nunca en `proyecto`.

### 2.3 Contexto que hay que agregar (por prioridad)

| # | Contexto | Herramienta que lo usa | De dónde sale | Si no se consigue |
|---|---|---|---|---|
| 1 | **Toneladas, tipo y presupuesto de los 38** (sobre todo de los 13 fuera de la muestra) | QRF y MC | Cotizaciones/facturas de la empresa | Imputar con regla declarada (`fuente_tonelaje = 'Imputada'`) y análisis de sensibilidad |
| 2 | **Causa del atraso** de los 12 atrasados (pintura, material, ingeniería/RFI, capacidad, cliente) | MC (qué perturbaciones modelar) y retrospectivo | Entrevista al jefe de taller o a gerencia, una línea por proyecto | Sin esto, el gemelo supone que domina la pintura externa |
| 3 | **Fechas por hito** (aprobación de planos, llegada de material, salida y regreso de pintura, despacho) | MC (plazos externos) | Guías de remisión, órdenes de compra, correos | Mantener los plazos simulados |
| 4 | **Carga simultánea**: qué proyectos se solapaban | MC (carga del taller) | Ya se deriva de las fechas de los 38 | — (se puede calcular hoy) |
| 5 | **Variables del plano**: n.º de piezas, piezas/t, % planchas, m² de pintura, montaje sí/no | QRF (features) | Listas de materiales o planos | Simuladas (hoy en `sim_feature`) |
| 6 | **Contratista** por proyecto | QRF (efecto contratista) | Planillas de pago por kg | Simulado (5 contratistas en el gemelo) |
| 7 | **HH reales** por proyecto o proceso, aunque sea para 5–10 proyectos | QRF (objetivo) y validación del gemelo | Planillas de pago por kg a contratistas ÷ tarifa, o tareos | El QRF sigue sobre datos simulados |

El ítem 7 tiene un atajo: los contratistas cobran por kg, y lo que la empresa paga por proyecto sí suele estar
registrado. Pago ÷ tarifa por HH ≈ HH reales de armado, soldeo y limpieza (los procesos con más horas).

## 3. Cómo hacer la BD más realista: propuesta concreta

### 3.1 Separar tres capas con procedencia explícita

```
REAL        proyecto, proyecto_proceso (fechas), ot_hh_real, pieza_avance, cotizacion
IMPUTADO    columnas nuevas con origen = 'imputado' y regla en una tabla de procedencia
SIMULADO    sim_* (mundos 1-5), gem_* (gemelo, mundo 6), syn_* (población sintética, mundo 7)
```

Cambios de esquema (en `sql/schema.sql`, luego `py scripts/build_db.py`):

1. `proyecto`: `causa_atraso`, `fecha_aprob_planos`, `fecha_llegada_material`, `fecha_salida_pintura`,
   `fecha_regreso_pintura`, `contratista`, `origen_presupuesto`. Corregir `motivo_exclusion` para los 13.
2. Tabla `procedencia(tabla, columna, proyecto_id, origen, regla, fecha)`: cada valor imputado o
   simulado deja rastro. Permite filtrar «solo real» en cualquier análisis.
3. Vista `v_proyecto_contexto`: carga simultánea (proyectos activos al inicio de cada uno), mes de inicio, cliente
   recurrente, días hábiles del plazo.
4. Renombrar los procesos 3 y 4.

### 3.2 Hacer más realista el gemelo (lo que pide el Monte Carlo)

El gemelo ya modela lotes, máquinas, cuadrillas y proveedores. Lo que falta para que sus conclusiones sean defendibles:

| Mejora | Por qué | Esfuerzo |
|---|---|---|
| **Réplicas** (`--replicas 4` o más) y versiones fijadas en `requirements.txt` | Hoy un cambio de pandas movió el cumplimiento de 80 % a 60 % | Bajo |
| **Validar con lo que no se calibró** | El gemelo ajusta un factor de ritmo **por proyecto** para reproducir su fecha real con la semilla base, así que «como se hizo» coincide con la historia por construcción y eso no lo valida. El planificador del DSS (CRP) ya se calibra con los 13 de fuera de la muestra y se evalúa con los 25 | Hecho: `validacion()` en `exp6` |
| **Reproducir la distribución bimodal del retraso con otro azar** (réplicas) | Es la firma más fuerte de la realidad; si con otras semillas el gemelo da muchos atrasos de 1–3 días, su estructura de variabilidad no es la de Steelser | Hecho: `exp6_validacion.csv` |
| **Factores de ritmo en el límite** (0.15 o 10) | Un factor en el límite indica un proyecto que el gemelo no logra explicar | Hecho: se cuenta en `exp6_validacion.csv` |
| **Sensibilidad global** sobre pintura externa, material, MTBF y ausentismo (diseño de Morris o Sobol) | Las conclusiones de política dependen de esos supuestos | Medio |
| **Validar φ contra las 4 OT reales** (29–121 HH/t) | Única evidencia directa de dispersión real | Bajo |
| Causa de atraso real (si se consigue) como restricción de calibración | Hoy se supone que domina la pintura | Medio |

### 3.3 Hacer más realista el banco del QRF

- Ajustar el modelo oculto de φ a **la dispersión observada** (las 4 OT) y no solo a la duración.
- Agregar **features que la empresa sí tiene al cotizar** (piezas/t, % planchas, m² de pintura, contratista); un
  revisor preguntará qué sabe el cotizador en el momento de cotizar.
- Mantener validación agrupada por proyecto y **temporal** (entrenar solo con proyectos terminados antes).

## 4. Diseño del estudio retrospectivo

La idea es correcta: **«así lo hizo la empresa» (real) frente a «así habría sido con el DSS» (contrafactual simulado)**.
El diseño que lo hace defendible:

### 4.1 Línea base real (A0)

Se usan las fechas reales: plazo cotizado, fin real, retraso, OTD 68.4 % (38) o 76 % (25). **No se simula.** La
penalidad se calcula con 1 %/día sobre el presupuesto (real o imputado y declarado).

### 4.2 Contrafactual anclado

Para cada proyecto y política P:

```
resultado_P = resultado_real + (simulado_P − simulado_A0)
```

con números aleatorios comunes. Solo se toma del simulador la **diferencia** que causa la decisión, no el nivel. Así,
si el simulador está sesgado, el sesgo se cancela en la resta. Es lo que ya hacen `dss/retrospectivo.py` (exp. 5) y el
gemelo (exp. 6).

### 4.3 Sin mirar el futuro (rolling origin)

Se recorren los proyectos en **orden cronológico**. Al cotizar el proyecto *k*, el DSS solo se entrena con los
proyectos terminados antes de la fecha de inicio de *k* y solo ve las paradas registradas hasta esa fecha. El gemelo ya
lo hace; hay que explicitarlo en la tesis como protocolo.

### 4.4 Políticas (mínimo publicable)

| Política | Qué representa | Rol |
|---|---|---|
| A0 Como se hizo | Real | Línea base |
| B1 Regla del jefe de taller | Lo que haría un buen supervisor sin DSS | Comparador justo |
| C1 Colchón fijo (+N días) | Lo más simple que podría hacer la empresa | Competidor fuerte (Mundt & Lödding) |
| D1 DSS fecha α = 0.80 | Solo cotización probabilística (MC) | Aporte C3 |
| D2 DSS fecha α\* | Cotización con costo de penalidad (newsvendor) | Aporte C3 + decisión |
| D3/D4 DSS con gestión | Re-pronóstico + palancas | Aporte del lazo |
| E1 / E2 **Monte Carlo sin QRF** (α = 0.80 / α\*) | Igual que D1 / D2, pero φ sale de la distribución empírica de los proyectos terminados, sin variables del proyecto | Implementada |

E1/E2 responden la pregunta «son dos herramientas»: **D1 − E1** es lo que aporta el QRF (horas condicionadas al
proyecto) y **E1 − A0** lo que aporta el Monte Carlo con capacidad finita. La celda «QRF determinista» no se usa: el
DSS ancla la mediana de su pronóstico al plazo del cotizador (`Planificador.anclar`), así que un plan determinista con
la mediana del QRF devuelve casi la fecha del cotizador (A0). Con el anclaje, el valor del QRF está en la **forma**
de la distribución (dispersión por proyecto y proceso), no en su nivel. Ese es un resultado en sí.

### 4.5 Métricas y reporte

- OTD, retraso medio, penalidad esperada, plazo cotizado (% sobre el del cotizador), **costo total ajustado**.
- Calibración: P(cumplir) prometida frente a observada (diagrama de confiabilidad, Brier).
- Intervalos por bootstrap sobre proyectos **y** sobre réplicas del gemelo.
- Reportar la **frontera cumplimiento-plazo**, no un solo punto: con N = 25 un punto engaña.

## 5. Plan de trabajo propuesto

| Paso | Qué | Resultado | Depende de la empresa |
|---|---|---|---|
| 1 | ✅ Fijar versiones (`requirements.txt`) y correr `exp6 --replicas 4` | Cifras estables | No |
| 2 | ✅ Esquema: `procedencia`, columnas de contexto en `proyecto`, procesos 3 y 4 renombrados, `v_proyecto_contexto`, `motivo_exclusion` | BD auditable | No |
| 3 | Pedir a la empresa: toneladas, presupuesto y causa de atraso de los 38; pagos a contratistas | Contexto real | **Sí** (1 reunión) |
| 4 | ✅ Validar el gemelo con réplicas (forma de los retrasos) y factores en el límite | Gemelo validado | No |
| 5 | ✅ Políticas E1/E2 (Monte Carlo sin QRF) | Aporte de cada herramienta | No |
| 6 | Sensibilidad global (Morris) sobre supuestos del gemelo | Robustez | No |
| 7 | Población sintética (mundo 7) para curva de aprendizaje y potencia | «Cuántos datos hacen falta» | No |

Pasos 1, 2, 4 y 5 se hicieron el 8/11/2026 (resultados en `docs/analisis/09_resultados_gemelo.md`, sección *Corrida con
réplicas y validación*). El 3 es el que más sube el potencial de paper.

**Lo que salió de los pasos 1–5:**
- Con versiones fijas, la semilla base se reproduce idéntica.
- **El gemelo no pasa la validación**: con otro azar, «como se hizo» da 41 % de OTD y 18 días de retraso medio frente a
  68 % y 2.3 días reales. Los factores por proyecto absorben la suerte de la semilla base.
- **El aporte del QRF no se distingue de cero** con el proyecto como unidad (D1 − E1: −0.13 puntos de costo, IC [−0.35, +0.08]); el Monte Carlo con α\* explica casi toda la mejora.
- El colchón fijo sigue siendo lo mejor.

**Calibración robusta (hecha el 8/11/2026):** factores ajustados a la mediana de 5 semillas, holgura de los proyectos
puntuales elegida en las semillas de calibración (0–18 días) y validación con otras 4 semillas. Fuera de muestra, A0 da
59 % de OTD (real 68 %) y 31 % de atrasos ≥ 4 días (real 32 %). Con eso, el Monte Carlo con α\* mejora a «como se hizo»
(−0.59 puntos de costo, +8.8 de OTD), el aporte del QRF no se distingue de cero con el proyecto como unidad y el
colchón fijo sigue siendo el más barato. **Nuevo dato a pedir:** la fecha real en que cada estructura quedó lista para
despacho; separa «la empresa tenía holgura» de «la variabilidad real es menor». Detalle en `analisis/09`.

## Consultas usadas

```sql
SELECT en_muestra, COUNT(*), SUM(dias_retraso>0), AVG(dias_retraso),
       AVG(julianday(fecha_fin_plan)-julianday(fecha_inicio)),
       SUM(toneladas IS NULL), SUM(presupuesto IS NULL), SUM(tipo_estructura_id IS NULL)
FROM proyecto GROUP BY 1;
SELECT fuente_tonelaje, COUNT(*) FROM proyecto GROUP BY 1;
SELECT group_concat(dias_retraso) FROM (SELECT dias_retraso FROM proyecto ORDER BY dias_retraso);
SELECT * FROM v_otd;
SELECT * FROM ot_hh_real;
SELECT p.nombre, AVG(dias_plan), AVG(dias_real), SUM(hh_real IS NOT NULL)
FROM proyecto_proceso pp JOIN proceso p ON p.id = pp.proceso_id GROUP BY pp.proceso_id;
```
- Plan del Capítulo V que usa esta base: [plan/09_plan_validacion.md](../plan/09_plan_validacion.md); causas e indicadores en [plan/10](../plan/10_causas_indicadores.md).
