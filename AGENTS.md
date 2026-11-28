# AGENTS.md

Guía para cualquier agente de código (Claude Code, Codex, Cursor…) que trabaje en este repositorio. Es la fuente única de instrucciones; `CLAUDE.md` solo la importa y agrega notas del entorno.

**Idioma de trabajo: español** (docs, comentarios, nombres de tablas y columnas).

## 1. Qué es este proyecto

Tesis de Ingeniería Industrial (UPC, Seminario de Investigación Aplicada 1FII0283, ciclo 202615) y su prototipo de software. Autoras: Ruth Vanessa Huamaní Hinostroza y Shirley Nikol Medina Luque. Asesor: Eduardo Emiliano Torres Yokoki. Estado: TF1 entregado (20/07/2026); en camino a TF2 y a un paper.

**Título**: «Modelo de mejora de procesos utilizando estandarización del trabajo y pronósticos con machine learning para mejorar el cumplimiento de entregas de estructuras metálicas en una industria metalmecánica».

**Caso**: Steelser S.A.C. (Lima), pyme que fabrica estructuras metálicas bajo pedido (MTO/ETO). Planta de 5 000 m², 4 máquinas de habilitado (sierra cinta Kaltenbach, cizalladora-punzonadora Pedimax, mesa CNC, roscadora RIDGID); armado, soldeo y limpieza los hacen **contratistas pagados por kg**; doblez y granallado/pintura son servicios externos.

**Problema**: OTD = **68.4 %** (26 de 38 proyectos, 2019–2026). Penalidad de **1 % del presupuesto por día, sin tope**. Causas raíz: (1) cotización con ratios HH/t estáticos; (2) programación con disponibilidad de planta asumida al 100 %; (3) cotizaciones y taller sin datos compartidos.

**Aporte**: un DSS de cotización probabilística de fechas. Son **dos herramientas** núcleo más dos de soporte:

| | Componente | Qué hace | Código |
|---|---|---|---|
| C1 | Estandarización de datos | Formato único de registro (tareo, fechas, paradas, servicios externos) | `plataforma/formato.py`, `plataforma/importador.py` |
| **C2** | **Quantile Regression Forest (ML)** | Predice φ = HH_real / HH_ratio por proyecto × proceso → P10/P50/P80/P90, con calibración conformal | `dss/c2_modelo.py` |
| **C3** | **CRP de carga finita + Monte Carlo** | Programa día a día 13 procesos y 4 máquinas, R = 1 000 réplicas → fecha al cuantil α, P(cumplir), penalidad esperada | `dss/crp_engine.py`, `dss/c3_montecarlo.py` |
| C4 | Lazo de control cerrado | Reentrenar si Md > 0.30 (≥ 3 proyectos) o PICP < 0.70 | `dss/c4_lazo.py`, `plataforma/c4.py` |

**Metas de la tesis**: OTD ≥ 85 %, retraso ≤ 0.5 días, lead time +5 % como máximo, PICP 0.80 ± 0.05, Dₖ ≥ 90 %.

## 2. Qué datos son reales y cuáles no (leer antes de tocar datos o resultados)

| Capa | Dónde | Qué es |
|---|---|---|
| **Real** | `proyecto` (38, fechas reales), `ot_hh_real` (4 OT con HH medidas), `pieza_avance` (77), `cotizacion` + `acu_linea` (ST087), catálogos | Registros de Steelser |
| **Real pero construido** | `proyecto_proceso.hh_ratio_vigente` = toneladas × ratio; `dias_plan`/`dias_real` = reparto ± 1 día; `toneladas` estimadas en 22 de 25; `presupuesto` vacío en los 38 | **No es medición**: no entrenar ni reportar como dato real |
| **Imputado** (28/11/2026) | Los 13 fuera de la muestra: tipo, toneladas (`fuente_tonelaje = 'Imputada'`), `proyecto_proceso` (`fuente = 'Imputado exp12'`) y `sim_feature`; historia en `sim_historico_completo` | **Simulado/imputado**, ver `docs/diseno/09_historico_y_entrenamiento.md` |
| **Vacío** | `proyecto_proceso.hh_real`, `tareo`, `parada_maquina`, `servicio_externo_plazo`, `estudio_tiempos`, `calendario_planta` | Espera datos de la empresa |
| **Simulado** | `sim_*` (mundos M1–M5, `dss/simulador.py`), `gem_*` (gemelo de eventos discretos, mundo 6) | Banco de pruebas. Declararlo siempre |
| **Demo** | `data/plataforma.db` (OT-DEMO-001, cuentas demo, plan preventivo sugerido) | Datos de la aplicación, no de la tesis |

