import java.nio.file.{Files, Paths}
import java.nio.charset.StandardCharsets
import org.apache.spark.sql.{DataFrame, SparkSession}
import org.apache.spark.sql.functions._
import org.apache.spark.sql.expressions.Window
import org.apache.spark.ml.{Estimator, Model, Pipeline}
import org.apache.spark.ml.feature._
import org.apache.spark.ml.classification._
import org.apache.spark.ml.regression._
import org.apache.spark.ml.clustering._
import org.apache.spark.ml.evaluation._
import org.apache.spark.ml.param.ParamMap
import org.apache.spark.ml.tuning.ParamGridBuilder
import org.apache.spark.ml.functions.vector_to_array

object Laboratorio {
  val seed = 42L
  val out = Paths.get("resultados")
  def write(name: String, lines: Seq[String]): Unit =
    Files.write(out.resolve(name + ".tsv"), (lines.mkString("\n") + "\n").getBytes(StandardCharsets.UTF_8))
  def table(name: String, df: DataFrame): Unit =
    write(name, df.columns.mkString("\t") +: df.collect.toSeq.map(_.toSeq.mkString("\t")))

  def main(args: Array[String]): Unit = {
    val spark = SparkSession.builder.appName("Consumo eléctrico CC531").getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    import spark.implicits._
    Files.createDirectories(out)
    val raw = spark.read.option("header",true).option("sep",";").csv("data/Reporte del consumo de energía eléctrica.csv")
    val cols = raw.columns
    val key = Seq("MES_FACTURACION","COD_EMPRESA","COD_SIS_ELECTR","COD_TARIFA","CTARIFA","USO")
    val normalized = cols.map(c => s"nullif(case when lower(trim($c))='nan' then null else trim($c) end,'') as $c").mkString(",")
    val typed = cols.map {
      case c @ ("FECHA_CORTE" | "FECHA_EMISION") => s"to_date($c,'yyyyMMdd') as $c"
      case "MES_FACTURACION" => "to_date(concat(MES_FACTURACION,'01'),'yyyyMMdd') as MES_FACTURACION"
      case c @ "SUMINISTROS" => s"cast($c as bigint) as $c"
      case c @ "PROMEDIO_CONSUMO" => s"cast($c as double) as $c"
      case c => c
    }.mkString(",")
    val clean = new Pipeline().setStages(Array(normalized,typed).map(s =>
      new SQLTransformer().setStatement(s"select $s from __THIS__"))).fit(raw).transform(raw)
    val audit = clean.withColumn("motivo",when(cols.map(c=>col(c).isNull).reduce(_ || _),"nulo_o_conversion")
      .when($"SUMINISTROS" <= 0,"suministros").when($"PROMEDIO_CONSUMO" < 0,"consumo")
      .when(!$"MES_FACTURACION".between("2024-01-01","2026-04-01"),"periodo").otherwise("valida")).cache
    table("auditoria",audit.groupBy("motivo").count)
    val base = audit.filter($"motivo"==="valida")
    require(cols.length==13 && audit.count==160270 && base.count==160269 && base.select(key.map(col):_*).distinct.count==160269)
    val clas = base.filter($"USO".isin("COMERCIAL","INDUSTRIAL","RESIDENCIAL"))
      .withColumn("label",when($"USO"==="COMERCIAL",0d).when($"USO"==="INDUSTRIAL",1d).otherwise(2d))
    val bt = base.filter($"USO"==="RESIDENCIAL" && $"CTARIFA"==="BT5B")
    table("estratos",bt.groupBy("COD_TARIFA","ATARIFA").count.orderBy("COD_TARIFA"))
    val entity = Seq("COD_EMPRESA","COD_SIS_ELECTR")
    val monthly = bt.groupBy((entity :+ "MES_FACTURACION").map(col):_*).agg(sum($"SUMINISTROS").as("n"),
      (sum($"SUMINISTROS" * $"PROMEDIO_CONSUMO") / sum($"SUMINISTROS")).as("kwh")).cache
    val w = Window.partitionBy(entity.map(col):_*).orderBy("MES_FACTURACION")
    val pairs = monthly.withColumn("objetivo",lead($"MES_FACTURACION",1).over(w))
      .withColumn("label",lead($"kwh",1).over(w)).filter($"objetivo"===add_months($"MES_FACTURACION",1))
    val profiles = monthly.filter(year($"MES_FACTURACION")===2025).groupBy(entity.map(col):_*).agg(
      count("*").as("meses"),avg("kwh").as("media"),(stddev_samp("kwh")/avg("kwh")).as("cv"),avg("n").as("tam"))
      .filter($"meses"===12).withColumn("logTam",log1p($"tam"))
    require(bt.count==81452 && monthly.count==10227 && profiles.count==350)
    def split(df: DataFrame,date: String) = Array(df.filter(col(date)<"2025-07-01"),
      df.filter(col(date).between("2025-07-01","2025-12-01")),df.filter(col(date)>="2026-01-01"))
    val c = split(clas,"MES_FACTURACION")
    val r = split(pairs,"objetivo")
    val bucket = pmod(xxhash64($"COD_EMPRESA",$"COD_SIS_ELECTR",lit(seed)),lit(100))
    val k = Array(profiles.filter(bucket<70),profiles.filter(bucket.between(70,84)),profiles.filter(bucket>=85))
    require(c.map(_.count).toSeq==Seq(100126,35636,23556) && r.map(_.count).toSeq==Seq(5971,2314,1536))
    write("particiones",Seq("tarea\tentrenamiento\tvalidacion\tprueba") ++ Seq("uso"->c,"consumo"->r,"perfiles"->k).map{
      case (name,parts) => name+"\t"+parts.map(_.count).mkString("\t")})
    def assembler(names: String*) = new VectorAssembler().setInputCols(names.toArray).setOutputCol("features")
    val catPipe = new Pipeline().setStages(Array(new StringIndexer().setInputCol("GRUPO").setOutputCol("grupoId").setHandleInvalid("keep"),
      new OneHotEncoder().setInputCol("grupoId").setOutputCol("grupoVec"),assembler("PROMEDIO_CONSUMO","SUMINISTROS","grupoVec"))).fit(c.head)
    require(catPipe.transform(c.head.limit(1).withColumn("GRUPO",lit("desconocido"))).select("features").head!=null)
    val cs = c.map(d=>catPipe.transform(d).cache)
    val rs = r.map(d=>assembler("kwh","n").transform(d).cache)
    val scale = new Pipeline().setStages(Array(assembler("media","cv","logTam").setOutputCol("vector"),
      new StandardScaler().setInputCol("vector").setOutputCol("features").setWithMean(true))).fit(k.head)
    val ks = k.map(d=>scale.transform(d).cache)
    val mc = new MulticlassClassificationEvaluator()
    val re = new RegressionEvaluator()
    val ce = new ClusteringEvaluator()
    val gridRows = collection.mutable.ArrayBuffer("modelo\tparametros\tvalidacion\terror_clasificacion\tcosto\tseleccionado")
    val metrics = collection.mutable.ArrayBuffer("modelo\tmetrica\tvalor")
    def evaluate(name:String,df:DataFrame,isClass:Boolean): Unit = {
      val names = if(isClass) Seq("accuracy","weightedPrecision","weightedRecall","f1") else Seq("rmse","mse","mae","r2")
      names.foreach{m =>
        val score = if(isClass) mc.setMetricName(m).evaluate(df) else re.setMetricName(m).evaluate(df)
        metrics += s"$name\t$m\t$score"
      }
      if(isClass) table("confusion_"+name,df.groupBy("USO","label","prediction").count.orderBy("label","prediction"))
    }
    evaluate("Mayoritaria",cs.last.withColumn("prediction",lit(cs.head.groupBy("label").count.orderBy(desc("count")).head.getDouble(0))),true)
    evaluate("Persistencia",rs.last.withColumn("prediction",$"kwh"),false)
    def run[M <: Model[M]](name:String,est:Estimator[M],params:Array[ParamMap],ds:Array[DataFrame],task:String):Unit = {
      println("Entrenando "+name)
      val fits = params.map{p =>
        val model=est.fit(ds.head,p)
        val pred=model.transform(ds(1))
        val score=task match {
          case "c"=>mc.setMetricName("f1").evaluate(pred)
          case "r"=>re.setMetricName("rmse").evaluate(pred)
          case _=>ce.evaluate(pred)
        }
        (model,score,p,if(task=="c") (1-mc.setMetricName("accuracy").evaluate(pred)).toString else "")
      }
      val best=fits.indices.maxBy(i=>if(task=="r") -fits(i)._2 else fits(i)._2)
      fits.zipWithIndex.foreach{case ((model,score,p,error),i)=>
        val cost=model match {case m:KMeansModel=>m.summary.trainingCost.toString;case _=>""}
        val pars=p.toSeq.sortBy(_.param.name).map(x=>s"${x.param.name}=${x.value}").mkString(",")
        gridRows += s"$name\t$pars\t$score\t$error\t$cost\t${i==best}"
      }
      val model=fits(best)._1
      val history=model match {
        case m:LogisticRegressionModel=>m.summary.objectiveHistory
        case m:LinearRegressionModel=>m.summary.objectiveHistory
        case _=>Array.empty[Double]
      }
      if(history.nonEmpty) write("objetivo_"+name, "iteracion\tobjetivo" +: history.indices.map(i=>s"$i\t${history(i)}"))
      val test=model.transform(ds.last).cache
      if(task!="k") evaluate(name,test,task=="c")
      task match {
        case "c" => table("ejemplos_"+name,test.withColumn("p",vector_to_array($"probability").cast("string"))
          .withColumn("orden",row_number.over(Window.partitionBy("USO").orderBy(key.map(col):_*))).filter($"orden"===1)
          .select((key++Seq("label","prediction","p")).map(col):_*).orderBy("label"))
        case "r" => table("ejemplos_"+name,test.withColumn("residuo",$"label"-$"prediction").orderBy("objetivo","COD_EMPRESA","COD_SIS_ELECTR")
          .select("COD_EMPRESA","COD_SIS_ELECTR","objetivo","kwh","label","prediction","residuo").limit(3))
        case _ =>
          metrics += s"$name\tsilueta\t${ce.evaluate(test)}"
          val all=model.transform(scale.transform(profiles))
          table("grupos",all.groupBy("prediction").agg(count("*").as("sistemas"),avg("media").as("kwh"),avg("cv").as("cv"),avg("tam").as("suministros")).orderBy("prediction"))
          table("ejemplos_KMeans",test.select("COD_EMPRESA","COD_SIS_ELECTR","media","cv","tam","prediction").orderBy("prediction","COD_EMPRESA","COD_SIS_ELECTR"))
      }
      test.unpersist()
      write("grillas",gridRows.toSeq)
      write("metricas",metrics.toSeq)
    }
    def grid=new ParamGridBuilder()
    val dt=new DecisionTreeClassifier().setSeed(seed)
    run("ArbolC",dt,grid.addGrid(dt.maxDepth,Array(3,6)).addGrid(dt.minInstancesPerNode,Array(5,20)).build,cs,"c")
    val rf=new RandomForestClassifier().setSeed(seed)
    run("BosqueC",rf,grid.addGrid(rf.maxDepth,Array(4,8)).addGrid(rf.numTrees,Array(25,50)).build,cs,"c")
    val lr=new LogisticRegression().setFamily("multinomial")
    run("Logistica",lr,grid.addGrid(lr.regParam,Array(0d,0.01,0.1)).addGrid(lr.elasticNetParam,Array(0d,0.5)).build,cs,"c")
    val dr=new DecisionTreeRegressor().setSeed(seed)
    run("ArbolR",dr,grid.addGrid(dr.maxDepth,Array(3,6)).addGrid(dr.minInstancesPerNode,Array(5,20)).build,rs,"r")
    val fr=new RandomForestRegressor().setSeed(seed)
    run("BosqueR",fr,grid.addGrid(fr.maxDepth,Array(4,8)).addGrid(fr.numTrees,Array(25,50)).build,rs,"r")
    val lin=new LinearRegression().setSolver("l-bfgs")
    run("Lineal",lin,grid.addGrid(lin.regParam,Array(0d,0.01,0.1)).addGrid(lin.elasticNetParam,Array(0d,0.5)).build,rs,"r")
    val km=new KMeans().setSeed(seed)
    run("KMeans",km,grid.addGrid(km.k,Array(2,3,4,5)).build,ks,"k")
    spark.stop()
  }
}
