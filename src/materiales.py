"""Genera las figuras, el informe y las diapositivas desde las salidas de Spark."""
import csv
import subprocess
from pathlib import Path
from collections import defaultdict

from docx import Document
from docx.shared import Inches as DocInches, Pt as DocPt
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'resultados'
DOCS = ROOT / 'docs'
FIG = OUT / 'figuras'
FIG.mkdir(exist_ok=True)
def rows(name):
    with (OUT / (name + '.tsv')).open() as file:
        return list(csv.DictReader(file, delimiter='\t'))

def fmt(x, digits=3):
    return f'{float(x):.{digits}f}'.replace('.', ',')

names = {'ArbolC':'Árbol de clasificación','BosqueC':'Bosque de clasificación','Logistica':'Logística multinomial','ArbolR':'Árbol de regresión','BosqueR':'Bosque de regresión','Lineal':'Regresión lineal','KMeans':'K-means','Persistencia':'Persistencia','Mayoritaria':'Clase mayoritaria'}
metrics = defaultdict(dict)
for row in rows('metricas'):
    metrics[row['modelo']][row['metrica']] = float(row['valor'])
grids = defaultdict(list)
for row in rows('grillas'):
    grids[row['modelo']].append(row)
selected = {m:next(r for r in rr if r['seleccionado']=='true') for m,rr in grids.items()}
def params(row):
    return dict(p.split('=') for p in row['parametros'].split(','))
def chart(model):
    series = defaultdict(list)
    if model in ('Logistica','Lineal'):
        x,y = 'Iteración','Objetivo de entrenamiento'
        series['Ajuste seleccionado'] = [(r['iteracion'],r['objetivo']) for r in rows('objetivo_'+model)]
    elif model=='KMeans':
        x,y = 'Número de grupos','Costo de entrenamiento'
        series['Entrenamiento'] = [(params(r)['k'],r['costo']) for r in grids[model]]
    else:
        tree = model.startswith('Arbol')
        x = 'Profundidad máxima' if tree else 'Número de árboles'
        y = 'Error de clasificación en validación' if model.endswith('C') else 'RMSE en validación (kWh/suministro)'
        for r in grids[model]:
            p = params(r)
            label = 'Mínimo por hoja: '+p['minInstancesPerNode'] if tree else 'Profundidad: '+p['maxDepth']
            series[label].append((p['maxDepth' if tree else 'numTrees'],r['error_clasificacion' if model.endswith('C') else 'validacion']))
    path=FIG/(model+'.png')
    lines = ['set terminal pngcairo size 1100,560 font "DejaVu Sans,15"',f'set output "{path}"',f'set xlabel "{x}"',f'set ylabel "{y}"','set grid ytics','set key outside top horizontal','set border 3','set tics nomirror','set offsets graph 0.04, graph 0.04, graph 0.08, graph 0.08']
    colors=['#086d72','#b05b23']
    lines += ['plot '+', '.join(f"'-' with linespoints lw 3 pt 7 lc rgb '{colors[i]}' title '{label}'" for i,label in enumerate(series))]
    for points in series.values():
        lines += [f'{a} {b}' for a,b in sorted(points,key=lambda t:float(t[0]))]+['e']
    subprocess.run(['gnuplot'],input='\n'.join(lines)+'\n',text=True,check=True)
for model in grids:
    chart(model)

d=Document()
d.styles['Normal'].font.size=DocPt(11)
def title(s): d.add_heading(s,1)
def para(s): d.add_paragraph(s)
def table(headers,data):
    t=d.add_table(rows=0,cols=len(headers))
    t.style='Light Shading Accent 1'
    for row in [headers,*data]:
        cells=t.add_row().cells
        for c,v in zip(cells,row): c.text=str(v)
