# 09 · Resultados: el DSS evaluado contra el gemelo de eventos discretos

> **Actualización 15/11/2026:** se corrigió `Gemelo.avance()` (la ingeniería figuraba terminada antes de empezar y la fecha del DSS salía sin esa espera) y se volvió a correr el exp. 6. Cifras vigentes: A0 70.4 % → D2 93.6 % (+23.2 pts, McNemar–Holm p < 0.001), +11 días (+16 %), penalidad 2.18 → 0.47 %; D1 84.8 % (+4.9 d); C1 92.8 %. Las cifras del exp. 6 que aparecen más abajo (+10.4 pts, p = 0.043, 80.8 %) son de la corrida anterior. Nuevo exp. 11 (12 proyectos nuevos): manual 68.3 % → SteelPlan 86.3 %.


> **Resultados contrafactuales simulados, anclados a historia real.** Los 38 proyectos y sus fechas históricas proceden de registros de Steelser. El gemelo hora a hora de [diseno/08](../diseno/08_gemelo_planta.md) genera eventos y datos de proceso calibrados a esas fechas; por ello, las comparaciones de políticas y las alertas son resultados del modelo, no observaciones de cómo habría operado la planta. Reemplaza al estudio retrospectivo de [08](08_retrospectivo_planta3d.md), cuya «verdad» salía del mismo motor que el DSS (circular).

