let listaPacientes = [];
let arbolActual = null;
let rutaResaltadaABB = new Set();
let idEncontradoABB = null;
let idPacienteEditando = null;
let textoOriginalBtnGuardar = null;

function mostrarToast(mensaje, tipo = "ok") {
  const toast = document.getElementById("toast");
  toast.textContent = mensaje;
  toast.className = `toast ${tipo}`;
  setTimeout(() => toast.classList.add("hidden"), 3200);
}

function claseTriaje(nivel) {
  const n = Math.min(Math.max(Number(nivel) || 1, 1), 5);
  return `triaje-${n}`;
}

async function apiRequest(url, options = {}) {
  const config = {
    headers: { "Content-Type": "application/json" },
    ...options,
  };
  const resp = await fetch(url, config);
  const data = await resp.json();
  if (!resp.ok && data.mensaje) {
    mostrarToast(data.mensaje, "error");
    return { ok: false, ...data };
  }
  return data;
}

// Menú lateral deslizable (móvil y tablet)
function abrirMenuMovil() {
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("sidebar-overlay");
  if (sidebar) sidebar.classList.add("open");
  if (overlay) overlay.classList.add("open");
  document.body.style.overflow = "hidden";
}

function cerrarMenuMovil() {
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("sidebar-overlay");
  if (sidebar) sidebar.classList.remove("open");
  if (overlay) overlay.classList.remove("open");
  document.body.style.overflow = "";
}

function configurarMenuMovil() {
  const btnAbrir = document.getElementById("btn-menu-mobile");
  const btnCerrar = document.getElementById("btn-close-sidebar");
  const overlay = document.getElementById("sidebar-overlay");

  if (btnAbrir) btnAbrir.addEventListener("click", abrirMenuMovil);
  if (btnCerrar) btnCerrar.addEventListener("click", cerrarMenuMovil);
  if (overlay) overlay.addEventListener("click", cerrarMenuMovil);

  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") cerrarMenuMovil();
  });
}

// Navegación entre módulos
function configurarNavegacion() {
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".module-section").forEach((s) => s.classList.remove("active"));
      btn.classList.add("active");
      const seccion = btn.dataset.section;
      document.getElementById(`sec-${seccion}`).classList.add("active");

      cerrarMenuMovil();

      if (seccion === "matriz") cargarCamas();
      if (seccion === "colas") cargarColas();
      if (seccion === "pila") cargarPila();
      if (seccion === "abb") cargarABB();
      if (seccion === "ordenamiento") ejecutarOrdenamiento();
    });
  });
}

// --- MÓDULO 1: EXPEDIENTES ---
async function cargarPacientes() {
  const data = await apiRequest("/api/pacientes");
  listaPacientes = data.pacientes || [];
  document.getElementById("total-pacientes-badge").textContent =
    `${listaPacientes.length} expedientes`;

  const tbody = document.getElementById("tabla-pacientes-body");
  tbody.innerHTML = "";
  listaPacientes.forEach((p) => {
    const esActivo = p.estado === "Activo";
    const badgeEstado = esActivo ? "badge-mint" : "badge-lavender";
    const textoEstado = esActivo ? "Activo" : "Archivado";
    const siguienteEstado = esActivo ? "Cerrado" : "Activo";
    const textoBtn = esActivo ? "Archivar" : "Reabrir";

    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>#${p.id_expediente}</strong></td>
      <td>${p.nombre}</td>
      <td>${p.edad}</td>
      <td><span class="badge ${claseTriaje(p.nivel_gravedad)}">${p.gravedad_texto}</span></td>
      <td>${p.diagnostico}</td>
      <td><span class="badge ${badgeEstado}">${textoEstado}</span></td>
      <td style="white-space: nowrap;">
        <button class="btn btn-sm" style="background:#e0f2fe;color:#0369a1;margin-right:4px;" onclick="iniciarEdicionPaciente(${p.id_expediente})">
          Editar
        </button>
        <button class="btn btn-primary btn-sm" onclick="cambiarEstado(${p.id_expediente}, '${siguienteEstado}')">
          ${textoBtn}
        </button>
      </td>
    `;
    tbody.appendChild(tr);
  });

  actualizarSelectoresPacientes();
}

function actualizarSelectoresPacientes() {
  const activos = listaPacientes.filter((p) => p.estado === "Activo");

  document.querySelectorAll(".select-paciente").forEach((select) => {
    const valorPrevio = select.value;
    select.innerHTML = "";

    if (activos.length === 0) {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = "Sin pacientes activos";
      select.appendChild(opt);
      return;
    }

    activos.forEach((p) => {
      const opt = document.createElement("option");
      opt.value = p.id_expediente;
      opt.textContent = `#${p.id_expediente} - ${p.nombre} (T${p.nivel_gravedad})`;
      select.appendChild(opt);
    });

    if (activos.some((p) => String(p.id_expediente) === valorPrevio)) {
      select.value = valorPrevio;
    }
  });
}

