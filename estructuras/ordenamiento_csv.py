import csv
import os


class GestorOrdenamientoYCSV:
    def _valor_clave(self, paciente, criterio):
        if criterio == "gravedad":
            return paciente.nivel_gravedad
        if criterio == "edad":
            return paciente.edad
        return paciente.id_expediente

    def _debe_ir_antes(self, val_a, val_b, descendente):
        return val_a > val_b if descendente else val_a < val_b

    # Ordenamiento por Inserción Directa (manual)
    def ordenar_insercion(self, lista_pacientes, criterio="gravedad", descendente=True):
        arr = [p for p in lista_pacientes]
        comparaciones = 0
        desplazamientos = 0
        pasos = []

        for i in range(1, len(arr)):
            clave = arr[i]
            val_clave = self._valor_clave(clave, criterio)
            j = i - 1

            while j >= 0:
                comparaciones += 1
                val_actual = self._valor_clave(arr[j], criterio)
                if self._debe_ir_antes(val_clave, val_actual, descendente):
                    arr[j + 1] = arr[j]
                    desplazamientos += 1
                    j -= 1
                else:
                    break

            arr[j + 1] = clave
            pasos.append(
                f"Iteración {i}: insertado {clave.nombre} ({criterio}={val_clave}) en posición {j + 1}."
            )

        return {
            "algoritmo": "Inserción Directa",
            "criterio": criterio,
            "orden": "Descendente" if descendente else "Ascendente",
            "comparaciones": comparaciones,
            "movimientos": desplazamientos,
            "pasos": pasos,
            "resultado": [p.to_dict() for p in arr],
        }

    # Ordenamiento por Selección Directa (manual)
    def ordenar_seleccion(self, lista_pacientes, criterio="gravedad", descendente=True):
        arr = [p for p in lista_pacientes]
        n = len(arr)
        comparaciones = 0
        intercambios = 0
        pasos = []

        for i in range(n - 1):
            idx_extremo = i
            for j in range(i + 1, n):
                comparaciones += 1
                val_j = self._valor_clave(arr[j], criterio)
                val_ext = self._valor_clave(arr[idx_extremo], criterio)
                if self._debe_ir_antes(val_j, val_ext, descendente):
                    idx_extremo = j

            if idx_extremo != i:
                arr[i], arr[idx_extremo] = arr[idx_extremo], arr[i]
                intercambios += 1
                pasos.append(
                    f"Iteración {i + 1}: intercambio posición {i} con {idx_extremo} ({arr[i].nombre})."
                )
            else:
                pasos.append(
                    f"Iteración {i + 1}: {arr[i].nombre} ya está en su posición correcta."
                )

        return {
            "algoritmo": "Selección Directa",
            "criterio": criterio,
            "orden": "Descendente" if descendente else "Ascendente",
            "comparaciones": comparaciones,
            "movimientos": intercambios,
            "pasos": pasos,
            "resultado": [p.to_dict() for p in arr],
        }

    # Exportación de historial cerrado ordenado por ID a CSV
    def exportar_historial_cerrado_csv(self, lista_pacientes, ruta_csv):
        cerrados = [p for p in lista_pacientes if p.estado == "Cerrado"]
        ordenados = self.ordenar_insercion(
            cerrados, criterio="id", descendente=False
        )["resultado"]

        os.makedirs(os.path.dirname(ruta_csv), exist_ok=True)
        with open(ruta_csv, mode="w", newline="", encoding="utf-8") as archivo:
            escritor = csv.writer(archivo)
            escritor.writerow(
                [
                    "id_expediente",
                    "nombre",
                    "edad",
                    "nivel_gravedad",
                    "diagnostico",
                    "estado",
                ]
            )
            for p in ordenados:
                escritor.writerow(
                    [
                        p["id_expediente"],
                        p["nombre"],
                        p["edad"],
                        p["nivel_gravedad"],
                        p["diagnostico"],
                        p["estado"],
                    ]
                )

        return {
            "exportados": len(ordenados),
            "ruta": ruta_csv,
            "registros": ordenados,
        }

    # Búsqueda Binaria directa sobre el archivo CSV (manual)
    def busqueda_binaria_csv(self, ruta_csv, id_objetivo):
        if not os.path.exists(ruta_csv):
            return {
                "encontrado": False,
                "mensaje": "Primero debes exportar el historial cerrado a CSV.",
                "total_registros": 0,
                "iteraciones": [],
                "paciente": None,
            }

        registros = []
        with open(ruta_csv, mode="r", newline="", encoding="utf-8") as archivo:
            lector = csv.DictReader(archivo)
            for fila in lector:
                registros.append(
                    {
                        "id_expediente": int(fila["id_expediente"]),
                        "nombre": fila["nombre"],
                        "edad": int(fila["edad"]),
                        "nivel_gravedad": int(fila["nivel_gravedad"]),
                        "diagnostico": fila["diagnostico"],
                        "estado": fila["estado"],
                    }
                )

        inicio = 0
        fin = len(registros) - 1
        iteraciones = []
        paso = 0

        while inicio <= fin:
            paso += 1
            medio = (inicio + fin) // 2
            id_medio = registros[medio]["id_expediente"]

            if id_medio == id_objetivo:
                iteraciones.append(
                    {
                        "paso": paso,
                        "inicio": inicio,
                        "medio": medio,
                        "fin": fin,
                        "id_medio": id_medio,
                        "nombre_medio": registros[medio]["nombre"],
                        "decision": "Encontrado en índice medio",
                    }
                )
                return {
                    "encontrado": True,
                    "mensaje": f"Expediente {id_objetivo} encontrado en {paso} iteración(es).",
                    "total_registros": len(registros),
                    "iteraciones": iteraciones,
                    "paciente": registros[medio],
                }
            elif id_objetivo < id_medio:
                iteraciones.append(
                    {
                        "paso": paso,
                        "inicio": inicio,
                        "medio": medio,
                        "fin": fin,
                        "id_medio": id_medio,
                        "nombre_medio": registros[medio]["nombre"],
                        "decision": f"{id_objetivo} < {id_medio} → fin = {medio - 1}",
                    }
                )
                fin = medio - 1
            else:
                iteraciones.append(
                    {
                        "paso": paso,
                        "inicio": inicio,
                        "medio": medio,
                        "fin": fin,
                        "id_medio": id_medio,
                        "nombre_medio": registros[medio]["nombre"],
                        "decision": f"{id_objetivo} > {id_medio} → inicio = {medio + 1}",
                    }
                )
                inicio = medio + 1

        return {
            "encontrado": False,
            "mensaje": f"Expediente {id_objetivo} no encontrado en el archivo CSV.",
            "total_registros": len(registros),
            "iteraciones": iteraciones,
            "paciente": None,
        }