def page(s): d.add_page_break(); title(s)
def pic(m): d.add_picture(str(FIG/(m+'.png')),width=DocInches(4.8))
def metric_table(models,keys): return [[names[m]]+[fmt(metrics[m][k]) for k in keys] for m in models]
classes=['COMERCIAL','INDUSTRIAL','RESIDENCIAL']
bestC=max(['ArbolC','BosqueC','Logistica'],key=lambda m:float(selected[m]['validacion']))
bestR=min(['ArbolR','BosqueR','Lineal'],key=lambda m:float(selected[m]['validacion']))
cm=[[0]*3 for _ in classes]
for r in rows('confusion_'+bestC): cm[int(float(r['label']))][int(float(r['prediction']))]=int(r['count'])
groups=rows('grupos')
csummary=f"{names[bestC]} obtuvo el mayor F1 ponderado en validación. En prueba alcanzó {fmt(metrics[bestC]['f1'])}, frente a {fmt(metrics['Mayoritaria']['f1'])} al asignar siempre uso residencial."
rsummary=f"{names[bestR]} obtuvo el menor RMSE en validación. En prueba su RMSE fue {fmt(metrics[bestR]['rmse'],2)} kWh por suministro. Repetir el consumo previo dio {fmt(metrics['Persistencia']['rmse'],2)}."
ksummary=f"La validación eligió {len(groups)} perfiles. La silueta en prueba fue {fmt(metrics['KMeans']['silueta'])}. La tabla describe las 350 entidades con el modelo ajustado en entrenamiento."
d.add_heading('Consumo eléctrico mensual en el Perú',0)
para('Laboratorio 4 · CC531 · Análisis en Macrodatos')
para('¿Qué revela un registro de facturación sobre el uso de la electricidad? ¿Cuánto consumirá un suministro residencial el próximo mes? ¿Qué sistemas comparten un perfil anual? El análisis cambia de escala para responder cada pregunta.')
for s in (csummary,rsummary,ksummary): para(s)
title('Cómo reproducir el estudio')
para('Desde la raíz, ejecutar bash src/ejecutar.sh con Spark 3.3.2, Scala 2.12.15 y Java 11. El script compila las fuentes con los JAR de Spark, lee el CSV original y escribe tablas TSV en resultados/. Para regenerar documentos y figuras, ejecutar python src/materiales.py con python-docx, python-pptx y gnuplot disponibles.')
para('La grilla compara configuraciones sobre las mismas filas. fit aprende parámetros de entrenamiento y transform los aplica a validación. Se conserva el primer máximo o mínimo en el orden de la grilla y se evalúa ese ajuste en prueba. La semilla es 42. grillas.tsv contiene parámetros y puntuaciones completas.')
page('Fuente y preparación')
para('Osinergmin recibe reportes mensuales de las distribuidoras en el Perú. El recurso de la Plataforma Nacional de Datos Abiertos cubre enero de 2024 a abril de 2026. Fuente y atribución: Osinergmin, Gerencia de Supervisión de Energía, Reporte del consumo de energía eléctrica (kWh-mes), licencia Open Data Commons Attribution. El diccionario y los metadatos acompañan el CSV en data/.')
para('En enero de 2024 Electro Centro reportó 15.031 suministros residenciales en el tramo 101–140 kWh del sistema SE0062, con 118,53 kWh en promedio. La fecha de emisión fue el 31 de enero. La fecha de corte del archivo fue el 5 de junio de 2026. Para pronosticar usamos únicamente mediciones conocidas al cierre del mes de entrada.')
table(['Campos','Tratamiento'],[['Fechas de corte, emisión y mes','Convertir yyyyMMdd o yyyyMM a fecha.'],['Empresa, razón social, grupo y sistema','Conservar códigos de texto. trim convierte «ELC » en «ELC».'],['Código, grupo y descripción de tarifa; uso','Identificar estratos y definir los filtros por tarea.'],['Suministros y promedio de consumo','Convertir a entero largo y decimal de doble precisión. Mantener los ceros válidos.']])
para('Dos SQLTransformer encadenados normalizan espacios, vacíos y nan, y tipifican las columnas. Se revisan nulos y conversiones fallidas, cantidades no positivas y consumos negativos. De 160.270 filas y 13 campos, una corresponde a diciembre de 2020. Las 160.269 retenidas tienen llave única por mes, empresa, sistema, código de tarifa, grupo tarifario y uso. Los 2.882 registros originales con consumo cero ilustran por qué comprobar el signo antes de descartar.')
table(['Tarea','Entrenamiento','Validación','Prueba'],[list(r.values()) for r in rows('particiones')])
para('Para uso y pronóstico, los cortes son junio y diciembre de 2025. Los cuatro primeros meses de 2026 se reservan para prueba. Un reparto aleatorio de filas mensuales permitiría aprender de meses posteriores al pronóstico.')
page('Clasificación del uso')
para('¿Qué uso tiene el registro? Tras excluir alumbrado público quedan 159.318 filas. Las entradas son consumo promedio, suministros y grupo empresarial. Los códigos y descripciones tarifarias pueden revelar el uso y se excluyen. StringIndexer y OneHotEncoder convierten el grupo en indicadores. VectorAssembler los reúne con las dos cantidades. El pipeline acepta grupos nuevos.')
para('El árbol aprende umbrales que reducen la mezcla de clases. El bosque combina votos de árboles entrenados con aleatoriedad. La logística multinomial convierte combinaciones ponderadas de las entradas en probabilidades de las tres clases.')
table(['Modelo','Accuracy','Precisión¹','Recall¹','F1¹'],metric_table(['Mayoritaria','ArbolC','BosqueC','Logistica'],['accuracy','weightedPrecision','weightedRecall','f1']))
para('¹ Promedio ponderado por soporte. '+csummary)
table(['Uso real / predicho',*classes],[ [cl,*rr] for cl,rr in zip(classes,cm)])
for i,cl in enumerate(classes):
    precision=cm[i][i]/max(1,sum(rr[i] for rr in cm))
    para(f'{cl.capitalize()}: {sum(cm[i])} filas, precisión {fmt(precision)}, recall {fmt(cm[i][i]/sum(cm[i]))}.')
