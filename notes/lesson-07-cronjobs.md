# Lesson 7: CronJobs

Tasks that run and finish, but **again and again on a schedule**: nightly DB backup, hourly cleanup of abandoned carts, a weekly sales report.

> 🧩 **Analogy:** A **Job** is the painter you hire once. A **CronJob** is the cleaner who comes every night at 2 AM. A CronJob is a Job with an alarm clock. Each tick creates a new Job.

## The schedule: 5 boxes
```
 +------- minute        (0-59)
 | +----- hour          (0-23)
 | | +--- day of month  (1-31)
 | | | +- month         (1-12)
 | | | | +- day of week (0-6, 0 = Sunday)
 | | | | |
 0 2 * * *        (* = every)
```

| Schedule | Means |
|---|---|
| `0 2 * * *` | Every day at 2:00 AM |
| `0 * * * *` | Every hour, at minute 0 |
| `0 9 * * 1` | Every Monday at 9:00 AM |
| `*/15 * * * *` | Every 15 minutes |
| `*/30 * * * *` | Every 30 minutes |

Helper site: **crontab.guru** translates schedules into plain words.

## Reference YAML: nightly DB backup

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: db-backup
  namespace: shop
spec:
  schedule: "0 2 * * *"            # the alarm clock
  timeZone: "Asia/Karachi"         # otherwise usually UTC
  concurrencyPolicy: Forbid        # don't start if the last one is still running
  successfulJobsHistoryLimit: 3    # keep the last 3 finished Jobs
  failedJobsHistoryLimit: 1
  jobTemplate:                     # below is a normal Job
    spec:
      backoffLimit: 2
      template:
        spec:
          restartPolicy: OnFailure
          containers:
          - name: backup
            image: postgres:16
            command: ["sh", "-c", "pg_dump -h postgres -U $POSTGRES_USER shopdb > /backup/shop-$(date +%F).sql"]
            envFrom:
            - secretRef:
                name: postgres-secret
```

> 📌 **Remember:**
> - Structure: `CronJob.spec.jobTemplate.spec.template.spec.containers`. Under `jobTemplate` is exactly a Job.
> - `timeZone`: without it, the schedule is usually UTC. 2 AM UTC = 7 AM in Pakistan.
> - `concurrencyPolicy`: `Allow` (default) / `Forbid` (skip if the last one is still running) / `Replace` (kill the old, start the new).

> ✅ **Check:** Clean carts every 30 minutes; it sometimes takes 40 minutes. Schedule? Policy?
> **Your answer:** `30 * * * *` and `Forbid`.
> **Feedback: 🟡 Schedule wrong:** `30 * * * *` = once an hour at minute 30. **Correct:** `*/30 * * * *`. `Forbid` is right, because otherwise two cleanups would delete the same carts at once.
> **Follow-up:** Every 15 minutes? **Your answer:** `*/15 * * * *`. **Correct.**

> ⚠️ **Gotcha (yours, now fixed):** The first box says **which minute**, not **how often**. `30` = "at minute 30". `*/30` = "every 30 minutes".
