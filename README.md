# Trayectorias académicas ICFES

Repositorio del trabajo de grado *Diseño y ejecución de un proceso ETL para la integración y análisis de datos públicos del ICFES, que sirva como soporte al análisis de trayectorias educativas en Colombia* (Leonardo Moreno Vargas, Universidad Nacional de Colombia, sede Manizales, 2026).

Contiene la aplicación web de consulta de trayectorias y los anexos del trabajo.

- **Aplicación publicada:** https://trayectorias-icfes.streamlit.app
- **Base integrada completa (Kaggle):** https://www.kaggle.com/datasets/leonardomorenovargas/icfes-integrado

## Anexos

| Anexo | Contenido | Ubicación |
|---|---|---|
| A | Notebooks del proceso ETL (01 a 11 y 04b) | [anexos/A_Notebooks_ETL](anexos/A_Notebooks_ETL) |
| B | Aplicación de consulta en Streamlit | `app.py`, `requirements.txt` (raíz del repositorio) |
| C | Diccionario de datos (438 variables) | [anexos/C_Diccionario_de_datos](anexos/C_Diccionario_de_datos) |
| D | Métricas de calidad y figuras | [anexos/D_Metricas_de_calidad](anexos/D_Metricas_de_calidad) |
| E | Diagrama entidad-relación (PNG, PDF y SVG) | [anexos/E_Diagrama_ER](anexos/E_Diagrama_ER) |
| F | Base integrada (DuckDB y Parquet, cerca de 2 GB) | [Kaggle](https://www.kaggle.com/datasets/leonardomorenovargas/icfes-integrado) |

## Aplicación de consulta

Permite consultar la trayectoria académica de los estudiantes en la base integrada (Saber 9, Saber 11, Saber Pro, Saber TyT y matrícula en educación superior del SNIES):

- Buscar un estudiante por su identificador.
- Filtrar por tipo de trayectoria o por etapa.
- Hacer clic en la fila de un estudiante para ver su ficha completa: resultados por prueba y módulo, módulos específicos, matrículas en el SNIES y demás variables con su descripción.

La versión publicada usa `icfes_muestra.duckdb`, una muestra estratificada de 61.508 estudiantes con al menos 100 estudiantes de cada tipo de trayectoria y todas sus variables. Si se descarga `icfes_integrado.duckdb` desde Kaggle y se ubica en la misma carpeta de `app.py`, la aplicación usa automáticamente la base completa (8.022.538 estudiantes).

Para ejecutarla en el computador:

```
pip install -r requirements.txt
streamlit run app.py
```

Se abre en http://localhost:8501.

Fuente de los datos: Instituto Colombiano para la Evaluación de la Educación (ICFES).
