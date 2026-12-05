from datetime import datetime
import threading
import webbrowser
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from config import CSV_HISTORIAL_PATH, SECRET_KEY, USUARIOS_ADMIN
from database import GestorBaseDatos
from estructuras.abb import ArbolBinarioBusqueda
from estructuras.colas import ColaCircularEmergencias, ColaConsulta
from estructuras.matriz_camas import MatrizCamas
from estructuras.modelos import AccionMedica, Paciente
from estructuras.ordenamiento_csv import GestorOrdenamientoYCSV
from estructuras.pila_recursion import CalculadoraDosisRecursiva, PilaHistorial

app = Flask(__name__)
app.secret_key = SECRET_KEY

db = GestorBaseDatos()
abb = ArbolBinarioBusqueda()
matriz_camas = MatrizCamas(pisos=3, especialidades=4)
cola_consulta = ColaConsulta()
cola_emergencias = ColaCircularEmergencias(capacidad=6)
pila_historial = PilaHistorial()
calculadora_dosis = CalculadoraDosisRecursiva()
gestor_ord_csv = GestorOrdenamientoYCSV()


def insertar_balanceado_en_abb(lista_ordenada, inicio, fin):
    if inicio > fin:
        return
    medio = (inicio + fin) // 2
    abb.insertar(lista_ordenada[medio])
    insertar_balanceado_en_abb(lista_ordenada, inicio, medio - 1)
    insertar_balanceado_en_abb(lista_ordenada, medio + 1, fin)


def inicializar_sistema():
    pacientes = db.cargar_pacientes()
    if pacientes:
        ordenados_dict = gestor_ord_csv.ordenar_insercion(
            pacientes, criterio="id", descendente=False
        )["resultado"]
        mapa_temp = {p.id_expediente: p for p in pacientes}
        pacientes_ordenados = [mapa_temp[d["id_expediente"]] for d in ordenados_dict]
        insertar_balanceado_en_abb(
            pacientes_ordenados, 0, len(pacientes_ordenados) - 1
        )

    matriz_camas.cargar_desde_bd(db.cargar_camas())

    for accion in db.cargar_acciones_activas():
        pila_historial.apilar(accion)

    activos = [p for p in abb.obtener_todos() if p.estado == "Activo"]
    for pac in activos[:2]:
        cola_consulta.encolar(pac)
    for pac in activos[2:4]:
        cola_emergencias.encolar(pac)


# Control de sesión administrativa
@app.before_request
def requerir_login():
    rutas_libres = {"login", "static"}
    if request.endpoint in rutas_libres or request.endpoint is None:
        return None
    if "usuario" not in session:
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "mensaje": "Sesión no iniciada."}), 401
        return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "usuario" in session:
        return redirect(url_for("inicio"))

    error = None
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        password = request.form.get("password", "")
        cuenta = USUARIOS_ADMIN.get(usuario)

        if cuenta and cuenta["password"] == password:
            session["usuario"] = usuario
            session["nombre_usuario"] = cuenta["nombre"]
            return redirect(url_for("inicio"))
        error = "Usuario o contraseña incorrectos."

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def inicio():
    return render_template(
        "index.html",
        usuario_actual=session.get("nombre_usuario", "Administrador"),
    )


# --- MÓDULO 1: EXPEDIENTES ---
@app.route("/api/pacientes", methods=["GET"])
def listar_pacientes():
    return jsonify({"pacientes": abb.recorrido_inorden()})


@app.route("/api/pacientes", methods=["POST"])
def crear_paciente():
    data = request.get_json()
    try:
        nuevo = Paciente(
            id_expediente=int(data["id_expediente"]),
            nombre=str(data["nombre"]).strip(),
            edad=int(data["edad"]),
            nivel_gravedad=int(data["nivel_gravedad"]),
            diagnostico=str(data["diagnostico"]).strip(),
            estado=str(data.get("estado", "Activo")),
        )
    except (KeyError, ValueError):
        return jsonify({"ok": False, "mensaje": "Datos inválidos o incompletos."}), 400

    if not nuevo.nombre or not nuevo.diagnostico:
        return jsonify({"ok": False, "mensaje": "Nombre y diagnóstico son obligatorios."}), 400

    ok, msg = abb.insertar(nuevo)
    if not ok:
        return jsonify({"ok": False, "mensaje": msg}), 400

    db.guardar_paciente(nuevo)
    return jsonify({"ok": True, "mensaje": msg, "paciente": nuevo.to_dict()})