> **Actualización 8/11/2026 (corrida con 4 réplicas, versiones fijadas, políticas E1/E2 y validación):** ver la sección
> [Corrida con réplicas y validación](#corrida-con-réplicas-y-validación-8112026) al final. La tabla principal de abajo
> (semilla 2026) se reprodujo **idéntica**; las réplicas muestran que con la calibración simple el gemelo **no pasa la validación**. La corrida vigente usa la **calibración robusta** (sección final).

> **Corrida de la semilla base: 9/10/2026, Windows, pandas 3.0.6** (`py scripts/exp6_gemelo.py`, semilla 2026, 740 s). Reproduce exactamente
> los `data/resultados/exp6_*.csv` del repositorio. La corrida anterior (8/10/2026, Linux, pandas 2) daba resultados más favorables al
> DSS (al final, en *Corrida anterior*). Con el mismo código y las mismas semillas, **el cambio de entorno movió las
> conclusiones principales**: hasta fijar versiones (`requirements.txt` no las fija) y correr réplicas (`--replicas 4`),
> ninguna cifra de este documento debe citarse en la tesis ni en el paper como definitiva.

## Qué se hizo

1. Se generó la historia 2019–2026 de los 38 proyectos (8 467 lotes, 1 425 paradas de máquina) y se **calibró el gemelo**: con la política «como se hizo» da 72 % de cumplimiento en la muestra (la realidad es 76 %: un proyecto de diferencia). El planificador (CRP) se calibró con los 13 proyectos fuera de la muestra: sesgo +33.9 → +2.4 d, error absoluto 33.9 → 4.4 d.
2. Se corrió **toda la historia una vez por política, con el mismo azar** (mismos tiempos de soldeo, mismas fallas, mismos proveedores). El DSS solo ve lo que vería la empresa.
3. Se midió también la **alerta temprana**: un observador que re-pronostica cada 12 días sin tocar la planta.

Políticas (25 proyectos de la muestra): **A0** como se hizo · **B1** regla del jefe de taller (compara avance con un plan lineal y pone horas extra y gente) · **C1** colchón fijo (fecha del cotizador + 7 días laborables, el cuantil 80 % del atraso de los 13 proyectos fuera de la muestra) · **D0** monitoreo · **D1** DSS con fecha al 80 % · **D2** DSS con fecha α\* (≈ 0.93) · **D3** DSS gestionando con la fecha original · **D4** DSS completo (α\* + gestión).

## Resultados

| Política | OTD | Retraso (d) | Palancas (% presup.) | Penalidad + palancas | + costo comercial del plazo | Plazo cotizado (d cal.) |
|---|---|---|---|---|---|---|
| A0 Como se hizo | 72 % | 1.56 | 0 | **1.56** | **1.56** | 66.6 |
| B1 Regla del jefe de taller | 80 % | 1.04 | 3.79 | 4.83 | 4.83 | 66.6 |
| C1 Colchón fijo (+7 d lab.) | 100 % | 0 | 0 | 0 | **0.66** | 74.8 (+12 %) |
| D1 DSS fecha α = 0.80 | 60 % | 3.40 | 0 | 3.40 | 3.13 | 63.2 (−5.1 %) |
| D2 DSS fecha α\* | 68 % | 1.76 | 0 | 1.76 | 1.95 | 68.9 (+3.5 %) |
| D3 DSS gestión (fecha original) | 72 % | 1.52 | 0.26 | 1.78 | 1.78 | 66.6 |
| D4 DSS completo | 68 % | 1.76 | 0.19 | 1.95 | 2.13 | 68.9 (+3.5 %) |

Penalidad = 1 % del presupuesto por día. El costo comercial del plazo extra es un **supuesto** (0.08 % por día, de `alpha_optimo`). Archivos: `data/resultados/exp6_resumen.csv`, `exp6_gemelo.csv` (por proyecto), `exp6_decisiones.csv`, `exp6_alerta.csv`.

**Diferencia frente a A0** en penalidad + palancas + costo comercial (IC 95 % bootstrap sobre los 25 proyectos): B1 **+3.27** [+1.45, +5.47] (peor) · C1 −0.90 [−2.03, +0.03] · D1 **+1.57** [+0.58, +2.74] (peor) · D2 +0.39 [−0.51, +1.38] · D3 **+0.22** [+0.04, +0.44] (peor) · D4 +0.57 [−0.46, +1.81]. Ninguna mejora es distinguible de cero; el colchón fijo es el único con tendencia favorable.

### Alerta temprana (D0)

| Tramo del plazo | Observaciones (atrasados) | AUC | Brier | Brier de la base | Error de fecha (d) |
|---|---|---|---|---|---|
| 0–25 % | 20 (7) | 0.63 | 0.234 | 0.232 | 7.5 |
| 25–50 % | 26 (8) | 0.69 | 0.213 | 0.214 | 9.1 |
| 50–75 % | 29 (9) | **0.78** | 0.246 | 0.215 | 9.5 |
| 75–100 % | 23 (8) | 0.73 | 0.259 | 0.231 | 5.9 |

AUC 0.5 = sin señal. El re-pronóstico **ordena** bien los proyectos que se atrasarán (AUC 0.63–0.78), pero sus **probabilidades no están calibradas**: el Brier es igual o peor que el de «la probabilidad histórica de atraso» en todos los tramos. La fecha pronosticada queda a ±6–10 días con un sesgo de +6 a +8 días (pesimista).

## Lectura

1. **En esta corrida la fecha del DSS no está calibrada: es optimista.** Con α = 0.80 cumple solo 60 % (20 puntos bajo lo nominal) y cotiza 5 % *menos* plazo que el cotizador; con α\* ≈ 0.93 cumple 68 % con +3.5 % de plazo. En la corrida anterior cumplía 80 % y 88 %. Un **colchón fijo** (+7 d lab.) cumple 100 % y es el mejor en costo ajustado, como en el experimento 4 de [04](04_resultados_banco_pruebas.md) y en Mundt & Lödding. La afirmación «α = 0.80 cumple 80 %» queda **pendiente de revalidar** (réplicas y versiones fijas); en el banco de pruebas de C2/C3 el rango fue 76–84 %.
2. **La gestión no se paga en este gemelo, y por una razón que se entiende.** La regla del jefe de taller ahora sube el cumplimiento de 72 % a 80 %, pero cuesta 3.8 % del presupuesto en palancas y queda peor en costo total. Los atrasos de los 6 proyectos tardíos vienen de la **pintura externa (13 a 26 días)** y de la espera de **material**, no de la capacidad de la planta. Para un proyecto normal el tiempo se reparte así: ingeniería 2.4 d, el material llega a los 19 d, el habilitado termina a los 26 d, limpieza a los 47 d, pintura +12 d y entrega +1 d. Las palancas internas (gente u horas extra en armado, soldeo y limpieza) actúan sobre unos 21 de los 60 días de un proyecto normal, es decir un tercio, y no tocan lo que atrasa. (En la corrida anterior la regla gastaba 9.6 % sin mejorar el cumplimiento.)
3. **Riesgo de modelo.** Las palancas internas que recomienda el DSS (+2 personas en limpieza, segundo turno en la sierra) mejoran la fecha en su planificador diario pero no en la planta: es lo que se espera cuando el modelo de planificación omite lo que de verdad domina el plazo. Por eso se le enseñó a aprender las esperas de compras e ingeniería desde los proyectos terminados y a calibrar sus solapes con el tareo (antes cotizaba +50 % de plazo y recomendaba palancas sobre el cuello equivocado). Aun así, la gestión no se justifica; **hace falta el lazo cerrado C4**: medir si cada palanca produjo el efecto que predijo y dejar de usar las que no.
4. **Cuando el DSS aprende del experto, mejora; cuando lo ignora, empeora.** Sin anclarlo al plazo del cotizador cotizaba +36 % de plazo para cumplir; anclado, +0.8 % para cumplir lo mismo que la realidad. Es un resultado sobre el diseño del DSS, consistente con Rokoss et al.: el experto es una base fuerte.
5. **La alerta temprana discrimina, pero sus probabilidades no sirven tal cual**: AUC hasta 0.78 a mitad del plazo, con Brier peor que la base. Sirve para ordenar qué proyectos vigilar, no como probabilidad para negociar; necesita recalibración (p. ej., isotónica sobre proyectos cerrados) y medirse desde el inicio del piloto.
6. **Robustez**: con N = 25, uno o dos proyectos mueven el cumplimiento 4–8 puntos, y un cambio de entorno (pandas 2 → 3) cambió la conclusión sobre la calibración. El estudio necesita réplicas del gemelo y versiones fijadas antes de reportarse.

## Qué cambia con datos reales

Todo lo anterior depende del gemelo. Con tareos reales: (a) el gemelo se **valida** en vez de calibrarse (¿reproduce las duraciones por proceso?), (b) el efecto de las palancas se mide en la planta, no se supone, (c) los plazos de proveedores y pintura se aprenden de las órdenes reales, (d) N crece más allá de 25. Es posible que la gestión sí funcione en Steelser; el experimento permite saberlo.

## Límites (declararlos)

- Simulado y de una sola historia (una realización del azar): los intervalos del bootstrap miden la variación entre proyectos, no entre realizaciones del gemelo.
- N = 25 proyectos (IC de proporciones ±16 puntos); A0 tiene solo 6 atrasos de 2 a 8 días.
- El factor de ritmo por proyecto es una caja negra que absorbe lo que el gemelo no modela; los plazos de proveedores y pintura son lognormales independientes.
- Costos de palancas y costo comercial del plazo son supuestos sin datos de la empresa.
- El error de planificación del CRP frente al gemelo, aun con las entradas observadas, es de ≈ 12 días laborables en promedio (24 %): es el tamaño del «riesgo de modelo».

## Corrida anterior (8/10/2026, Linux, pandas 2; reemplazada)

OTD por política: A0 76 % · B1 76 % · C1 100 % · D1 80 % · D2 88 % · D3 76 % · D4 88 %. Costo de palancas B1 9.64 %, D3 1.29 %. Alerta temprana AUC 0.55 / 0.68 / 0.68 / 0.83 por cuartil del plazo, Brier 0.140 en el último cuarto. El generador cambió una línea (el `tipo` de los 13 proyectos sin tipo llega como `NaN` en pandas 3 y se reemplaza por el tipo por defecto); con pandas 2 llegaba como `None` y ya recibía ese mismo tipo, así que la diferencia viene del entorno de librerías, no de esa línea.

## Reproducir

```bash
py scripts/reconstruir_muestra.py   # solo si falta xtra/originales_empresa/
py -m dss.simulador && py -m dss.simulador_planta
py scripts/exp6_gemelo.py           # ≈ 6 min con 6 núcleos (12 min en la PC de Shirley); escribe data/resultados/exp6_*.csv y las tablas gem_*
py scripts/exp6_gemelo.py --replicas 4   # réplicas del gemelo: necesarias antes de citar cifras
py -m pytest tests -q
```

## Corrida con réplicas y validación (8/11/2026)

`py scripts/exp6_gemelo.py --replicas 4` tras `build_db` → `dss.simulador` → `dss.simulador_planta`, con las versiones fijadas en `requirements.txt` (registradas en `data/resultados/exp6_versiones.csv`: Python 3.12.10, Windows 10, pandas 3.0.6, numpy 2.5.3, scikit-learn 1.9.1, quantile-forest 1.4.2). 10 políticas × 5 semillas, 48 min. Calibración del gemelo: error medio 1.03 días laborables; CRP calibrado con los 13 de fuera de la muestra (sesgo +33.9 → +2.4 d).

### 1. Reproducibilidad: sí

Con la semilla 2026 los resultados de la muestra son **idénticos** a los del 9/10 (A0 72 %, B1 80 %, C1 100 %, D1 60 %, D2 68 %, D3 72 %, D4 68 %). Con versiones fijas, en este equipo el experimento es reproducible.

### 2. Validación del gemelo: no pasa

El gemelo ajusta un factor de ritmo por proyecto para reproducir su fecha real **con la semilla 2026**. Con otro azar (las réplicas), «como se hizo» debería seguir pareciéndose a la historia. No lo hace (`exp6_validacion.csv`, 38 proyectos):

| Fuente | A tiempo | Atraso 1–3 d | Atraso ≥ 4 d | Retraso medio (d) |
|---|---|---|---|---|
| Real | 68.4 % | 0 % | 31.6 % | 2.3 |
| Gemelo A0, semilla calibrada | 60.5 % | 5.3 % | 34.2 % | 2.6 |
| Gemelo A0, 4 réplicas | **41.4 %** | 4.6 % | **53.9 %** | **18.1** |

En la muestra, el OTD de A0 por semilla es 72, 60, 40, 56 y 56 %. Un factor de ritmo quedó en el límite (10). **Lectura:** los factores absorben la suerte de la semilla base (proveedores, fallas, ausentismo que tocaron ese día). Con otra suerte, el mundo es mucho más atrasado que Steelser. Las cifras promediadas sobre réplicas describen un mundo **más hostil que el real** y no deben citarse como estimación del efecto en Steelser. Corrección propuesta: calibrar los factores contra el **promedio de varias semillas** (calibración robusta) y exigir que las réplicas reproduzcan la tabla de arriba antes de comparar políticas.

### 3. Políticas (promedio de 5 semillas, 25 proyectos; en un mundo no validado)

| Política | OTD | Retraso (d) | Total ajustado (% presup.) | Plazo (d) | Dif. frente a A0, IC 95 % |
|---|---|---|---|---|---|
| A0 Como se hizo | 56.8 % | 7.8 | 7.82 | 66.6 | — |
| B1 Regla del jefe | 61.6 % | 6.4 | 12.00 | 66.6 | +4.18 [+2.85, +5.71] |
| C1 Colchón fijo +7 d | **81.6 %** | 5.1 | **5.71** | 74.8 | **−2.11 [−2.73, −1.49]** |
| D1 DSS α = 0.80 | 51.2 % | 9.8 | 9.48 | 63.2 | +1.66 [+0.97, +2.34] |
| D2 DSS α\* | 64.8 % | 7.5 | 7.68 | 68.9 | −0.13 [−0.80, +0.50] |
| D3 DSS gestión | 55.2 % | 7.6 | 8.24 | 66.6 | +0.42 [+0.04, +0.79] |
| D4 Sistema completo | 64.8 % | 7.3 | 8.04 | 68.9 | +0.22 [−0.66, +1.11] |
| E1 MC sin QRF α = 0.80 | 47.2 % | 10.3 | 9.96 | 62.4 | +2.15 [+1.60, +2.71] |
| E2 MC sin QRF α\* | 60.8 % | 8.1 | 8.12 | 67.5 | +0.31 [−0.37, +0.93] |

### 4. Las dos herramientas por separado (ablación E1/E2)

Diferencias pareadas por proyecto y semilla (penalidad + palancas, % del presupuesto):

| Comparación | Qué mide | Costo | OTD | Plazo |
|---|---|---|---|---|
| D1 − E1 | Aporte del **QRF** con α = 0.80 | **−0.55 [−1.13, −0.16]** | +4.0 pts | +0.8 d |
| D2 − E2 | Aporte del **QRF** con α\* | **−0.55 [−0.84, −0.30]** | +4.0 pts | +1.4 d |
| E1 − A0 | **Monte Carlo** solo, α = 0.80 | +2.49 [+1.90, +3.08] | −9.6 pts | −4.2 d |
| E2 − A0 | **Monte Carlo** solo, α\* | +0.23 [−0.49, +0.90] | +4.0 pts | +0.9 d |

1. **El QRF sí aporta**, y es la primera diferencia del estudio distinguible de cero a favor de un componente del DSS: con igual α, el QRF da fechas algo más largas donde hace falta y baja el costo 0.55 puntos. Lo hace al ajustar la dispersión por proyecto, no el nivel (el nivel lo fija el anclaje al cotizador).
2. **El Monte Carlo solo, con α = 0.80, es optimista**: cotiza 4 días menos y pierde 10 puntos de OTD. Con α\* queda a la par de A0.
3. **El colchón fijo sigue siendo lo mejor** y, con réplicas, la diferencia ya es significativa.
4. Alerta temprana con réplicas: AUC 0.63 / 0.69 / **0.82** / **0.85** por cuartil del plazo; el Brier sigue peor que la base (discrimina, no está calibrada).

Todo esto se mide en un gemelo que no pasa la validación del punto 2: el orden de las políticas es informativo, las magnitudes no.

## Calibración robusta (8/11/2026, corrida vigente)

**Qué cambió** (`dss/gemelo/calibrar.py::calibrar_robusto`, por defecto en `exp6` desde esta fecha; la anterior queda como `--calibracion-simple`):

1. Cada factor de ritmo se ajusta para que la **mediana** de la duración del proyecto sobre **5 semillas de calibración** (2026, 3027, 4028, 5029, 6030) coincida con el objetivo histórico. La suerte de una semilla ya no queda absorbida en el factor.
2. Las réplicas de evaluación (2127, 2228, 2329, 2430) son **distintas** de las de calibración: la validación es fuera de muestra.
3. **Holgura de los proyectos puntuales.** No se sabe cuántos días antes de su fecha quedaron listos los proyectos que cumplieron. Antes se suponía de 0 a 6 días laborables. Ese supuesto es el único parámetro libre de la calibración. Se eligió entre {6, 12, 18, 24} con una regla fijada de antemano: el valor con el que «como se hizo» iguala el OTD real (68.4 %) **en las semillas de calibración**. Resultado: **0 a 18 días** (en promedio 9 días laborables antes de la fecha).

| Holgura máx. | OTD (semillas de calibración) | OTD (evaluación) | Atraso ≥ 4 d (eval.) | Retraso medio (eval.) |
|---|---|---|---|---|
| 6 | 57.9 % | 42.1 % | 48.7 % | 7.8 |
| 12 | 64.2 % | 50.7 % | 36.2 % | 6.6 |
| **18** | **68.4 %** | 59.2 % | 30.9 % | 6.3 |
| 24 | 69.5 % | 63.8 % | 30.9 % | 6.4 |

Error de la calibración: 0.61 días laborables (mediana). Dos factores quedaron en el límite. CRP recalibrado con los 13 de fuera de la muestra: sesgo +28.6 → +1.3 d.

### Validación (38 proyectos; lo que no se calibró)

| Fuente | A tiempo | Atraso 1–3 d | Atraso ≥ 4 d | Retraso medio (d) |
|---|---|---|---|---|
| Real | 68.4 % | 0 % | 31.6 % | 2.3 |
| Calibración simple, réplicas | 41.4 % | 4.6 % | 53.9 % | 18.1 |
| **Calibración robusta, réplicas de evaluación** | **59.2 %** | 9.9 % | **30.9 %** | 6.3 |

En la muestra de 25, A0 da 80, 80, 68, 56 y 68 % por semilla; en las réplicas de evaluación, **68 %** frente al 76 % real.

**Lectura.** La validación pasa a medias. La proporción de atrasos largos coincide con la real y el OTD queda 9 puntos bajo. Lo que el gemelo todavía no reproduce es la **forma**: genera atrasos de 1 a 3 días que en Steelser nunca ocurrieron, y una cola más pesada (retraso medio 6.3 frente a 2.3 días). Ya se puede usar para comparar políticas, declarando estos límites.

### Hallazgo sobre los datos

La historia solo es compatible con la variabilidad del gemelo (desviación de la duración de un mismo proyecto ≈ 6.6 días laborables, 12.5 % del plazo) si los proyectos puntuales quedaron listos **unos 9 días laborables antes** de su fecha, o si la variabilidad real es menor que la supuesta. Las dos explicaciones no se distinguen sin la **fecha real en que cada estructura quedó lista para despacho**. Es un dato concreto que pedir a la empresa (guías de remisión), y entra en `proyecto` como hito.

### Políticas (25 proyectos, 5 semillas)

| Política | OTD | Total ajustado (% presup.) | Plazo (d) | Dif. frente a A0, IC 95 % |
|---|---|---|---|---|
| A0 Como se hizo | 70.4 % | 2.18 | 66.6 | — |
| B1 Regla del jefe | 72.0 % | 5.44 | 66.6 | +3.26 [+2.35, +4.25] |
| C1 Colchón fijo +7 d | **92.8 %** | **1.31** | 74.8 | **−0.87 [−1.35, −0.41]** |
| D1 DSS α = 0.80 | 72.0 % | 2.41 | 65.3 | +0.24 [−0.10, +0.59] |
| D2 DSS α\* | 80.8 % | 1.77 | 70.6 | **−0.41 [−0.83, −0.00]** |
| D3 DSS gestión | 70.4 % | 2.37 | 66.6 | +0.19 [+0.04, +0.36] |
| D4 Sistema completo | 81.6 % | 1.94 | 70.6 | −0.23 [−0.73, +0.26] |
| E1 MC sin QRF α = 0.80 | 70.4 % | 2.54 | 64.6 | +0.36 [−0.01, +0.74] |
| E2 MC sin QRF α\* | 79.2 % | 1.81 | 69.4 | −0.37 [−0.80, +0.02] |

### Las dos herramientas por separado

| Comparación | Qué mide | Costo (pts del presupuesto) | OTD | Plazo |
|---|---|---|---|---|
| D1 − E1 | QRF, α = 0.80 | −0.13 [−0.35, +0.08] | +1.6 pts | +0.7 d |
| D2 − E2 | QRF, α\* | −0.04 [−0.25, +0.13] | +1.6 pts | +1.2 d |
| E1 − A0 | Monte Carlo solo, α = 0.80 | +0.53 [+0.13, +0.93] | 0 pts | −2.0 d |
| E2 − A0 | Monte Carlo solo, α\* | **−0.59 [−1.05, −0.18]** | +8.8 pts | +2.8 d |
| D2 − C1 | DSS α\* frente al colchón fijo | +0.80 [+0.40, +1.26] | −12 pts | −4.2 d |

**Corrección (8/11/2026, `scripts/analisis_validacion.py`).** Una primera versión de esta tabla usó el bootstrap sobre pares proyecto × semilla, que trata las 5 semillas de un mismo proyecto como independientes y estrecha el intervalo. Con el **proyecto como unidad** (bootstrap sobre proyectos), el aporte del QRF **no es distinguible de cero**; las cifras de arriba ya están corregidas.

1. **El Monte Carlo con α\* explica casi toda la mejora; el aporte del QRF no se distingue de cero.** E2 eleva el cumplimiento 8.8 puntos frente a A0; el QRF agrega 1.6 puntos y baja levemente el costo, sin significancia con 25 proyectos. Es coherente con el anclaje al plazo del cotizador: el QRF actúa sobre la forma de la distribución, no sobre su nivel.
2. **El DSS con α\* mejora el cumplimiento de forma significativa** (+10.4 pts; McNemar con Holm, p = 0.043), con 4 días más de plazo; su efecto sobre el costo (−0.41 puntos, IC [−1.15, +0.28] con el proyecto como unidad) no se distingue de cero.
3. **El colchón fijo sigue ganando** en costo (−0.87 frente a A0), pero cotiza 4 días más que el DSS. El costo comercial de ese plazo extra es un supuesto (0.08 %/día); si fuera de ~0.3 %/día, el orden se invertiría. Hay que medirlo.
4. Con α = 0.80, el DSS sigue siendo algo optimista: no gana a «como se hizo».
5. Alerta temprana: AUC 0.78 / 0.75 / 0.68 / 0.78 por cuartil del plazo, con Brier todavía igual o peor que la base.
6. La gestión con palancas (B1, D3) sigue sin pagarse.

Estos son los resultados que se pueden reportar, **como simulados**, junto con los límites de la validación. Siguiente mejora del gemelo: reproducir la ausencia de atrasos de 1 a 3 días. Hipótesis: en la realidad un atraso corto se absorbe con horas extra o se renegocia la fecha, cosa que el gemelo no modela.

### Pruebas estadísticas y contraste con fechas reales (8/11/2026)

`py scripts/analisis_validacion.py` → `data/resultados/validacion_pruebas.csv`. Unidad: proyecto (bootstrap sobre proyectos; Wilcoxon sobre la
diferencia por proyecto promediada en semillas; McNemar exacto sobre pares proyecto × semilla; corrección de Holm).

| Frente a A0 | Δ OTD (pts) | McNemar p (Holm) | Δ costo, IC 95 % | Wilcoxon p (Holm) |
|---|---|---|---|---|
| C1 colchón fijo | +22.4 | < 0.001 | −0.87 [−1.68, −0.15] | 1.000 |
| D2 DSS α\* | +10.4 | 0.043 | −0.41 [−1.15, +0.28] | 1.000 |
| D4 sistema completo | +11.2 | 0.018 | −0.23 [−1.06, +0.68] | 1.000 |
| E2 MC sin QRF α\* | +8.8 | 0.096 | −0.37 [−1.08, +0.28] | 1.000 |
| B1 regla del jefe | +1.6 | 1.000 | +3.26 [+1.85, +4.86] | 0.001 |

**Contraste con fechas reales** (`py scripts/exp10_backtest_real.py`, 25 proyectos cotizados *ex ante*, origen rodante): la fecha P80 cubre el
término real en **92 %** (conservadora; nominal 80 %); la P50 es optimista en 2.5 días laborables y su error (2.56 d) es mayor que el de la
fecha del cotizador (1.44 d); la probabilidad de atraso **no discrimina** (AUC 0.57; Brier 0.204 frente a 0.199 de la base). Las fechas son
reales; el modelo de horas se entrena con horas simuladas.
