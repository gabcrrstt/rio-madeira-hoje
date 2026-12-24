"use strict";
const NS = "http://www.w3.org/2000/svg";
const $ = (id) => document.getElementById(id);
const m = (cm) => (cm / 100).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const cmTxt = (cm) => Math.round(cm).toLocaleString("pt-BR");
const COLORS = { atencao: "#f5c069", alerta: "#fb8c7a", inundacao: "#fb8c7a" };
const el = (name, attrs = {}, text) => {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
};
const fmtDT = (iso) => {
  const d = new Date(iso);
  return d.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", timeZone: "America/Porto_Velho" });
};
const fmtDay = (iso) => {
  const [y, mo, d] = iso.slice(0, 10).split("-");
  return `${d}/${mo}`;
};
const row = (cells, tag = "td") => {
  const tr = document.createElement("tr");
  cells.forEach((c, i) => {
    const td = document.createElement(tag);
    if (typeof c === "object" && c !== null) { td.textContent = c.t; if (c.cls) td.className = c.cls; }
    else { td.textContent = c; if (i > 0 && tag === "td") td.className = "num"; }
    tr.appendChild(td);
  });
  return tr;
};

function hero(d) {
  const u = d.ultima_medicao, s = d.situacao;
  const label = { normal: "Normal", atencao: "Atenção", alerta: "Alerta" }[s.nivel];
  const arrow = { subindo: "↑ subindo", descendo: "↓ descendo", "estável": "→ estável" }[u.tendencia];
  const ageH = (Date.now() - new Date(u.instante).getTime()) / 36e5;
  const sign = u.var_24h_cm > 0 ? "+" : "";
  const warn = ageH > 12 || Object.keys(d.erros_de_coleta || {}).length
    ? `<p class="warn">Atenção: a última leitura tem ${Math.round(ageH)} h. Mostrando o último dado bom; a fonte pode estar fora do ar.</p>` : "";
  $("hero").innerHTML = `
    <span class="badge ${s.nivel}">${label}</span>
    <div class="level">${m(u.cota_cm)}<small> m</small></div>
    <p>${s.texto} Nível ${arrow} (${sign}${u.var_24h_cm} cm em 24 h).</p>
    <p class="meta">Leitura de ${fmtDT(u.instante)} (hora de Porto Velho). Site atualizado em ${fmtDT(d.gerado_em)}.</p>
    ${warn}`;
}

