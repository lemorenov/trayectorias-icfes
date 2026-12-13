# Trayectorias académicas ICFES

Aplicación web en Streamlit para consultar la trayectoria académica de los estudiantes en la base integrada de datos públicos del ICFES (Saber 9, Saber 11, Saber Pro, Saber TyT y matrícula en educación superior del SNIES).

Desarrollada como parte del trabajo de grado *Diseño y ejecución de un proceso ETL para la integración y análisis de datos públicos del ICFES, que sirva como soporte al análisis de trayectorias educativas en Colombia* (Leonardo Moreno Vargas, Universidad Nacional de Colombia, sede Manizales, 2026).

## Datos

- `icfes_muestra.duckdb`: muestra estratificada de 61.508 estudiantes, con al menos 100 estudiantes de cada tipo de trayectoria y todas sus variables. Es la que usa la versión publicada.
- La base completa (8.022.538 estudiantes, cerca de 2 GB) está en Kaggle: https://www.kaggle.com/datasets/leonardomorenovargas/icfes-integrado. Si se descarga `icfes_integrado.duckdb` y se ubica en esta carpeta, la app la usa automáticamente.

## Ejecutar en el computador

```
pip install -r requirements.txt
streamlit run app.py
```

Se abre en http://localhost:8501.

## Uso

- Buscar un estudiante por su identificador.
- Filtrar por tipo de trayectoria o por etapa.
- Hacer clic en la fila de un estudiante para ver su ficha completa: resultados por prueba y módulo, módulos específicos, matrículas en el SNIES y demás variables con su descripción.

Fuente de los datos: Instituto Colombiano para la Evaluación de la Educación (ICFES).
