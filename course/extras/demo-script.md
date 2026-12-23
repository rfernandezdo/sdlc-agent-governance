# Demo GitHub Copilot enfocada en el SDLC

Demo pensada para una sesión de 35 a 45 minutos, con una app Python sencilla y un repositorio GitHub preparado para enseñar gobernanza, CI/CD, seguridad y trabajo agéntico.

## 1) Apertura y contexto

**Objetivo:** explicar el problema que resuelve Copilot a lo largo de todo el SDLC.

**Duración estimada:** 3 minutos

**Qué mostrar:**
- El repositorio `repo/` y su estructura.
- El `README.md` del proyecto con la narrativa del demo.
- El mapa de fases que se va a recorrer.

**Frase clave para el presenter:**
- "Hoy no vamos a ver una función aislada; vamos a ver cómo Copilot acompaña todo el flujo de entrega, desde la idea hasta la producción."

**Prompt en vivo sugerido:**
- `Crea un resumen ejecutivo de este repositorio demo para una audiencia técnica y otra de negocio.`

---

## 2) Planning

**Objetivo:** usar Copilot Chat para convertir una idea en artefactos de planificación claros.

**Duración estimada:** 6 minutos

**Qué mostrar en Copilot:**
- Generación de user stories.
- Criterios de aceptación.
- Desglose en issues o checklist de trabajo.

**Pasos concretos:**
1. Abrir Copilot Chat en el contexto del proyecto.
2. Pedir una historia de usuario principal para una app demo de SDLC.
3. Pedir criterios de aceptación en formato Given/When/Then.
4. Pedir una lista de issues para implementar el demo.

**Acciones exactas:**
- Seleccionar el archivo `repo/docs/architecture.md` como contexto.
- Pedir a Copilot que proponga el alcance mínimo viable.
- Convertir la salida en tickets o checklist.

**Prompts en vivo:**
- `Con este repositorio como contexto, redacta 3 user stories para una demo de GitHub Copilot enfocada en SDLC.`
- `Convierte esta historia en criterios de aceptación con formato Given/When/Then.`
- `Desglosa esta historia en issues pequeñas y ordenadas por fase del SDLC.`

**Tips del presenter:**
- Enfatiza que Copilot ayuda a arrancar más rápido, pero el criterio de producto sigue siendo humano.
- Si la audiencia es mixta, subraya cómo la misma salida sirve para negocio y para ingeniería.

**Frase clave:**
- "Copilot no sustituye el diseño; acelera la traducción de una idea en artefactos accionables."

---

## 3) Development

**Objetivo:** demostrar inline completion y Copilot Chat para escribir código, tests y documentación.

**Duración estimada:** 10 minutos

**Qué mostrar en Copilot:**
- Inline completion al editar `src/app.py` o `src/utils.py`.
- Generación de funciones auxiliares.
- Creación de tests en `tests/test_app.py`.
- Generación de documentación breve para el código.

**Pasos concretos:**
1. Abrir `repo/src/app.py`.
2. Escribir un endpoint base y dejar que Copilot sugiera el resto.
3. Pedir un helper en `src/utils.py`.
4. Usar Copilot Chat para crear tests de la API.
5. Pedir una explicación del flujo para documentar `docs/architecture.md`.

**Acciones exactas:**
- Escribir `def create_app():` y dejar que Copilot complete la app.
- Pedir: `Escribe tests de pytest para estos endpoints.`
- Pedir: `Genera una doc breve de arquitectura y decisiones técnicas.`

**Prompts en vivo:**
- `Implementa un helper para normalizar títulos a slugs y añade validación básica.`
- `Genera tests de pytest para /health y /api/estimate con casos positivos y negativos.`
- `Documenta este endpoint con un ejemplo de request y response.`

**Tips del presenter:**
- Muestra el ahorro de tiempo, pero también revisa la salida antes de aceptarla.
- Señala cómo Copilot aprende del contexto abierto, no solo del prompt.

**Frase clave:**
- "La ganancia real aparece cuando Copilot ve el archivo, los tests y la intención al mismo tiempo."

