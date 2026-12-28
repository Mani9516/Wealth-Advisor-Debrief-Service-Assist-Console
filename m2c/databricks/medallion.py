# Databricks notebook source
# Bronze -> Silver -> Gold. Create schema main.m2c and volume main.m2c.landing first.
from pyspark.sql import functions as F

raw = spark.read.json("/Volumes/main/m2c/landing/actions.jsonl")
raw.withColumn("ingested_at", F.current_timestamp()).write.mode("append") \
   .option("mergeSchema", "true").saveAsTable("main.m2c.bronze_actions")

# COMMAND ----------
# Snapshot export holds every action, so silver is rebuilt from it
(raw.select("id", "meeting_id", "client_id", "client", "kind", "status", "reviewer",
            F.col("blocked").cast("boolean").alias("blocked"),
            F.to_timestamp("decided_at").alias("decided_at"))
    .dropDuplicates(["id"])
    .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("main.m2c.silver_actions"))

# COMMAND ----------
spark.sql("""
CREATE OR REPLACE TABLE main.m2c.gold_approval_funnel AS
SELECT kind, COUNT(*) proposed, COUNT_IF(status='approved') approved,
       COUNT_IF(status='rejected') rejected, COUNT_IF(blocked) blocked
FROM main.m2c.silver_actions GROUP BY kind""")

# COMMAND ----------
clients = spark.read.json("/Volumes/main/m2c/landing/clients.jsonl")
clients.withColumn("ingested_at", F.current_timestamp()).write.mode("append") \
   .option("mergeSchema", "true").saveAsTable("main.m2c.bronze_clients")
clients.dropDuplicates(["id"]).write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("main.m2c.silver_clients")

# COMMAND ----------
spark.sql("""
CREATE OR REPLACE TABLE main.m2c.gold_client_summary AS
SELECT risk_profile, COUNT(*) clients, SUM(aum) total_aum, AVG(cash) avg_cash
FROM main.m2c.silver_clients GROUP BY risk_profile""")
