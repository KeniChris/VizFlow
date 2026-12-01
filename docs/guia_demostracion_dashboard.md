# Guía de Demostración: Pipeline y Dashboard en VizFlow

Esta guía documenta cómo compilar y ejecutar el ejemplo `tests/test_codegen/entradas/dashboard/test_dashboard.vf` durante la presentación.

---

## 1. El ejemplo base (`test_dashboard.vf`)

Archivo: `tests/test_codegen/entradas/dashboard/test_dashboard.vf`

```vizflow
DATASET ventas = LOAD "../../datos/ventas.csv";

ventas
    |> FILTER(monto > 100)
    |> GROUP_BY(region, SUM(monto))
    |> PLOT BAR(X = region, Y = monto)
    |> DASHBOARD;
```

### Datos de entrada (`tests/test_codegen/datos/ventas.csv`)

| region | monto | cantidad | destacado |
| :--- | ---: | ---: | :--- |
| Lima | 150 | 10 | False |
| Lima | 200 | 20 | False |
| Cusco | 80 | 5 | True |
| Cusco | 120 | 15 | False |
| Arequipa | 300 | 30 | False |

### ¿Qué hace cada operación del pipeline?

1. **`LOAD "../../datos/ventas.csv"`:** carga los 5 registros del archivo CSV en el dataset `ventas`.
2. **`FILTER(monto > 100)`:** filtra únicamente las ventas con monto mayor a 100. Se descarta el registro de `Cusco` con monto `80`, quedando 4 filas.
3. **`GROUP_BY(region, SUM(monto))`:** agrupa los 4 registros restantes por `region` (en orden alfabético) y suma la columna `monto`:
   - `Arequipa`: **300**
   - `Cusco`: **120**
   - `Lima`: **350** (`150 + 200`)
4. **`PLOT BAR(X = region, Y = monto)`:** genera un gráfico de barras con `region` en el eje X y `monto` en el eje Y, y lo guarda como imagen PNG (`grafico_bar_1.png`) sin abrir ventanas interactivas.
5. **`DASHBOARD`:** ensambla un reporte web (`dashboard.html`) que reúne los KPIs principales, el gráfico generado, el historial de operaciones aplicadas y la tabla final de datos.

---

## 2. Cómo lo procesa VizFlow y qué código Python genera

Al analizar y compilar `test_dashboard.vf`, VizFlow ejecuta dos etapas principales:

1. **Frontend (`vizflow/frontend.py`):**
   - `VizFlowLexer` y `VizFlowParser` (ANTLR 4.13.1) verifican léxico y sintaxis.
   - `SemanticVisitor` (`ASTBuilder` + `SemanticAnalyzer`) construye el AST, infiere el esquema de `ventas.csv` (`region: STRING`, `monto: NUMBER`, `cantidad: NUMBER`, `destacado: BOOLEAN`) y valida tipos, columnas y ejes del gráfico.
2. **Generación de código:**
   - `CodeGenVisitor` recorre el árbol sintáctico validado y traduce sus operaciones y expresiones a líneas de Python. `PythonCodeBuilder` recibe esas líneas y las reúne en el código de salida.

### Código Python generado

```python
import pandas as pd

ventas = pd.read_csv('/ruta/al/repositorio/tests/test_codegen/datos/ventas.csv')
ventas = ventas[(ventas['monto'] > 100)]
ventas = ventas.groupby('region', as_index=False).agg(**{'monto': ('monto', 'sum')})
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ventas.plot(kind='bar', x='region', y='monto')
plt.tight_layout()
plt.savefig('grafico_bar_1.png')
plt.close()
from vizflow.dashboard_builder import generate_dashboard

generate_dashboard(
    ventas,
    plots=['grafico_bar_1.png'],
    operations=[
        {'type': 'LOAD', 'description': 'Cargar dataset desde ../../datos/ventas.csv'},
        {'type': 'FILTER', 'description': "Filtrar registros donde (ventas['monto'] > 100)"},
        {'type': 'GROUP_BY', 'description': 'Agrupar por region utilizando SUM'},
        {'type': 'PLOT', 'description': 'Generar gráfico de tipo BAR'}
    ],
    main_variable='monto'
)
```

---

## 3. Comandos para reproducir la demostración

### Requisitos previos
- **Python 3.10 o superior** (la sintaxis de tipos del proyecto requiere 3.10+).
- Dependencias definidas en `requirements.txt`: `antlr4-python3-runtime==4.13.1`, `pandas==2.3.3` y `matplotlib==3.10.9`.

### Paso 1: Crear el entorno virtual e instalar dependencias (solo la primera vez)

```bash
python3 -m venv .venv
source .venv/bin/activate        # En Windows (PowerShell): .venv\Scripts\Activate.ps1
python3 -m pip install -r requirements.txt
```

### Paso 2 (opcional): Mostrar el análisis semántico y la tabla de símbolos

```bash
python3 main.py --semantico tests/test_codegen/entradas/dashboard/test_dashboard.vf --tabla
```

### Pasos 3 y 4: Compilar y ejecutar desde la raíz del repositorio

```bash
python3 main.py --compilar tests/test_codegen/entradas/dashboard/test_dashboard.vf
cat salida.py
python3 salida.py
```

Cambia `monto > 100` por `monto > 150` en el archivo `.vf` y repite los comandos para ver el cambio: quedan Arequipa con 300 y Lima con 200.

### Paso 5: Abrir el dashboard

Abre `vizflow_output/dashboard.html` en el navegador. En Linux puedes usar `xdg-open vizflow_output/dashboard.html`.

---

## 4. Archivos generados y resultados esperados

| Archivo generado | Descripción |
| :--- | :--- |
| `salida.py` | Código Python generado por el compilador. |
| `grafico_bar_1.png` | Imagen PNG del gráfico de barras. |
| `vizflow_output/dashboard.html` | Dashboard listo para abrir en el navegador. |
| `vizflow_output/plots/grafico_bar_1.png` | Copia del gráfico enlazada desde el dashboard. |

### Contenido que muestra `dashboard.html`

1. **Tarjetas KPI** (calculadas sobre `main_variable = 'monto'`):
   - **Total de registros:** `3`
   - **Suma:** `770.00`
   - **Promedio:** `256.67`
   - **Máximo:** `350.00`
2. **Visualizaciones:** inserta el gráfico de barras `plots/grafico_bar_1.png` con las barras de Arequipa (`300`), Cusco (`120`) y Lima (`350`).
3. **Operaciones aplicadas:** muestra el historial de las 4 operaciones del pipeline (`LOAD`, `FILTER`, `GROUP_BY` y `PLOT`).
4. **Resultados del análisis:** tabla HTML con el resultado final del DataFrame:

| region | monto |
| :--- | ---: |
| Arequipa | 300 |
| Cusco | 120 |
| Lima | 350 |
