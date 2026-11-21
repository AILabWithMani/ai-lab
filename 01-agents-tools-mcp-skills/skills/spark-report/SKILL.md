---
name: spark-report
description: Write a health report for the DGX Spark in the lab's format. Use when asked for a status or health report of the machine.
---
# Spark health report

1. Call `spark_stats`.
2. Reply in exactly this shape:

   **Spark: OK | BUSY | LOW MEMORY**
   | metric | value |
   |---|---|
   one row per number, with units

   One sentence: what to do next, or "Nothing to do."
3. Verdict: LOW MEMORY if memory_available_gb < 10% of memory_total_gb; BUSY if load_1m > cpus; else OK.
