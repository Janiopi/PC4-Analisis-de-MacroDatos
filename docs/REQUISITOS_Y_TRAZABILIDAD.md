# Requisitos y trazabilidad del laboratorio 4

Fuente normativa: [P4cc531_262.pdf](P4cc531_262.pdf), páginas 1–2. Revisión estática del repositorio: 28 de noviembre de 2026. **Cumplido** significa que existe evidencia documental o de código; no implica ejecución independiente. **Parcial** indica evidencia incompleta o una limitación. **Por verificar** depende de información externa o de una acción no demostrada. Las filas son una interpretación verificable del enunciado, no una calificación oficial.

| ID | Requisito del enunciado | Estado | Evidencia o acción pendiente |
|---|---|---|---|
| R01 | Investigar, exponer y elaborar un informe sobre una base externa de energía y minería, analizada con Scala y Spark ML. | Parcial | [Informe](Informe.docx), [presentación](Exposicion.pptx) y [código](../src/Laboratorio.scala); la exposición efectiva no está acreditada. |
| R02 | Elegir una base de la Plataforma Nacional de Datos Abiertos relacionada con energía y minería. | Cumplido | Informe, sección «Fuente y preparación»; CSV y metadatos en [data](../data/). Fuente: consumo eléctrico de Osinergmin. |
| R03 | La base no debe haberse usado en evaluaciones anteriores ni por otro grupo, incluso con otro período o subconjunto. | Por verificar | El [README](../README.md) solicita confirmar exclusividad con el curso; no hay constancia de ambas comprobaciones. |
| R04 | Describir la base, el rubro de la organización, la teoría de los datos, características, campos, reglas e información potencial. | Parcial | Informe: fuente, ejemplo, campos y tratamientos, preguntas e interpretación; comprobar que la explicación del rubro y fundamentos de facturación eléctrica, y el detalle y reglas de todos los campos, satisfacen la profundidad exigida. Diccionario y metadatos en data/. |
| R05 | Implementar con Spark ML clasificación mediante árbol de decisión, Random Forest y regresión logística multiclase. | Cumplido | [Laboratorio.scala](../src/Laboratorio.scala): `DecisionTreeClassifier`, `RandomForestClassifier`, `LogisticRegression` multinomial; salidas en resultados/. |
| R06 | Implementar con Spark ML regresión mediante árbol de decisión, regresión lineal y Random Forest. | Cumplido | [Laboratorio.scala](../src/Laboratorio.scala): `DecisionTreeRegressor`, `LinearRegression`, `RandomForestRegressor`. |
| R07 | Implementar un modelo de agrupamiento con Spark ML. | Cumplido | [Laboratorio.scala](../src/Laboratorio.scala): `KMeans`; [grupos.tsv](../resultados/grupos.tsv). |
| R08 | Usar pipeline para limpieza, eliminación de nulos y one-hot encoding; detallar limpieza en informe y presentación. | Parcial | [Código](../src/Laboratorio.scala) usa pipeline de transformación y pipeline categórico con `OneHotEncoder`; informe describe normalización y filtros. Revisar que la presentación detalle suficientemente cada regla y que el filtrado de nulos externo a las etapas satisfaga la interpretación del docente. |
| R09 | Comparar Accuracy, precisión, Recall y F1 de clasificación en una tabla. | Cumplido | Tabla de clasificación del informe; [metricas.tsv](../resultados/metricas.tsv). Precisión, recall y F1 son ponderados por soporte. |
| R10 | Comparar RMSE, MSE, MAE y R² de regresión en una tabla. | Cumplido | Tabla de pronóstico del informe y [metricas.tsv](../resultados/metricas.tsv). |
| R11 | Usar Grid Search para obtener mejores métricas. | Cumplido | `ParamGridBuilder` y evaluación explícita de configuraciones en [código](../src/Laboratorio.scala); [grillas.tsv](../resultados/grillas.tsv) registra selección sobre validación. |
| R12 | Mostrar gráficos que representen pérdidas de los modelos y adjuntarlos al informe. | Parcial | Informe incluye siete gráficos; [figuras](../resultados/figuras/) y [materiales.py](../src/materiales.py). Lineales muestran objetivo por iteración; árboles y bosques muestran error o RMSE frente a hiperparámetros, y K-means costo frente a k. Confirmar si el docente acepta estas curvas de sensibilidad como gráficos de pérdida. |
| R13 | Ejecutar ejemplos de prueba después del entrenamiento. | Cumplido | Archivos `ejemplos_*.tsv` en [resultados](../resultados/) para los siete modelos; informe interpreta ejemplos de cada tarea. |
| R14 | Usar versión de Spark y bibliotecas usadas en clase. | Por verificar | [README](../README.md) indica Spark 3.3.2, Scala 2.12.15 y Java 11; falta contrastar con el entorno del curso. |
| R15 | Interpretar los resultados en el informe. | Cumplido | Informe interpreta métricas, matriz de confusión, pronóstico, grupos y limitaciones. |
| R16 | Organizar informe y presentación por consulta o grupo de preguntas; indicar tipo, pregunta al dataset, solución, interpretación, columnas, filas o características y partes importantes del código. | Parcial | Informe desarrolla clasificación, pronóstico y agrupamiento con preguntas y datos; presentación existe. Verificar en cada consulta de ambos materiales la presencia explícita de todos los elementos, especialmente fragmentos importantes del código y filas empleadas. |
| R17 | Entregar código Spark `.scala` y salidas (obligatorio). | Cumplido | [Laboratorio.scala](../src/Laboratorio.scala), TSV y figuras en [resultados](../resultados/); incluidos en [ZIP](../Laboratorio4.zip). |
| R18 | Entregar informe y presentación (obligatorio). | Cumplido | [Informe.docx](Informe.docx) y [Exposicion.pptx](Exposicion.pptx), presentes en ZIP. |
| R19 | Entregar gráficos de pérdidas y dataset. | Parcial | CSV y figuras incluidos en ZIP; interpretación de gráficos pendiente de R12. |
| R20 | Cada integrante debe subir lo anterior en un ZIP al aula virtual. | Por verificar | [Laboratorio4.zip](../Laboratorio4.zip) existe; no hay evidencia de entrega individual. Antes de subir, comprobar que el ZIP coincide con la versión final. |
| R21 | Grupo de máximo tres personas. | Por verificar | El README pide completar los nombres; no se acredita composición. |
| R22 | Exposición de máximo diez minutos; evitar ruido o distracciones. | Por verificar | README propone 9:30 y ensayo; falta cronometrar la exposición real y cumplir las condiciones en aula. |
| R23 | Entregar todos los componentes antes de la fecha del aula virtual, sin plazo adicional. | Por verificar | Consultar fecha vigente y registrar entrega. El enunciado advierte que la ausencia de un obligatorio puede impedir la evaluación o limitarla a lo verificable. |

## Comprobaciones complementarias

- [auditoria.tsv](../resultados/auditoria.tsv) registra 160.269 filas válidas y una fuera del período: concuerda con el total esperado de 160.270. Es una salida guardada, no una ejecución realizada durante esta revisión.
- El enunciado exige exclusividad también frente a evaluaciones anteriores: consultar expresamente ambos puntos, no solo otros grupos.
- La revisión no ejecutó Spark ni regeneró documentos; los resultados, la compatibilidad del entorno y la correspondencia final del ZIP deben comprobarse antes de entregar.
