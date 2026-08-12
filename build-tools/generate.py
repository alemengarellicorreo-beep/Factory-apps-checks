#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Convierte un Excel de checklist (una o varias hojas) en el index.html de la app.

Uso:
    python build-tools/generate.py <archivo.xlsx> <salida_index.html>

Reglas de lectura (por cada hoja):
  - Fila 1 = titulo de la hoja (celda A1).
  - Un SECTOR es una fila que cumple una de estas condiciones:
        a) tiene la palabra "Observaciones" en la columna C, o
        b) su texto (columna A) esta TODO EN MAYUSCULAS y viene precedido
           por una fila en blanco (o es el primer renglon de datos).
  - Debajo de cada sector, una fila por ITEM (nombre en la columna A).

Modo de puntaje por hoja (celda B1, al lado del titulo):
  - Vacio  -> binario: OK / No  (1 / 0)
  - "OK/REG/NO" (o que contenga REG o PUNTAJE) -> triple: OK / Reg / No (1 / 0,5 / 0)

Imprime por stdout una sola linea:  APP_ID|APP_NAME|OUT_NAME
"""
import sys, os, re, json
import openpyxl


def log(*a):
    print(*a, file=sys.stderr)


def slug_pkg(text):
    s = re.sub(r'[^a-z0-9]', '', text.lower())
    if not s:
        s = "app"
    if s[0].isdigit():
        s = "c" + s
    return s


def is_upper_name(a):
    letters = [c for c in a if c.isalpha()]
    return len(letters) >= 2 and all(c.isupper() for c in letters)


def detect_mode(ws):
    # Marcador en D1 (a la derecha del titulo) o B1 si la fila 1 no esta combinada.
    marks = []
    for col in (4, 2):
        v = ws.cell(row=1, column=col).value
        if v:
            marks.append(re.sub(r'[^A-Z]', '', str(v).upper()))
    norm = " ".join(marks)
    if "REG" in norm or "PUNTAJE" in norm or "TRIPLE" in norm:
        return "triple"
    return "binary"


def parse_sheet(ws):
    title = ws.cell(row=1, column=1).value
    title = str(title).strip() if title else ""
    mode = detect_mode(ws)

    sections = []
    cur = None
    prev_blank = True
    for r in range(2, ws.max_row + 1):
        a = ws.cell(row=r, column=1).value
        b = ws.cell(row=r, column=2).value
        c = ws.cell(row=r, column=3).value
        blank = (a is None or str(a).strip() == "") and (b is None or str(b).strip() == "") and (c is None or str(c).strip() == "")
        if blank:
            prev_blank = True
            continue
        a = str(a).strip() if a is not None else ""
        if a == "":
            prev_blank = False
            continue
        c_is_obs = isinstance(c, str) and c.strip().lower() == "observaciones"
        is_header = c_is_obs or (is_upper_name(a) and prev_blank)
        if is_header:
            obs_label = c.strip() if c_is_obs else "Observaciones"
            cur = {"seccion": a, "items": [], "obs": obs_label}
            sections.append(cur)
        else:
            if cur is None:
                cur = {"seccion": "GENERAL", "items": [], "obs": "Observaciones"}
                sections.append(cur)
            cur["items"].append(a)
        prev_blank = False

    return {"name": ws.title, "title": title, "mode": mode, "sections": sections}


def main():
    if len(sys.argv) < 3:
        log("Uso: python generate.py <archivo.xlsx> <salida_index.html>")
        sys.exit(1)

    xlsx_path = sys.argv[1]
    out_path = sys.argv[2]
    here = os.path.dirname(os.path.abspath(__file__))
    template_path = os.path.join(here, "template", "index.html")

    stem = os.path.splitext(os.path.basename(xlsx_path))[0].strip()
    app_name = stem
    app_id = "com.megatlon." + slug_pkg(stem)
    out_name = re.sub(r'\s+', '_', stem)

    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    sheets = [parse_sheet(ws) for ws in wb.worksheets]
    sheets = [s for s in sheets if s["sections"]]

    total_items = sum(len(sec["items"]) for s in sheets for sec in s["sections"])
    log(f"  App name : {app_name}   (id {app_id})")
    log(f"  Hojas    : {len(sheets)}")
    for s in sheets:
        n_items = sum(len(sec['items']) for sec in s['sections'])
        log(f"    - '{s['name']}'  modo={s['mode']}  sectores={len(s['sections'])}  items={n_items}")
    if total_items == 0:
        log("  ADVERTENCIA: no se detectaron items.")

    app = {"name": app_name, "key": slug_pkg(stem), "sheets": sheets}

    tpl = open(template_path, encoding="utf-8").read()
    tpl = tpl.replace("@@APP_JSON@@", json.dumps(app, ensure_ascii=False))

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(tpl)
    log(f"  -> {out_path} ({round(len(tpl.encode())/1024)} KB)")

    print(f"{app_id}|{app_name}|{out_name}")


if __name__ == "__main__":
    main()
