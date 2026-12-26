# -*- coding: utf-8 -*-
"""Integrador local de un módulo terminológico externo para Lotkat.

Este repositorio NO distribuye el contenido de ningún tesauro.
El CSV de importación debe obtenerse por separado y colocarse junto a este archivo.
El script solo modifica archivos locales del equipo; no escribe en GitHub.
"""
import csv
import io
import json
import os
import re
import shutil
import unicodedata
import urllib.request
from datetime import datetime
from pathlib import Path

FIELDS = ["category", "term", "contexts", "weight", "family", "synonyms", "related"]
BASE_URL = "https://raw.githubusercontent.com/hidralisco-kw/bibliopredict-diccionario/main/diccionario.csv"
HERE = Path(__file__).resolve().parent
DEFAULT_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "BiblioPredict"
APP_DIR = Path(os.environ.get("BIBLIOPREDICT_DATA_DIR", str(DEFAULT_DIR))).expanduser()
IMPORT_NAME = "tesauro_csic_2002_import_lotkat.csv"


def norm(value):
    value = unicodedata.normalize("NFKD", str(value or "").lower())
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[^\w]+", " ", value)).strip()


def read_rows(text):
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not reader.fieldnames or not {"category", "term"}.issubset(reader.fieldnames):
        raise ValueError("El CSV no contiene las columnas category y term.")
    result = []
    for raw in reader:
        row = {k: (raw.get(k) or "").strip() for k in FIELDS}
        if row["category"] and row["term"]:
            result.append(row)
    return result


def read_file(path):
    return path.read_text(encoding="utf-8-sig")


def combine_pipe(old, new):
    values, seen = [], set()
    for value in (str(old or "") + "|" + str(new or "")).split("|"):
        value = value.strip().lower()
        key = norm(value)
        if key and key not in seen:
            values.append(value)
            seen.add(key)
    return "|".join(values)


def get_base():
    try:
        request = urllib.request.Request(BASE_URL, headers={"User-Agent": "Lotkat-local-integrator/1.0"})
        with urllib.request.urlopen(request, timeout=15) as response:
            rows = read_rows(response.read(3_000_000).decode("utf-8-sig"))
        if len(rows) < 100:
            raise ValueError("La respuesta de GitHub parece incompleta.")
        return rows, "GitHub"
    except Exception as remote_error:
        for candidate in (APP_DIR / "diccionario_cache.csv", APP_DIR / "diccionario.csv"):
            if candidate.exists():
                rows = read_rows(read_file(candidate))
                if rows:
                    return rows, candidate.name
        raise RuntimeError("No se pudo descargar el diccionario base ni se encontró una copia local. "
                           "Detalle: " + str(remote_error))


def main():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    import_path = HERE / IMPORT_NAME
    if not import_path.exists():
        import_path = APP_DIR / IMPORT_NAME
    if not import_path.exists():
        raise FileNotFoundError("Falta " + IMPORT_NAME +
                                ". Colócalo junto al integrador o en " + str(APP_DIR))

    incoming = read_rows(read_file(import_path))
    if len(incoming) != 914:
        raise ValueError("Se esperaban 914 descriptores preferentes; se encontraron " + str(len(incoming)) + ".")

    base, origin = get_base()
    index = {}
    for row in base:
        index.setdefault(norm(row["term"]), []).append(row)

    added = enriched = 0
    for inc in incoming:
        key = norm(inc["term"])
        target = next((r for r in index.get(key, [])
                       if r["category"].lower() in {"keyword", "information"}), None)
        if target is None:
            target = dict(inc)
            target["category"] = "keyword"
            base.append(target)
            index.setdefault(key, []).append(target)
            added += 1
        else:
            before = (target["synonyms"], target["related"], target["family"])
            target["synonyms"] = combine_pipe(target["synonyms"], inc["synonyms"])
            target["related"] = combine_pipe(target["related"], inc["related"])
            if not target["contexts"] and inc["contexts"]:
                target["contexts"] = inc["contexts"]
            if not target["family"]:
                target["family"] = inc["family"]
            if before != (target["synonyms"], target["related"], target["family"]):
                enriched += 1

    for row in base:
        for field in ("category", "term", "family"):
            row[field] = (row[field] or "").strip().lower()
        for field in ("synonyms", "related"):
            row[field] = combine_pipe("", row[field])
        row["contexts"] = "|".join(x.strip().lower() for x in row["contexts"].split("|") if x.strip())
        if not row["weight"]:
            row["weight"] = "1.0"

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backups = []
    for name in ("diccionario.csv", "diccionario_cache.csv", "config.json"):
        path = APP_DIR / name
        if path.exists():
            backup = path.with_name(path.name + ".antes_modulo_" + stamp + ".bak")
            shutil.copy2(path, backup)
            backups.append(backup.name)

    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(base)
    payload = output.getvalue().encode("utf-8-sig")
    (APP_DIR / "diccionario.csv").write_bytes(payload)
    (APP_DIR / "diccionario_cache.csv").write_bytes(payload)

    config_path = APP_DIR / "config.json"
    config = {}
    if config_path.exists():
        try:
            config = json.loads(read_file(config_path))
            if not isinstance(config, dict):
                config = {}
        except Exception:
            config = {}
    config["raw_csv_url"] = ""
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return ("Integración local completada.\n"
            f"Diccionario base: {origin}\n"
            f"Descriptores procesados: {len(incoming)}\n"
            f"Nuevas filas: {added}\n"
            f"Filas existentes enriquecidas: {enriched}\n"
            f"Filas finales: {len(base)}\n"
            f"Carpeta de datos: {APP_DIR}\n"
            "No se modificó ni publicó el CSV en GitHub.\n"
            "Copias de seguridad: " + (", ".join(backups) if backups else "no había archivos previos"))


if __name__ == "__main__":
    try:
        import tkinter as tk
        from tkinter import messagebox
        result = main()
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo("Lotkat · Integración local", result)
        root.destroy()
    except Exception as exc:
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Lotkat · Error de integración", str(exc))
            root.destroy()
        except Exception:
            print("Error:", exc)
