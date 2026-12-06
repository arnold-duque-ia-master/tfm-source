// Interfaz del asistente: carga conjuntos y modelos, envía la pregunta y pinta cada respuesta.
const $ = (id) => document.getElementById(id);
const COMPARAR = "__comparar__";
let conjuntos = [];
let modelos = [];

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function fmt(v) {
  if (v === null || v === undefined) return "";
  if (typeof v === "number") return v.toLocaleString("es-CO", { maximumFractionDigits: 2 });
  return String(v);
}

function ms(v) {
  if (v === null || v === undefined) return "—";
  return v >= 1000 ? (v / 1000).toLocaleString("es-CO", { maximumFractionDigits: 1 }) + " s"
                   : Math.round(v) + " ms";
}

async function api(ruta, opciones) {
  const r = await fetch(ruta, opciones);
  if (!r.ok && r.status !== 400) throw new Error(`HTTP ${r.status}`);
  return r.json();
}

async function iniciar() {
  try {
    const [estado, ms_, cs] = await Promise.all([api("/api/estado"), api("/api/modelos"), api("/api/conjuntos")]);
    modelos = ms_;
    conjuntos = cs;
    pintarEstado(estado);
  } catch (e) {
    $("estado").innerHTML = `<span class="error">No se pudo conectar con el servidor (${esc(e.message)})</span>`;
    return;
  }

  $("conjunto").innerHTML = conjuntos.map((c) =>
    `<option value="${esc(c.id)}">${esc(c.descripcion.split(".")[0])} (${esc(c.id)})${c.reservado ? " · no visto en el entrenamiento" : ""}</option>`
  ).join("");

  const disponibles = modelos.filter((m) => m.disponible);
  $("modelo").innerHTML = modelos.map((m) =>
    `<option value="${esc(m.nombre)}" ${m.disponible ? "" : "disabled"}>${esc(m.etiqueta)}${m.disponible ? "" : " (no disponible)"}</option>`
  ).join("") + (disponibles.length > 1
    ? `<option value="${COMPARAR}">Comparar los ${disponibles.length} modelos disponibles</option>` : "");
  const primero = disponibles[0];
  if (primero) $("modelo").value = primero.nombre;

  $("conjunto").addEventListener("change", pintarConjunto);
  pintarConjunto();
}

function pintarEstado(e) {
  const no = modelos.filter((m) => !m.disponible);
  $("estado").innerHTML =
    `Dispositivo <b>${esc(e.dispositivo)}</b> · cuantización <b>${esc(e.cuantizacion)}</b><br>` +
    `Datos <b>${e.offline ? "solo caché (sin conexión)" : "en vivo con caché"}</b>` +
    (e.cargado ? `<br>Cargado <b>${esc(e.cargado)}</b>` : "") +
    (no.length ? `<br><span title="${esc(no.map((m) => m.motivo).join("\n"))}">${no.length} modelo(s) no disponible(s)</span>` : "");
}

function pintarConjunto() {
  const c = conjuntos.find((x) => x.id === $("conjunto").value);
  if (!c) return;
  $("descripcion").textContent = c.descripcion + (c.reservado
    ? " Este conjunto quedó fuera del entrenamiento, por lo que sirve para ver cómo generalizan los modelos." : "");
  $("ejemplos").innerHTML = c.ejemplos.map((p) => `<button type="button">${esc(p)}</button>`).join("");
  $("ejemplos").querySelectorAll("button").forEach((b) =>
    b.addEventListener("click", () => { $("pregunta").value = b.textContent; $("pregunta").focus(); }));
}

function tarjetaCargando(m) {
  return `<article class="tarjeta" id="t-${esc(m.nombre)}"><h2>${esc(m.etiqueta)}</h2>` +
         `<div class="cargando">${m.cargado ? "Generando la consulta…" : "Cargando el modelo y generando la consulta…"}</div></article>`;
}

function tabla(r) {
  if (!r.columnas.length) return "";
  const numericas = r.columnas.map((_, i) => r.filas.every((f) => f[i] === null || typeof f[i] === "number"));
  const cab = r.columnas.map((c) => `<th>${esc(c)}</th>`).join("");
  const filas = r.filas.map((f) =>
    "<tr>" + f.map((v, i) => `<td class="${numericas[i] ? "num" : ""}">${esc(fmt(v))}</td>`).join("") + "</tr>").join("");
  return `<p class="nfilas">${r.n_filas} fila(s)</p><div class="tabla"><table><thead><tr>${cab}</tr></thead><tbody>${filas}</tbody></table></div>`;
}

function tarjeta(m, r) {
  const t = r.tiempos;
  const tiempos = [
    t.carga_ms ? `<span title="Carga del modelo en memoria">carga ${ms(t.carga_ms)}</span>` : "",
    `<span title="Generación de la consulta GraphQL">inferencia ${ms(t.inferencia_ms)}</span>`,
    `<span title="Validación, traducción a SoQL, consulta a datos.gov.co y conversión">capa ${ms(t.capa_ms)}</span>`,
    `<span title="Tiempo total en el servidor">total ${ms(t.total_ms)}</span>`,
    r.cache === null || r.cache === undefined ? "" : `<span class="${r.cache ? "cache" : ""}">${r.cache ? "desde caché" : "desde el portal"}</span>`,
  ].join("");
  return `<h2>${esc(m.etiqueta)}</h2><div class="tiempos">${tiempos}</div>` +
    r.errores.map((e) => `<div class="error">${esc(e)}</div>`).join("") +
    (r.aviso ? `<div class="aviso">${esc(r.aviso)}</div>` : "") +
    (r.frase ? `<p class="frase">${esc(r.frase)}</p>` : "") +
    tabla(r) +
    (r.graphql ? `<details open><summary>Consulta GraphQL generada</summary><pre>${esc(r.graphql)}</pre></details>` : "") +
    (r.soql ? `<details><summary>Traducción a SoQL</summary><pre>${esc(r.soql)}</pre></details>` : "") +
    (r.respuesta_modelo && r.respuesta_modelo.trim() !== r.graphql
      ? `<details><summary>Respuesta literal del modelo</summary><pre>${esc(r.respuesta_modelo)}</pre></details>` : "");
}

async function preguntar(ev) {
  ev.preventDefault();
  const pregunta = $("pregunta").value.trim();
  if (!pregunta) return;
  const dataset = $("conjunto").value;
  const sel = $("modelo").value;
  const lista = sel === COMPARAR ? modelos.filter((m) => m.disponible) : modelos.filter((m) => m.nombre === sel);

  $("enviar").disabled = true;
  const res = $("resultados");
  res.className = lista.length > 1 ? "comparar" : "";
  res.innerHTML = lista.map(tarjetaCargando).join("");

  // Secuencial: solo cabe un modelo en memoria, así que el servidor los carga por turnos.
  for (const m of lista) {
    const art = document.getElementById(`t-${m.nombre}`);
    try {
      const r = await api("/api/preguntar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pregunta, dataset, modelo: m.nombre }),
      });
      art.innerHTML = tarjeta(m, r);
    } catch (e) {
      art.innerHTML = `<h2>${esc(m.etiqueta)}</h2><div class="error">Fallo de la petición: ${esc(e.message)}</div>`;
    }
    modelos.forEach((x) => { x.cargado = x.nombre === m.nombre; });
  }
  $("enviar").disabled = false;
  api("/api/estado").then(pintarEstado).catch(() => {});
}

$("form").addEventListener("submit", preguntar);
$("pregunta").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) $("form").requestSubmit();
});
iniciar();