function iniciarEdicionPaciente(idExp) {
  const pac = listaPacientes.find((p) => p.id_expediente === idExp);
  if (!pac) return;

  idPacienteEditando = idExp;
  const inputId = document.getElementById("pac-id");
  inputId.value = pac.id_expediente;
  inputId.disabled = true;

  document.getElementById("pac-nombre").value = pac.nombre;
  document.getElementById("pac-edad").value = pac.edad;
  document.getElementById("pac-gravedad").value = pac.nivel_gravedad;
  document.getElementById("pac-diagnostico").value = pac.diagnostico;
  document.getElementById("pac-estado").value = pac.estado;

  const form = document.getElementById("form-paciente");
  const btnSubmit = form.querySelector('button[type="submit"]');
  if (textoOriginalBtnGuardar === null) {
    textoOriginalBtnGuardar = btnSubmit.textContent;
  }
  btnSubmit.textContent = `Guardar cambios (#${idExp})`;

  let btnCancelar = document.getElementById("btn-cancelar-edicion");
  if (!btnCancelar) {
    btnCancelar = document.createElement("button");
    btnCancelar.type = "button";
    btnCancelar.id = "btn-cancelar-edicion";
    btnCancelar.className = "btn btn-danger";
    btnCancelar.style.marginLeft = "8px";
    btnCancelar.textContent = "Cancelar";
    btnCancelar.addEventListener("click", cancelarEdicionPaciente);
    btnSubmit.insertAdjacentElement("afterend", btnCancelar);
  }
  btnCancelar.style.display = "inline-block";

  form.scrollIntoView({ behavior: "smooth", block: "center" });
  document.getElementById("pac-nombre").focus();
}

function cancelarEdicionPaciente() {
  idPacienteEditando = null;
  const form = document.getElementById("form-paciente");
  form.reset();
  document.getElementById("pac-id").disabled = false;

  const btnSubmit = form.querySelector('button[type="submit"]');
  if (textoOriginalBtnGuardar !== null) {
    btnSubmit.textContent = textoOriginalBtnGuardar;
  }

  const btnCancelar = document.getElementById("btn-cancelar-edicion");
  if (btnCancelar) {
    btnCancelar.style.display = "none";
  }
}

async function cambiarEstado(idExp, nuevoEstado) {
  if (nuevoEstado === "Cerrado") {
    const confirmado = window.confirm(
      `¿Archivar el expediente #${idExp}? Se conservará en el archivo histórico (CSV) y, si ocupa una cama, se liberará automáticamente.`
    );
    if (!confirmado) return;
  }

  const res = await apiRequest(`/api/pacientes/${idExp}/estado`, {
    method: "PATCH",
    body: JSON.stringify({ estado: nuevoEstado }),
  });
  if (res.ok) {
    mostrarToast(res.mensaje, "ok");
    if (idPacienteEditando === idExp) cancelarEdicionPaciente();
    await cargarPacientes();
    cargarCamas();
  }
}

