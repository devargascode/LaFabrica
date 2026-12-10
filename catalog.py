"""Catálogo editorial. Un campo contiene clave, etiqueta, valor inicial y límites."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Tool:
    slug: str
    title: str
    question: str
    description: str
    fields: tuple

def field(key, label, value, minimum=0, maximum=1000000000, step="any"):
    return key, label, value, minimum, maximum, step

costs = (
    field("materials", "Ingredientes y envases", 180),
    field("hours", "Horas de trabajo", 2),
    field("rate", "Coste por hora", 60),
    field("extra", "Otros gastos del pedido", 20),
    field("margin", "Margen deseado (%)", 25, 0, 99.99),
)
tools = {
    "precio": Tool("precio-por-pedido", "Precio por pedido", "¿Cuánto cobrar por un pedido?",
        "Suma tus gastos y el tiempo de trabajo. El margen se calcula sobre el precio final.",
        costs + (field("units", "Unidades del pedido", 24, 1, 100000, "1"),)),
    "molde": Tool("convertir-moldes", "Conversión de moldes", "¿Cómo ajustar una receta a otro molde?",
        "Para moldes redondos de paredes rectas. Ajusta cada ingrediente en proporción al volumen de masa.",
        (field("old", "Diámetro original (cm)", 18, 0.1, 200),
         field("new", "Diámetro nuevo (cm)", 24, 0.1, 200),
         field("h1", "Altura original de masa (cm)", 5, 0.1, 100),
         field("h2", "Altura deseada de masa (cm)", 5, 0.1, 100),
         field("grams", "Cantidad original del ingrediente (g)", 200, 0.1))),
    "porciones": Tool("calcular-porciones", "Porciones de tarta", "¿Cuántas porciones salen de un molde?",
        "Estima raciones de igual altura a partir del área de un molde redondo. El corte real puede variar.",
        (field("diam", "Diámetro del molde (cm)", 24, 1, 200),
         field("area", "Área por ración (cm²)", 20, 1, 1000))),
    "mesa": Tool("cotizar-mesa-de-postres", "Mesa de postres", "¿Cómo cotizar una mesa de postres?",
        "Calcula las piezas necesarias y un presupuesto para imprimir. Introduce el coste medio de una pieza.",
        (field("people", "Invitados", 50, 1, 100000, "1"), field("each", "Piezas por invitado", 3, 1, 100, "1"),
         field("piece", "Coste de ingredientes por pieza", 6), *costs[1:])),
}
markets = {"mx": ("México", "MXN"), "co": ("Colombia", "COP")}
colombia_examples = {"materials": 38000, "rate": 14000, "extra": 4800, "piece": 1250}