@app.route("/api/pacientes/<int:id_expediente>", methods=["PUT"])
def actualizar_paciente(id_expediente):
    data = request.get_json()
    paciente = abb.buscar_objeto(id_expediente)
    if paciente is None:
        return jsonify({"ok": False, "mensaje": "Expediente no encontrado."}), 404

    try:
        nombre = str(data["nombre"]).strip()
        edad = int(data["edad"])
        nivel_gravedad = int(data["nivel_gravedad"])
        diagnostico = str(data["diagnostico"]).strip()
        nuevo_estado = str(data.get("estado", paciente.estado))
    except (KeyError, ValueError):
        return jsonify({"ok": False, "mensaje": "Datos inválidos o incompletos."}), 400

    if not nombre or not diagnostico:
        return jsonify({"ok": False, "mensaje": "Nombre y diagnóstico son obligatorios."}), 400
    if edad < 0 or edad > 120 or nivel_gravedad < 1 or nivel_gravedad > 5:
        return jsonify({"ok": False, "mensaje": "Edad o nivel de triaje fuera de rango."}), 400

    paciente.nombre = nombre
    paciente.edad = edad
    paciente.nivel_gravedad = nivel_gravedad
    paciente.diagnostico = diagnostico
    paciente.estado = nuevo_estado
    db.actualizar_paciente(paciente)

    extra = ""
    if nuevo_estado == "Cerrado":
        ubicacion = matriz_camas.paciente_tiene_cama(id_expediente)
        if ubicacion is not None:
            piso, esp_idx = ubicacion
            matriz_camas.liberar_cama(piso, esp_idx)
            db.actualizar_cama(piso, esp_idx, None)
            extra = f" Cama [{piso}][{esp_idx}] liberada automáticamente."

    return jsonify(
        {
            "ok": True,
            "mensaje": f"Expediente #{id_expediente} actualizado correctamente.{extra}",
            "paciente": paciente.to_dict(),
        }
    )


@app.route("/api/pacientes/<int:id_expediente>/estado", methods=["PATCH"])
def cambiar_estado_paciente(id_expediente):
    data = request.get_json()
    nuevo_estado = str(data.get("estado", "Cerrado"))
    paciente = abb.buscar_objeto(id_expediente)
    if paciente is None:
        return jsonify({"ok": False, "mensaje": "Paciente no encontrado."}), 404

    paciente.estado = nuevo_estado
    db.actualizar_estado_paciente(id_expediente, nuevo_estado)

    extra = ""
    if nuevo_estado == "Cerrado":
        ubicacion = matriz_camas.paciente_tiene_cama(id_expediente)
        if ubicacion is not None:
            piso, esp_idx = ubicacion
            matriz_camas.liberar_cama(piso, esp_idx)
            db.actualizar_cama(piso, esp_idx, None)
            extra = f" Cama [{piso}][{esp_idx}] liberada automáticamente."

    return jsonify(
        {
            "ok": True,
            "mensaje": f"Expediente {id_expediente} actualizado a {nuevo_estado}.{extra}",
            "paciente": paciente.to_dict(),
        }
    )


# --- MÓDULO 2: GESTIÓN DE CAMAS ---
@app.route("/api/camas", methods=["GET"])
def obtener_camas():
    mapa = {p.id_expediente: p for p in abb.obtener_todos()}
    return jsonify(matriz_camas.obtener_estado(mapa))