ex=rows('ejemplos_'+bestC)[0]
para(f"Ejemplo de prueba: {ex['COD_EMPRESA']} / {ex['COD_SIS_ELECTR']}, {ex['MES_FACTURACION']}, tarifa {ex['COD_TARIFA']}. Uso observado {ex['USO']}; predicción {classes[int(float(ex['prediction']))]}. Las probabilidades siguen el orden comercial, industrial y residencial: "+', '.join(fmt(p) for p in ex['p'].strip('[]').split(','))+'.')
page('Pronóstico residencial a un mes')
para('¿Cuál será el consumo medio el próximo mes? Se filtran 81.452 filas residenciales BT5B. Los nueve tramos tarifarios se reúnen en 10.227 combinaciones de empresa, sistema y mes. La media ponderada da a cada suministro el mismo peso. Un promedio simple daría igual influencia a un tramo con diez suministros y a uno con diez mil.')
para('Expresión Scala: sum($"SUMINISTROS" * $"PROMEDIO_CONSUMO") / sum($"SUMINISTROS"). Se conservan consumos fuera del intervalo nominal de ATARIFA: la descripción se refiere al estrato y el CSV contiene promedios reportados y redondeados.')
para('Una ventana ordena cada serie. lead obtiene el objetivo y add_months comprueba la continuidad. Hay 9.821 pares consecutivos. Partimos por mes objetivo para que la etiqueta de enero de 2026 quede en prueba aunque la entrada sea de diciembre de 2025. Las entradas son kWh y suministros del mes anterior.')
para('La regresión lineal ajusta una suma ponderada. El árbol pronostica una media por hoja y el bosque promedia varios árboles. La persistencia repite el último valor observado.')
table(['Modelo','RMSE','MSE','MAE','R²'],metric_table(['Persistencia','ArbolR','BosqueR','Lineal'],['rmse','mse','mae','r2']))
para(rsummary+' MAE expresa la magnitud media del error. RMSE penaliza más los errores grandes. MSE queda en unidades cuadradas y R² mide variación explicada frente a la media.')
rx=rows('ejemplos_'+bestR)[0]
para(f"En {rx['COD_EMPRESA']} / {rx['COD_SIS_ELECTR']}, objetivo {rx['objetivo']}, el consumo previo fue {fmt(rx['kwh'],2)}. El modelo predijo {fmt(rx['prediction'],2)} y se observaron {fmt(rx['label'],2)} kWh por suministro. El residuo observado menos predicho fue {fmt(rx['residuo'],2)}.")
page('Perfiles residenciales de 2025')
para('¿Qué sistemas se parecen durante un año completo? Para cada pareja empresa–sistema con doce meses se calcula el promedio de sus doce medias mensuales, la desviación estándar muestral dividida entre la media y el tamaño mensual medio en suministros. log1p atenúa la asimetría del tamaño; StandardScaler centra y escala las tres entradas con estadísticas de entrenamiento.')
para('Un hash determinista de empresa, sistema y semilla asigna cada perfil completo a un único bloque, con proporciones objetivo 70/15/15. K-means aproxima cada observación por su centroide más cercano y actualiza los centros para reducir distancias cuadráticas. Los códigos identifican los ejemplos y quedan fuera del vector.')
table(['k','Silueta de validación','Costo de entrenamiento'],[[params(r)['k'],fmt(r['validacion']),fmt(r['costo'],1)] for r in grids['KMeans']])
para(ksummary+' Una silueta próxima a uno indica mayor separación. Spark la calcula con distancia euclídea cuadrática.')
groupdata=[[r['prediction'],r['sistemas'],fmt(r['kwh'],1),fmt(r['cv'],2),fmt(r['suministros'],0)] for r in groups]
table(['Grupo','Sistemas','kWh/sum.','CV medio','Suministros'],groupdata)
large=max(groups,key=lambda r:float(r['suministros']))
variable=max(groups,key=lambda r:float(r['cv']))
interpret=f"El grupo {large['prediction']} reúne los sistemas de mayor tamaño medio ({fmt(large['suministros'],0)} suministros). El grupo {variable['prediction']} presenta la mayor variabilidad relativa media ({fmt(variable['cv'],2)})."
para(interpret+' Los perfiles describen entidades con cobertura anual completa. Los sistemas con meses faltantes quedan fuera de esta interpretación.')
kx=rows('ejemplos_KMeans')[0]
para(f"Ejemplo reservado: {kx['COD_EMPRESA']} / {kx['COD_SIS_ELECTR']}, media anual {fmt(kx['media'],1)} kWh por suministro, CV {fmt(kx['cv'],2)}, grupo {kx['prediction']}.")
for heading,models,caption in [
    ('Sensibilidad de los clasificadores',['ArbolC','BosqueC'],'Error = 1 − accuracy sobre validación. Cada serie mantiene fijo el segundo hiperparámetro. La selección final usa F1 ponderado.'),
    ('Sensibilidad de los regresores',['ArbolR','BosqueR'],'El eje vertical mide RMSE de validación en kWh por suministro. El eje horizontal recorre configuraciones independientes.'),
    ('Convergencia de los modelos lineales',['Logistica','Lineal'],'Cada punto corresponde a una iteración del optimizador de la configuración seleccionada. Los dos objetivos tienen escalas diferentes.'),
    ('Costo del agrupamiento',['KMeans'],'Más centroides suelen reducir la distancia interna de entrenamiento. La selección de k se apoya en la separación de perfiles reservados.')]:
    page(heading); para(caption)
    for m in models:
        para(names[m]+' · '+selected[m]['parametros']); pic(m)
