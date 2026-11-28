# xtra/ — material local que el código necesita

Todo lo que hay aquí está **fuera de git** (se ignora salvo este archivo): es confidencial (declaración jurada con Steelser). Un agente no debe subirlo a servicios externos ni copiarlo al historial.

| Carpeta | Qué contiene | Quién la usa |
|---|---|---|
| `originales_empresa/` | Archivos originales de Steelser: Word TF1 (Tabla 3), `Proyectos_muestra_25 Dep.xlsx`, `REPORTE DE AVANCE...xlsx`, `Ejemplo data de un proyecto.xlsx`, PDF ST087. **No editar.** | `scripts/build_db.py`, `scripts/docx_a_md.py` |
| `entregables/` | Excel generados: formato único, ejemplo OT-DEMO-001, solicitud de datos a Steelser; zip de SteelPlan | `scripts/generar_*.py`; `/api/plantilla` lee el formato único de aquí |

## Documentos de la tesis (fuera de este repositorio)

Desde el 8/11/2026 el repositorio vive en `C:\Proyectos\SteelSAC` y contiene **solo código y lo que el código necesita**. Los documentos están en la carpeta de la tesis:

| Dónde | Qué |
|---|---|
| `Desktop\NIKOL\UPC\9 Ciclo\TESIS - WORD\` | Word vigente de la tesis y plantilla; `Articulos Tesis\` con los 34 artículos renombrados `Autor_año_tema.pdf` |
| `Desktop\NIKOL\UPC\9 Ciclo\TESIS 2\` | `WORD final\` (versiones anteriores), `Articulos Tesis\` (juego anterior de 27 con nombres numéricos; mapeo en `docs/analisis/papers_mapeo.csv`), `capturas_ppt\`, `nueva cotización\` (ST087) |

Respaldo general en `~/Documents/shirley docs/`. Si llega un archivo nuevo de la empresa, va a `originales_empresa/` y se extiende `scripts/build_db.py`.