---

## 4) Code Review

**Objetivo:** enseñar cómo Copilot ayuda antes y durante el pull request.

**Duración estimada:** 6 minutos

**Qué mostrar en Copilot:**
- Generación de descripción de PR.
- Copilot Code Review como segunda lectura.
- Reglas de gobernanza asociadas al PR.

**Pasos concretos:**
1. Abrir un PR de ejemplo con cambios en `src/` y `tests/`.
2. Pedir a Copilot una descripción del PR con resumen, riesgos y pruebas.
3. Mostrar el template de PR y cómo fuerza consistencia.
4. Mostrar `CODEOWNERS` y las reglas de review obligatorias.

**Acciones exactas:**
- Copiar el diff abierto y pedir un resumen ejecutivo.
- Mostrar el archivo `.github/pull_request_template.md`.
- Revisar `.github/CODEOWNERS`.

**Prompts en vivo:**
- `Escribe la descripción de este pull request con resumen, pruebas realizadas y riesgos.`
- `Actúa como revisor y detecta posibles problemas de mantenibilidad o cobertura.`

**Tips del presenter:**
- Resalta que Copilot no reemplaza el proceso de review; lo hace más rápido y más uniforme.
- Enseña cómo los checks automáticos reducen ruido antes de llegar al revisor humano.

**Frase clave:**
- "Copilot acelera la revisión, pero la decisión final sigue siendo del equipo y de los owners."

---

## 5) CI/CD

**Objetivo:** mostrar cómo Copilot genera workflows y cómo GitHub Actions orquesta el pipeline.

**Duración estimada:** 8 minutos

**Qué mostrar en Copilot:**
- Generación de workflows desde una descripción en lenguaje natural.
- Uso de triggers `push`, `pull_request`, `workflow_dispatch`, `schedule` y `workflow_call`.
- Outputs entre jobs, `needs`, matrices y reusable workflows.

**Pasos concretos:**
1. Abrir `.github/workflows/ci.yml`.
2. Explicar lint, tests y build como checks requeridos.
3. Abrir `.github/workflows/cd.yml` y explicar staging/production.
4. Abrir `.github/workflows/reusable-deploy.yml` para mostrar `workflow_call`.
5. Mostrar cómo `outputs` pasan datos entre jobs.

**Acciones exactas:**
- Pedir a Copilot que redacte un workflow de CI para una app Python.
- Revisar el bloque de `needs:` y los outputs del job.
- Mostrar la condición que separa staging de producción.

**Prompts en vivo:**
- `Genera un workflow de GitHub Actions para lint, test y build en una app Flask con Python 3.11.`
- `Añade un reusable workflow para despliegue con inputs, outputs y secrets.`
- `Explícame cómo pasan datos entre jobs usando outputs y needs.`

**Tips del presenter:**
- Señala que la reutilización reduce duplicación entre pipelines.
- Si la audiencia pregunta por seguridad, aclara el uso de secretos mínimos y permisos limitados.

**Frase clave:**
- "Copilot puede diseñar el pipeline, pero la gobernanza la termina de cerrar GitHub Actions con reglas y environments."

---

## 6) Security

**Objetivo:** mostrar la respuesta asistida a vulnerabilidades detectadas por code scanning.

**Duración estimada:** 5 minutos

**Qué mostrar en Copilot:**
- Copilot Autofix como ayuda para corregir findings.
- Explicación de la vulnerabilidad.
- Revisión de la corrección antes de aceptar.

**Pasos concretos:**
1. Simular o mostrar un finding de seguridad.
2. Abrir la sugerencia de Copilot Autofix.
3. Revisar la propuesta y comparar con el código original.
4. Confirmar el fix con pruebas.

**Acciones exactas:**
- Abrir un alert de code scanning si existe.
- Pedir a Copilot una explicación del problema y una corrección mínima.
- Validar el cambio con tests.

**Prompts en vivo:**
- `Analiza este finding de seguridad y propon una corrección mínima y segura.`
- `Antes de aplicar el fix, dime qué riesgo funcional introduce.`