d.save(DOCS/'Informe.docx')

# Las notas acompañan cada lámina y fijan el tiempo de ensayo.
deck=Presentation()
deck.slide_width=Inches(13.333)
deck.slide_height=Inches(7.5)
def box(slide,x,y,w,h,s,size,color='18363E',bold=False):
    sh=slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame=sh.text_frame
    frame.word_wrap=True
    p=frame.paragraphs[0]
    run=p.add_run(); run.text=s
    run.font.name='DejaVu Sans'; run.font.size=Pt(size); run.font.bold=bold
    run.font.color.rgb=RGBColor.from_string(color)
def slide(section,heading,notes):
    s=deck.slides.add_slide(deck.slide_layouts[6])
    s.background.fill.solid(); s.background.fill.fore_color.rgb=RGBColor.from_string('FAFAF6')
    box(s,.65,.35,12,.45,section,14,'096C70',True)
    box(s,.65,.95,12,1.35,heading,32,bold=True)
    box(s,.65,7.05,12,.3,'CC531   /   OSINERGMIN                                      Laboratorio 4   ·   '+str(len(deck.slides)),11,'44656B')
    s.notes_slide.notes_text_frame.text=notes
    return s
def stat(s,value,description):
    box(s,.65,2.25,12,1.2,value,52,'096C70',True)
    box(s,.7,3.85,11.75,2.6,description,25)
