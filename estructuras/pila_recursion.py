class NodoPila:
    def __init__(self, dato):
        self.dato = dato
        self.siguiente = None


# Pila LIFO para historial clínico y función Deshacer
class PilaHistorial:
    def __init__(self):
        self.cima = None
        self.tamano = 0

    def esta_vacia(self):
        return self.cima is None

    def apilar(self, accion):
        nuevo = NodoPila(accion)
        nuevo.siguiente = self.cima
        self.cima = nuevo
        self.tamano += 1

    def desapilar(self):
        if self.esta_vacia():
            return None
        eliminada = self.cima.dato
        self.cima = self.cima.siguiente
        self.tamano -= 1
        return eliminada

    def ver_cima(self):
        return None if self.esta_vacia() else self.cima.dato

    def obtener_lista(self):
        elementos = []
        actual = self.cima
        nivel = self.tamano
        while actual is not None:
            item = actual.dato.to_dict()
            item["nivel_pila"] = nivel
            item["es_cima"] = actual is self.cima
            elementos.append(item)
            actual = actual.siguiente
            nivel -= 1
        return elementos


# Cálculo recursivo de dosis acumuladas con traza de llamadas
class CalculadoraDosisRecursiva:
    def calcular_dosis_acumulada(self, dosis_inicial, dias, ajuste_porcentaje=0.0):
        trazas = []
        total = self._recursivo(
            dosis_inicial, dias, ajuste_porcentaje, 1, trazas
        )
        return {
            "dosis_inicial": dosis_inicial,
            "dias": dias,
            "ajuste_porcentaje": ajuste_porcentaje,
            "dosis_total_mg": round(total, 2),
            "trazas": trazas,
        }

    def _recursivo(self, dosis_actual, dias_restantes, ajuste_pct, dia_num, trazas):
        dosis_actual = round(dosis_actual, 2)
        trazas.append(
            {
                "fase": "llamada",
                "dia": dia_num,
                "dosis_dia": dosis_actual,
                "detalle": f"Llamada Día {dia_num}: dosis = {dosis_actual} mg (quedan {dias_restantes} días)",
            }
        )

        if dias_restantes <= 1:
            trazas.append(
                {
                    "fase": "caso_base",
                    "dia": dia_num,
                    "acumulado": dosis_actual,
                    "detalle": f"Caso Base alcanzado en Día {dia_num}: retorna {dosis_actual} mg",
                }
            )
            return dosis_actual

        siguiente_dosis = dosis_actual * (1 + (ajuste_pct / 100.0))
        subtotal = self._recursivo(
            siguiente_dosis, dias_restantes - 1, ajuste_pct, dia_num + 1, trazas
        )
        acumulado = round(dosis_actual + subtotal, 2)

        trazas.append(
            {
                "fase": "retorno",
                "dia": dia_num,
                "acumulado": acumulado,
                "detalle": f"Retorno Día {dia_num}: {dosis_actual} + {round(subtotal, 2)} = {acumulado} mg",
            }
        )
        return acumulado