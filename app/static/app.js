// LabSO Remoto - lógica de la página (JavaScript sin librerías).

const $ = (sel) => document.querySelector(sel);
const editor = $("#codigo");
const numeros = $("#numeros");
const resultado = $("#resultado");
const btnEjecutar = $("#btn-ejecutar");
const btnTodas = $("#btn-todas");

let arquitecturas = [];

const CODIGO_INICIAL = `#include <stdio.h>
#include <sys/utsname.h>

int main(void) {
    struct utsname u;
    uname(&u);
    printf("Hola desde %s\\n", u.machine);
    return 0;
}
`;

// ---------- Utilidades ----------

function escapar(texto) {
  const div = document.createElement("div");
  div.textContent = texto ?? "";
  return div.innerHTML;
}

function guardar(clave, valor) {
  try { localStorage.setItem(clave, valor); } catch (e) { /* sin almacenamiento */ }
}
function leer(clave) {
  try { return localStorage.getItem(clave); } catch (e) { return null; }
}

function segundos(valor) {
  return typeof valor === "number" ? `${valor.toFixed(3)} s` : "—";
}

function arquitecturaElegida() {
  const marcada = document.querySelector('input[name="arq"]:checked');
  return marcada ? marcada.value : "x86_64";
}

function nombreArq(id) {
  const a = arquitecturas.find((x) => x.id === id);
  return a ? a.nombre : id;
}

// ---------- Editor ----------

function actualizarNumeros() {
  const lineas = editor.value.split("\n").length;
  let texto = "";
  for (let i = 1; i <= lineas; i++) texto += i + "\n";
  numeros.textContent = texto;
  numeros.scrollTop = editor.scrollTop;
}

editor.addEventListener("input", () => {
  actualizarNumeros();
  guardar("labso-codigo", editor.value);
});
editor.addEventListener("scroll", () => { numeros.scrollTop = editor.scrollTop; });

editor.addEventListener("keydown", (e) => {
  if (e.key === "Tab" && !e.shiftKey) {
    // Tab escribe 4 espacios en lugar de saltar al siguiente control.
    e.preventDefault();
    const ini = editor.selectionStart;
    editor.setRangeText("    ", ini, editor.selectionEnd, "end");
    actualizarNumeros();
  }
});

document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    ejecutarUna();
  }
});

// ---------- Carga inicial ----------

async function cargarArquitecturas() {
  const resp = await fetch("/api/arquitecturas");
  arquitecturas = await resp.json();
  const grupo = $("#arquitecturas");
  const guardada = leer("labso-arq");
  let hayMarcada = false;

  for (const a of arquitecturas) {
    const etiqueta = document.createElement("label");
    etiqueta.className = "arq" + (a.disponible ? "" : " no-disponible");
    etiqueta.title = a.disponible ? a.descripcion : "No instalada en este servidor";
    const marcar = a.disponible && (guardada ? guardada === a.id : !hayMarcada);
    if (marcar) hayMarcada = true;
    etiqueta.innerHTML = `
      <input type="radio" name="arq" value="${a.id}" ${a.disponible ? "" : "disabled"} ${marcar ? "checked" : ""}>
      <strong>${escapar(a.nombre)}</strong>
      <small>${escapar(a.disponible ? a.descripcion : "No disponible")}</small>`;
    etiqueta.querySelector("input").addEventListener("change", (ev) => guardar("labso-arq", ev.target.value));
    grupo.appendChild(etiqueta);
  }
  if (!document.querySelector('input[name="arq"]:checked')) {
    const primera = document.querySelector('input[name="arq"]:not(:disabled)');
    if (primera) primera.checked = true;
  }
}

async function cargarEjemplos() {
  const resp = await fetch("/api/ejemplos");
  const lista = await resp.json();
  const select = $("#ejemplos");
  for (const e of lista) {
    const op = document.createElement("option");
    op.value = e.id;
    op.textContent = e.titulo;
    select.appendChild(op);
  }
  select.addEventListener("change", async () => {
    if (!select.value) return;
    const r = await fetch(`/api/ejemplos/${encodeURIComponent(select.value)}`);
    const ej = await r.json();
    editor.value = ej.codigo;
    editor.scrollTop = 0;
    actualizarNumeros();
    guardar("labso-codigo", editor.value);
  });
}

async function revisarEstado() {
  const caja = $("#estado-servidor");
  try {
    const r = await fetch("/api/estado");
    const e = await r.json();
    caja.textContent = `Servidor en línea · ${e.espacios_libres}/${e.espacios_totales} espacios libres`;
    if (e.modo !== "sandbox") caja.textContent += " · modo desarrollo";
  } catch (err) {
    caja.textContent = "Servidor sin conexión";
  }
}

// ---------- Ejecución ----------

async function pedirEjecucion(arquitectura) {
  const cuerpo = {
    codigo: editor.value,
    arquitectura,
    entrada: $("#entrada").value,
    limite_tiempo: Number($("#limite").value),
  };
  try {
    const r = await fetch("/ejecutar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cuerpo),
    });
    return await r.json();
  } catch (err) {
    return { ok: false, etapa: "red", error: "No se pudo contactar al servidor: " + err.message };
  }
}

