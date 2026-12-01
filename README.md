# VizFlow - Compilador para Análisis y Visualización de Datos

## Información del Proyecto
* **Curso:** 1ACC0218 - Teoría de Compiladores (UPC)
* **Sección:** 4889
* **Docente:** José Luis Soncco Álvarez
* **Integrantes del Grupo:**
  * Pamela Rivera Contreras (U202216662)
  * Piero Antonio Aguilar Anticona (U202419995)
  * Leicy Cristell Cahuana López (U20231E777)


## Descripción de la solución

VizFlow es un lenguaje de dominio específico para organizar, analizar y visualizar datos CSV de manera secuencial y legible. Permite declarar datasets y encadenar filtros, transformaciones, agrupaciones y gráficos mediante el operador `|>`.

VizFlow analiza el programa fuente y genera un archivo Python ejecutable. El repositorio incluye las gramáticas, el compilador, datos de ejemplo y pruebas automatizadas.

## Tecnologías

- Python 3.10 o superior.
- ANTLR 4.13.1.
- Java 11 o superior para regenerar el lexer y el parser.

## Ejecución básica

```bash
python3 -m pip install -r requirements.txt
python3 main.py --compilar tests/integracion/pipeline_completo.vf
python3 salida.py
```

El programa genera `vizflow_output/dashboard.html`. Puedes elegir el archivo Python con `-o nombre.py`.

```bash
python3 run_tests.py
python3 -m unittest discover -s tests/integracion -v
```

## Declaración del uso de IA

Se utilizó IA como apoyo para revisar las gramáticas, estructurar el analizador semántico y proponer pruebas. Las propuestas fueron revisadas, adaptadas y validadas por los integrantes del equipo.
