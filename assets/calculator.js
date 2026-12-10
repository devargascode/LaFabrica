const form = document.querySelector("form");
const result = document.querySelector("#result");
const { kind, currency, locale } = form.dataset;
const number = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 });
const money = new Intl.NumberFormat(locale, { style: "currency", currency, currencyDisplay: "code" });
function calculate(v) {
  if (kind === "molde") {
    const factor = (v.new / v.old) ** 2 * v.h2 / v.h1;
    return [["Cantidad ajustada", number.format(v.grams * factor) + " g"], ["Multiplica cada ingrediente por", number.format(factor)]];
  }
  if (kind === "porciones") {
    return [["Porciones aproximadas", number.format(Math.floor(Math.PI * (v.diam / 2) ** 2 / v.area))]];
  }
  const units = kind === "mesa" ? v.people * v.each : v.units;
  const materials = kind === "mesa" ? units * v.piece : v.materials;
  const cost = materials + v.hours * v.rate + v.extra;
  const price = cost / (1 - v.margin / 100);
  const rows = [["Precio del pedido", money.format(price)], ["Coste total", money.format(cost)], ["Precio por pieza", money.format(price / units)]];
  if (kind === "mesa") rows.push(["Piezas necesarias", number.format(units)]);
  return rows;
}
function render() {
  result.replaceChildren();
  if (!form.checkValidity()) {
    result.textContent = "Revisa las cantidades para calcular el resultado.";
    return;
  }
  const values = Object.fromEntries([...new FormData(form)].map(([k, v]) => [k, Number(v)]));
  for (const [label, value] of calculate(values)) {
    const row = document.createElement("div");
    const amount = document.createElement("strong");
    amount.textContent = value;
    row.append(label, amount);
    result.append(row);
  }
}
form.addEventListener("input", render);
form.addEventListener("submit", event => { event.preventDefault(); render(); });
document.querySelector("#print")?.addEventListener("click", () => { if (form.reportValidity()) window.print(); });
render();
