# Referencia · Literatura

27 PDFs renombrados a su título (mapeo en `docs/analisis/papers_mapeo.csv`; script `scripts/renombrar_papers.py`, que espera una carpeta local `xtra/articulos/`). Los PDFs **no se versionan en git** (tamaño y derechos de autor) y se guardan en `~/Documents/shirley docs/Papers/`. Análisis en `docs/analisis/05_literatura_papers.md` y ruta a Q1 con ampliación de BD en `06_ruta_q1_y_ampliacion_bd.md`. Hallazgos:
- Ninguno de los 27 usa QRF, calibración conformal ni Monte Carlo con penalidad; ninguno junta ML de horas + capacidad + incertidumbre.
- Fuera de los 27 (`analisis/05` §7): Mehdiyev et al. 2025 sí usa QRF + SHAP en manufactura (QRF no es novedad) y Flores-Gómez & Dauzère-Pérès 2026 define el *makespan service level*, equivalente a nuestro P(cumplir).
- **El experto es base fuerte**: Rokoss (planificación RMSE 5.87 vs ML 5.56 días) y Roblek (el plan humano gana) coinciden con nuestro banco de pruebas.
- Antecedentes externos a tratar: Bekci et al. 2022 (arXiv, lead time probabilístico para cotizar), Keskinocak & Tayur (cotización de fechas), Mundt & Lödding 2025 (fecha confiable con colchón fijo).
- Disponibilidad real de una celda CNC: 69–78 % (Hollerweger); los escenarios M1–M4 asumen ≈ 92 %. El escenario M5 (≈ 80 %) cubre la sensibilidad: el método no se degrada si las paradas se registran.
- La tesis tiene dos citas mal resumidas (Hajj Chehade, Rokoss); ver `analisis/02` #13–#15.

