# Fábrica de Apps de Check — MEGATLON

Convierte un Excel de checklist en una APK Android, sin programar.
Vos dejás uno (o varios) Excel en la carpeta `checklists/` y GitHub te
devuelve una APK por cada uno. Las apps funcionan 100% OFFLINE y exportan
el Excel con el mismo formato (verde = OK, rojo = No OK) a Descargas o por mail.

---

## Puesta en marcha (una sola vez)

1. Creá un repositorio nuevo en https://github.com (ej: `check-factory`).
2. Subí TODO el contenido de esta carpeta (incluida `.github`, `build-tools`,
   `app`, `gradle`, `checklists`, etc.).
   - En Mac, mostrá archivos ocultos con Cmd+Shift+. antes de arrastrar `.github`.
3. Andá a la pestaña **Actions**. Se compila solo y, al terminar, en **Artifacts**
   vas a tener las APKs. Ya viene con un checklist de ejemplo (Rosario) en `checklists/`.

---

## Crear una app nueva (el día a día)

1. Tomá la plantilla `plantilla/PLANTILLA - Check.xlsx` (o copiá un Excel ya hecho).
2. Completala siguiendo la hoja **INSTRUCCIONES** que trae adentro:
   - Título del check en la celda **A1**.
   - Cada **sector**: nombre en columna A + la palabra **Observaciones** en columna C.
   - Debajo de cada sector, un **ítem por fila** (nombre en columna A).
3. Guardá el archivo con un nombre claro. **Ese nombre será el nombre de la app.**
   Ej: `Recorrida Instalaciones - Fisherton.xlsx`, `Check Máquinas - Rosario.xlsx`.
4. Subí ese `.xlsx` a la carpeta **`checklists/`** del repo (Add file → Upload) y **Commit**.
5. GitHub compila solo. En **Actions → (última corrida) → Artifacts → APKs** descargás
   el ZIP con la/las APK. Cada Excel produce su propia APK (nombre = nombre del archivo).

> Para actualizar una app existente: editás/reemplazás su `.xlsx` en `checklists/`,
> commit, y descargás la APK nueva. Se instala encima de la vieja.

---




## Dos tipos de app (se detectan solos)

La fábrica reconoce sola qué clase de Excel dejaste:

- **Checklist** (recorridas/inspecciones): cada ítem se marca OK/No (o OK/Reg/No
  si la hoja tiene `OK/REG/NO` en D1). Es el caso de Rosario y Pileta.
- **Control de stock**: si una hoja tiene encabezados **IDEAL** y **REAL**
  (fila de títulos: MATERIALES | IDEAL | REAL | DESVIO | ESTADO | OBSERVACIONES),
  se arma la app de inventario:
    - REAL arranca en el valor IDEAL, con botones – / + (y se puede tipear).
    - DESVIO se calcula solo (REAL - IDEAL) y se muestra en vivo.
    - ESTADO con 3 botones: Ok (verde) / C. Parcial (amarillo) / C. Total (rojo).
    - Observaciones a texto libre.
  El Excel exportado respeta las pestañas, pone la fórmula del desvío y pinta el estado.

En ambos casos: una pestaña del Excel = una solapa en la app. Y el nombre del
archivo sigue siendo el nombre de la app.

---

## Varias pestañas y puntaje

- Si el Excel tiene **varias pestañas**, la app las muestra como **solapas** arriba
  (una por hoja). Cada hoja mantiene sus sectores e ítems.
- Por defecto cada ítem se marca **OK / No** (1 / 0).
- Para que una hoja use **OK / Reg / No** (puntaje 1 / 0,5 / 0), escribí
  **`OK/REG/NO`** en la celda **D1** de esa hoja (a la derecha del título).
  El Excel que exporta la app respeta ese puntaje y lo pinta:
  verde = 1, amarillo = 0,5, rojo = 0.
- Los sectores se detectan solos: sirve tanto que el nombre esté en MAYÚSCULAS
  como que tenga la palabra "Observaciones" en la columna C.

---

## Actualizaciones sin conflicto (firma fija)

Todas las APKs se firman con una llave fija incluida en `app/keystore/checkgym.jks`.
Gracias a eso, cuando recompilás una app y la instalás encima de la anterior,
se actualiza en el lugar **sin pedir desinstalar y sin perder los datos cargados**.
(No hace falta que toques nada de esto; ya viene configurado.)

---

## Instalar la APK en el teléfono

1. Pasá el `.apk` al celular (mail / WhatsApp / Drive) y abrilo.
2. Si aparece "Play Protect": tocá **Más detalles → Instalar de todos modos**
   (es normal en apps fuera del Play Store; es tu propia app).
3. Permití "instalar apps de origen desconocido" e instalá.

---

## Cómo funciona por dentro (por si algún día lo tocás)

- `checklists/*.xlsx` … un Excel = una app.
- `build-tools/generate.py` … lee el Excel y arma el `index.html` de la app.
- `build-tools/template/index.html` … la app base (UI + motor de Excel), con huecos
  que el generador rellena (título, nombre, listado).
- `app/` … proyecto Android (WebView + guardar/compartir nativo).
- `.github/workflows/build-apks.yml` … recorre cada Excel, genera y compila su APK.

Nada de esto usa internet en el teléfono ni envía datos: todo corre local en el celular.
