# Laboratorio 4 de CC531 · Consumo eléctrico en el Perú

El [informe](docs/Informe.docx) presenta los resultados de siete modelos sobre la facturación eléctrica de Osinergmin. La [presentación](docs/Exposicion.pptx) incluye notas del expositor, siete láminas para 9:30 minutos y tres láminas de consulta. En PowerPoint, abrir la vista del moderador para ensayar con las notas.

## Reproducir el análisis

Desde la raíz del proyecto, con Java 11, Spark 3.3.2 y Scala 2.12.15 incluidos en la distribución de Spark, ejecutar:

```bash
bash src/ejecutar.sh
```

El script usa cuatro hilos locales, 2 GB para el driver y el sistema de archivos local. Compila la fuente Scala en un directorio temporal y escribe los TSV en `resultados/`. Para repetir las figuras y los documentos a partir de los TSV, usar Python 3 con `python-docx` y `python-pptx` y tener `gnuplot` con terminal pngcairo en PATH:

```bash
python3 src/materiales.py
```

## Seguir una cifra desde las diapositivas al código

- **Clasificación.** En `src/Laboratorio.scala`, buscar `catPipe`. La llamada `assembler("PROMEDIO_CONSUMO","SUMINISTROS","grupoVec")` define qué puede conocer el modelo. El orden fijo de etiquetas y probabilidades es 0 comercial, 1 industrial, 2 residencial. En `confusion_BosqueC.tsv` sumar por fila real para obtener el soporte y dividir los aciertos por ese total para obtener el recall de cada clase.
- **Pronóstico.** Buscar `monthly` y `pairs`. Una ventana por empresa y sistema construye el par. La condición `objetivo === add_months(MES_FACTURACION,1)` descarta saltos. Ver el mes objetivo, el consumo previo, la predicción y el residuo en `ejemplos_Lineal.tsv`.
- **Agrupamiento.** Buscar `assembler("media","cv","logTam")`. El vector escalado determina las distancias. En `grupos.tsv` están las medias de los indicadores originales de las 350 entidades; en `ejemplos_KMeans.tsv`, únicamente las 53 entidades de prueba.
- **Selección.** Revisar las 32 configuraciones en `grillas.tsv`. La columna seleccionado identifica un ajuste por algoritmo. En `metricas.tsv` se comparan los siete modelos y las dos referencias sobre prueba; en `figuras/` están los siete gráficos.

## Antes de entregar

Confirmar con el curso la exclusividad de la fuente y completar los nombres de los integrantes. Ensayar las siete primeras láminas, cronometrar los cambios de expositor y reservar los anexos para preguntas. Cada integrante debe subir el ZIP con los archivos solicitados al aula virtual.
