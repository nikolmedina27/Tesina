# Referencia · Módulos del código y base de datos

| Módulo | Qué hace |
|---|---|
| `dss/crp_engine.py` | Motor día a día (lunes a sábado), 13 procesos con precedencias y solapes calibrados (error 2.0 d vs. plazo planificado real) |
| `dss/datos.py` | Acceso a BD, ratio vigente, cuadrillas y plazos externos típicos, **carga del taller** (proyectos en curso ocupan las 4 máquinas; κ = 0.5), MTBF estimado |
| `dss/simulador.py` | Datos SIMULADOS de 4 mundos condicionados a los 25 proyectos reales |
| `dss/c2_modelo.py` | `PhiEmpirico` y `PhiQRF` (QRF + calibración conformal agrupada por proyecto); predicen φ = HH_real / HH_ratio |
| `dss/c3_montecarlo.py` | `Cotizador.cotizar()`: φ con dependencia gaussiana entre procesos, paradas aleatorias, carga del taller, plazos externos → `Resultado` (fecha α, P(cumplir), penalidad esperada, curva); `alpha_optimo()` tipo newsvendor |
| `dss/whatif.py` | Palancas de gestión (personas, segundo turno, horas extra, expeditar), evaluación con semillas comunes, búsqueda automática por etapas y sensibilidad por proceso; costos de palancas = SUPUESTOS (`COSTOS`) |
| `dss/multiproyecto.py` | Varios proyectos comparten las 4 máquinas por prioridad (probado; aún sin interfaz) |
| `dss/retrospectivo.py` | `Retro` simula escenarios contrafactuales; 6 políticas (A0 como se hizo … A5 sistema completo); la línea base observada es real y el efecto de la decisión se estima con diferencias simuladas |
| `dss/simulador_planta.py` | Layout de la planta (100 × 50 m; lo usa el gemelo) y datos de planta del estudio retrospectivo anterior (`sim_planta_elemento`, `sim_lote`, …) |
| `dss/gemelo/` | **Gemelo de eventos discretos** hora a hora: `calendario` (turnos, feriados, ventanas por recurso), `generador` (38 proyectos, 8 467 lotes, paradas, proveedores, RFIs; modelo oculto de φ), `motor` (flujo por lote, 4 máquinas, 2 grúas, mesas, puestos, cuadrillas con ausentismo, camiones; palancas), `calibrar` (ritmo por proyecto → reproduce fechas reales), `calibrar_dss` (solapes del CRP con el tareo de los 13 proyectos fuera de la muestra), `politicas` (A0, B1, C1, D0–D4), `exportar` (tablas `gem_*` y mundo 6) |
| `app/streamlit_app.py` | Cotizador web (`py -m streamlit run app/streamlit_app.py`; también `.claude/launch.json`) |
| `scripts/exp1_prediccion.py`, `exp2_backtest.py`, `exp3_frontera.py`, `exp4_ablacion.py` | Experimentos; resultados en `data/resultados/*.csv`. exp1 y exp4 usan los 5 escenarios; exp2 y exp3 se corrieron con 4 |
| `scripts/exp5_retrospectivo.py` | Retrospectivo con el CRP como verdad (histórico, circular; ver `analisis/08`) |
| `scripts/exp6_gemelo.py` | **Estudio principal**: calibra el gemelo, corre la historia 2019-2026 con 8 políticas y mide alerta temprana (`data/resultados/exp6_*.csv`, tablas `gem_*`) |
| `tests/` | 72 pruebas (`py -m pytest tests -q`; las que necesitan la BD se omiten si falta): motor CRP, multi-proyecto, what-if, C3, planta, gemelo, retrospectivo, importador, semanas de producción, orden de etapas, mantenimiento, programación de cartera y tableros |

Pendiente: C1 (`c1_datos`: depuración contra estudio de tiempos, Io), ablaciones A2–A4 y sensibilidades, módulo del formato único en Excel. Ver `docs/diseno/01_arquitectura_dss.md`.


## Base de datos (data/steelser.db)

Cargado hoy: `proyecto` (38, Tabla 3 del Word; `en_muestra = 1` para los 25), `proyecto_proceso` (325), `ratio_vigente` (52), `proceso` (13), `centro_trabajo` (11), `tipo_estructura` (4), `ot_hh_real` (4 OT con HH reales), `pieza_avance` (77), `cotizacion` + `acu_linea` (ST087), `parametro` (11).
Vacías, para la implementación: `tareo`, `parada_maquina`, `calendario_planta`, `estudio_tiempos`, `servicio_externo_plazo`, `modelo_version`, `prediccion`, `simulacion`, `alerta_reentreno`.
Simuladas (`py -m dss.simulador`): `sim_mundo`, `sim_feature`, `sim_proyecto_proceso`, `sim_parada`, `sim_verificacion`.
Vistas: `v_otd`, `v_hh_por_tipo`, `v_disponibilidad`.
Imputado (28/11/2026, `py scripts/integrar_historico.py`): ficha de los 13 fuera de la muestra (`proyecto_proceso` 494, `sim_feature` 38, `sim_historico_completo` 494). Qué se entrena y qué no: `docs/diseno/09_historico_y_entrenamiento.md`.

