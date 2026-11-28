# Repository Guidelines

## Project structure

This CC531 lab uses Scala and Spark ML to analyze monthly electricity billing in Peru. It covers three questions: how to classify electricity use, forecast next-month residential consumption, and group electrical systems by their annual consumption profiles.

- `data/` contains the original Osinergmin CSV, its Excel data dictionary, and a Word metadata file. Preserve the source files and write derived data separately.
- `docs/P4cc531_262.pdf` defines the assignment and deliverables. `docs/Plan_Laboratorio_4_CC531 (1).pdf` specifies cleaning rules, data splits, and evaluation metrics.

The repository currently has no Scala sources, test directory, or build configuration.

## Local development

Use the Spark version and libraries from class. From the repository root, run `spark-shell --version` to check the installation, then `spark-shell --master 'local[*]'` to start a local session. Inspect the source data in the shell with:

```scala
val billing = spark.read
  .option("header", "true")
  .option("delimiter", ";")
  .csv("data/Reporte del consumo de energía eléctrica.csv")
billing.printSchema()
billing.count()
```

## Scala style and data handling

Use two-space indentation, `camelCase` for values and methods, and `PascalCase` for classes and objects. Preserve source column names such as `COD_EMPRESA`. Read identifiers as strings to retain leading zeros. Put shared cleaning rules in one Spark ML pipeline so all three analyses apply the same filters. No formatter or linter is configured.

## Validation

No automated test suite or coverage threshold is configured. Check the raw input against the baseline of 13 columns and 160,270 data rows. Filtering `MES_FACTURACION` to January 2024 through April 2026 inclusive should retain 160,269 rows. Record discard counts by reason and keep valid zero-consumption records.

## Commits and pull requests

The repository has no commit history yet. Use short imperative subjects such as `Validate billing month range`. In a pull request, identify the study question affected and give the command used to verify the change. For changes to cleaning or modeling, include the affected row counts or evaluation metrics so reviewers can reproduce the result.