def stab(s,headers,data,y=2.4):
    t=s.shapes.add_table(len(data)+1,len(headers), Inches(.75), Inches(y), Inches(11.85), Inches(.5*(len(data)+1))).table
    for i,row in enumerate([headers,*data]):
        for j,val in enumerate(row):
            cell=t.cell(i,j); cell.text=str(val); cell.fill.solid()
            cell.fill.fore_color.rgb=RGBColor.from_string('15555B' if i==0 else ('E8F1EE' if i%2 else 'F4F6F2'))
            p=cell.text_frame.paragraphs[0]; p.font.name='DejaVu Sans'; p.font.size=Pt(16)
            p.font.color.rgb=RGBColor.from_string('FFFFFF' if i==0 else '18363E')
s=slide('00:00–00:45   /   PREGUNTAS','Consumo eléctrico mensual en el Perú','Abrir con una pregunta: si dos registros tienen consumos parecidos, ¿podemos distinguir su uso? Explicar que una misma fuente permite abordar tres preguntas con unidades diferentes. Presentar clasificación por fila, pronóstico por sistema y mes y agrupamiento anual.')
stat(s,'28 meses','De enero de 2024 a abril de 2026. Usamos los reportes de facturación para reconocer el uso, anticipar el consumo residencial y comparar sistemas eléctricos.')
s=slide('00:45–02:00   /   FUENTE','Una fila resume miles de suministros','Leer la fila de Electro Centro y explicar cada unidad. Mostrar por qué 118,53 es una media. El CSV usa punto y coma, fechas con formato explícito y códigos con espacios. Señalar el registro de 2020 y la llave única. Las fechas de emisión y extracción tienen significados distintos.')
stat(s,'15.031 suministros','Electro Centro · SE0062 · enero de 2024. En el tramo residencial de 101 a 140 kWh, la media reportada fue 118,53 kWh. El filtro temporal conservó 160.269 de las 160.270 filas.')
s=slide('02:00–04:00   /   CLASIFICACIÓN','El bosque reconoce mejor el uso residencial','Explicar umbrales de un árbol y combinación de árboles. Comparar con predecir residencial siempre. Describir diagonal y leer la fila comercial. El bosque confundió 2.192 comerciales con residenciales. Excluimos tarifas porque algunas nombran el uso. Los resultados corresponden a enero–abril de 2026.')
stab(s,['Real / predicho','Comercial','Industrial','Residencial'],[[cl.capitalize(),*rr] for cl,rr in zip(classes,cm)])
box(s,.75,4.95,11.8,1.5,f"F1 ponderado en prueba: {fmt(metrics[bestC]['f1'])}. Referencia mayoritaria: {fmt(metrics['Mayoritaria']['f1'])}. Solo 1.829 de 5.417 registros comerciales se clasificaron correctamente.",22)
s=slide('04:00–06:00   /   PRONÓSTICO','El último mes ya ofrece una buena referencia','Explicar la ponderación con dos estratos de tamaños distintos. Ilustrar por qué un salto de enero a marzo se descarta. Comparar RMSE y MAE y leer el ejemplo. Un R² alto por sí solo aporta poca evidencia de mejora frente a persistencia.')
stab(s,['Modelo','RMSE','MAE','R²'],metric_table(['Persistencia','ArbolR','BosqueR','Lineal'],['rmse','mae','r2']))
box(s,.75,5.25,11.9,1.35,f"Ejemplo {rx['COD_SIS_ELECTR']} · mes previo {fmt(rx['kwh'],1)} → pronóstico {fmt(rx['prediction'],1)} · observado {fmt(rx['label'],1)} kWh por suministro.",22)
s=slide('06:00–07:30   /   AGRUPAMIENTO','Cinco perfiles entre 350 sistemas','Explicar las tres variables, log del tamaño y escalado aprendido en entrenamiento. La validación eligió cinco grupos entre dos y cinco. Leer ejemplos de tamaños y variabilidad en unidades originales. Los grupos con tres y seis sistemas deben interpretarse con cautela.')
stab(s,['Grupo','Sistemas','kWh / sum.','CV medio','Suministros'],groupdata)
box(s,.75,5.75,11.8,.95,'El grupo 3 concentra seis sistemas de gran tamaño. El grupo 4 reúne tres sistemas con alta variabilidad relativa.',20)
s=slide('07:30–08:40   /   EVALUACIÓN','Cómo leer dos curvas de ajuste','La izquierda compara configuraciones independientes del bosque. La derecha muestra pasos sucesivos del optimizador de regresión. Evitar interpretar los árboles como iteraciones de descenso. Señalar las particiones y que el conjunto de prueba se reserva hasta fijar parámetros.')
for i,m in enumerate(['BosqueC','Lineal']):
    box(s,.7+6.2*i,2.2,6,.55,names[m],20,bold=True)
    s.shapes.add_picture(str(FIG/(m+'.png')), Inches(.65+6.2*i), Inches(2.9),width=Inches(6.05))
