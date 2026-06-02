# Declaración de uso de IA

**Alumno:** Rodrigo Emilio Campuzano Culebro · **Matrícula:** 233283
**Proyecto:** Pipeline Full Stack de Minería de Datos (Corte 1)

Declaro de forma honesta el uso de IA en este proyecto, por componente.

## Herramienta usada
- Claude (Anthropic), vía Claude Code, como asistente durante todo el desarrollo.

## Cómo usé la IA

### La IA me ayudó a entender los temas
Usé la IA como apoyo para **comprender los conceptos** del corte —el esquema estrella, las
operaciones OLAP, qué es la fuga de datos, y cómo leer las métricas de cada modelo—. Sobre esa
explicación fui tomando las decisiones del proyecto.

### Generado con IA: el frontend y la API (plomería permitida por el curso)
- **Frontend** (React + Vite): componentes, gráficas y estilos del dashboard y los formularios.
- **API** (FastAPI): estructura de los endpoints, CORS y validación de entradas.
- Scripts de andamiaje: descarga reproducible, `Makefile` y la conversión del reporte a PDF.

Esta capa es la "plomería" que el curso permite delegar; no es lo que se evalúa.

### Desarrollado con ayuda de la IA y revisado por mí: el núcleo de minería de datos
El núcleo lo construí con apoyo de la IA y lo fui **revisando y ajustando** a medida que
entendía cada paso:
- **Diseño del warehouse**: grano de la tabla de hechos (línea de pedido), elección de las
  dimensiones y sus jerarquías.
- **EDA y decisiones de limpieza**: imputación de faltantes, tratamiento de fechas y la
  definición de "reseña mala" (≤ 2 estrellas).
- **Modelado**: planteamiento de las dos tareas, comparación de algoritmos y elección del
  ganador en cada una.
- **Métricas y fuga de datos**: por qué uso RMSE/MAE/R² en regresión y F1/recall/ROC-AUC en
  clasificación, y por qué el preprocesamiento se ajusta solo con datos de entrenamiento.

## Honestidad sobre lo que aún no domino del todo
Para ser transparente: todavía **no tengo dominio completo de todos los temas**. Entiendo la
idea general y las decisiones tomadas, pero hay detalles que sigo afianzando:
- El detalle fino de cómo el modelo de árboles (HistGradientBoosting) construye sus
  predicciones internamente.
- Detalles de la mecánica interna del preprocesamiento (one-hot, escalado) más allá de para
  qué sirve cada paso.

Declaro este uso de IA de forma abierta, sabiendo que hacerlo no baja la nota y que ocultarlo
sí sería falta de integridad.