document.getElementById("form-paciente").addEventListener("submit", async (e) => {
  e.preventDefault();

  if (idPacienteEditando !== null) {
    const payload = {
      nombre: document.getElementById("pac-nombre").value,
      edad: Number(document.getElementById("pac-edad").value),
      nivel_gravedad: Number(document.getElementById("pac-gravedad").value),
      diagnostico: document.getElementById("pac-diagnostico").value,
      estado: document.getElementById("pac-estado").value,
    };
    const res = await apiRequest(`/api/pacientes/${idPacienteEditando}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      mostrarToast(res.mensaje, "ok");
      cancelarEdicionPaciente();
      await cargarPacientes();
      cargarCamas();
      cargarColas();
      cargarABB();
      ejecutarOrdenamiento();
    }
    return;
  }

  const payload = {
    id_expediente: Number(document.getElementById("pac-id").value),
    nombre: document.getElementById("pac-nombre").value,
    edad: Number(document.getElementById("pac-edad").value),
    nivel_gravedad: Number(document.getElementById("pac-gravedad").value),
    diagnostico: document.getElementById("pac-diagnostico").value,
    estado: document.getElementById("pac-estado").value,
  };
  const res = await apiRequest("/api/pacientes", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (res.ok) {
    mostrarToast(res.mensaje, "ok");
    e.target.reset();
    await cargarPacientes();
    cargarABB();
  }
});

// --- MÓDULO 2: GESTIÓN DE CAMAS ---
async function cargarCamas() {
  const data = await apiRequest("/api/camas");
  document.getElementById("camas-stats").innerHTML = `
    <span class="badge badge-blue">Total: ${data.total}</span>
    <span class="badge badge-mint">Libres: ${data.libres}</span>
    <span class="badge badge-pink">Ocupadas: ${data.ocupadas}</span>
  `;

  const grid = document.getElementById("matriz-camas-grid");
  grid.innerHTML = `<div class="matriz-header">Piso \\ Unidad</div>`;
  data.especialidades.forEach((esp, idx) => {
    grid.innerHTML += `<div class="matriz-header">[${idx}] ${esp}</div>`;
  });

  data.matriz.forEach((fila, pIdx) => {
    grid.innerHTML += `<div class="matriz-piso">Piso ${pIdx}</div>`;
    fila.forEach((cama) => {
      const clase = cama.ocupada ? "cama-ocupada" : "cama-libre";
      const info = cama.ocupada
        ? `<strong>#${cama.id_expediente}</strong><div>${cama.nombre_paciente || "Paciente"}</div>`
        : `<strong>Disponible</strong><div class="muted">Sin asignar</div>`;
      const boton = cama.ocupada
        ? `<button class="btn btn-danger btn-sm" onclick="liberarCama(${cama.piso}, ${cama.especialidad_idx})">Liberar cama</button>`
        : "";

      grid.innerHTML += `
        <div class="cama-cell ${clase}">
          <span class="cama-coord">matriz${cama.coordenada}</span>
          <div>${info}</div>
          ${boton}
        </div>
      `;
    });
  });
}

