// M12. Control del aviso «no medido» con datos sinteticos: carga frontend/cobertura.js de la base como modulo y le pasa
// un archivo inventado con una busqueda fallida y una pasada no medida. Sirve como control positivo de que el texto sale,
// porque en la base los 11 archivos tienen no_medidas vacio (m11) y en el sitio no hay ningun caso que mirar.
// Ademas mide el caso de M05: un archivo con dias cerrados y no_medidas vacio (NASA no publico la pasada) => texto vacio.
const C = require('D:/vrp-trabajo/temporales/s213-audit/main/frontend/cobertura.js');
const datos = { volcan: 'X', no_medidas: [
  { fecha: '2026-12-05', plataforma: 'MODIS_AQUA', motivo: 'busqueda_fallida' },
  { fecha: '2026-12-05', plataforma: 'VIIRS_NOAA20', motivo: 'pasadas_no_medidas', pasadas: [{ minuto: '2026-12-05 05:42', etapa: 'descarga' }] } ] };
const items = C.pendientes(datos, { desdeMs: Date.parse('2026-12-04T09:00:00Z'), hastaMs: Date.parse('2026-12-06T09:00:00Z') });
console.log('sintetico:', JSON.stringify(C.textoCorto(items)));
console.log('lineas:', items.map(C.lineaItem));
const hueco_nasa = { volcan: 'Lascar', no_medidas: [], dias_cerrados: { '2026-12-04': ['MODIS_AQUA'], '2026-12-05': ['MODIS_AQUA'] } };
console.log('hueco de NASA (dias cerrados, sin pasada nocturna de Aqua):', JSON.stringify(C.textoCorto(C.pendientes(hueco_nasa, {}))));
