# Paso 6 · Orquestación fan-out / fan-in

Unidad de Learn: [Orquestar agentes con workflows](https://learn.microsoft.com/en-us/training/modules/multi-agent-systems-orchestration/3-agent-orchestration-github-workflows)

## Concepto

Los agentes no se hablan por mensajes privados: coordinan con **artefactos** y eventos. En **fan-out** varios jobs independientes
corren en paralelo (solo si sus ámbitos no se solapan); en **fan-in** un job espera a todos con `needs` y combina sus resultados.
Separar «razonar» (producir un artefacto) de «escribir» (aplicarlo) mantiene todo revisable.

## Qué hacer

Crea `.github/workflows/multi-agent.yml` (`workflow_dispatch`) con:

1. dos jobs paralelos (`spec_analyzer`, `risk_reviewer`) que cada uno publique un JSON con `actions/upload-artifact`;
2. un job `plan_merger` con `needs: [spec_analyzer, risk_reviewer]` que los recoja con `actions/download-artifact` y publique el plan combinado;
3. `concurrency.group` con `github.ref` para que no se solapen ejecuciones en la misma rama;
4. `permissions` mínimos.

## Cómo se valida

El grafo de jobs tiene una oleada paralela de ≥2 jobs y un job posterior que depende de todos; los jobs del fan-out suben artefactos, el de fan-in los descarga.

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
