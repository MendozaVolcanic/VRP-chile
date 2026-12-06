// v508b: que diria nrt-monitor (decidir, tope 12 h) si el disparador externo muriera y quedaran solo las corridas `schedule`
// de runs_200.json (NRT, 2026-12-03 13:42Z a 2026-12-06 09:14Z). Se evalua cada hora de la ventana.
// P1: si el monitor viera la degradacion, apareceria 'alerta'. P2: control +: con 3 corridas en failure debe dar 'alerta'.
const M=require('D:/vrp-trabajo/temporales/s213-audit/main/scripts/nrt_monitor_decision.js');
const rs=JSON.parse(require('fs').readFileSync('D:/vrp-trabajo/temporales/s213-audit/insumos/runs_200.json','utf8'))
 .filter(r=>r.workflowName==='NRT VRP Pipeline (both profiles)')
 .map(r=>({created_at:r.createdAt,conclusion:r.conclusion,event:r.event}));
const sched=rs.filter(r=>r.event==='schedule');
const t0=Date.parse('2026-12-03T14:00:00Z'), t1=Date.parse('2026-12-06T09:00:00Z');
function barrido(runs,etq){const c={};for(let t=t0;t<=t1;t+=3600e3){const visibles=runs.filter(r=>Date.parse(r.created_at)<=t);const a=M.decidir(visibles,t,12).accion;c[a]=(c[a]||0)+1;}console.log(etq,JSON.stringify(c));}
barrido(rs,'con disparador externo (todas las corridas)  :');
barrido(sched,'sin disparador (solo schedule)               :');
const rojo=sched.map(r=>({...r,conclusion:'failure'}));
barrido(rojo,'CONTROL +: schedule todas en failure          :');