s=slide('08:40–09:30   /   CONCLUSIONES','Qué se puede defender con estos datos','Cerrar con una respuesta por pregunta. Recordar que son estratos agregados, promedios redondeados y perfiles anuales completos. Dejar treinta segundos de margen para el cambio de expositor o una pausa.')
box(s,.75,2.25,11.8,1.0,'Uso · El bosque mejora el F1 ponderado, pero confunde con frecuencia los registros comerciales.',23)
box(s,.75,3.6,11.8,1.15,'Pronóstico · La regresión lineal reduce el RMSE en aproximadamente 0,19 kWh por suministro frente a persistencia.',23)
box(s,.75,5.0,11.8,1.4,'Perfiles · Tamaño y variabilidad distinguen sistemas. La interpretación se limita a los que reportaron los doce meses de 2025.',23)
for section,models in [('Clasificación',['ArbolC','Logistica']),('Regresión',['ArbolR','BosqueR']),('Agrupamiento',['KMeans'])]:
    s=slide('ANEXO   /   CURVAS',section,'Material de consulta durante las preguntas. Para cada curva, identificar ejes, partición y algoritmo.')
    for i,m in enumerate(models):
        box(s,.7+6.2*i,2.2,6,.55,names[m],20,bold=True)
        s.shapes.add_picture(str(FIG/(m+'.png')), Inches(.65+6.2*i), Inches(2.9),width=Inches(6.05))
deck.save(DOCS/'Exposicion.pptx')