function insignia(r) {
  if (r.etapa === "validacion" || r.etapa === "cola" || r.etapa === "red") return ["error", "Error"];
  if (r.etapa === "compilacion") return ["error", "Error de compilación"];
  const e = r.ejecucion || {};
  if (e.tiempo_agotado) return ["aviso", "Tiempo agotado"];
  if (e.salida_truncada) return ["aviso", "Salida muy larga"];
  if (e.senal) return ["error", e.senal];
  if (e.codigo !== 0) return ["aviso", `Código de salida ${e.codigo}`];
  return ["ok", "Correcto"];
}

function tarjeta(r, compacta = false) {
  const [clase, texto] = insignia(r);
  const titulo = r.nombre_arquitectura || nombreArq(r.arquitectura);
  let html = `<article class="tarjeta">
    <div class="tarjeta-cabeza"><h3>${escapar(titulo)}</h3><span class="insignia ${clase}">${escapar(texto)}</span></div>
    <div class="tarjeta-cuerpo">`;

  if (r.error) {
    html += `<pre class="salida error">${escapar(r.error)}</pre></div></article>`;
    return html;
  }

  const c = r.compilacion || {};
  const e = r.ejecucion;
  html += `<div class="tiempos">
      <span>Compilación <b>${segundos(c.tiempo)}</b></span>
      ${e ? `<span>Ejecución <b>${segundos(e.tiempo)}</b></span>` : ""}
      <span>Total <b>${segundos(r.tiempo_total)}</b></span>
    </div>`;

  if (c.mensajes) {
    html += `<div class="etiqueta">Mensajes del compilador</div>
             <pre class="salida ${c.exito ? "" : "error"}">${escapar(c.mensajes)}</pre>`;
  }
  if (e) {
    html += `<div class="etiqueta">Salida (stdout)</div>
             <pre class="salida">${escapar(e.stdout) || "<em>(sin salida)</em>"}</pre>`;
    if (e.stderr) {
      html += `<div class="etiqueta">Errores (stderr)</div><pre class="salida error">${escapar(e.stderr)}</pre>`;
    }
    if (e.tiempo_agotado) {
      html += `<div class="nota">El programa superó el límite de ${e.limite_tiempo} s y el servidor lo detuvo.</div>`;
    }
    if (e.salida_truncada) {
      html += `<div class="nota">El programa imprimió demasiado texto; se muestra solo el comienzo y se detuvo.</div>`;
    }
    if (!compacta && !e.tiempo_agotado && !e.salida_truncada) {
      html += `<div class="tiempos" style="margin-top:.5rem">
        <span>Código de salida <b>${e.codigo}</b></span>
        ${r.espera_en_cola > 0.05 ? `<span>Espera en cola <b>${segundos(r.espera_en_cola)}</b></span>` : ""}
      </div>`;
    }
  }
  html += `</div></article>`;
  return html;
}

function ocupado(si) {
  btnEjecutar.disabled = si;
  btnTodas.disabled = si;
}

async function ejecutarUna() {
  if (btnEjecutar.disabled) return;
  const arq = arquitecturaElegida();
  ocupado(true);
  resultado.innerHTML = `<p class="cargando">Compilando y ejecutando en ${escapar(nombreArq(arq))}…</p>`;
  const r = await pedirEjecucion(arq);
  resultado.innerHTML = tarjeta(r);
  ocupado(false);
  revisarEstado();
}

async function ejecutarTodas() {
  const disponibles = arquitecturas.filter((a) => a.disponible);
  ocupado(true);
  resultado.innerHTML = `<p class="cargando">Ejecutando en ${disponibles.length} arquitecturas en paralelo…</p>`;
  const respuestas = await Promise.all(disponibles.map((a) => pedirEjecucion(a.id)));

  // Tabla comparativa de tiempos
  let tabla = `<table class="comparacion"><thead><tr>
      <th>Arquitectura</th><th>Compilación</th><th>Ejecución</th><th>Total</th></tr></thead><tbody>`;
  respuestas.forEach((r, i) => {
    const c = r.compilacion || {};
    const e = r.ejecucion || {};
    tabla += `<tr><td>${escapar(disponibles[i].nombre)}</td><td>${segundos(c.tiempo)}</td>
              <td>${segundos(e.tiempo)}</td><td>${segundos(r.tiempo_total)}</td></tr>`;
  });
  tabla += `</tbody></table>`;

  resultado.innerHTML = tabla + `<div class="cuadricula">${respuestas.map((r) => tarjeta(r, true)).join("")}</div>`;
  ocupado(false);
  revisarEstado();
}

btnEjecutar.addEventListener("click", ejecutarUna);
btnTodas.addEventListener("click", ejecutarTodas);

// ---------- Inicio ----------

editor.value = leer("labso-codigo") || CODIGO_INICIAL;
actualizarNumeros();
Promise.all([cargarArquitecturas(), cargarEjemplos()]).catch(() => {
  resultado.innerHTML = `<pre class="salida error">No se pudo cargar la configuración del servidor.</pre>`;
});
revisarEstado();