**Tips del presenter:**
- Reforzar que Autofix acelera el remediado, pero no sustituye la validación de seguridad.
- Menciona que el objetivo es corregir rápido sin romper funcionalidad.

**Frase clave:**
- "La seguridad gana velocidad sin perder criterio humano."

---

## 7) Agent Mode / Workspace

**Objetivo:** enseñar Copilot como agente capaz de resolver tareas multi-step dentro del workspace.

**Duración estimada:** 6 minutos

**Qué mostrar en Copilot:**
- Agent Mode para una tarea con varios pasos.
- Lectura del workspace completo.
- Actualización de varios archivos de forma coordinada.

**Pasos concretos:**
1. Pedir una tarea compleja: añadir un endpoint, test y documentación.
2. Dejar que Copilot proponga el plan.
3. Revisar cómo toca varios archivos con coherencia.
4. Validar el resultado antes de guardar.

**Acciones exactas:**
- Pedir a Copilot que haga una mejora end-to-end.
- Aceptar o rechazar cada cambio sugerido.
- Ver cómo actualiza archivos relacionados.

**Prompts en vivo:**
- `Añade un endpoint /api/story que devuelva una user story ejemplo, sus tests y una nota en docs/architecture.md.`
- `Haz un plan de cambios multi-archivo y ejecútalo paso a paso.`

**Tips del presenter:**
- Explica que Agent Mode destaca cuando el trabajo exige coordinación entre archivos y decisiones intermedias.
- Señala la importancia de revisar el plan antes de aceptar la ejecución.

**Frase clave:**
- "Cuando la tarea ya no cabe en una sola sugerencia, el modo agente brilla."

---

## 8) Gobernanza de agentes (módulo de Microsoft Learn)

**Objetivo:** mostrar que un agente solo es fiable si el flujo lo obliga: «los agentes proponen; las personas y la política aceptan».

**Duración estimada:** 10 minutos (5 si solo se hace la demo de consola)

**Preparación:** `cd repo` y `python -m pytest -q` en verde. Abrir `repo/tutorial/index.html` en el navegador (funciona sin servidor ni red).

**Recorrido recomendado:**
1. *Responsabilidades y contrato (2 min).* Tutorial, secciones 1-2: acotar al agente a implementación/validación; cargar «arregla las dependencias» y ver los 4 huecos; cargar el ejemplo del módulo.
2. *Plan-first vs plan + ejecución (2 min).* Sección 3: `src/app.py` → plan+ejecución; añadir `infra/main.tf` → plan-first. Enseñar `.github/agents/planner.agent.md` (solo `read`, `search`).
3. *PR como mecanismo de cumplimiento (3 min).* Sección 4: pegar «Arreglo rápido» (Plan Gate rojo) y luego el plan completo; ver CODEOWNERS por ruta; en el simulador, una ruta crítica exige aprobación de environment.
4. *Workflows fiables (1 min).* Sección 5: quitar `outputs:` y ver que `implement` recibe vacío; evento `schedule` sin puerta `if`.
5. *Operar (2 min).* Sección 6: fallar `test` dos veces → escalado; hook que bloquea `git push origin main`; config MCP peligrosa.
6. *Prueba de que no es humo.* `python -m src.governance.demo` y `python -m pytest -q`.

**Frase clave:** «El prompt es una guía; los checks requeridos, CODEOWNERS, los allowlists de herramientas y los environments son cumplimiento.»

**Aviso para el presenter:** es una simulación determinista de las reglas, no un agente real; los umbrales de riesgo son decisiones de este repo. Rulesets, branch protection y environments se configuran en GitHub; el repo aporta los checks (`plan-gate.yml`) y la documentación.

---

## 9) Cierre

**Objetivo:** sintetizar el valor de Copilot a lo largo del SDLC.

**Duración estimada:** 2 minutos

**Qué mostrar:**
- Recapitulación de fases.
- Repositorio demo listo.
- Próximos pasos para adaptar el patrón a un proyecto real.

**Frase final:**
- "Copilot no es solo autocompletado; es un acelerador de todo el ciclo de entrega."