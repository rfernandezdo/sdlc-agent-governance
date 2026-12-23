# Paso 2 · CODEOWNERS por ruta sensible

Unidad de Learn: [Gobernanza de PR](https://learn.microsoft.com/en-us/training/modules/design-agent-architecture-integration/5-pull-request-governance-controls)

## Concepto

CODEOWNERS **enruta** las reviews según las rutas que toca un cambio. Los cambios en workflows, infraestructura y seguridad
son de mayor riesgo que el código de aplicación y deben pasar por quien conoce esas áreas. Solo *obliga* si activas la regla
«Require review from Code Owners» (lo harás en el paso 13).

## Qué hacer

Crea `.github/CODEOWNERS` con:

- una regla por defecto `*` para el equipo general;
- propietarios **distintos** para `/.github/workflows/`, `/infra/` y `/security/`.

Recuerda: **gana la última regla que casa**, así que pon las generales primero y las específicas después.
Usa tu usuario o un equipo reales (`@tu-usuario`).

## Cómo se valida

`*` tiene propietario y las tres rutas sensibles tienen propietarios diferentes del equipo por defecto.

<details><summary>Pistas</summary>

Si trabajas solo, puedes usar dos usuarios distintos o un equipo de organización para las rutas sensibles; el validador solo
exige que el propietario sea distinto del de `*`.
</details>

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