function ruler(d) {
  const W = 360, H = 150, L = 10, R = 10, MAX = 2000, Y = 74;
  const x = (cm) => L + (cm / MAX) * (W - L - R);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}` });
  svg.appendChild(el("rect", { x: L, y: Y - 5, width: W - L - R, height: 10, rx: 5, fill: "#1c2540" }));
  const cur = d.ultima_medicao.cota_cm;
  svg.appendChild(el("rect", { x: L, y: Y - 5, width: x(cur) - L, height: 10, rx: 5, fill: "#2dd4bf" }));
  const names = { min2024: "mín. 2024", min2023: "mín. 2023", cheia2014: "cheia 2014", atencao: "atenção", alerta: "alerta", inundacao: "inundação" };
  const marks = [
    ...d.referencias.map((r, i) => ({ cm: r.cota_cm, id: r.id, color: "#a78bfa", up: false, row: r.id === "min2023" ? 1 : 0 })),
    ...d.cotas_oficiais.map((t) => ({ cm: t.cota_cm, id: t.id, color: COLORS[t.id], up: true, row: t.id === "alerta" ? 1 : 0 })),
  ];
  marks.forEach((k) => {
    const px = x(k.cm), dy = k.row * 26;
    const y1 = k.up ? Y - 5 : Y + 5, y2 = k.up ? Y - 14 - dy : Y + 14 + dy;
    svg.appendChild(el("line", { x1: px, x2: px, y1, y2, stroke: k.color, "stroke-width": 1.5 }));
    const anchor = { atencao: "end", inundacao: "start" }[k.id] || (px > W - 70 ? "end" : px < 70 ? "start" : "middle");
    const ty = k.up ? y2 - 16 : y2 + 12;
    svg.appendChild(el("text", { x: px, y: ty, fill: k.color, "font-size": 11, "text-anchor": anchor }, names[k.id]));
    svg.appendChild(el("text", { x: px, y: ty + 11, fill: "#8f9ab8", "font-size": 10, "text-anchor": anchor }, m(k.cm) + " m"));
  });
  const px = x(cur);
  svg.appendChild(el("circle", { cx: px, cy: Y, r: 8, fill: "#070b16", stroke: "#e6eaf5", "stroke-width": 2 }));
  svg.appendChild(el("text", { x: px, y: Y + 26, fill: "#e6eaf5", "font-size": 12, "text-anchor": "middle", "font-weight": "bold" }, "hoje " + m(cur) + " m"));
  $("ruler").appendChild(svg);
  const ul = $("refs");
  d.referencias.forEach((r) => {
    const li = document.createElement("li");
    li.innerHTML = `${r.rotulo}: <b>${m(r.cota_cm)} m</b> · <a href="${r.fonte}">${r.fonte_nome}</a>`;
    ul.appendChild(li);
  });
}

function chart(d) {
  const W = 360, H = 260, L = 34, R = 8, T = 12, B = 24, DAYS = 60;
  const hist = d.serie.datas.map((t, i) => ({ t: new Date(t.length > 10 ? t : t + "T12:00:00-04:00").getTime(), v: d.serie.cota_cm[i] })).filter((p) => p.v !== null).slice(-DAYS);
  const last = hist[hist.length - 1];
  const fc = d.previsao.map((f) => ({ t: last.t + f.h * 864e5, v: f.cota_cm, mae: f.mae_cm }));
  const all = [...hist.map((p) => p.v), ...fc.flatMap((p) => [p.v - p.mae, p.v + p.mae])];
  let lo = Math.max(0, Math.floor((Math.min(...all) - 40) / 100) * 100);
  let hi = Math.ceil((Math.max(...all) + 40) / 100) * 100;
  const t0 = hist[0].t, t1 = fc[fc.length - 1].t;
  const x = (t) => L + ((t - t0) / (t1 - t0)) * (W - L - R);
  const y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}` });
  for (let v = lo; v <= hi; v += 100) {
    svg.appendChild(el("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: "#1c2540" }));
    svg.appendChild(el("text", { x: L - 6, y: y(v) + 4, fill: "#8f9ab8", "font-size": 10, "text-anchor": "end" }, (v / 100) + " m"));
  }
  const ticks = 5;
  for (let i = 0; i <= ticks; i++) {
    const t = t0 + ((t1 - t0) * i) / ticks;
    svg.appendChild(el("text", { x: x(t), y: H - 8, fill: "#8f9ab8", "font-size": 10, "text-anchor": i === 0 ? "start" : i === ticks ? "end" : "middle" }, fmtDay(new Date(t).toISOString())));
  }
  d.cotas_oficiais.forEach((th) => {
    if (th.cota_cm >= lo && th.cota_cm <= hi) {
      svg.appendChild(el("line", { x1: L, x2: W - R, y1: y(th.cota_cm), y2: y(th.cota_cm), stroke: COLORS[th.id], "stroke-dasharray": "5 4" }));
      svg.appendChild(el("text", { x: W - R, y: y(th.cota_cm) - 4, fill: COLORS[th.id], "font-size": 10, "text-anchor": "end" }, th.rotulo));
    }
  });
  const band = [...fc.map((p) => [x(p.t), y(p.v + p.mae)]), ...[...fc].reverse().map((p) => [x(p.t), y(p.v - p.mae)])];
  svg.appendChild(el("polygon", { points: band.map((p) => p.join(",")).join(" "), fill: "#a78bfa", opacity: 0.18 }));
  svg.appendChild(el("polyline", { points: hist.map((p) => `${x(p.t)},${y(p.v)}`).join(" "), fill: "none", stroke: "#2dd4bf", "stroke-width": 2.5 }));
  svg.appendChild(el("polyline", { points: [last, ...fc].map((p) => `${x(p.t)},${y(p.v)}`).join(" "), fill: "none", stroke: "#a78bfa", "stroke-width": 2.5, "stroke-dasharray": "6 4" }));
  svg.appendChild(el("circle", { cx: x(last.t), cy: y(last.v), r: 4, fill: "#e6eaf5" }));
  $("chart").appendChild(svg);
  const a = d.avaliacao;
  $("chart-note").textContent = `Linha verde: cota diária dos últimos ${hist.length} dias (histórico guardado: ${a.dias_de_historico} dias, desde ${fmtDay(a.primeiro_dia)}). Tracejado roxo: previsão; faixa: ± erro típico de cada dia. Cotas acima de ${hi / 100} m ficam fora do gráfico (veja a régua).`;
}

function tables(d) {
  const fc = $("forecast");
  fc.appendChild(row(["Dia", "Cota (m)", "± erro (cm)", "Método"], "th"));
  d.previsao.forEach((f) => fc.appendChild(row([`+${f.h} d · ${fmtDay(f.data)}`, m(f.cota_cm), "± " + Math.round(f.mae_cm), f.fonte])));
  const up = $("upstream");
  up.appendChild(row(["Estação", "Cota (m)", "Var. 3 d (cm)"], "th"));
  d.montante.forEach((s) => up.appendChild(row([`${s.nome} (${s.rio})`, m(s.cota_cm), (s.var_3d_cm > 0 ? "+" : "") + s.var_3d_cm])));
  const ev = $("eval");
  ev.appendChild(row(["Horizonte", "Erro modelo (cm)", "Erro persistência (cm)", "Testes"], "th"));
  d.avaliacao.horizontes.forEach((b) => {
    const win = b.mae_modelo !== null && b.mae_modelo < b.mae_persistencia;
    ev.appendChild(row([`${b.h} d`, { t: b.mae_modelo ?? "–", cls: "num " + (win ? "good" : "bad") }, { t: b.mae_persistencia ?? "–", cls: "num" }, b.n]));
  });
  const a = d.avaliacao;
  const wins = a.horizontes.filter((b) => b.mae_modelo !== null && b.mae_modelo < b.mae_persistencia).map((b) => b.h);
  $("eval-text").textContent = `Regressão ridge sobre as cotas recentes de Porto Velho e das estações a montante. Persistência = dizer que o rio ficará como está hoje. O modelo vence a persistência em ${wins.length ? wins.map((h) => h + " d").join(", ") : "nenhum horizonte"}; nos outros a previsão publicada é a própria persistência.`;
  $("eval-note").textContent = `Teste: ${a.metodo}. Só há ${a.dias_de_historico} dias de histórico (o SACE entrega cerca de 4 meses por vez e este projeto acumula o resto a cada execução), então não é uma validação em anos inteiros e não cobre uma cheia. ${a.sazonalidade ? "Sazonalidade ativa." : "Sazonalidade desligada até haver 2 anos de dados."}`;
}

fetch("data/status.json", { cache: "no-cache" })
  .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
  .then((d) => { hero(d); ruler(d); chart(d); tables(d); })
  .catch((e) => { $("hero").innerHTML = `<p class="warn">Não foi possível carregar os dados (${e.message}).</p>`; });