document.getElementById("btn-ocupar-cama").addEventListener("click", async () => {
  const idVal = document.getElementById("cama-paciente").value;
  if (!idVal) {
    mostrarToast("No hay pacientes activos disponibles.", "error");
    return;
  }
  const payload = {
    piso: Number(document.getElementById("cama-piso").value),
    especialidad_idx: Number(document.getElementById("cama-esp").value),
    id_expediente: Number(idVal),
  };
  const res = await apiRequest("/api/camas/ocupar", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (res.ok) {
    mostrarToast(res.mensaje, "ok");
    cargarCamas();
  }
});

async function liberarCama(piso, espIdx) {
  const res = await apiRequest("/api/camas/liberar", {
    method: "POST",
    body: JSON.stringify({ piso, especialidad_idx: espIdx }),
  });
  if (res.ok) {
    mostrarToast(res.mensaje, "ok");
    cargarCamas();
  }
}

// --- MÓDULO 3: TURNOS Y EMERGENCIAS ---
async function cargarColas() {
  const data = await apiRequest("/api/colas");

  const consulta = data.consulta_externa;
  document.getElementById("consulta-tamano").textContent = `${consulta.tamano} en espera`;
  const listaConsulta = document.getElementById("consulta-lista");
  if (consulta.elementos.length === 0) {
    listaConsulta.innerHTML = `<p class="muted">No hay pacientes en espera en consulta externa.</p>`;
  } else {
    listaConsulta.innerHTML = consulta.elementos
      .map(
        (p, idx) => `
        <div class="queue-node">
          <div>
            <strong>Turno #${p.posicion} · ${p.nombre}</strong>
            <div class="muted">Exp. #${p.id_expediente} · ${p.diagnostico}</div>
          </div>
          <span class="badge ${idx === 0 ? "badge-mint" : "badge-blue"}">
            ${idx === 0 ? "SIGUIENTE (FRENTE)" : "EN ESPERA"}
          </span>
        </div>`
      )
      .join("");
  }

  const em = data.emergencias;
  document.getElementById("emergencia-meta").textContent =
    `front: ${em.front} | rear: ${em.rear} | ${em.tamano}/${em.capacidad}`;
  const slotsDiv = document.getElementById("emergencia-slots");
  slotsDiv.innerHTML = em.slots
    .map((s) => {
      const tags = [];
      if (s.es_front) tags.push(`<span class="badge badge-mint">FRONT</span>`);
      if (s.es_rear) tags.push(`<span class="badge badge-amber">REAR</span>`);
      const cuerpo = s.ocupado
        ? `<strong>#${s.paciente.id_expediente}</strong><div>${s.paciente.nombre}</div>`
        : `<span class="muted">Cubículo libre</span>`;

      return `
        <div class="circular-slot ${s.ocupado ? "ocupado" : ""}">
          <div class="cama-coord">Índice [${s.indice}]</div>
          <div>${cuerpo}</div>
          <div class="slot-tags">${tags.join("")}</div>
        </div>
      `;
    })
    .join("");
}

document.getElementById("btn-encolar-consulta").addEventListener("click", async () => {
  const idVal = document.getElementById("consulta-paciente").value;
  if (!idVal) {
    mostrarToast("No hay pacientes activos disponibles.", "error");
    return;
  }
  const res = await apiRequest("/api/colas/consulta/encolar", {
    method: "POST",
    body: JSON.stringify({ id_expediente: Number(idVal) }),
  });
  if (res.ok) {
    mostrarToast(res.mensaje, "ok");
    cargarColas();
  }
});

document.getElementById("btn-atender-consulta").addEventListener("click", async () => {
  const res = await apiRequest("/api/colas/consulta/atender", { method: "POST" });
  if (res.ok) {
    mostrarToast(res.mensaje, "ok");
    cargarColas();
  }
});

document.getElementById("btn-encolar-emergencia").addEventListener("click", async () => {
  const idVal = document.getElementById("emergencia-paciente").value;
  if (!idVal) {
    mostrarToast("No hay pacientes activos disponibles.", "error");
    return;
  }
  const res = await apiRequest("/api/colas/emergencias/encolar", {
    method: "POST",
    body: JSON.stringify({ id_expediente: Number(idVal) }),
  });
  if (res.ok) {
    mostrarToast(res.mensaje, "ok");
    cargarColas();
  }
});

document.getElementById("btn-atender-emergencia").addEventListener("click", async () => {
  const res = await apiRequest("/api/colas/emergencias/atender", { method: "POST" });
  if (res.ok) {
    mostrarToast(res.mensaje, "ok");
    cargarColas();
  }
});

// --- MÓDULO 4: HISTORIAL Y DOSIFICACIÓN ---
async function cargarPila() {
  const data = await apiRequest("/api/pila");
  document.getElementById("pila-tamano").textContent = `${data.tamano} acciones`;
  const cont = document.getElementById("pila-lista");
  if (data.elementos.length === 0) {
    cont.innerHTML = `<p class="muted">No hay acciones registradas en la bitácora.</p>`;
    return;
  }
  cont.innerHTML = data.elementos
    .map(
      (a) => `
      <div class="stack-item ${a.es_cima ? "cima" : ""}">
        <div class="card-head">
          <strong>[${a.tipo}] Exp. #${a.id_expediente}</strong>
          <span class="badge ${a.es_cima ? "badge-amber" : "badge-blue"}">
            ${a.es_cima ? "ÚLTIMA · CIMA (TOP)" : `Nivel ${a.nivel_pila}`}
          </span>
        </div>
        <div>${a.descripcion}</div>
        <div class="muted">${a.fecha_hora}</div>
      </div>`
    )
    .join("");
}

document.getElementById("form-pila").addEventListener("submit", async (e) => {
  e.preventDefault();
  const idVal = document.getElementById("pila-paciente").value;
  if (!idVal) {
    mostrarToast("No hay pacientes activos disponibles.", "error");
    return;
  }
  const payload = {
    id_expediente: Number(idVal),
    tipo: document.getElementById("pila-tipo").value,
    descripcion: document.getElementById("pila-descripcion").value,
  };
  const res = await apiRequest("/api/pila/apilar", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (res.ok) {
    mostrarToast(res.mensaje, "ok");
    document.getElementById("pila-descripcion").value = "";
    cargarPila();
  }
});

document.getElementById("btn-deshacer-pila").addEventListener("click", async () => {
  const res = await apiRequest("/api/pila/deshacer", { method: "POST" });
  if (res.ok) {
    mostrarToast(res.mensaje, "ok");
    cargarPila();
  }
});

document.getElementById("form-recursion").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    dosis_inicial: Number(document.getElementById("rec-dosis").value),
    dias: Number(document.getElementById("rec-dias").value),
    ajuste_porcentaje: Number(document.getElementById("rec-ajuste").value),
  };
  const res = await apiRequest("/api/recursion/dosis", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (res.ok) {
    const banner = document.getElementById("rec-resultado");
    banner.textContent = `Dosis total acumulada en ${res.dias} días: ${res.dosis_total_mg} mg`;
    banner.className = "result-banner";

    const trazasDiv = document.getElementById("rec-trazas");
    trazasDiv.innerHTML = res.trazas
      .map((t) => {
        const cls =
          t.fase === "caso_base"
            ? "base"
            : t.fase === "retorno"
            ? "retorno"
            : "";
        return `<div class="trace-item ${cls}">${t.detalle}</div>`;
      })
      .join("");
  }
});

