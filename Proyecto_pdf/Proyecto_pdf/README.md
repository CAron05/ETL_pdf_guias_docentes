# Proyecto PDF

Script en Python para **extraer texto y metadatos** de PDFs y **organizarlos** en carpetas por fecha (AAAA/MM).

## Instalar
```bash
pip install -r requirements.txt
```

## Usar
```bash
# Extraer texto y metadatos a JSON
python pdf_app.py extraer data/inbox/ejemplo.pdf --salida data/ejemplo.json

# Simular organización
python pdf_app.py organizar data/inbox data/organized --simulacion

# Organizar de verdad
python pdf_app.py organizar data/inbox data/organized
```
