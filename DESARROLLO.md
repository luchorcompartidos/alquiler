# DESARROLLO — Calculadora de Alquiler

> Se carga solo en cada chat (lo importa `CLAUDE.md`). Corto: solo lo vigente. Historial en `CHANGELOG.md`.

## 1. Ficha rápida
| Campo | Valor |
|---|---|
| App | Calculadora de Alquiler |
| Repo | luchorcompartidos/alquiler |
| URL publicada | https://luchorcompartidos.github.io/alquiler/ |
| Tipo | Web HTML (PWA instalable) |
| Estado | Prototipo |
| Última versión (Release) | v0.0.4 — 2026-12-18 |
| Se conecta con | ninguno (datos oficiales bajados por GitHub Actions a `datos/indices.json`) |
| Dispositivos viejos (Android 5/6) | No aplica (sin APK) |
| Guías del repo home que aplican | ESTANDAR-VERSIONES.md; GUIA-TECNICA.md: «Entorno de Claude para probar», «Web instalable (PWA)», «Fechas "hoy" en JavaScript», «Datos públicos de referencia» |

## 2. Etapa actual
**Etapa 1.0 — Primera versión completa**
- Objetivo: que el usuario la pruebe con sus contratos reales y que el flujo de índices baje los datos oficiales.
- En curso: falta la prueba del usuario (ahora con las cuatro versiones del cronograma). «Actualizar índices» ya corre bien (IPC hasta nov-2026; ICL, UVA y CER hasta ene-2027).

## 3. Pendientes (en orden: el primero es la próxima tarea)
1. Probar la app publicada con un contrato real (IPC y, si hay, ICL), cargando los montos confirmados, los % a 1 decimal y, en «Montos y % ajustados», montos y % juntos, y revisar la pestaña Resumen — listo cuando: el cálculo coincide con el de la inmobiliaria o el contrato.
2. Sumar la app a Mi Panel, a la caja de apps (`mapa-apps.md`) y a la tabla de ESTANDAR-VERSIONES.md del repo home.
3. Ideas: fuente automática para IPC CABA y Casa Propia; aviso de próximo ajuste; compartir el cronograma.
- Dudas abiertas: los ids de la API del BCRA (ICL 40, UVA 31, CER 30) se buscan por descripción; si el BCRA cambia la API, mirar el log del flujo.

## 4. Decisiones vigentes
- 2026-12-18 Índices configurables en Ajustes: IPC (por defecto) e ICL habilitados; IPC CABA, Casa Propia, UVA, CER y fijo, deshabilitados hasta que se habiliten.
- 2026-12-18 Modos para meses sin dato publicado: Conservador (repite el último publicado), Estimación (valor del escenario elegido; si falta, repite y marca) y Rezago (corre la ventana N meses, 1 por defecto; en el ajuste de este mes o del próximo, hasta el último mes publicado).
- 2026-12-18 Ventana: índices mensuales toman los N meses anteriores al mes de ajuste; diarios, cociente entre el día de ajuste y el del ajuste anterior (día de la fecha de inicio). Todo se maneja como variación mensual.
- 2026-12-18 IPC: la API de Series (apis.datos.gob.ar) da 504 o tarda desde Actions; el flujo prueba también el CSV del dataset 145 en infra.datos.gob.ar, que respondió. BCRA respondió con la API v4.0.
- 2026-12-18 Versiones que conviven en todos los cuadros (resumen, gráfico, próximo ajuste por modo, cronogramas y CSV): Calculado (sin cambios manuales), Montos confirmados (`c.ajustados`, por número de ajuste; los siguientes parten de ahí) y % ajustados (`c.pctMan` por mes y `c.pctDec` para redondear todos los %; solo de ese contrato, no toca Índices). Las versiones no se combinan entre sí. Motor: `calcular(c, { version: 'calc'|'conf'|'pct' })`.
- 2026-12-18 Cuarta versión «Montos y % ajustados» (`mix`): edita montos y % en el mismo cronograma, con datos propios (`c.mixAj`, `c.mixPct`, `c.mixDec`); el cálculo usa siempre el % editado. Mapa de datos por versión: `VER_DAT`.
- 2026-12-18 Donde el % se edita (% ajustados y Montos y %), dos columnas: «% original» (valor del índice, fijo) y a su derecha «% editado» (el que usa el cálculo). Con 4 cronogramas, en pantallas ≥1000 px van de a 2 por fila.
- 2026-12-18 Cronogramas: cada ajuste lista mes por mes el % del índice que toma y su origen (Of., Man., Est., Rep., Aj.). En pantallas ≥1000 px van de a 2 por fila; en celular, uno abajo del otro. El gráfico muestra las tres versiones; en Estimación/Rezago se puede cambiar a los escenarios del calculado.
- 2026-12-18 Pestaña Resumen (`vResumen`): una línea por período con % del período (acumulado de los % mensuales = factor − 1) y monto de la versión ajustada elegida (`RVER`, por defecto «Montos y % ajustados», guardada en `alq_rver`), % y monto originales (= versión Calculado), diferencias (ajustado − original; % en p.p.) e incremento real (monto ajustado vs. monto ajustado del período anterior). Porcentajes con 2 decimales.
- 2026-12-18 Donde se edita el %, la fila del período muestra en «% original» el acumulado con los % originales. Donde se edita el monto, debajo va «Ref. original» (monto de Calculado) en un recuadro punteado, legible, marcado como solo referencia.
- 2026-12-18 Datos oficiales por GitHub Actions (desde el navegador o el entorno de Claude no se llega a INDEC/BCRA); la carga manual reemplaza al oficial del mes.

## 5. Datos técnicos de esta app
- Archivos principales: `index.html` (todo: estilos, app y bloque de versión), `sw.js`, `manifest.webmanifest`, `icono.svg`, `icono-maskable.svg`, `datos/indices.json`.
- Datos: localStorage `alq_v1` (contratos, ajustes, manual, estimaciones) y `alq_oficial` (copia de `datos/indices.json`).
- Índices oficiales: `herramientas/indices.py` + `.github/workflows/indices.yml` (diario 10:17, a mano o al cambiar el script). Commit sin etiqueta → sin Release.
- Cómo se publica: push a main → GitHub Pages (main / root).
- Cómo se prueba: `python3 pruebas/prueba.py` (Playwright con servidor local y datos inventados; controla el motor, los modos y la interfaz).
- Releases: según `ESTANDAR-VERSIONES.md` del repo home (`[major]` / `[minor]` / `[patch]` / `[skip release]`).