// --- MÓDULO 5: BUSCADOR DE EXPEDIENTES (ABB) ---
async function cargarABB() {
  const data = await apiRequest("/api/abb");
  arbolActual = data.arbol;
  document.getElementById("abb-total-nodos").textContent = `${data.total_nodos} expedientes`;
  document.getElementById("abb-inorden").textContent = data.inorden.join(" → ");
  document.getElementById("abb-preorden").textContent = data.preorden.join(" → ");
  document.getElementById("abb-postorden").textContent = data.postorden.join(" → ");
  dibujarArbolSVG(arbolActual);
}

function dibujarArbolSVG(raiz) {
  const cont = document.getElementById("abb-svg-container");
  if (!raiz) {
    cont.innerHTML = `<p class="muted">Sin expedientes indexados.</p>`;
    return;
  }

  const ancho = 640;
  const alto = 295;
  let lineas = "";
  let nodos = "";

  function recorrer(nodo, x, y, pasoX) {
    if (!nodo) return;
    const sigY = y + 66;
    const sigPaso = Math.max(pasoX / 2, 36);

    if (nodo.izquierdo) {
      const xIzq = x - pasoX;
      lineas += `<line x1="${x}" y1="${y}" x2="${xIzq}" y2="${sigY}" stroke="#cbd5e1" stroke-width="2" />`;
      recorrer(nodo.izquierdo, xIzq, sigY, sigPaso);
    }
    if (nodo.derecho) {
      const xDer = x + pasoX;
      lineas += `<line x1="${x}" y1="${y}" x2="${xDer}" y2="${sigY}" stroke="#cbd5e1" stroke-width="2" />`;
      recorrer(nodo.derecho, xDer, sigY, sigPaso);
    }

    const esEncontrado = nodo.id_expediente === idEncontradoABB;
    const enRuta = rutaResaltadaABB.has(nodo.id_expediente);
    const fill = esEncontrado ? "#059669" : enRuta ? "#d97706" : "#0f766e";

    nodos += `
      <g>
        <circle cx="${x}" cy="${y}" r="22" fill="${fill}" stroke="#ffffff" stroke-width="2.5" />
        <text x="${x}" y="${y + 4}" text-anchor="middle" fill="#ffffff" font-size="11.5" font-weight="700">
          ${nodo.id_expediente}
        </text>
      </g>
    `;
  }

  recorrer(raiz, ancho / 2, 36, 150);
  cont.innerHTML = `<svg width="${ancho}" height="${alto}" viewBox="0 0 ${ancho} ${alto}">${lineas}${nodos}</svg>`;
}