Hallazgos que condicionan todo:
1. **No hay HH reales por proceso**: el objetivo del QRF solo existe en datos simulados.
2. **Muestra de estudio = 25 proyectos** con detalle por proceso de la empresa (`en_muestra` = `en_muestra_tesis`; los otros 13 tienen detalle imputado, no usarlo como evidencia; OTD 76.0 %, Tabla 14 de la tesis); los 13 excluidos tienen `criterio_exclusion` (8 asignaciones por confirmar, ver `docs/plan/10_causas_indicadores.md` §3). Sesgo de selección: la muestra deja fuera 6 de los 12 atrasados (población 68.4 %). `py scripts/linea_base.py` recalcula la Tabla 14.
3. El retraso es **bimodal**: o se cumple (−3 a 0 días) o se falla por 4 a 18 días.
4. La tesis tiene inconsistencias conocidas: `docs/analisis/02_diagnostico_calidad_datos.md`.

Análisis completo de la BD y diseño del retrospectivo: **`docs/analisis/10_bd_historica_y_retrospectivo.md`**.
La tabla `procedencia` dice de dónde sale cada columna (Real, Construido, Estimado, Imputado, Simulado, Vacío) y la vista `v_proyecto_contexto` da contexto derivable de la historia (proyectos solapados, cliente recurrente, mes). Todo valor nuevo que no sea medición directa debe registrarse en `procedencia`.

## 3. Mapa del repositorio

**Ubicación: `C:\Proyectos\SteelSAC`** (desde el 8/11/2026; antes estaba en la carpeta de la tesis, en el escritorio). **El repo es solo código y Markdown.** Lo que el código necesita y no se versiona (originales de la empresa, Excel generados, BD) está en `xtra/` y `data/`. Los documentos de la tesis (Word, artículos, capturas, cotizaciones) están **fuera del repo**, en la carpeta de la tesis; ver `xtra/LEEME.md`.

```
AGENTS.md            este archivo (instrucciones para agentes)
CLAUDE.md            importa AGENTS.md + notas del entorno de Claude Code
README.md            presentación e instalación para personas
requirements.txt     dependencias Python
sql/schema.sql       esquema de la BD histórica (fuente de verdad)
dss/                 núcleo: crp_engine, c2_modelo, c3_montecarlo, c4_lazo, whatif, multiproyecto, programador,
                     mantenimiento, datos, simulador (M1–M5), retrospectivo (exp5), simulador_planta, gemelo/ (M6)
plataforma/          SteelPlan: server.py (FastAPI), db_plataforma, importador, formato, avance, mantenimiento,
                     programacion, tableros, c4, gemelo; web/ (SPA vanilla JS + vendor/)
scripts/             build_db, reconstruir_muestra, docx_a_md, calibrar_solapes, generar_*, exp1–exp6
tests/               pytest (72 pruebas)
data/                steelser.db y plataforma.db (locales, no versionadas) + resultados/ (CSV de los experimentos, versionados)
docs/                Markdown; índice en docs/README.md
  tesis/             tesis convertida del Word (generada: no editar)
  analisis/          diagnósticos y resultados (01–10)
  diseno/            arquitectura, BD, formato único, ecuaciones, Monte Carlo, simulación, plataforma, gemelo
  plan/              datos a recolectar, hoja de ruta, diseño experimental, kit empresa, alcance Q1, planes v3
  referencia/        detalle de plataforma, código y BD, resultados, literatura
  guia/              entorno Python y procedimientos de planta
lanzador/            accesos directos de SteelPlan (Windows .bat/.ps1, Linux .desktop/.sh)
app/                 cotizador Streamlit (LEGADO, ver §7)
xtra/                originales de la empresa y Excel generados (fuera de git; ver xtra/LEEME.md)
.claude/launch.json  servidores para el navegador de la app (cotizador, plataforma)
```

