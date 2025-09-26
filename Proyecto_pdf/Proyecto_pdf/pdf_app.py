import argparse, json, re, shutil
from pathlib import Path
from datetime import datetime
import pdfplumber

REGEX_FECHAS = [
    r"(?P<yyyy>20\d{2})[-/](?P<mm>0?[1-9]|1[0-2])[-/](?P<dd>0?[1-9]|[12]\d|3[01])",
    r"(?P<dd>0?[1-9]|[12]\d|3[01])[-/](?P<mm>0?[1-9]|1[0-2])[-/](?P<yyyy>20\d{2})",
]

def slug(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii","ignore").decode()
    s = re.sub(r"[^A-Za-z0-9]+","-",s).strip("-")
    return s or "desconocido"

def extraer_texto(pdf: Path) -> str:
    partes = []
    with pdfplumber.open(pdf) as doc:
        for p in doc.pages:
            partes.append(p.extract_text() or "")
    return "\n".join(partes).strip()

def metadatos(pdf: Path) -> dict:
    with pdfplumber.open(pdf) as doc:
        md = doc.metadata or {}
    return {
        "title": md.get("Title") or md.get("title"),
        "author": md.get("Author") or md.get("author"),
        "creation_raw": md.get("CreationDate") or md.get("creationDate"),
        "mod_raw": md.get("ModDate") or md.get("modDate"),
    }

def fecha(pdf: Path, texto_cache=None) -> str | None:
    md = metadatos(pdf)
    for raw in (md.get("creation_raw"), md.get("mod_raw")):
        if raw:
            m = re.search(r"(\d{4})(\d{2})(\d{2})", raw)
            if m:
                try:
                    return datetime(int(m[1]), int(m[2]), int(m[3])).date().isoformat()
                except: pass
    texto = texto_cache or extraer_texto(pdf)
    for pat in REGEX_FECHAS:
        for m in re.finditer(pat, texto):
            gd = m.groupdict()
            try:
                dt = datetime(int(gd["yyyy"]), int(gd["mm"]), int(gd["dd"]))
                return dt.date().isoformat()
            except: pass
    return None

def cmd_extraer(args):
    pdf = Path(args.pdf)
    if not pdf.exists(): raise SystemExit(f"No existe: {pdf}")
    tx = extraer_texto(pdf)
    md = metadatos(pdf)
    out = {"metadata": md, "texto": tx}
    if args.salida:
        Path(args.salida).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Guardado: {args.salida}")
    else:
        print(json.dumps({"metadata": md, "chars": len(tx)}, ensure_ascii=False, indent=2))

def cmd_organizar(args):
    origen = Path(args.entrada)
    destino = Path(args.salida)
    destino.mkdir(parents=True, exist_ok=True)
    for pdf in sorted(origen.glob("*.pdf")):
        tx = None
        f = fecha(pdf, texto_cache=tx) or "9999-12-31"
        yyyy, mm, _ = f.split("-")
        carpeta = destino / yyyy / mm
        carpeta.mkdir(parents=True, exist_ok=True)
        md = metadatos(pdf)
        nombre = f"{slug(md.get('author') or '')}_{slug(md.get('title') or pdf.stem)}.pdf"
        final = carpeta / nombre
        i = 1
        while final.exists():
            final = carpeta / f"{final.stem}_{i}.pdf"
            i += 1
        if args.simulacion:
            print(f"[SIM] {pdf.name} -> {final}")
        else:
            shutil.copy2(pdf, final)
            print(f"OK -> {final}")

def main():
    p = argparse.ArgumentParser(description="PDF: extraer y organizar.")
    sub = p.add_subparsers(dest="cmd", required=True)

    pe = sub.add_parser("extraer", help="Extrae texto y metadatos a JSON")
    pe.add_argument("pdf")
    pe.add_argument("--salida")
    pe.set_defaults(func=cmd_extraer)

    po = sub.add_parser("organizar", help="Organiza PDFs por AAAA/MM")
    po.add_argument("entrada")
    po.add_argument("salida")
    po.add_argument("--simulacion", action="store_true")
    po.set_defaults(func=cmd_organizar)

    args = p.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
