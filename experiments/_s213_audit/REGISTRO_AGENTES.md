# Registro de agentes de la auditoría S213

El modelo y el esfuerzo se leen desde el lado que lanza (`get_session` para sesiones, el parámetro `effort` de la
llamada para subagentes), no de lo que el agente declara (`GUIA_MAESTRA_AUDITORIAS.md` §5, corregida en S213). Lo que
el agente declaró va aparte, sólo como dato.

| agente | tipo | sesión o subagente | modelo (app) | effort (app) | declarado por el agente | lanzado (UTC) | informe |
|---|---|---|---|---|---|---|---|
| A | auditor | sesión local_d852ca07 | claude-opus-5-5 (se pidió Fable 5.2; la app no lo aplicó) | high | pendiente | ~10:18 | `a\INFORME.md` |
| B | auditor | sesión local_ef3db22e | claude-opus-5-5 | high | pendiente | ~10:18 | `b\INFORME.md` (terminado ~11:26) |
| D | auditor | sesión local_1d41c2f3 | claude-opus-5-5 | high | pendiente | ~10:18 | `d\INFORME.md` |
| E | auditor | sesión local_e10915a2 | claude-opus-5-5 | high (get_session, 11:44) | «presupuesto de razonamiento bajo» | 10:18:47 | `e\INFORME.md` (terminado 11:18:58) |
| C | auditor | sesión local_e59cad84 | claude-opus-5-5 | high | pendiente | ~11:05 | `c\INFORME.md` |
| F | auditor | sesión local_b5fc201b | claude-opus-5-5 | high | pendiente | ~11:05 | `f\INFORME.md` |
| G | auditor | sesión local_e44814ce (la inició Nicolás desde la tarjeta) | claude-opus-5-5 | high (get_session, 12:04) | pendiente | 11:05:10 | `g\INFORME.md` |
| VE | verificador | subagente | sonnet (5.5) | **no fijado**: lanzado sin `effort` y en otro modelo que la sesión, así que no hereda el high de la sesión (docs de sub-agents); SIN DATO | | ~11:22 | `ve\VEREDICTO.md` |
| VB | verificador | subagente | sonnet (5.5) | high (explícito) | | ~11:50 | `vb\VEREDICTO.md` |

Desvíos del plan, con su causa:
- Auditores en Opus 5.5 y no Fable 5.2: `start_session` no aplica un modelo superior al de la sesión que lanza. Por eso
  los verificadores van en Sonnet 5.5 (el otro modelo).
- Verificadores como subagentes y no como sesiones: la app no deja abrir sesiones en un turno disparado por otra sesión
  o por un evento, y tiene un tope de sesiones trabajando a la vez por mensaje del usuario.
- Dos olas en una: C y F se lanzaron con la ola 1 tras medir memoria (37,3 de 48,6 GB comprometidos, 11 GB de RAM
  libre, C: 14,9 GB) a pedido de Nicolás; G quedó en tarjeta por el tope de la app y la inició él.
