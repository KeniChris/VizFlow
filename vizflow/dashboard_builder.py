
from pathlib import Path
import shutil
import html


def generate_dashboard(
    df,
    plots=None,
    metadata=None,
    operations=None,
    main_variable=None,
    output_dir=None
):
    """Genera un dashboard HTML básico para los resultados de VizFlow."""

    # --------------------------------------------------
    # Selección de variable para los KPIs
    # --------------------------------------------------

    numeric_columns = df.select_dtypes(include="number").columns.tolist()

    if (
        main_variable is not None
        and main_variable in df.columns
        and main_variable in numeric_columns
    ):
        kpi_variable = main_variable
    else:
        kpi_variable = numeric_columns[0] if numeric_columns else None

    # --------------------------------------------------
    # Cálculo de KPIs
    # --------------------------------------------------

    kpis = {
        "total_registros": len(df),
        "suma": None,
        "promedio": None,
        "maximo": None
    }

    if kpi_variable is not None and not df.empty:
        kpis["suma"] = df[kpi_variable].sum()
        kpis["promedio"] = df[kpi_variable].mean()
        kpis["maximo"] = df[kpi_variable].max()

    # --------------------------------------------------
    # Construcción de tarjetas KPI
    # --------------------------------------------------

    if kpi_variable is not None:
        variable_label = (
            f"Variable analizada: {html.escape(str(kpi_variable))}"
        )

        suma_texto = (
            f"{kpis['suma']:,.2f}"
            if kpis["suma"] is not None
            else "N/D"
        )

        promedio_texto = (
            f"{kpis['promedio']:,.2f}"
            if kpis["promedio"] is not None
            else "N/D"
        )

        maximo_texto = (
            f"{kpis['maximo']:,.2f}"
            if kpis["maximo"] is not None
            else "N/D"
        )

    else:
        variable_label = "No hay variables numéricas disponibles"
        suma_texto = "N/D"
        promedio_texto = "N/D"
        maximo_texto = "N/D"

    kpis_html = f"""
    <div class="kpis">
        <div class="kpi">
            <h3>Total de registros</h3>
            <p>{kpis["total_registros"]:,}</p>
        </div>

        <div class="kpi">
            <h3>Suma</h3>
            <p>{suma_texto}</p>
        </div>

        <div class="kpi">
            <h3>Promedio</h3>
            <p>{promedio_texto}</p>
        </div>

        <div class="kpi">
            <h3>Máximo</h3>
            <p>{maximo_texto}</p>
        </div>
    </div>

    <p class="variable-info">{variable_label}</p>
    """

    # --------------------------------------------------
    # Configuración del dashboard
    # --------------------------------------------------

    plots = plots or []
    metadata = metadata or {}
    operations = operations or []

    if output_dir is None:
        output_dir = Path("vizflow_output")
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    plots_dir = output_dir / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------
    # Construcción de tabla
    # --------------------------------------------------

    tabla_html = df.to_html(
        index=False,
        border=0,
        classes="tabla-datos"
    )

    # --------------------------------------------------
    # Construcción de historial de operaciones
    # --------------------------------------------------

    operations_html = ""

    for operation in operations:
        tipo = html.escape(str(operation.get("type", "OPERACIÓN")))
        descripcion = html.escape(
            str(operation.get("description", ""))
        )

        operations_html += f"""
        <div class="operacion">
            <strong>{tipo}</strong>
            <p>{descripcion}</p>
        </div>
        """

    if not operations_html:
        operations_html = "<p>No se registraron operaciones.</p>"

    # --------------------------------------------------
    # Construcción de visualizaciones
    # --------------------------------------------------

    plots_html = ""

    for i, plot in enumerate(plots, start=1):
        plot_path = Path(plot)

        # Si ya está en la carpeta de destino, no se copia.
        destino = plots_dir / plot_path.name

        if destino.exists():
            plot_path = destino

        elif plot_path.is_file():
            shutil.copy2(plot_path, destino)
            plot_path = destino

        else:
            raise FileNotFoundError(
                f"No se encontró el gráfico generado: {plot}"
            )

        ruta_html = f"plots/{plot_path.name}"

        plots_html += f"""
        <div class="grafico">
            <h3>Gráfico {i}</h3>
            <img src="{ruta_html}" alt="Gráfico {i}">
        </div>
        """

    if not plots_html:
        plots_html = """
        <p>No se generaron gráficos en este análisis.</p>
        """

    # --------------------------------------------------
    # HTML y CSS del dashboard
    # --------------------------------------------------

    html_content = f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">

        <title>VizFlow Dashboard</title>

        <style>
            * {{
                box-sizing: border-box;
            }}

            body {{
                margin: 0;
                padding: 30px;
                font-family: Arial, sans-serif;
                background: #f4f6f9;
                color: #263238;
            }}

            .contenedor {{
                max-width: 1200px;
                margin: auto;
            }}

            header {{
                margin-bottom: 30px;
            }}

            header h1 {{
                color: #263b59;
                margin-bottom: 8px;
            }}

            header p {{
                color: #64748b;
            }}

            section {{
                background: white;
                padding: 25px;
                margin-bottom: 25px;
                border-radius: 12px;
                box-shadow: 0 2px 8px rgba(0,0,0,0.06);
            }}

            h2 {{
                color: #263b59;
                margin-top: 0;
            }}

            .kpis {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
                gap: 18px;
            }}

            .kpi {{
                background: #edf3fa;
                padding: 20px;
                border-radius: 10px;
                border-left: 5px solid #4776a8;
            }}

            .kpi h3 {{
                font-size: 14px;
                color: #64748b;
                margin: 0 0 12px;
            }}

            .kpi p {{
                font-size: 25px;
                font-weight: bold;
                margin: 0;
                color: #263b59;
                overflow-wrap: anywhere;
            }}

            .variable-info {{
                color: #64748b;
                font-size: 13px;
                margin-top: 18px;
            }}

            .operacion {{
                padding: 15px;
                margin-bottom: 12px;
                background: #f4f7fb;
                border-left: 4px solid #4776a8;
                border-radius: 6px;
            }}

            .operacion strong {{
                color: #263b59;
            }}

            .operacion p {{
                margin-bottom: 0;
                overflow-wrap: anywhere;
            }}

            .grafico {{
                margin-bottom: 25px;
                text-align: center;
            }}

            .grafico img {{
                max-width: 100%;
                height: auto;
                border-radius: 8px;
            }}

            .tabla-contenedor {{
                overflow-x: auto;
            }}

            .tabla-datos {{
                width: 100%;
                border-collapse: collapse;
                font-size: 14px;
            }}

            .tabla-datos th,
            .tabla-datos td {{
                padding: 12px;
                text-align: left;
                border-bottom: 1px solid #e5e7eb;
                white-space: nowrap;
            }}

            .tabla-datos th {{
                background: #edf3fa;
                color: #263b59;
            }}

            .tabla-datos tr:hover {{
                background: #f8fafc;
            }}

            footer {{
                text-align: center;
                color: #94a3b8;
                font-size: 12px;
                margin-top: 30px;
            }}
        </style>
    </head>

    <body>
        <div class="contenedor">

            <header>
                <h1>VizFlow Dashboard</h1>
                <p>Resumen del análisis de datos</p>
            </header>

            <section>
                <h2>Indicadores principales</h2>
                {kpis_html}
            </section>

            <section>
                <h2>Visualizaciones</h2>
                {plots_html}
            </section>

            <section>
                <h2>Operaciones aplicadas</h2>
                {operations_html}
            </section>

            <section>
                <h2>Datos resultantes</h2>
                <div class="tabla-contenedor">
                    {tabla_html}
                </div>
            </section>

            <footer>
                Generado automáticamente por VizFlow
            </footer>

        </div>
    </body>
    </html>
    """

    # --------------------------------------------------
    # Guardado del dashboard
    # --------------------------------------------------

    dashboard_path = output_dir / "dashboard.html"

    dashboard_path.write_text(
        html_content,
        encoding="utf-8"
    )

    return dashboard_path

