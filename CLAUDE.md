# CLAUDE.md

Las instrucciones del proyecto están en `AGENTS.md` (fuente única para todos los agentes):

@AGENTS.md

## Notas del entorno de Claude Code

- **Windows (equipo de Shirley)**: Python 3.12 en `%LOCALAPPDATA%\Programs\Python\Python312`; usar `py` (si `python` abre la Microsoft Store). **Linux (equipo de Paolo)**: `.venv/bin/python`.
- `python-docx` está instalado pero roto (falta el binario de `lxml`); los scripts leen el `.docx` con `zipfile` + `xml.etree`.
- `.claude/launch.json` define dos servidores para el navegador de la app: `cotizador` (Streamlit, legado) y `plataforma` (SteelPlan, puerto 8600).
- Cuentas demo y sus claves en `data/credenciales_demo.txt` (ignorado por git): no copiar las claves en documentos ni respuestas.
- `origin` = `https://github.com/nikolmedina27/Tesina.git` (público; Paolo es colaborador con escritura). `xtra/` es confidencial y nunca debe entrar al historial (comprobado limpio hasta `e8a23d7`).
- La suite de pruebas tarda ~3.5 min: correrla en segundo plano.
- Detalle que antes estaba aquí: `docs/referencia/` (plataforma, código y BD, resultados, literatura).
