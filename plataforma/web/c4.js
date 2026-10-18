/* SteelPlan · C4, lazo de control cerrado del modelo de horas: Md, PICP, alerta y botón Reentrenar.
   Usa los helpers de app.js; se carga antes que app.js y solo se ejecuta al navegar. */
'use strict';
const REENTRENAN_C4 = ['jefe_taller', 'cotizador'];

async function vModelo() {
  const m = shell('modelo', `${ic('chispa', 20)} Modelo de horas · lazo de control (C4)`,
    puede(REENTRENAN_C4) ? `<button class="btn prim" id="breent">${ic('rayo', 15)} Reentrenar</button>` : '');
  const d = await api('/api/c4');
  const e = d.evaluacion, u = d.umbrales, a = d.alerta;
  const num = (x, dec = 2) => x == null ? '—' : x.toFixed(dec);
  const cls = (x, malo) => x == null ? '' : malo(x) ? 'roj' : 'ver';
  const estado = a ? `<div class="semaforo ROJO" style="margin-bottom:14px"><span class="luz"></span><div><b>Alerta de reentrenamiento #${a.id}</b> (${esc(a.fecha)}): ${esc(a.motivo)}. Se recomienda reentrenar el modelo.</div></div>`
    : e.faltan > 0 && d.modelo.version && !e.n_proyectos ? `<div class="semaforo VERDE" style="margin-bottom:14px"><span class="luz"></span><div><b>Modelo reentrenado (v${d.modelo.version})</b> con los 25 simulados + ${d.modelo.n_reales_v} proyectos reales cerrados hasta el ${fmtCorta(d.modelo.hasta)}. Las próximas cotizaciones ya usan este modelo.<br>Ahora se esperan nuevos proyectos cerrados con tareo para volver a evaluar Md y PICP (mínimo ${u.min_proyectos}).</div></div>`
    : e.faltan > 0 ? `<div class="semaforo AMBAR" style="margin-bottom:14px"><span class="luz"></span><div><b>Esperando datos:</b> hay ${e.n_proyectos} proyecto(s) cerrado(s) con tareo desde el último entrenamiento; la regla se evalúa con ${u.min_proyectos} como mínimo (faltan ${e.faltan}).<br>${puede(REENTRENAN_C4) ? `El botón <b>Reentrenar</b> (arriba a la derecha) se activa en cuanto haya al menos un proyecto cerrado nuevo con tareo.` : 'Reentrenar lo hace el jefe de taller, el cotizador o gerencia.'}</div></div>`
      : `<div class="semaforo VERDE" style="margin-bottom:14px"><span class="luz"></span><div><b>Modelo vigente:</b> Md y PICP dentro de los umbrales con ${e.n_proyectos} proyectos cerrados.</div></div>`;
  m.innerHTML = `${estado}
  <div class="kpis">
    ${kpi('Md · deriva del error', num(e.md), `reentrenar si > ${u.md.toFixed(2)} · error ${e.error_reciente == null ? '—' : pct(e.error_reciente, 1)} vs inicial ${pct(e.error_inicial, 1)}`, cls(e.md, x => x > u.md), 'curva')}
    ${kpi('PICP · cobertura P10–P90', e.picp == null ? '—' : pct(e.picp), `reentrenar si < ${pct(u.picp)} · meta 80 % ± 5`, cls(e.picp, x => x < u.picp), 'check')}
    ${kpi('Proyectos cerrados nuevos', `${e.n_proyectos} / ${u.min_proyectos}`, 'con tareo, desde el último entrenamiento', e.faltan ? 'nar' : 'ver', 'proyectos')}
    ${kpi('Modelo vigente', d.modelo.version ? `v${d.modelo.version}` : 'inicial', esc(d.modelo.descripcion), '', 'chispa')}</div>
  <div class="tarjeta" style="margin-bottom:14px"><h3>Proyectos cerrados desde el último entrenamiento <span class="nota">HH reales del tareo vs. lo pronosticado</span></h3><div class="cuerpo">
    ${e.proyectos.length ? `<table class="tabla"><tr><th>OT</th><th>Entregado</th><th class="num">HH reales</th><th class="num">HH P50</th><th class="num">Error</th><th>Procesos dentro de P10–P90</th><th>Pronóstico</th></tr>
      ${e.proyectos.map(x => `<tr><td><b>${esc(x.codigo)}</b><div class="nota">${esc(x.nombre)}</div></td><td>${fmtCorta(x.fin)}</td><td class="num">${fmtNum(x.hh_real)}</td><td class="num">${fmtNum(x.hh_p50)}</td>
        <td class="num"><span class="badge ${x.error > e.error_inicial * (1 + u.md) ? 'b-roj' : 'b-ver'}">${pct(x.error, 1)}</span></td><td>${x.dentro} de ${x.procesos}</td><td class="nota">${esc(x.fuente)}</td></tr>`).join('')}</table>`
      : '<div class="vacio">Todavía no hay proyectos cerrados con tareo.</div>'}
    ${d.sin_tareo.length ? `<p class="nota">Cerrados sin tareo (no se pueden evaluar): ${d.sin_tareo.map(esc).join(', ')}.</p>` : ''}
    <p class="nota">Un proyecto se cierra al registrar su <b>fecha fin real</b> (hoja PROYECTO del formato único, vista Importar). Sus HH reales salen del tareo y se comparan con las HH P10/P50/P90 guardadas al cotizar.
      Md = error reciente / error inicial − 1, con el error de HH por proyecto (el error inicial ${pct(e.error_inicial, 2)} es el del modelo en el experimento 1).</p></div></div>
  <div class="grid g2">
    <div class="tarjeta"><h3>Versiones del modelo</h3><div class="cuerpo">${d.versiones.length ? `<table class="tabla"><tr><th>Versión</th><th>Fecha</th><th>Datos</th><th>Motivo</th><th>Usuario</th></tr>
      ${d.versiones.map(v => `<tr><td><b>v${v.id}</b></td><td>${esc(String(v.creado_en).slice(0, 16))}</td><td>25 simulados + ${v.n_reales} reales</td><td class="nota">${esc(v.motivo || '')}</td><td class="nota">${esc(v.usuario || '')}</td></tr>`).join('')}</table>`
      : '<div class="vacio">Modelo inicial: 25 proyectos SIMULADOS (escenario M2). Aún no se reentrenó.</div>'}</div></div>
    <div class="tarjeta"><h3>Alertas de reentrenamiento</h3><div class="cuerpo">${d.alertas.length ? `<table class="tabla"><tr><th>#</th><th>Fecha</th><th class="num">Md</th><th class="num">PICP</th><th class="num">Proyectos</th><th>Estado</th></tr>
      ${d.alertas.map(x => `<tr title="${esc(x.motivo || '')}"><td>${x.id}</td><td>${esc(x.fecha)}</td><td class="num">${num(x.md)}</td><td class="num">${x.picp == null ? '—' : pct(x.picp)}</td><td class="num">${x.proyectos_nuevos}</td>
        <td>${x.atendida ? `<span class="badge b-ver">atendida → v${x.modelo_nuevo}</span>` : '<span class="badge b-roj">activa</span>'}</td></tr>`).join('')}</table>` : '<div class="vacio">Sin alertas.</div>'}</div></div></div>`;
  const b = $('#breent');
  if (b) {
    b.disabled = !e.n_proyectos;
    b.title = e.n_proyectos ? 'Entrena el QRF con los 25 simulados más los proyectos cerrados con tareo' : 'No hay proyectos cerrados nuevos con tareo: no hay nada que aprender';
    b.onclick = async () => {
      if (!confirm(`¿Reentrenar el modelo de horas con ${e.n_proyectos} proyecto(s) real(es) nuevo(s)? Las próximas cotizaciones usarán el modelo nuevo.`)) return;
      b.disabled = true; b.innerHTML = `${ic('reloj', 15)} Entrenando…`;
      try { const r = await api('/api/c4/reentrenar', { method: 'POST' }); toast(`Modelo v${r.version} entrenado con ${r.n_reales} proyectos reales`); vModelo(); }
      catch (err) { toast(err.message, 1); b.disabled = false; }
    };
  }
}
