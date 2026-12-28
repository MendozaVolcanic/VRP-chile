// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: pone sobre una foto satelital las mismas pasadas que ya muestra el gráfico de la tarjeta.
//
// POR QUÉ (S244, maqueta y fondo de mapa aprobados por Nicolás el 2026-12-27). El gráfico dice cuánto calor y cuándo, no
// dónde: un foco que se mueve dentro de la cumbre, o dos focos a la vez, se ven iguales. El mapa responde eso sin abrir
// volcán por volcán.
// CUIDADOS:
//   - La posición de una pasada es el centro de un grupo de píxeles de 375 m a 1 km: el calor puede estar en cualquier parte
//     de ese terreno. Por eso la máxima y la última llevan recuadros con el terreno de cada píxel alertado, a escala. La
//     serie larga no guarda los píxeles: ahí va uno solo, y el globo dice cuántos eran.
//   - Las distancias se miden desde la cruz, que es el punto de final_hotspot_dist_km (el cráter en los 11, las coordenadas
//     del volcán en los preliminares; en Nevados de Chillán, el Nicanor: `crater_activo` de volcanes.js, S246). El globo dice la distancia publicada, la misma del gráfico.
//   - El fondo es una foto de archivo, no de esa noche, y puede no llegar: el mapa se lee igual sin ella.
//   - Son imágenes sueltas con carga diferida y no 53 mapas Leaflet: sólo se bajan las tarjetas que se miran.
// Prueba: tests/test_mapa_mosaico_s244.py
(function (raiz) {
  "use strict";
  const KM_LAT = 110.95, KM_LON = 111.32, RAD = Math.PI / 180, MEDIO_KM = 1, MEDIO_MIN = 0.25, MEDIO_MAX = 45;   // medio alto mínimo del encuadre solo, y límites de los botones
  const PIXEL_KM = { "VIIRS 375": 0.375, "VIIRS 750": 0.75, "MODIS": 1 };
  const FONDO = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/";   // el de la página del volcán
  const CREDITO = 'Fondo: Powered by <a href="https://www.esri.com" target="_blank" rel="noopener">Esri</a> | Sources: Esri, Vantor, Earthstar Geographics, and the GIS User Community';
  const AZUL = "#58a6ff", NARANJA = "#f0883e";   // los de los rótulos del gráfico

  function centro(v) {
    const n = x => x != null && Number.isFinite(Number(x));
    if (v.crater_activo) return [v.crater_activo.lat, v.crater_activo.lon];   // S246: la cruz, donde se mide la distancia
    return n(v.vent_lat) && n(v.vent_lon) && v.fuente !== "sombra_34" ? [Number(v.vent_lat), Number(v.vent_lon)] : [Number(v.lat), Number(v.lon)];
  }

  // Posición de una pasada en km al este y al norte de la cruz; null si el record no la trae. La serie larga no lleva
  // final_hotspot_lat: ahí sirve el centroide del cúmulo, que en la vía es el mismo punto (medido: 0 excepciones en los 11).
  function lugar(rec, c) {
    const pc = (rec && rec.primary_cluster) || {}, hay = rec && rec.final_hotspot_lat != null && rec.final_hotspot_lon != null;
    const lat = hay ? rec.final_hotspot_lat : pc.centroid_lat, lon = hay ? rec.final_hotspot_lon : pc.centroid_lon;
    if (lat == null || lon == null || !Number.isFinite(+lat) || !Number.isFinite(+lon)) return null;
    const e = (lon - c[1]) * KM_LON * Math.cos(c[0] * RAD), n = (lat - c[0]) * KM_LAT;
    return { e, n, km: Math.hypot(e, n) };
  }

  // Medio alto del mapa en km: el mínimo, o lo que haga falta para que entren (con aire para los rótulos de arriba).
  // S246 (aprobado por Nicolás el 2026-12-28): 9 de cada 10 pasadas, y todas si son 10 o menos. POR QUÉ: una sola a 10 km alejaba el
  // mapa entero (Tupungatito) y no se veía dónde se concentra el calor. Lo que queda afuera se dice en el mapa.
  function medioAlto(puntos, w, h) {
    const l = puntos.map(p => Math.max(p.n > 0 ? p.n * 1.45 : -p.n * 1.15, Math.abs(p.e) * 1.12 * h / w)).sort((a, b) => a - b);
    return l.length ? Math.max(MEDIO_KM, l[Math.ceil(0.9 * (l.length - 1))]) : MEDIO_KM;
  }

  // Encuadre que dejó una persona en este volcán: {m: medio alto, e, n: centro en km desde la cruz}; null si no hay o no sirve.
  function vistaValida(x) {
    if (!x || ![x.m, x.e, x.n].every(Number.isFinite) || Math.abs(x.e) > 60 || Math.abs(x.n) > 60) return null;
    return { m: Math.min(MEDIO_MAX, Math.max(MEDIO_MIN, x.m)), e: x.e, n: x.n };
  }

  // Imágenes del fondo que cubren el mapa: [{url, x, y, w, h}] en píxeles, con el nivel de detalle que toca a la pantalla.
  function fondo(c, medio, w, h) {
    const k = h / 2 / medio, mpp = 1000 / k;
    const z = Math.max(8, Math.min(16, Math.ceil(Math.log2(156543.034 * Math.cos(c[0] * RAD) / (mpp * 1.25)))));
    const N = Math.pow(2, z), xDe = lon => (lon + 180) / 360 * N;
    const yDe = lat => (1 - Math.log(Math.tan(lat * RAD) + 1 / Math.cos(lat * RAD)) / Math.PI) / 2 * N;
    const lonDe = x => x / N * 360 - 180, latDe = y => Math.atan(Math.sinh(Math.PI * (1 - 2 * y / N))) / RAD;
    const kx = KM_LON * Math.cos(c[0] * RAD) * k, ky = KM_LAT * k, X = lon => w / 2 + (lon - c[1]) * kx, Y = lat => h / 2 - (lat - c[0]) * ky;
    const x0 = Math.floor(xDe(c[1] - w / 2 / kx)), x1 = Math.floor(xDe(c[1] + w / 2 / kx)), y0 = Math.floor(yDe(c[0] + h / 2 / ky)), y1 = Math.floor(yDe(c[0] - h / 2 / ky));
    const out = [];
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      const a = X(lonDe(x)), b = Y(latDe(y));
      out.push({ url: FONDO + z + "/" + y + "/" + x, x: a, y: b, w: X(lonDe(x + 1)) - a, h: Y(latDe(y + 1)) - b });
    }
    return out;
  }

  const esc = t => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");   // «<0,01» es un valor posible
  const num = x => x.toFixed(1), coma = x => x.toFixed(1).replace(".", ",");
  function forma(fam, x, y, r, resto) {
    if (fam === "VIIRS 375") return '<rect x="' + num(x - r) + '" y="' + num(y - r) + '" width="' + 2 * r + '" height="' + 2 * r + '" ' + resto + "/>";
    if (fam === "VIIRS 750") return '<circle cx="' + num(x) + '" cy="' + num(y) + '" r="' + r * 1.1 + '" ' + resto + "/>";
    return '<path d="M' + num(x) + " " + num(y - r * 1.3) + "L" + num(x + r * 1.25) + " " + num(y + r) + "H" + num(x - r * 1.25) + 'Z" ' + resto + "/>";
  }

  // Qué se dibuja: {puntos, sinLugar, max, ult, medio}. `max` y `ult` son las del gráfico (TarjetaGrafico.maximaYUltima).
  function armar(pasadas, v, w, h, TG, vista) {
    const c = centro(v), puntos = [];
    for (const p of pasadas || []) { const l = lugar(p.rec, c); if (l) puntos.push(Object.assign({ p, fam: TG.familiaDe(p) }, l)); }
    // La máxima y la última son las de TODAS las pasadas: si una no trae posición no se marca otra en su lugar.
    const m = TG.maximaYUltima(pasadas || []), de = p => puntos.find(q => q.p === p) || null;
    return { c, puntos, sinLugar: (pasadas || []).length - puntos.length, unica: !!m && m.max === m.ult, max: m ? de(m.max) : null, ult: m ? de(m.ult) : null, medio: vista ? vista.m : medioAlto(puntos, w, h), e: vista ? vista.e : 0, n: vista ? vista.n : 0 };
  }

  // Terreno de la pasada: el lugar de cada píxel alertado (su potencia es la suma de todos), o el centro si no vienen.
  function pixeles(q, c) {
    const l = ((q.p.rec && q.p.rec.anomaly_pixels) || []).map(x => lugar({ final_hotspot_lat: x.lat, final_hotspot_lon: x.lon }, c)).filter(Boolean);
    return l.length ? l : [q];
  }
  // {grupo, aparte}: el punto es el centro del grupo principal; la potencia suma también los píxeles que quedaron aparte.
  function cuantosPixeles(rec) {
    const n = Number(rec && rec.n_anomalous_pixels) || 0, pc = Number(rec && rec.primary_cluster && rec.primary_cluster.n_pixels) || 0;
    const grupo = pc > 0 ? pc : Math.max(1, n);
    return { grupo, aparte: Math.max(0, n - grupo) };
  }

  function svg(A, w, h, o) {
    const k = h / 2 / A.medio, cx = w / 2 - (A.e || 0) * k, cy = h / 2 + (A.n || 0) * k, X = q => cx + q.e * k, Y = q => cy - q.n * k, TG = o.TG;   // (cx, cy): la cruz
    const lejos = A.medio + Math.hypot(A.e || 0, A.n || 0), paso = A.medio > 12 ? 5 : A.medio > 4 ? 2 : A.medio > 1.3 ? 1 : 0.5, regla = [1, 0.5, 0.2, 0.1].find(x => x * k < w / 3) || 0.1, cifra = x => String(x).replace(".", ",");
    let s = "";
    for (let r = paso === 0.5 ? 0.5 : 1; r <= Math.min(lejos, 40); r += paso)
      s += '<circle class="mm-anillo" cx="' + cx + '" cy="' + cy + '" r="' + num(r * k) + '"/><text class="mm-txt" x="' + num(cx + r * k * 0.707 + 3) + '" y="' + num(cy + r * k * 0.707 + 10) + '">' + cifra(r) + " km</text>";
    const marcas = (A.unica ? [[A.max, "MÁX. Y ÚLTIMA", AZUL, 0]] : [[A.max, "MÁX.", AZUL, 0], [A.ult, "ÚLTIMA", NARANJA, 1]]).filter(m => m[0]);
    const fuera = [0, 0];   // píxeles de la máxima y de la última que no caben: se dicen, sin alejar el mapa entero por uno a 19 km
    for (const [q, , col, j] of marcas) {
      const l = PIXEL_KM[q.fam] * k;
      for (const t of pixeles(q, A.c)) if (X(t) < 0 || X(t) > w || Y(t) < 0 || Y(t) > h) fuera[j]++; else s += '<rect class="mm-pixel" x="' + num(X(t) - l / 2) + '" y="' + num(Y(t) - l / 2) + '" width="' + num(l) + '" height="' + num(l) + '" fill="' + col + '" stroke="' + col + '"/>';
    }
    A.puntos.forEach((q, i) => { s += forma(q.fam, X(q), Y(q), 4, 'class="mm-pto" fill="' + TG.COLOR[q.fam] + '" data-i="' + i + '"'); });
    s += '<path class="mm-cruz-borde" d="M' + cx + " " + (cy - 8) + "V" + (cy + 8) + "M" + (cx - 8) + " " + cy + "H" + (cx + 8) + '"/><path class="mm-cruz" d="M' + cx + " " + (cy - 8) + "V" + (cy + 8) + "M" + (cx - 8) + " " + cy + "H" + (cx + 8) + '"/>';
    marcas.forEach(([q, t, col, j]) => {
      const txt = t + ": " + o.fmt(q.p.v) + " MW", an = txt.length * 6.7 + 12, x = j ? w - an - 5 : 5;
      s += '<path class="mm-guia" stroke="' + col + '" d="M' + num(x + an / 2) + " 24L" + num(X(q)) + " " + num(Y(q) - 7) + '"/>' +
        forma(q.fam, X(q), Y(q), 5.5, 'class="mm-marca" fill="' + TG.COLOR[q.fam] + '" data-i="' + A.puntos.indexOf(q) + '"') +
        '<rect class="mm-caja" x="' + num(x) + '" y="5" width="' + num(an) + '" height="19" stroke="' + col + '"/><text class="mm-rot" x="' + num(x + 6) + '" y="18.5">' + esc(txt) + "</text>" +
        (fuera[j] ? '<text class="mm-txt mm-fuera" text-anchor="' + (j ? "end" : "start") + '" x="' + (j ? w - 6 : 6) + '" y="37">' + (fuera[j] === 1 ? "1 píxel" : fuera[j] + " píxeles") + " fuera del mapa</text>" : "");
    });
    if (!A.puntos.length && o.vacio) s += '<text class="mm-txt mm-vacio" x="' + w / 2 + '" y="' + (h / 2 - 22) + '">' + esc(o.vacio) + "</text>";
    return s + '<path class="mm-escala" d="M8 ' + (h - 8) + "h" + num(regla * k) + '"/><text class="mm-txt" x="8" y="' + (h - 13) + '">' + cifra(regla) + ' km</text><text class="mm-txt" x="' + (w - 26) + '" y="' + (h - 8) + '">N ↑</text><text class="mm-credito" x="' + w / 2 + '" y="' + (h - 5) + '">Fondo: Esri</text>';
  }

  // Globo: la pasada tocada, desde dónde se mide, y cuántas comparten ese punto (las posiciones caen en una grilla).
  function textoPunto(A, i, o) {
    const q = A.puntos[i];
    if (!q) return "";
    const n = A.puntos.filter(x => Math.abs(x.e - q.e) < 0.01 && Math.abs(x.n - q.n) < 0.01).length;
    const px = cuantosPixeles(q.p.rec);
    return o.hora(q.p) + " · " + q.fam + "\n" + o.fmt(q.p.v) + " MW a " + coma(q.p.dist == null ? q.km : q.p.dist) + " km " + o.desde + (px.grupo > 1 ? "\ncentro de un grupo de " + px.grupo + " píxeles" : "") + (px.aparte ? "\n" + (px.aparte === 1 ? "1 píxel caliente más" : px.aparte + " píxeles calientes más") + ", aparte" : "") + (n > 1 ? "\n" + n + " pasadas en este mismo punto" : "");
  }

  // Los botones y el arrastre cambian el encuadre y lo avisan con o.guardar(vista | null); quien llama lo guarda y redibuja.
  // Se arrastra sólo con el mouse: con el dedo, el mapa trabaría el desplazamiento de la página (ahí están los botones).
  function controles(caja, A, w, h, o) {
    const actual = () => ({ m: A.medio, e: A.e, n: A.n }), k = h / 2 / A.medio;
    const caj = caja.querySelector(".mm-zoom");
    caj.onclick = ev => {
      const b = ev.target.closest && ev.target.closest("button"); if (!b) return;
      ev.stopPropagation();
      const x = actual(), z = b.dataset.z;
      if (z === "auto") return o.guardar(null);
      x.m = z === "mas" ? x.m / 1.5 : x.m * 1.5; o.guardar(vistaValida(x));
    };
    caja.onpointerdown = ev => {
      if (ev.pointerType !== "mouse" || ev.button !== 0 || (ev.target.closest && ev.target.closest(".mm-zoom"))) return;
      const x0 = ev.clientX, y0 = ev.clientY, mueve = [caja.querySelector(".mm-fondo"), caja.querySelector("svg")]; let dx = 0, dy = 0;
      const mv = e => { dx = e.clientX - x0; dy = e.clientY - y0; for (const m of mueve) m.style.transform = "translate(" + dx + "px," + dy + "px)"; };
      const fin = () => {
        raiz.removeEventListener("pointermove", mv); raiz.removeEventListener("pointerup", fin); raiz.removeEventListener("pointercancel", fin);
        if (Math.hypot(dx, dy) < 4) { for (const m of mueve) m.style.transform = ""; return; }   // fue un clic
        const x = actual(); x.e -= dx / k; x.n += dy / k; o.guardar(vistaValida(x) || actual());
      };
      raiz.addEventListener("pointermove", mv); raiz.addEventListener("pointerup", fin); raiz.addEventListener("pointercancel", fin); ev.preventDefault();
    };
  }

  // Pinta el mapa en `caja` (vacía o con uno anterior). o: {TG, fmt, hora, desde, vacio, vista, guardar}. Devuelve lo dibujado.
  function pintar(caja, pasadas, v, o) {
    const w = caja.clientWidth || 400, h = caja.clientHeight || 290, vista = vistaValida(o.vista), A = armar(pasadas, v, w, h, o.TG, vista), centroVista = [A.c[0] + A.n / KM_LAT, A.c[1] + A.e / (KM_LON * Math.cos(A.c[0] * RAD))];
    const imgs = fondo(centroVista, A.medio, w, h).map(t => '<img loading="lazy" decoding="async" alt="" src="' + t.url + '" style="left:' + num(t.x) + "px;top:" + num(t.y) + "px;width:" + num(t.w + 0.6) + "px;height:" + num(t.h + 0.6) + 'px">').join("");
    caja.innerHTML = '<div class="mm-fondo">' + imgs + '</div><svg width="' + w + '" height="' + h + '" role="img" aria-label="Mapa de ' + A.puntos.length + " pasadas nocturnas con calor de " + esc(v.display) + '">' + svg(A, w, h, o) + '</svg><div class="mm-globo" hidden></div>' + (!o.guardar ? "" : '<div class="mm-zoom"><button type="button" data-z="mas" title="Acercar" aria-label="Acercar">+</button><button type="button" data-z="menos" title="Alejar" aria-label="Alejar">\u2212</button>' +
      (vista ? '<button type="button" data-z="auto" title="Volver al encuadre automático" aria-label="Volver al encuadre automático">⟲</button>' : "") + "</div>");
    if (o.guardar) controles(caja, A, w, h, o);
    const globo = caja.querySelector(".mm-globo");
    for (const im of caja.querySelectorAll("img")) im.addEventListener("error", () => im.remove());
    const ver = ev => {
      const i = ev.target.getAttribute && ev.target.getAttribute("data-i");
      if (i == null) { globo.hidden = true; return; }
      globo.textContent = textoPunto(A, +i, o); globo.hidden = false;
      const b = caja.getBoundingClientRect(), x = ev.clientX - b.left, y = ev.clientY - b.top;
      globo.style.left = Math.max(2, Math.min(x + 12, w - globo.offsetWidth - 2)) + "px";
      globo.style.top = (y + 14 + globo.offsetHeight > h ? Math.max(2, y - globo.offsetHeight - 10) : y + 14) + "px";
    };
    caja._medida = w + "x" + h;
    caja.onpointermove = ver; caja.onclick = ver; caja.onpointerleave = () => { globo.hidden = true; };
    return A;
  }

  // Vuelve a dibujar cuando la caja cambia de tamaño, por lo que sea: ventana, pantalla completa, foco o un aviso que aparece.
  // `revisar` se llama después de cada dibujo: si el alto cambió y volvió entre dos cuadros (una tarjeta vecina que muestra
  // «Cargando la historia…»), el navegador no avisa y el dibujo quedaría con la medida vieja.
  function vigilar(caja, redibujar) {
    let espera = null;
    const mal = () => !!(caja.clientWidth && caja.clientHeight && caja._medida && caja._medida !== caja.clientWidth + "x" + caja.clientHeight);
    const revisar = () => { clearTimeout(espera); espera = setTimeout(() => { if (mal()) redibujar(); }, 150); };
    const ro = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(() => { if (mal()) revisar(); });
    if (ro) ro.observe(caja);
    return { revisar, soltar() { clearTimeout(espera); if (ro) ro.disconnect(); } };
  }

  const api = { PIXEL_KM, FONDO, CREDITO, MEDIO_KM, centro, lugar, medioAlto, vistaValida, controles, fondo, armar, pixeles, cuantosPixeles, svg, textoPunto, pintar, vigilar };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.MapaMosaico = api;
})(typeof window !== "undefined" ? window : this);
