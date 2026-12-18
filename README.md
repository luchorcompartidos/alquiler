# Calculadora de Alquiler

WebApp instalable para calcular los aumentos de alquiler en Argentina y proyectarlos a futuro.

**App:** https://luchorcompartidos.github.io/alquiler/

- Índices: IPC (INDEC) e ICL (BCRA) por defecto; IPC CABA, Casa Propia, UVA, CER y porcentaje fijo se habilitan en Ajustes.
- Frecuencia de ajuste mensual a anual, duración del contrato, redondeo y montos pactados a mano.
- Modos para los meses sin dato publicado: **Conservador** (repite el último publicado), **Estimación** (usa lo que estima el usuario) y **Rezago** (corre el período hacia atrás).
- Pestaña Resumen: una línea por período con % y monto ajustados contra los originales, sus diferencias y el incremento real respecto del período anterior.
- Cuatro versiones del cronograma en paralelo: calculado, con montos confirmados, con % del índice ajustados (o redondeados) y con montos y % a la vez; donde se edita el %, se ve el % original al lado del editado.
- Tres escenarios de estimación (Base, Pesimista, Optimista) con gráfico comparativo.
- Pantalla de índices para ver, corregir y estimar el valor de cada mes, con importación y exportación CSV.
- Los datos se guardan en el navegador (copia de seguridad en .json).

## Datos oficiales

El flujo `.github/workflows/indices.yml` corre todos los días, baja IPC (datos.gob.ar / INDEC) e ICL, UVA y CER
(API del BCRA) con `herramientas/indices.py` y guarda `datos/indices.json`. Ese commit no crea Release.

## Desarrollo

Ver `CLAUDE.md` y `DESARROLLO.md`. Prueba: `python3 pruebas/prueba.py` (Playwright, con datos inventados).
Versiones según `ESTANDAR-VERSIONES.md` del repo `luchorcompartidos/home`.
