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
| Última versión (Release) | v0.0.1 — 2026-12-18 |
| Se conecta con | ninguno (datos oficiales bajados por GitHub Actions a `datos/indices.json`) |
| Dispositivos viejos (Android 5/6) | No aplica (sin APK) |
| Guías del repo home que aplican | ESTANDAR-VERSIONES.md; GUIA-TECNICA.md: «Entorno de Claude para probar», «Web instalable (PWA)», «Fechas "hoy" en JavaScript», «Datos públicos de referencia» |

## 2. Etapa actual
**Etapa 1.0 — Primera versión completa**
- Objetivo: que el usuario la pruebe con sus contratos reales y que el flujo de índices baje los datos oficiales.
- En curso: falta la prueba del usuario. «Actualizar índices» ya corre bien (IPC hasta nov-2026; ICL, UVA y CER hasta ene-2027).

## 3. Pendientes (en orden: el primero es la próxima tarea)
1. Probar la app publicada con un contrato real (IPC y, si hay, ICL) — listo cuando: el cálculo coincide con el de la inmobiliaria o el contrato.
2. Sumar la app a Mi Panel, a la caja de apps (`mapa-apps.md`) y a la tabla de ESTANDAR-VERSIONES.md del repo home.
3. Ideas: fuente automática para IPC CABA y Casa Propia; aviso de próximo ajuste; compartir el cronograma.
- Dudas abiertas: los ids de la API del BCRA (ICL 40, UVA 31, CER 30) se buscan por descripción; si el BCRA cambia la API, mirar el log del flujo.

## 4. Decisiones vigentes
- 2026-12-18 Índices configurables en Ajustes: IPC (por defecto) e ICL habilitados; IPC CABA, Casa Propia, UVA, CER y fijo, deshabilitados hasta que se habiliten.
- 2026-12-18 Modos para meses sin dato publicado: Conservador (repite el último publicado), Estimación (valor del escenario elegido; si falta, repite y marca) y Rezago (corre la ventana N meses, 1 por defecto; en el ajuste de este mes o del próximo, hasta el último mes publicado).
- 2026-12-18 Ventana: índices mensuales toman los N meses anteriores al mes de ajuste; diarios, cociente entre el día de ajuste y el del ajuste anterior (día de la fecha de inicio). Todo se maneja como variación mensual.
- 2026-12-18 IPC: la API de Series (apis.datos.gob.ar) da 504 o tarda desde Actions; el flujo prueba también el CSV del dataset 145 en infra.datos.gob.ar, que respondió. BCRA respondió con la API v4.0.
- 2026-12-18 Datos oficiales por GitHub Actions (desde el navegador o el entorno de Claude no se llega a INDEC/BCRA); la carga manual reemplaza al oficial del mes.

## 5. Datos técnicos de esta app
- Archivos principales: `index.html` (todo: estilos, app y bloque de versión), `sw.js`, `manifest.webmanifest`, `icono.svg`, `icono-maskable.svg`, `datos/indices.json`.
- Datos: localStorage `alq_v1` (contratos, ajustes, manual, estimaciones) y `alq_oficial` (copia de `datos/indices.json`).
- Índices oficiales: `herramientas/indices.py` + `.github/workflows/indices.yml` (diario 10:17, a mano o al cambiar el script). Commit sin etiqueta → sin Release.
- Cómo se publica: push a main → GitHub Pages (main / root).
- Cómo se prueba: `python3 pruebas/prueba.py` (Playwright con servidor local y datos inventados; controla el motor, los modos y la interfaz).
- Releases: según `ESTANDAR-VERSIONES.md` del repo home (`[major]` / `[minor]` / `[patch]` / `[skip release]`).