document.getElementById("form-abb-buscar").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = Number(document.getElementById("abb-buscar-id").value);
  const res = await apiRequest(`/api/abb/buscar/${id}`);

  rutaResaltadaABB = new Set(res.ruta.map((r) => r.id_expediente));
  idEncontradoABB = res.encontrado ? id : null;
  dibujarArbolSVG(arbolActual);

  const banner = document.getElementById("abb-resultado-busqueda");
  if (res.encontrado) {
    banner.textContent = `Encontrado: ${res.paciente.nombre} (${res.paciente.diagnostico}) en ${res.comparaciones} comparaciones.`;
    banner.className = "result-banner";
  } else {
    banner.textContent = `Expediente #${id} no encontrado (${res.comparaciones} comparaciones).`;
    banner.className = "result-banner error";
  }

  document.getElementById("abb-ruta-lista").innerHTML = res.ruta
    .map(
      (paso, i) => `
      <div class="trace-item ${paso.decision === "Encontrado" ? "base" : ""}">
        <strong>Paso ${i + 1}:</strong> Nodo #${paso.id_expediente} (${paso.nombre}) → ${paso.decision}
      </div>`
    )
    .join("");
});

// --- MÓDULO 6: REPORTES Y ARCHIVO CSV ---
async function ejecutarOrdenamiento() {
  const payload = {
    algoritmo: document.getElementById("ord-algoritmo").value,
    criterio: document.getElementById("ord-criterio").value,
    orden: document.getElementById("ord-direccion").value,
  };
  const res = await apiRequest("/api/ordenamiento", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  document.getElementById("ord-stats").innerHTML = `
    <span class="badge badge-teal">${res.algoritmo}</span>
    <span class="badge badge-blue">Comparaciones: ${res.comparaciones}</span>
    <span class="badge badge-mint">Movimientos: ${res.movimientos}</span>
  `;

  document.getElementById("ord-tabla-body").innerHTML = res.resultado
    .map(
      (p) => `
      <tr>
        <td><strong>#${p.id_expediente}</strong></td>
        <td>${p.nombre}</td>
        <td>${p.edad}</td>
        <td><span class="badge ${claseTriaje(p.nivel_gravedad)}">${p.gravedad_texto}</span></td>
        <td><span class="badge ${p.estado === "Activo" ? "badge-mint" : "badge-lavender"}">${p.estado === "Activo" ? "Activo" : "Archivado"}</span></td>
      </tr>`
    )
    .join("");

  document.getElementById("ord-pasos").innerHTML = res.pasos
    .map((paso) => `<div class="trace-item">${paso}</div>`)
    .join("");
}

document.getElementById("btn-ordenar").addEventListener("click", ejecutarOrdenamiento);

document.getElementById("btn-exportar-csv").addEventListener("click", async () => {
  const res = await apiRequest("/api/csv/exportar", { method: "POST" });
  if (res.ok) {
    const ids = res.registros.map((r) => r.id_expediente).join(", ");
    document.getElementById("csv-estado-msg").textContent =
      `CSV generado con ${res.exportados} expedientes archivados ordenados por ID: [${ids}].`;
    mostrarToast(`Exportados ${res.exportados} registros a historial_cerrado.csv`, "ok");
  }
});

document.getElementById("form-csv-buscar").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = Number(document.getElementById("csv-buscar-id").value);
  const res = await apiRequest(`/api/csv/buscar/${id}`);

  const banner = document.getElementById("csv-resultado-card");
  if (res.encontrado) {
    banner.textContent = `${res.mensaje} → ${res.paciente.nombre} (${res.paciente.diagnostico})`;
    banner.className = "result-banner";
  } else {
    banner.textContent = res.mensaje;
    banner.className = "result-banner error";
  }

  document.getElementById("csv-iteraciones-body").innerHTML = res.iteraciones
    .map(
      (it) => `
      <tr>
        <td>${it.paso}</td>
        <td>${it.inicio}</td>
        <td><strong>${it.medio}</strong></td>
        <td>${it.fin}</td>
        <td>#${it.id_medio} (${it.nombre_medio})</td>
        <td>${it.decision}</td>
      </tr>`
    )
    .join("");
});

// Inicialización
window.addEventListener("DOMContentLoaded", async () => {
  configurarMenuMovil();
  configurarNavegacion();
  await cargarPacientes();
  cargarCamas();
  cargarColas();
  cargarPila();
  cargarABB();
  ejecutarOrdenamiento();
});