Dos BD que **no se mezclan**: `data/steelser.db` (histórico; la recrea `build_db.py`, que borra `sim_*` y `gem_*`) y `data/plataforma.db` (operativa; **nunca se recrea**).

## 4. Por dónde empezar según la tarea

| Tarea | Lee primero | Toca |
|---|---|---|
| Entender datos y límites | `docs/analisis/10_bd_historica_y_retrospectivo.md`, `02_diagnostico_calidad_datos.md` | — |
| Mejorar la BD histórica | `docs/analisis/10_…` §3, `docs/diseno/02_base_de_datos.md` | `sql/schema.sql`, `scripts/build_db.py` |
| Qué se entrena, histórico imputado, mantenimiento | `docs/diseno/09_historico_y_entrenamiento.md` | `scripts/integrar_historico.py` |
| Modelo C2 (QRF) | `docs/diseno/04_modelo_matematico.md`, `docs/referencia/codigo_y_bd.md` | `dss/c2_modelo.py`, `scripts/exp1_prediccion.py` |
| Monte Carlo C3 | `docs/diseno/05_simulacion_montecarlo_crp.md` | `dss/crp_engine.py`, `dss/c3_montecarlo.py` |
| Retrospectivo (empresa vs. DSS) | `docs/analisis/10_…` §4, `docs/analisis/09_resultados_gemelo.md` | `dss/gemelo/politicas.py`, `scripts/exp6_gemelo.py` |
| Datos simulados | `docs/diseno/06_datos_simulados.md`, `docs/diseno/08_gemelo_planta.md` | `dss/simulador.py`, `dss/gemelo/generador.py` |
| Resultados citables | `docs/referencia/resultados_y_simulacion.md` | `data/resultados/*.csv` |
| Plataforma web | `docs/referencia/plataforma.md`, `docs/diseno/07_plataforma_web.md` | `plataforma/` |
| Gemelo 3D | `docs/diseno/08_gemelo_planta.md`, `docs/plan/07_realismo_3d.md` | `plataforma/gemelo.py`, `plataforma/web/gemelo3d.js` |
| Mantenimiento, programación, tableros | `docs/plan/08_plan_mejoras_v3.md`, `docs/guia/procedimientos_planta.md` | `plataforma/mantenimiento.py`, `programacion.py`, `tableros.py` |
| Formato único Excel (C1) | `docs/diseno/03_formato_unico_registro.md`, `docs/plan/04_kit_empresa.md` | `plataforma/formato.py` (fuente única) |
| **Validación (Capítulo V)** | `docs/plan/09_plan_validacion.md`, `docs/plan/10_causas_indicadores.md` | `scripts/exp6_gemelo.py`, `scripts/linea_base.py`, `scripts/exp7`–`exp10` (por crear) |
| Literatura y paper | `docs/referencia/literatura.md`, `docs/plan/06_alcance_q1.md`, `docs/analisis/05_literatura_papers.md` §8 | — |
| Texto de la tesis | `docs/tesis/` (solo lectura) | el Word, fuera del repo (`TESIS - WORD/`, ver `xtra/LEEME.md`) |

## 5. Comandos

Python 3.12. Windows: `py`. Linux: `.venv/bin/python` (sustituir `py` por `python`).

