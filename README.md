# Pipeline Ecobici — Bronze / Silver / Gold

Pipeline de datos en Python + pandas sobre los viajes del sistema Ecobici (CABA), años 2016, 2019 y 2024.
UTN FRVM — Ingeniería en Sistemas de Información — Ciencia de Datos.

## Requisitos

- Python 3.14 (probado con 3.14.4)
- Dependencias: `pip install -r requirements.txt` (pandas, pyarrow)

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows (Git Bash: source .venv/Scripts/activate)
pip install -r requirements.txt
```

## Datos de entrada

Descargar de https://data.buenosaires.gob.ar/dataset/bicicletas-publicas y colocar **sin modificar** en `data/raw/`:

```
data/raw/
├── recorridos-realizados-2016.zip
├── recorridos-realizados-2019.zip
├── recorridos-realizados-2024.zip
├── usuarios-ecobici-2016.csv
├── usuarios_ecobici_2019.csv
└── usuarios_ecobici_2024.csv
```

## Ejecución

```bash
python main.py
```

Genera `data/bronze/`, `data/silver/`, `data/gold/` y los reportes CSV en `data/gold/reportes/`.

Ver `DECISIONES.md` para las diferencias entre archivos y las decisiones de limpieza.
