#!/usr/bin/env python3
"""Baja los índices oficiales y arma datos/indices.json (lo corre el flujo indices.yml).

- IPC nacional (INDEC, nivel general base dic-2016) desde la API de Series de Tiempo
  de datos.gob.ar -> variación mensual en %.
- ICL, UVA y CER (BCRA, valores diarios) desde la API de Estadísticas del BCRA.

Si una fuente falla, se conserva lo que ya había en el JSON para ese índice
(la app sigue andando con el último dato bajado y la carga manual).
Sale con código 0 si al menos una fuente respondió; 1 si fallaron todas.
"""
import csv
import io
import json
import sys
import time
import warnings
from datetime import date, datetime, timezone

import requests

SALIDA = "datos/indices.json"
DESDE_DIARIO = "2019-01-01"
UA = {"User-Agent": "calculadora-alquiler (github.com/luchorcompartidos/alquiler)"}

IPC_SERIE = "148.3_INIVELNAL_DICI_M_26"
IPC_URLS = [
    f"https://apis.datos.gob.ar/series/api/series/?ids={IPC_SERIE}&format=csv&limit=1000&start_date=2016-12-01",
    "https://infra.datos.gob.ar/catalog/sspm/dataset/145/distribution/145.3/download/"
    "indice-precios-al-consumidor-nivel-general-base-diciembre-2016-mensual.csv",
    f"https://apis.datos.gob.ar/series/api/series/?ids={IPC_SERIE}&format=csv&limit=5000",
]
BCRA_BASES = [
    "https://api.bcra.gob.ar/estadisticas/v4.0/monetarias",
    "https://api.bcra.gob.ar/estadisticas/v3.0/monetarias",
]
# Para buscar la variable por su descripción; si no aparece, se usa el id conocido.
BCRA_VARS = {
    "ICL": (["contratos de locaci", "icl"], 40),
    "UVA": (["unidad de valor adquisitivo", "uva"], 31),
    "CER": (["coeficiente de estabilizaci", "cer"], 30),
}


def get(url, intentos=3, **kw):
    """GET con reintentos (datos.gob.ar a veces tarda o corta)."""
    for n in range(intentos):
        try:
            return _get(url, **kw)
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            print(f"::warning::intento {n + 1} de {intentos} falló ({url}): {e}")
            if n == intentos - 1:
                raise
            time.sleep(10 * (n + 1))


def _get(url, **kw):
    """GET con reintento sin verificar el certificado solo para el BCRA,
    cuyo certificado suele venir sin la cadena intermedia (los datos son públicos)."""
    try:
        r = requests.get(url, headers=UA, timeout=180, **kw)
    except requests.exceptions.SSLError:
        if "bcra.gob.ar" not in url:
            raise
        print(f"::warning::Certificado del BCRA no verificable; se reintenta sin verificar: {url}")
        warnings.filterwarnings("ignore")
        r = requests.get(url, headers=UA, timeout=180, verify=False, **kw)
    r.raise_for_status()
    return r


def ipc():
    ultimo_error = None
    for url in IPC_URLS:
        try:
            texto = get(url).text
            filas = list(csv.reader(io.StringIO(texto.lstrip("\ufeff"))))
            cab = [c.strip().lower() for c in filas[0]]
            col = next((i for i, c in enumerate(cab) if c in (IPC_SERIE.lower(), "ipc_ng_nacional", "ipc_nivel_general_nacional")), None)
            if col is None:
                col = next((i for i, c in enumerate(cab) if "nacional" in c), 1)
            niveles = []
            for f in filas[1:]:
                if len(f) <= col or not f[col].strip():
                    continue
                niveles.append((f[0][:7], float(f[col])))
            niveles.sort()
            if len(niveles) < 24:
                raise ValueError(f"muy pocos datos ({len(niveles)})")
            datos = {}
            for (m0, n0), (m1, n1) in zip(niveles, niveles[1:]):
                datos[m1] = round((n1 / n0 - 1) * 100, 4)
            return {"tipo": "mensual", "fuente": "INDEC (datos.gob.ar)", "datos": datos}
        except Exception as e:  # noqa: BLE001
            ultimo_error = e
            print(f"::warning::IPC: falló {url}: {e}")
    raise RuntimeError(f"IPC sin datos: {ultimo_error}")


def bcra_lista(base):
    j = get(base).json()
    return j.get("results") or []


def bcra_serie(base, idv):
    hasta = date.today().replace(year=date.today().year + 1).isoformat()
    puntos, offset = {}, 0
    while True:
        url = f"{base}/{idv}?desde={DESDE_DIARIO}&hasta={hasta}&limit=3000&offset={offset}"
        j = get(url).json()
        res = j.get("results") or []
        nuevos = 0
        for item in res:
            detalle = item.get("detalle")
            for p in (detalle if isinstance(detalle, list) else [item]):
                f, v = p.get("fecha"), p.get("valor")
                if f and v is not None:
                    puntos[str(f)[:10]] = float(v)
                    nuevos += 1
        meta = (j.get("metadata") or {}).get("resultset") or {}
        total = meta.get("count")
        offset += 3000
        if not nuevos or (total is not None and offset >= int(total)) or nuevos < 3000:
            break
    return dict(sorted(puntos.items()))


def bcra():
    salida, ultimo_error = {}, None
    for base in BCRA_BASES:
        try:
            lista = bcra_lista(base)
        except Exception as e:  # noqa: BLE001
            ultimo_error = e
            print(f"::warning::BCRA: no responde {base}: {e}")
            continue
        for clave, (palabras, id_conocido) in BCRA_VARS.items():
            if clave in salida:
                continue
            idv = id_conocido
            for v in lista:
                desc = str(v.get("descripcion", "")).lower()
                if all(p in desc for p in palabras[:1]) or f"({palabras[1]})" in desc:
                    idv = v.get("idVariable", idv)
                    break
            try:
                datos = bcra_serie(base, idv)
                if len(datos) < 100:
                    raise ValueError(f"muy pocos datos ({len(datos)})")
                salida[clave] = {"tipo": "diario", "fuente": f"BCRA (variable {idv})", "datos": datos}
                print(f"{clave}: {len(datos)} valores, último {list(datos)[-1]}")
            except Exception as e:  # noqa: BLE001
                ultimo_error = e
                print(f"::warning::BCRA {clave} ({base}, id {idv}): {e}")
        if len(salida) == len(BCRA_VARS):
            break
    return salida, ultimo_error


def main():
    try:
        with open(SALIDA, encoding="utf-8") as fh:
            actual = json.load(fh)
    except Exception:  # noqa: BLE001
        actual = {}
    nuevo = {k: v for k, v in actual.items() if isinstance(v, dict) and "datos" in v}
    ok = 0
    try:
        nuevo["IPC"] = ipc()
        ok += 1
        print(f"IPC: {len(nuevo['IPC']['datos'])} meses, último {list(nuevo['IPC']['datos'])[-1]}")
    except Exception as e:  # noqa: BLE001
        print(f"::error::{e}")
    diarios, err = bcra()
    nuevo.update(diarios)
    ok += len(diarios)
    if len(diarios) < len(BCRA_VARS):
        print(f"::error::BCRA incompleto ({', '.join(diarios) or 'nada'}): {err}")
    nuevo["generado"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not ok:
        print("::error::No respondió ninguna fuente; no se cambia el archivo.")
        return 1
    with open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump(nuevo, fh, ensure_ascii=False, separators=(",", ":"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