```bash
py -m pip install -r requirements.txt   # dependencias
py -m pytest tests -q                   # 72 pruebas, ~3.5 min (las que necesitan la BD se omiten si falta)
py scripts/linea_base.py                # recalcula la Tabla 14 (muestra de 25) desde la BD
py scripts/generar_solicitud_datos.py   # hoja para pedir datos a Steelser (xtra/entregables/)
py scripts/build_db.py                  # recrea data/steelser.db desde xtra/originales_empresa/ (borra sim_* y gem_*)
py scripts/reconstruir_muestra.py       # alternativa SIMULADA si falta xtra/originales_empresa/
py scripts/integrar_historico.py        # ficha IMPUTADA de los 13 en steelser.db (copia previa en .backup/; repetir tras build_db)
py -m dss.simulador                     # mundos M1–M5 (después de build_db)
py -m dss.simulador_planta              # layout de la planta
py scripts/exp6_gemelo.py               # estudio principal: gemelo + 8 políticas (~6–12 min); crea gem_*
py scripts/exp1_prediccion.py           # exp1–exp5: varios minutos cada uno; escriben en data/resultados/
py scripts/exp10_backtest_real.py       # validez externa: fechas del DSS frente a las fechas reales (~3 min)
py scripts/exp11_proyectos_nuevos.py    # 12 proyectos NUEVOS simulados: cotización manual vs SteelPlan en el gemelo (~12 min)
py scripts/analisis_validacion.py       # pruebas del Cap. V (Wilcoxon, McNemar, Holm) sobre exp6
py scripts/docx_a_md.py                 # regenera docs/tesis/ desde el Word
py -m uvicorn plataforma.server:app --port 8600   # SteelPlan en http://localhost:8600
```

Orden de regeneración: `build_db` → `dss.simulador` → `dss.simulador_planta` → `exp6_gemelo`.

## 6. Reglas

- **Nunca** editar `xtra/originales_empresa/`. Un archivo nuevo de la empresa va ahí y se extiende `scripts/build_db.py`.
- No agregar Word, Excel, PDF ni PowerPoint al repo: los documentos de la tesis van en la carpeta de la tesis (fuera del repo) y los archivos que el código lee, en `xtra/`. Los textos de trabajo (tesis, paper) se escriben en `.md` bajo `docs/`.
- Cambios de esquema: en `sql/schema.sql`, luego `py scripts/build_db.py`. Tablas nuevas de `plataforma.db`: `ESQUEMA` y `COLUMNAS_V2` en `plataforma/db_plataforma.py` (migración sin perder datos).
- `docs/tesis/` se regenera desde el Word: no editarlo a mano.
- No entrenar ni reportar modelos sobre `hh_ratio_vigente` como si fuera dato real.
- **Nunca** presentar datos `sim_*`, `gem_*` o demo como reales. Nunca agregar proyectos sintéticos a la tabla `proyecto`: van en tablas propias.
- Toda cifra de la tesis o del paper debe recalcularse desde `data/steelser.db` o `data/resultados/` con un script.
- Validación siempre agrupada por proyecto (leave-one-project-out) y, para el retrospectivo, cronológica (sin mirar el futuro).
- Fijar y guardar la semilla en toda simulación. Antes de citar cifras del gemelo, correr `--replicas 4` con versiones fijas: el resultado cambió entre entornos.
- Datos de la empresa: confidenciales (declaración jurada). No subirlos a servicios externos sin anonimizar.
- Plataforma: al cambiar `app.js`/`styles.css` subir `?v=` en `index.html` y `VERSION` en `sw.js`; si cambian rutas de la API, reiniciar el servidor. `creado_en` de SQLite está en UTC.
- Git: `git pull --rebase` antes de empezar y de subir. `xtra/` nunca entra al historial.

## 7. Legado y candidatos a retirar

Siguen en el repo porque las pruebas o la tesis los usan, pero **no son la vía principal**. No construir encima sin consultar.

