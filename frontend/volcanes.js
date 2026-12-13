// volcanes.js (S221). La lista de volcanes del tablero, en un solo lugar para index.html y mosaico.html.
//
// POR QUÉ. index.html tenía la lista (VOLCANOES_ALL y los activos que muestra, VOLCANOES) y mosaico.html otra, escrita a
// mano con los 11 del NRT de 2 h: el mosaico no veía los 42 de la sombra diaria y cada cambio de la red había que
// repetirlo en dos lugares (A102). El bloque se movió tal cual desde index.html (sólo dos guiones largos de comentarios pasaron a «;» y «:»). Cada página lo
// carga en su línea de módulos de display, antes de su script principal, y usa VOLCANOES_ALL y VOLCANOES como antes.
// Sólo display. Prueba: tests/test_mosaico_53_s221.py

// S18 2026-04-24: el dashboard operacional muestra SOLO los 11 volcanes Tier A
// que procesa el perfil `mirova_equivalent` (flag `mirova_monitored: true` en
// volcanoes.yaml; aquí `hasMirova: true`). Los 34 restantes se procesan en el
// perfil `experimental` y tienen su propio flujo; mezclarlos contamina la
// lectura operacional (ver encargo S18).
const VOLCANOES_ALL = [
  // === Zona Norte CVZ (N→S) ===
  { name: "Taapaca",              display: "Taapaca",                region: "Arica y Parinacota", lat: -18.100, lon: -69.500, radius_km: 10 },
  { name: "Parinacota",           display: "Parinacota",             region: "Arica y Parinacota", lat: -18.166, lon: -69.142, radius_km: 10 },
  { name: "Guallatiri",           display: "Guallatiri",             region: "Arica y Parinacota", lat: -18.420, lon: -69.090, radius_km: 10 },
  { name: "Isluga",               display: "Isluga",                 region: "Tarapacá",      lat: -19.150, lon: -68.830, radius_km: 25, inner_radius_km: 5, vent_radius_km: 2, hasMirova: true,  vent_lat: -19.150, vent_lon: -68.830 },
  { name: "Irruputuncu",          display: "Irruputuncu",            region: "Tarapacá",      lat: -20.730, lon: -68.550, radius_km: 10 },
  { name: "OlcaParuma",           display: "Olca-Paruma",            region: "Tarapacá",      lat: -20.942, lon: -68.503, radius_km: 10 },
  { name: "Ollague",              display: "Ollagüe",                region: "Antofagasta",   lat: -21.300, lon: -68.180, radius_km: 10 },
  { name: "SanPedro",             display: "San Pedro",              region: "Antofagasta",   lat: -21.890, lon: -68.390, radius_km: 10 },
  { name: "Putana",               display: "Putana",                 region: "Antofagasta",   lat: -22.557, lon: -67.853, radius_km: 10 },
  { name: "Lascar",               display: "Láscar",                 region: "Antofagasta",   lat: -23.369, lon: -67.732, radius_km: 25, inner_radius_km: 5, vent_radius_km: 3, hasMirova: true,  vent_lat: -23.362930, vent_lon: -67.731416 },  { name: "Socompa", display: "Socompa", region: "Antofagasta", lat: -24.396, lon: -68.246, radius_km: 10 },  // S212: etapa 1 de los 87 (ranking SERNAGEOMIN 2023) en la misma línea por G8
  { name: "Lastarria",            display: "Lastarria",              region: "Antofagasta",      lat: -25.168, lon: -68.507, radius_km: 25, inner_radius_km: 3, vent_radius_km: 3, hasMirova: true,  vent_lat: -25.168, vent_lon: -68.507 },
  // === Zona Central SVZ ===
  { name: "Tupungatito",          display: "Tupungatito",            region: "Metropolitana", lat: -33.400, lon: -69.800, radius_km: 25, inner_radius_km: 7, vent_radius_km: 5, hasMirova: true,  vent_lat: -33.389044, vent_lon: -69.826374 },
  // S29: POI hardcoded "Hotspot NE recurrente" S19 M2 eliminado: ya cumplió su
  // función de identificar Nevado El Plomo / planta solar / ruta minera como
  // FPs. El pipeline ahora descarta esos hotspots correctamente como "far".
  { name: "SanJose",              display: "San José",               region: "Metropolitana",  lat: -33.789, lon: -69.897, radius_km: 10 },  { name: "Maipo", display: "Maipo", region: "Metropolitana", lat: -34.166, lon: -69.828, radius_km: 10 },  // S212: etapa 1 de los 87 (ranking SERNAGEOMIN 2023) en la misma línea por G8
  { name: "Tinguiririca",         display: "Tinguiririca",           region: "O'Higgins",     lat: -34.814, lon: -70.352, radius_km: 10 },
  { name: "PlanchonPeteroa",      display: "Planchón-Peteroa",       region: "Maule",         lat: -35.240, lon: -70.568, radius_km: 25, inner_radius_km: 3, vent_radius_km: 3, hasMirova: true,  vent_lat: -35.241099, vent_lon: -70.573345, mirova_center_lat: -35.2232, mirova_center_lon: -70.5695 },
  { name: "DescabezadoGrande",    display: "Descabezado Grande",     region: "Maule",         lat: -35.580, lon: -70.750, radius_km: 10 },
  { name: "CerroAzulQuizapu",     display: "Cerro Azul-Quizapu",     region: "Maule",         lat: -35.653, lon: -70.761, radius_km: 10 },
  { name: "LagunaDelMaule",       display: "Laguna del Maule",       region: "Maule",         lat: -36.056836, lon: -70.501398, radius_km: 15 },   // S183: las de volcanoes.yaml (antes a 8,2 km)
  { name: "NevadoDeLongavi",      display: "Nevado de Longaví",      region: "Maule",         lat: -36.193, lon: -71.161, radius_km: 10 },
  { name: "NevadosDeChillan",     display: "Nevados de Chillán",     region: "Ñuble",         lat: -36.863, lon: -71.377, radius_km: 25, inner_radius_km: 5, vent_radius_km: 2, hasMirova: true,  vent_lat: -36.863, vent_lon: -71.377 },
  { name: "Antuco",               display: "Antuco",                 region: "Biobío",        lat: -37.406, lon: -71.349, radius_km: 10 },
  { name: "Copahue",              display: "Copahue",                region: "Biobío",        lat: -37.856, lon: -71.183, radius_km: 25, inner_radius_km: 4, vent_radius_km: 2, hasMirova: true,  vent_lat: -37.856, vent_lon: -71.183 },
  { name: "Callaqui",             display: "Callaqui",               region: "Biobío",        lat: -37.930, lon: -71.450, radius_km: 10 },
  // === Zona Sur SVZ ===
  { name: "Tolhuaca",             display: "Tolhuaca",               region: "Araucanía",     lat: -38.310, lon: -71.645, radius_km: 10 },
  { name: "Lonquimay",            display: "Lonquimay",              region: "Araucanía",     lat: -38.380, lon: -71.580, radius_km: 10 },
  { name: "Llaima",               display: "Llaima",                 region: "Araucanía",     lat: -38.692, lon: -71.729, radius_km: 25, inner_radius_km: 5, vent_radius_km: 2, hasMirova: true,  vent_lat: -38.692, vent_lon: -71.729 },
  { name: "Sollipulli",           display: "Sollipulli",             region: "Araucanía",     lat: -38.970, lon: -71.520, radius_km: 10 },
  { name: "Villarrica",           display: "Villarrica",             region: "Araucanía",     lat: -39.420292, lon: -71.939908, radius_km: 25, inner_radius_km: 5, vent_radius_km: 2, hasMirova: true,  vent_lat: -39.420227, vent_lon: -71.939876 },  // S51 fix coord visualización: lat/lon = cráter Google Maps real (Nicolás 2026-05-17)
  { name: "Quetrupillan",         display: "Quetrupillán",           region: "Araucanía",     lat: -39.496, lon: -71.722, radius_km: 10 },
  { name: "Lanin",                display: "Lanín",                  region: "Araucanía",     lat: -39.633, lon: -71.503, radius_km: 10 },  { name: "Fui", display: "Fui", region: "Los Ríos", lat: -39.901, lon: -71.928, radius_km: 10 },  // S212: etapa 1 de los 87 (ranking SERNAGEOMIN 2023) en la misma línea por G8
  { name: "MochoChoshuenco",      display: "Mocho-Choshuenco",       region: "Los Ríos",      lat: -39.927, lon: -72.027, radius_km: 10 },
  { name: "CarranLosVenados",     display: "Carrán-Los Venados",     region: "Los Ríos",      lat: -40.350, lon: -72.070, radius_km: 10 },
  { name: "PuyehueCordonCaulle",  display: "Puyehue-Cordón Caulle",  region: "Los Ríos",      lat: -40.590, lon: -72.117, radius_km: 25, inner_radius_km: 20, vent_radius_km: 3, hasMirova: true,  vent_lat: -40.525499, vent_lon: -72.146137, mirova_center_lat: -40.5903, mirova_center_lon: -72.1187 },  // S89: sync mirova_center al KMZ oficial MIROVA (= volcanoes.yaml S81). Antes -40.582/-72.131 = centroide térmico empírico S48 (stale, 1.39 km off); ese punto es la *feature* lacolito, no el centro de grilla.
  { name: "AntillancaCasablanca", display: "Antillanca-Casablanca",  region: "Los Lagos",     lat: -40.780, lon: -72.160, radius_km: 10 },  { name: "PuntiagudoCordonCenizos", display: "Puntiagudo-Cordón Cenizos", region: "Los Lagos", lat: -40.973, lon: -72.269, radius_km: 10 },  // S212: etapa 1 de los 87 (ranking SERNAGEOMIN 2023) en la misma línea por G8
  { name: "Osorno",               display: "Osorno",                 region: "Los Lagos",     lat: -41.100, lon: -72.493, radius_km: 10 },
  { name: "Calbuco",              display: "Calbuco",                region: "Los Lagos",     lat: -41.330, lon: -72.614, radius_km: 10 },
  { name: "YateHornopiren",       display: "Yate",                   region: "Los Lagos",     lat: -41.760, lon: -72.390, radius_km: 10 },  { name: "Hornopiren", display: "Hornopirén", region: "Los Lagos", lat: -41.876, lon: -72.431, radius_km: 10 },  { name: "ApagadoHualaihue", display: "Apagado o Hualaihué", region: "Los Lagos", lat: -41.884, lon: -72.589, radius_km: 10 },  // S212: etapa 1 de los 87 (ranking SERNAGEOMIN 2023) en la misma línea por G8
  { name: "Huequi",               display: "Huequi",                 region: "Los Lagos",     lat: -42.377, lon: -72.578, radius_km: 10 },
  { name: "Michinmahuida",        display: "Michinmahuida",          region: "Los Lagos",     lat: -42.800, lon: -72.450, radius_km: 10 },
  { name: "Chaiten",              display: "Chaitén",                region: "Los Lagos",     lat: -42.833, lon: -72.646, radius_km: 25, inner_radius_km: 5, vent_radius_km: 3, hasMirova: true,  vent_lat: -42.8344815, vent_lon: -72.6528875 },
  // === Zona Austral ===
  { name: "CorcovadoYanteles",    display: "Corcovado",              region: "Los Lagos",     lat: -43.190, lon: -72.790, radius_km: 10 },  { name: "Yanteles", display: "Yanteles", region: "Los Lagos", lat: -43.5, lon: -72.814, radius_km: 10 },  // S212: etapa 1 de los 87 (ranking SERNAGEOMIN 2023) en la misma línea por G8
  { name: "Melimoyu",             display: "Melimoyu",               region: "Aysén",         lat: -44.080, lon: -72.880, radius_km: 10 },
  { name: "Mentolat",             display: "Mentolat",               region: "Aysén",         lat: -44.700, lon: -73.080, radius_km: 10 },
  { name: "MacaCay",              display: "Macá-Cay",               region: "Aysén",         lat: -45.10501, lon: -73.169326, radius_km: 10 },
  { name: "Hudson",               display: "Hudson",                 region: "Aysén",         lat: -45.900, lon: -72.970, radius_km: 15 },  { name: "Lautaro", display: "Lautaro", region: "Magallanes", lat: -49.02, lon: -73.506, radius_km: 10 },  { name: "Reclus", display: "Reclus", region: "Magallanes", lat: -50.96, lon: -73.58, radius_km: 10 },  { name: "MonteBurney", display: "Monte Burney", region: "Magallanes", lat: -52.326, lon: -73.379, radius_km: 10 },  // S212: etapa 1 de los 87 (ranking SERNAGEOMIN 2023) en la misma línea por G8
];

// S180 (decisión de Nicolás, 2026-11-12: la misma funcionalidad en todas las tarjetas): las tarjetas con datos. Los 11 Tier A leen
// data/mirova_equivalent (NRT cada 2 h); los demás, data/sombra_34 (vía «código MIROVA», diaria), sin referencia de MIROVA,
// cumbre de 5 km (D5) y grilla de unos 51 km. S190, D1 opción 1a (Nicolás, 2026-11-17): la lista son los 43 de la RNVV;
// Olca-Paruma y Putana (active: false en volcanoes.yaml) no se muestran y quedan en VOLCANOES_ALL por si D1 cambia.
const VOLCANOES = VOLCANOES_ALL.filter(v => !["OlcaParuma", "Putana"].includes(v.name)).map(v => v.hasMirova ? v : Object.assign({}, v, { fuente: "sombra_34", inner_radius_km: 5, radius_km: 25 }));

if (typeof module !== "undefined" && module.exports) module.exports = { VOLCANOES_ALL, VOLCANOES };
