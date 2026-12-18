#!/usr/bin/env python3
"""Prueba de la Calculadora de Alquiler con datos sintéticos (no son los oficiales).

Uso: python3 pruebas/prueba.py   (desde la raíz del repo; necesita playwright)
Copia la app a una carpeta temporal con un datos/indices.json inventado, la sirve en local
y controla el motor de cálculo en los tres modos, la carga manual, los escenarios y la interfaz.
"""
import functools
import http.server
import json
import os
import shutil
import sys
import tempfile
import threading


class Silencioso(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass
from datetime import date, timedelta

from playwright.sync_api import sync_playwright

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOY = date.today()


def ym(i):
    return f"{i // 12}-{i % 12 + 1:02d}"


def datos_sinteticos():
    hoy_i = HOY.year * 12 + HOY.month - 1
    ipc = {}
    # IPC: 2,0 % todos los meses hasta 2 meses antes del actual, salvo 3 meses conocidos
    for i in range(2024 * 12, hoy_i - 1):
        ipc[ym(i)] = 2.0
    ipc["2025-11"], ipc["2025-12"], ipc["2026-01"] = 2.5, 2.8, 2.9
    # ICL diario: crece 1 % por mes (compuesto), hasta hoy - 3 días
    icl, d, v = {}, date(2024, 1, 1), 10.0
    while d <= HOY - timedelta(days=3):
        icl[d.isoformat()] = round(v, 6)
        v *= 1.01 ** (1 / 30.4375)
        d += timedelta(days=1)
    return {"generado": "2026-12-18T12:00:00Z",
            "IPC": {"tipo": "mensual", "fuente": "prueba", "datos": ipc},
            "ICL": {"tipo": "diario", "fuente": "prueba", "datos": icl}}, hoy_i


def main():
    tmp = tempfile.mkdtemp()
    for f in ["index.html", "sw.js", "manifest.webmanifest", "icono.svg", "icono-maskable.svg"]:
        shutil.copy(os.path.join(RAIZ, f), tmp)
    os.makedirs(os.path.join(tmp, "datos"))
    datos, hoy_i = datos_sinteticos()
    json.dump(datos, open(os.path.join(tmp, "datos", "indices.json"), "w"))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Silencioso, directory=tmp))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/index.html"
    fallas = []

    def ok(cond, msg):
        print(("OK   " if cond else "FALLA ") + msg)
        if not cond:
            fallas.append(msg)

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--no-proxy-server"])
        pg = b.new_page(viewport={"width": 1100, "height": 900})
        errores = []
        pg.on("pageerror", lambda e: errores.append(str(e)))
        pg.route("https://api.github.com/**", lambda r: r.fulfill(status=200, body="[]", content_type="application/json"))
        pg.goto(url)
        pg.wait_for_function("Object.keys(OF).length > 1")

        # 1) Ejemplo de la prensa: nov-2025, trimestral, $300.000 → feb-2026 = 300000 × 1,025 × 1,028 × 1,029
        r = pg.evaluate("""() => { const c={monto:300000,inicio:'2025-11-15',duracion:24,freq:3,indice:'IPC',modo:'conservador',rezago:1};
            return calcular(c).filas[1]; }""")
        esperado = 300000 * 1.025 * 1.028 * 1.029
        ok(abs(r["monto"] - esperado) < 0.01, f"IPC trimestral feb-2026: {r['monto']:.2f} (esperado {esperado:.2f}, +{r['pct']:.2f} %)")
        ok([m["i"] for m in r["meses"]] == [2025 * 12 + 10, 2025 * 12 + 11, 2026 * 12], "toma nov, dic y ene")

        # 2) Modos en el ajuste que cae en el mes actual + 1 (ventana con meses sin publicar)
        base = f"{{monto:100000,inicio:'{ym(hoy_i - 2)}-01',duracion:12,freq:3,indice:'IPC',rezago:1,escenario:'base'}}"
        pg.evaluate("() => { S.estim.base.IPC = {}; }")
        ult = pg.evaluate("ultimoPublicado('IPC',1)")
        ok(ult == hoy_i - 2, f"último IPC publicado = {ym(ult)}")
        cons = pg.evaluate(f"() => calcular({base},{{modo:'conservador'}}).filas[1]")
        ok(all(m["v"] == 2.0 for m in cons["meses"]) and cons["estado"] == "estimado", "Conservador replica 2,0 % y marca estimado")
        pg.evaluate(f"() => {{ S.estim.base.IPC = {{ '{ym(hoy_i - 1)}': 5, '{ym(hoy_i)}': 5 }}; }}")
        est = pg.evaluate(f"() => calcular({base},{{modo:'estimacion'}}).filas[1]")
        vals = [m["v"] for m in est["meses"]]
        ok(vals == [2.0, 5, 5], f"Estimación usa las estimaciones: {vals}")
        rez = pg.evaluate(f"() => calcular({base},{{modo:'rezago'}}).filas[1]")
        ok([m["i"] for m in rez["meses"]] == [hoy_i - 4, hoy_i - 3, hoy_i - 2] and rez["estado"] == "real",
           "Rezago termina en el último mes publicado y queda con datos publicados")

        # 3) Carga manual reemplaza al oficial
        pg.evaluate("() => { S.manual.IPC = {'2026-01': 3.5}; }")
        r = pg.evaluate("() => calcular({monto:300000,inicio:'2025-11-15',duracion:24,freq:3,indice:'IPC',modo:'conservador'}).filas[1]")
        ok(abs(r["monto"] - 300000 * 1.025 * 1.028 * 1.035) < 0.01, "valor manual reemplaza al oficial")
        pg.evaluate("() => { S.manual = {}; S.estim.base = {}; }")

        # 4) ICL: crece 1 %/mes → ajuste anual ≈ 12,68 %
        r = pg.evaluate("() => calcular({monto:100000,inicio:'2024-03-10',duracion:36,freq:12,indice:'ICL',modo:'conservador'}).filas[1]")
        ok(abs(r["pct"] - (1.01 ** 12 - 1) * 100) < 0.2, f"ICL anual ≈ 12,68 %: {r['pct']:.3f} %")

        # 5) Porcentaje fijo y redondeo
        r = pg.evaluate("() => { S.ajustes.redondeo = 1000; const x = calcular({monto:123456,inicio:'2026-01-01',duracion:12,freq:6,indice:'FIJO',fijo:10}).filas[1]; S.ajustes.redondeo = 0; return x; }")
        ok(r["monto"] == 136000, f"fijo 10 % con redondeo a $1.000: {r['monto']}")

        # 6) Interfaz: contrato nuevo, cambiar modo, gráfico, cronograma, índices, ajustes
        pg.click("text=+ Nuevo contrato")
        pg.wait_for_selector("#graf svg")
        ok(pg.locator(".crono").count() == 4, "cuatro cronogramas en pantalla")
        filas = pg.locator(".ctbl tr.aj").count()
        ok(filas == 32, f"cronogramas con {filas} filas de período (8 × 4)")
        meses = pg.locator(".ctbl tr.mes").count()
        ok(meses == 84, f"índice mes a mes: {meses} filas (7 ajustes × 3 meses × 4 versiones)")
        cab = [pg.locator(".crono").nth(k).locator("thead").inner_text() for k in range(4)]
        ok("% original" not in cab[0] and "% original" not in cab[1] and all("% original" in x and "% editado" in x for x in cab[2:]), "columnas % original y % editado solo donde se edita el %")
        ok(pg.locator(".vtbl").count() >= 2, "resumen y próximo ajuste con las cuatro versiones")
        # Montos confirmados: solo cambia esa versión
        calc1 = pg.evaluate("calcular(contratoActual()).filas[1].monto")
        inp = pg.locator("input[data-aj='1'][data-ver='conf']")
        inp.fill("600000")
        inp.dispatch_event("change")
        r = pg.evaluate("(() => { const c = contratoActual(); return [calcular(c).filas[1].monto, calcular(c,{version:'conf'}).filas[1].monto, calcular(c,{version:'conf'}).filas[2].monto]; })()")
        ok(r[0] == calc1 and r[1] == 600000 and r[2] > 600000, f"montos confirmados no tocan el calculado: {r}")
        # % ajustados: mes manual y redondeo a 1 decimal
        ym1 = pg.evaluate("idxYm(calcular(contratoActual()).filas[1].meses[0].i)")
        pm = pg.locator(f".crono:nth-child(3) input[data-pm='{ym1}']").first
        orig = pg.locator(".crono:nth-child(3) tr.mes td.po").first.inner_text()
        pm.fill("10")
        pm.dispatch_event("change")
        r = pg.evaluate("(() => { const c = contratoActual(); return [c.pctMan, calcular(c,{version:'pct'}).filas[1].meses[0], calcular(c).filas[1].meses[0].v]; })()")
        ok(r[1]["v"] == 10 and r[1]["src"] == "ajustado" and r[2] != 10, f"% ajustado a mano solo en esa versión: {r[0]}")
        orig2 = pg.locator(".crono:nth-child(3) tr.mes td.po").first.inner_text()
        ok(orig == orig2 and "10" not in orig2.split(",")[0], f"la columna % original no cambia al editar: {orig2}")
        # Montos y % ajustados: las dos ediciones en el mismo cronograma, con datos propios
        pmx = pg.locator(f".crono:nth-child(4) input[data-pm='{ym1}']").first
        pmx.fill("20"); pmx.dispatch_event("change")
        r = pg.evaluate("(() => { const c = contratoActual(); const m = calcular(c,{version:'mix'}); return [m.filas[1].meses[0].v, m.filas[1].factor, calcular(c,{version:'pct'}).filas[1].meses[0].v, Object.keys(c.mixPct)]; })()")
        ok(r[0] == 20 and r[2] == 10 and r[1] > 1.2, f"montos y %: usa el % editado y no toca % ajustados: {r}")
        mx = pg.locator("input[data-aj='2'][data-ver='mix']")
        mx.fill("900000"); mx.dispatch_event("change")
        r = pg.evaluate("(() => { const c = contratoActual(); const m = calcular(c,{version:'mix'}); return [m.filas[2].monto, m.filas[3].monto / m.filas[3].factor, calcular(c,{version:'conf'}).filas[2].monto === 900000, c.mixAj]; })()")
        ok(r[0] == 900000 and abs(r[1] - 900000) < 0.01 and not r[2], f"montos y %: el monto cargado se usa y los siguientes parten de ahí: {r}")
        # v0.0.4: referencia del monto original, % acumulado original y pestaña Resumen
        refs = pg.locator(".crono:nth-child(4) .ref")
        calc2 = pg.evaluate("fmt$(calcular(contratoActual()).filas[2].monto)")
        ok(refs.count() >= 2 and calc2 in refs.nth(1).inner_text(), f"montos y %: se ve la referencia del monto original: {calc2}")
        ok(pg.locator(".crono:nth-child(2) .ref").count() >= 1 and pg.locator(".crono:nth-child(3) .ref").count() == 0, "la referencia aparece solo donde se edita el monto")
        acu = pg.locator(".crono:nth-child(4) tr.aj td.acu").nth(1).inner_text()
        esp = pg.evaluate("(() => { const f = calcular(contratoActual()).filas[1]; return fmtPct((f.factor - 1) * 100); })()")
        ok(acu == esp, f"% acumulado original del período: {acu} vs {esp}")
        pg.click("nav button[data-tab=resumen]")
        pg.wait_for_selector(".rtbl")
        ok(pg.locator(".rtbl tbody tr").count() == pg.evaluate("calcular(contratoActual()).filas.length"), "Resumen: una línea por período")
        r = pg.evaluate("""(() => { const c = contratoActual(), a = calcular(c,{version:'mix'}), o = calcular(c); const td = [...document.querySelectorAll('.rtbl tbody tr')][2].querySelectorAll('td');
          return [td[2].innerText.includes(fmt$(900000)), td[4].innerText.trim() === fmt$(o.filas[2].monto), td[7].innerText.trim() === fmtPct((900000 / a.filas[1].monto - 1) * 100),
            [...document.querySelectorAll('.rtbl tbody tr')][1].querySelectorAll('td')[5].innerText.trim() === ('+' + fmtPct((a.filas[1].factor - o.filas[1].factor) * 100))]; })()""")
        ok(all(r), f"Resumen: montos, diferencia de % e incremento real: {r}")
        pg.select_option("select[data-a=rver]", "conf")
        ok("Montos confirmados" in pg.locator("#v-resumen p.mut").inner_text(), "Resumen: se puede cambiar la versión ajustada")
        pg.screenshot(path=os.path.join(tmp, "resumen.png"), full_page=True)
        pg.select_option("select[data-a=rver]", "mix")
        pg.click("nav button[data-tab=contratos]")
        pg.evaluate("(() => { const c = contratoActual(); c.mixAj = {}; c.mixPct = {}; guardar(); render(); })()")
        pg.evaluate("(() => { const c = contratoActual(); c.pctMan = {}; c.pctDec = '1'; S.manual.IPC = {}; S.manual.IPC[idxYm(calcular(c).filas[1].meses[1].i)] = 2.37; guardar(); render(); })()")
        r = pg.evaluate("(() => { const c = contratoActual(); return [calcular(c).filas[1].meses[1].v, calcular(c,{version:'pct'}).filas[1].meses[1].v]; })()")
        ok(r == [2.37, 2.4], f"redondeo a 1 decimal en % ajustados: {r}")
        pg.evaluate("(() => { S.manual = {}; const c = contratoActual(); c.pctDec = ''; guardar(); render(); })()")
        pg.click("label:has(input[name=modo][value=estimacion])")
        pg.wait_for_selector(".legend")
        ok(pg.locator(".legend span.sw").count() == 4, "el gráfico muestra las cuatro versiones")
        pg.click("label:has(input[name=gv][value=escenarios])")
        ok("Pesimista" in pg.locator(".legend").inner_text(), "en Estimación el gráfico puede comparar los 3 escenarios")
        pg.hover("#ghit", position={"x": 200, "y": 100})
        ok(pg.locator(".chart .tip").is_visible(), "tooltip del gráfico")
        pg.click("nav button[data-tab=indices]")
        pg.wait_for_selector(".grid")
        pg.click("label:has(input[name=vista][value=base])")
        pg.fill("#rVal", "3")
        pg.click("button[data-a=rellenar]")
        n = pg.evaluate("Object.keys(S.estim.base.IPC||{}).length")
        ok(n == 24, f"Completar escenario: {n} meses")
        pg.click("label:has(input[name=vista][value=datos])")
        celda = pg.locator(f"input[data-ym='{ym(hoy_i - 2)}']")
        celda.fill("4,2")
        celda.dispatch_event("change")
        ok(pg.evaluate(f"S.manual.IPC['{ym(hoy_i - 2)}']") == 4.2, "edición manual en la grilla (coma decimal)")
        pg.click("nav button[data-tab=ajustes]")
        pg.check("input[data-hab=UVA]")
        ok(pg.evaluate("S.ajustes.habilitados.UVA") is True, "habilitar UVA en Ajustes")
        pg.click("nav button[data-tab=contratos]")
        ok(pg.locator("select[data-f=indice] option[value=UVA]").count() == 1, "UVA aparece en la lista del contrato")
        ok(pg.locator("select[data-f=indice] option[value=CER]").count() == 0, "CER deshabilitado no aparece")
        pg.screenshot(path=os.path.join(tmp, "contratos.png"), full_page=True)
        pg.emulate_media(color_scheme="dark")
        pg.reload()
        pg.wait_for_selector("#graf svg")
        pg.screenshot(path=os.path.join(tmp, "oscuro.png"))
        pg.set_viewport_size({"width": 1440, "height": 900})
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(tmp, "ancho.png"), full_page=True)
        pg.set_viewport_size({"width": 390, "height": 844})
        pg.wait_for_timeout(500)
        pg.screenshot(path=os.path.join(tmp, "celular.png"), full_page=True)
        ok(not errores, f"sin errores de JavaScript {errores}")
        b.close()
    srv.shutdown()
    print("Capturas en", tmp)
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