| Archivo | Estado | Reemplazo |
|---|---|---|
| `app/streamlit_app.py` | Cotizador del prototipo anterior; solo lo abre `.claude/launch.json` | Cotizador de `plataforma/` |
| `plataforma/planta.py` | API de la planta 3D retrospectiva sin interfaz; aún registrada en `server.py` | `plataforma/gemelo.py` |
| `dss/retrospectivo.py` + `scripts/exp5_retrospectivo.py` | Retrospectivo con el CRP como verdad (circular) | `dss/gemelo/` + `scripts/exp6_gemelo.py` |
| `dss/simulador_planta.py` (tablas `sim_planta_elemento`, `sim_lote`, …) | Datos del retrospectivo anterior; su `layout()` sí lo usa el gemelo | mover `layout()` a `dss/gemelo/` y retirar el resto |
| `docs/analisis/08_retrospectivo_planta3d.md`, `docs/plan/05_planta_3d.md` | Documentan el enfoque anterior | `docs/analisis/09_…`, `docs/diseno/08_…` |

**Estado del gemelo (8/11/2026):** reproducible con versiones fijas y con **calibración robusta** (`calibrar_robusto`: mediana de 5 semillas de calibración, holgura de 0 a 18 días para los proyectos puntuales; evaluación con otras 4 semillas). Validación fuera de muestra **parcial**: la proporción de atrasos ≥ 4 días coincide con la real (31 %) y el OTD queda 9 puntos bajo; aún genera atrasos de 1 a 3 días que en la realidad no existen. Resultados citables (como simulados, corrida corregida del 15/11/2026): el DSS con α\* sube el OTD 23.2 pts (McNemar–Holm p < 0.001) con +16 % de plazo; el aporte del QRF no se distingue de cero (unidad = proyecto); en costo ajustado E2 (1.28) y el colchón fijo (1.31) están prácticamente empatados; frente a fechas reales la P80 cubre 92 % pero sin discriminación (AUC 0.57). Pruebas en `scripts/analisis_validacion.py`, backtest real en `scripts/exp10_backtest_real.py`. Detalle en `docs/analisis/09_resultados_gemelo.md`, sección *Calibración robusta*. No volver a la calibración simple (`--calibracion-simple`) salvo para comparar.

**Exp. 11, proyectos nuevos (15/11/2026, SIMULADO):** 12 proyectos por remuestreo de la muestra, cotización manual = regla log-días ~ log-t ajustada a la historia, gemelo calibrado a la cartera con el mismo método robusto y evaluado en 20 semillas fuera de la calibración. Manual 68.3 % (control: histórico 68.4 %) → SteelPlan α\* 86.3 % (43 a 0, McNemar p < 0.001), penalidad 3.93 → 1.24 %, +12 días de plazo; promete 93 % y cumple 86 %. Solo escribe CSV `data/resultados/exp11_*.csv`.

**Corrección del gemelo (15/11/2026):** `Gemelo.avance()` devolvía la ingeniería como terminada antes de que arrancara, y las fechas del DSS en exp6 salían sin la espera de ingeniería. Corregido en `dss/gemelo/motor.py` y exp6 vuelto a correr con la misma calibración: A0 70.4 % → D2 93.6 % (+23.2 pts, 29 a 0, McNemar–Holm p < 0.001), +11 días (+16 %), penalidad 2.18 → 0.47 %; D1 84.8 % con +4.9 d; C1 92.8 %; D2 − C1 sin diferencia significativa; QRF (D − E) no distinguible. Resultados anteriores en el historial de git.

Pendiente del DSS: C1 (`c1_datos`: depuración contra estudio de tiempos, Io), sensibilidad global del gemelo (Morris/Sobol sobre pintura, material, MTBF, ausentismo), población sintética separada (mundo 7) para curva de aprendizaje y potencia, y cargar el contexto real que entregue la empresa en las columnas nuevas de `proyecto` (`causa_atraso`, hitos, `contratista`, presupuesto) registrando su origen en `procedencia`.
