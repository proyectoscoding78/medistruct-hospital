class NodoABB:
    def __init__(self, paciente):
        self.paciente = paciente
        self.izquierdo = None
        self.derecho = None


# Árbol Binario de Búsqueda indexado por id_expediente
class ArbolBinarioBusqueda:
    def __init__(self):
        self.raiz = None
        self.total_nodos = 0

    def insertar(self, paciente):
        if self.raiz is None:
            self.raiz = NodoABB(paciente)
            self.total_nodos += 1
            return True, f"Paciente {paciente.id_expediente} insertado como raíz."
        return self._insertar_recursivo(self.raiz, paciente)

    def _insertar_recursivo(self, actual, paciente):
        if paciente.id_expediente == actual.paciente.id_expediente:
            return False, f"El expediente {paciente.id_expediente} ya existe en el ABB."
        if paciente.id_expediente < actual.paciente.id_expediente:
            if actual.izquierdo is None:
                actual.izquierdo = NodoABB(paciente)
                self.total_nodos += 1
                return True, f"Paciente {paciente.id_expediente} insertado a la izquierda de {actual.paciente.id_expediente}."
            return self._insertar_recursivo(actual.izquierdo, paciente)
        else:
            if actual.derecho is None:
                actual.derecho = NodoABB(paciente)
                self.total_nodos += 1
                return True, f"Paciente {paciente.id_expediente} insertado a la derecha de {actual.paciente.id_expediente}."
            return self._insertar_recursivo(actual.derecho, paciente)

    def buscar(self, id_expediente):
        actual = self.raiz
        ruta = []
        comparaciones = 0

        while actual is not None:
            comparaciones += 1
            id_actual = actual.paciente.id_expediente
            if id_expediente == id_actual:
                ruta.append(
                    {
                        "id_expediente": id_actual,
                        "nombre": actual.paciente.nombre,
                        "decision": "Encontrado",
                    }
                )
                return {
                    "encontrado": True,
                    "comparaciones": comparaciones,
                    "ruta": ruta,
                    "paciente": actual.paciente.to_dict(),
                }
            elif id_expediente < id_actual:
                ruta.append(
                    {
                        "id_expediente": id_actual,
                        "nombre": actual.paciente.nombre,
                        "decision": f"{id_expediente} < {id_actual} → Izquierda",
                    }
                )
                actual = actual.izquierdo
            else:
                ruta.append(
                    {
                        "id_expediente": id_actual,
                        "nombre": actual.paciente.nombre,
                        "decision": f"{id_expediente} > {id_actual} → Derecha",
                    }
                )
                actual = actual.derecho

        return {
            "encontrado": False,
            "comparaciones": comparaciones,
            "ruta": ruta,
            "paciente": None,
        }

    def buscar_objeto(self, id_expediente):
        actual = self.raiz
        while actual is not None:
            if id_expediente == actual.paciente.id_expediente:
                return actual.paciente
            if id_expediente < actual.paciente.id_expediente:
                actual = actual.izquierdo
            else:
                actual = actual.derecho
        return None

    def obtener_todos(self):
        lista = []
        self._inorden_objetos(self.raiz, lista)
        return lista

    def _inorden_objetos(self, nodo, lista):
        if nodo is not None:
            self._inorden_objetos(nodo.izquierdo, lista)
            lista.append(nodo.paciente)
            self._inorden_objetos(nodo.derecho, lista)

    def recorrido_inorden(self):
        return [p.to_dict() for p in self.obtener_todos()]

    def recorrido_preorden(self):
        resultado = []
        self._preorden(self.raiz, resultado)
        return resultado

    def _preorden(self, nodo, resultado):
        if nodo is not None:
            resultado.append(nodo.paciente.id_expediente)
            self._preorden(nodo.izquierdo, resultado)
            self._preorden(nodo.derecho, resultado)

    def recorrido_postorden(self):
        resultado = []
        self._postorden(self.raiz, resultado)
        return resultado

    def _postorden(self, nodo, resultado):
        if nodo is not None:
            self._postorden(nodo.izquierdo, resultado)
            self._postorden(nodo.derecho, resultado)
            resultado.append(nodo.paciente.id_expediente)

    def obtener_estructura_visual(self):
        return self._serializar_nodo(self.raiz)

    def _serializar_nodo(self, nodo):
        if nodo is None:
            return None
        return {
            "id_expediente": nodo.paciente.id_expediente,
            "nombre": nodo.paciente.nombre,
            "nivel_gravedad": nodo.paciente.nivel_gravedad,
            "estado": nodo.paciente.estado,
            "izquierdo": self._serializar_nodo(nodo.izquierdo),
            "derecho": self._serializar_nodo(nodo.derecho),
        }