@app.route("/api/camas/ocupar", methods=["POST"])
def ocupar_cama():
    data = request.get_json()
    piso = int(data["piso"])
    esp_idx = int(data["especialidad_idx"])
    id_exp = int(data["id_expediente"])

    paciente = abb.buscar_objeto(id_exp)
    if paciente is None:
        return jsonify({"ok": False, "mensaje": "El expediente no existe."}), 404
    if paciente.estado != "Activo":
        return jsonify({"ok": False, "mensaje": "No se puede asignar cama a un expediente cerrado."}), 400

    ok, msg = matriz_camas.ocupar_cama(piso, esp_idx, id_exp)
    if not ok:
        return jsonify({"ok": False, "mensaje": msg}), 400

    db.actualizar_cama(piso, esp_idx, id_exp)
    return jsonify({"ok": True, "mensaje": msg})


@app.route("/api/camas/liberar", methods=["POST"])
def liberar_cama():
    data = request.get_json()
    piso = int(data["piso"])
    esp_idx = int(data["especialidad_idx"])

    ok, msg = matriz_camas.liberar_cama(piso, esp_idx)
    if not ok:
        return jsonify({"ok": False, "mensaje": msg}), 400

    db.actualizar_cama(piso, esp_idx, None)
    return jsonify({"ok": True, "mensaje": msg})


# --- MÓDULO 3: COLAS Y COLA CIRCULAR ---
@app.route("/api/colas", methods=["GET"])
def obtener_colas():
    return jsonify(
        {
            "consulta_externa": {
                "tamano": cola_consulta.tamano,
                "elementos": cola_consulta.obtener_lista(),
            },
            "emergencias": cola_emergencias.obtener_estado(),
        }
    )


@app.route("/api/colas/consulta/encolar", methods=["POST"])
def encolar_consulta():
    id_exp = int(request.get_json()["id_expediente"])
    pac = abb.buscar_objeto(id_exp)
    if pac is None:
        return jsonify({"ok": False, "mensaje": "Paciente no encontrado."}), 404
    if pac.estado != "Activo":
        return jsonify({"ok": False, "mensaje": "No se puede asignar turno a un expediente cerrado."}), 400

    ok, msg = cola_consulta.encolar(pac)
    return jsonify({"ok": ok, "mensaje": msg}), (200 if ok else 400)


@app.route("/api/colas/consulta/atender", methods=["POST"])
def atender_consulta():
    atendido = cola_consulta.desencolar()
    if atendido is None:
        return jsonify({"ok": False, "mensaje": "La cola de consulta externa está vacía."}), 400
    return jsonify(
        {
            "ok": True,
            "mensaje": f"Atendido en Consulta Externa: {atendido.nombre} (#{atendido.id_expediente}).",
            "paciente": atendido.to_dict(),
        }
    )


@app.route("/api/colas/emergencias/encolar", methods=["POST"])
def encolar_emergencias():
    id_exp = int(request.get_json()["id_expediente"])
    pac = abb.buscar_objeto(id_exp)
    if pac is None:
        return jsonify({"ok": False, "mensaje": "Paciente no encontrado."}), 404
    if pac.estado != "Activo":
        return jsonify({"ok": False, "mensaje": "No se puede ingresar a emergencias a un expediente cerrado."}), 400

    ok, msg = cola_emergencias.encolar(pac)
    return jsonify({"ok": ok, "mensaje": msg}), (200 if ok else 400)


@app.route("/api/colas/emergencias/atender", methods=["POST"])
def atender_emergencias():
    atendido = cola_emergencias.desencolar()
    if atendido is None:
        return jsonify({"ok": False, "mensaje": "La sala de emergencias está vacía."}), 400
    return jsonify(
        {
            "ok": True,
            "mensaje": f"Atendido en Emergencias: {atendido.nombre} (#{atendido.id_expediente}).",
            "paciente": atendido.to_dict(),
        }
    )


# --- MÓDULO 4: PILA LIFO Y RECURSIÓN ---
@app.route("/api/pila", methods=["GET"])
def obtener_pila():
    return jsonify(
        {
            "tamano": pila_historial.tamano,
            "elementos": pila_historial.obtener_lista(),
        }
    )


