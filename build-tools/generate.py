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


# ---------------- STOCK ----------------
def find_stock_header(ws):
    """Devuelve (fila_header, {col_name: idx}) si la hoja parece de stock, si no None."""
    for r in range(1, min(ws.max_row, 8) + 1):
        row = {}
        for c in range(1, ws.max_column + 1):
            v = ws.cell(row=r, column=c).value
            if isinstance(v, str):
                row[v.strip().upper()] = c
        keys = " ".join(row.keys())
        if "IDEAL" in keys and "REAL" in keys:
            cols = {}
            for k, idx in row.items():
                if "IDEAL" in k: cols["ideal"] = idx
                elif "REAL" in k: cols["real"] = idx
                elif "DESVIO" in k or "DESV" in k: cols["desvio"] = idx
                elif "ESTADO" in k: cols["estado"] = idx
                elif "OBSERVAC" in k: cols["obs"] = idx
                elif "MATERIAL" in k: cols["item"] = idx
            cols.setdefault("item", 1)
            return r, cols
    return None


def is_stock_file(wb):
    for ws in wb.worksheets:
        if find_stock_header(ws):
            return True
    return False


def parse_stock_sheet(ws):
    hdr = find_stock_header(ws)
    if not hdr:
        return None
    hrow, cols = hdr
    title = ws.cell(row=1, column=2).value
    title = str(title).strip() if title else ws.title
    period = ws.cell(row=2, column=2).value
    period = str(period).strip() if period else ""
    items = []
    icol = cols.get("item", 1)
    ideal_col = cols.get("ideal")
    for r in range(hrow + 1, ws.max_row + 1):
        name = ws.cell(row=r, column=icol).value
        if name is None or str(name).strip() == "":
            continue
        ideal = ws.cell(row=r, column=ideal_col).value if ideal_col else None
        try:
            ideal = int(ideal)
        except (TypeError, ValueError):
            ideal = 0
        items.append({"name": str(name).strip(), "ideal": ideal})
    return {"name": ws.title, "title": title, "period": period, "items": items}


# ---------------- CHECKLIST ----------------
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

    stem = os.path.splitext(os.path.basename(xlsx_path))[0].strip()
    app_name = stem
    app_id = "com.megatlon." + slug_pkg(stem)
    out_name = re.sub(r'\s+', '_', stem)

    wb = openpyxl.load_workbook(xlsx_path, data_only=True)

    if is_stock_file(wb):
        sheets = [parse_stock_sheet(ws) for ws in wb.worksheets]
        sheets = [s for s in sheets if s and s["items"]]
        total = sum(len(s["items"]) for s in sheets)
        log(f"  App name : {app_name}   (id {app_id})")
        log(f"  Tipo     : STOCK | hojas: {len(sheets)}")
        for s in sheets:
            log(f"    - '{s['name']}'  items={len(s['items'])}")
        app = {"name": app_name, "key": slug_pkg(stem), "type": "stock", "sheets": sheets}
        template_path = os.path.join(here, "template-stock", "index.html")
    else:
        sheets = [parse_sheet(ws) for ws in wb.worksheets]
        sheets = [s for s in sheets if s["sections"]]
        total = sum(len(sec["items"]) for s in sheets for sec in s["sections"])
        log(f"  App name : {app_name}   (id {app_id})")
        log(f"  Tipo     : CHECKLIST | hojas: {len(sheets)}")
        for s in sheets:
            n_items = sum(len(sec['items']) for sec in s['sections'])
            log(f"    - '{s['name']}'  modo={s['mode']}  sectores={len(s['sections'])}  items={n_items}")
        app = {"name": app_name, "key": slug_pkg(stem), "sheets": sheets}
        template_path = os.path.join(here, "template", "index.html")

    if total == 0:
        log("  ADVERTENCIA: no se detectaron items.")

    tpl = open(template_path, encoding="utf-8").read()
    tpl = tpl.replace("@@APP_JSON@@", json.dumps(app, ensure_ascii=False))

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(tpl)
    log(f"  -> {out_path} ({round(len(tpl.encode())/1024)} KB)")

    print(f"{app_id}|{app_name}|{out_name}")


if __name__ == "__main__":
    main()