@app.route("/api/pila/apilar", methods=["POST"])
def apilar_accion():
    data = request.get_json()
    id_exp = int(data["id_expediente"])
    tipo = str(data["tipo"]).strip()
    descripcion = str(data["descripcion"]).strip()

    pac = abb.buscar_objeto(id_exp)
    if pac is None:
        return jsonify({"ok": False, "mensaje": "Paciente no encontrado."}), 404
    if pac.estado != "Activo":
        return jsonify({"ok": False, "mensaje": "No se pueden registrar acciones en un expediente cerrado."}), 400
    if not descripcion:
        return jsonify({"ok": False, "mensaje": "La descripción es obligatoria."}), 400

    accion = AccionMedica(
        id_expediente=id_exp,
        tipo=tipo,
        descripcion=descripcion,
        fecha_hora=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )
    accion.id_accion = db.guardar_accion(accion)
    pila_historial.apilar(accion)
    return jsonify({"ok": True, "mensaje": "Acción registrada en la cima de la pila."})


@app.route("/api/pila/deshacer", methods=["POST"])
def deshacer_accion():
    eliminada = pila_historial.desapilar()
    if eliminada is None:
        return jsonify({"ok": False, "mensaje": "La pila está vacía, no hay acciones para deshacer."}), 400
    if eliminada.id_accion is not None:
        db.desactivar_accion(eliminada.id_accion)
    return jsonify(
        {
            "ok": True,
            "mensaje": f"Deshecha acción [{eliminada.tipo}]: {eliminada.descripcion}",
            "accion": eliminada.to_dict(),
        }
    )


@app.route("/api/recursion/dosis", methods=["POST"])
def calcular_dosis():
    data = request.get_json()
    dosis_inicial = float(data["dosis_inicial"])
    dias = int(data["dias"])
    ajuste = float(data.get("ajuste_porcentaje", 0))

    if dosis_inicial <= 0 or dias < 1 or dias > 30:
        return jsonify({"ok": False, "mensaje": "Ingresa dosis > 0 y días entre 1 y 30."}), 400

    resultado = calculadora_dosis.calcular_dosis_acumulada(dosis_inicial, dias, ajuste)
    return jsonify({"ok": True, **resultado})


# --- MÓDULO 5: ÁRBOL BINARIO DE BÚSQUEDA (ABB) ---
@app.route("/api/abb", methods=["GET"])
def obtener_abb():
    return jsonify(
        {
            "total_nodos": abb.total_nodos,
            "arbol": abb.obtener_estructura_visual(),
            "inorden": [p["id_expediente"] for p in abb.recorrido_inorden()],
            "preorden": abb.recorrido_preorden(),
            "postorden": abb.recorrido_postorden(),
        }
    )


@app.route("/api/abb/buscar/<int:id_expediente>", methods=["GET"])
def buscar_en_abb(id_expediente):
    return jsonify(abb.buscar(id_expediente))


# --- MÓDULO 6: ORDENAMIENTO Y BÚSQUEDA EN CSV ---
@app.route("/api/ordenamiento", methods=["POST"])
def ejecutar_ordenamiento():
    data = request.get_json()
    algoritmo = data.get("algoritmo", "insercion")
    criterio = data.get("criterio", "gravedad")
    descendente = data.get("orden", "desc") == "desc"

    pacientes = abb.obtener_todos()
    if algoritmo == "seleccion":
        res = gestor_ord_csv.ordenar_seleccion(pacientes, criterio, descendente)
    else:
        res = gestor_ord_csv.ordenar_insercion(pacientes, criterio, descendente)
    return jsonify(res)


@app.route("/api/csv/exportar", methods=["POST"])
def exportar_csv():
    res = gestor_ord_csv.exportar_historial_cerrado_csv(
        abb.obtener_todos(), CSV_HISTORIAL_PATH
    )
    return jsonify({"ok": True, **res})


@app.route("/api/csv/buscar/<int:id_expediente>", methods=["GET"])
def buscar_en_csv(id_expediente):
    return jsonify(gestor_ord_csv.busqueda_binaria_csv(CSV_HISTORIAL_PATH, id_expediente))


def abrir_navegador():
    webbrowser.open("http://127.0.0.1:5000")


inicializar_sistema()

if __name__ == "__main__":
    threading.Timer(1.2, abrir_navegador).start()
    app.run(debug=False, port=5000)
