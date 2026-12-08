# Lesson 6: Seeders

After the migration builds the shelves, a **seeder** puts the first items on them: the admin user, roles, a country list.

| | Migration | Seeder |
|---|---|---|
| Does | Builds the shelves | Puts the first items on them |
| Example | `create table users` | `insert admin user` |
| Order | First | After the migration |
| Has a notebook? | Yes (safe to repeat) | Usually no |

> ⚠️ **Gotcha:** A seeder without checks, run on every deploy, inserts the admin again and again: duplicates, or an "email already exists" error that fails the Job. If it's an Argo CD hook, the whole deployment stops.

**Two fixes:**
1. Run it **only once, by hand**, on first setup.
2. Make it **idempotent** (best practice): "Admin exists? Skip. Otherwise create." Safe to run again and again with the same result.

> 🚫 **Never in production:** Fake test-data seeders (500 fake products, fake customers) are for local or test environments only. Essential seeders (admin, roles, countries) are fine.

> ✅ **Check:** A non-checking seeder runs on every Argo CD deploy. What happens after deploy 2, and what are the two fixes?
> **Your answer:** It tries to add the data again. Fixes: run only once, or run every deploy but check whether the data exists and skip.
> **Feedback: Correct.** The result is duplicates or a failed Job that blocks the release.

## Reference YAML: seeder Job

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: shop-seed
  namespace: shop
  annotations:
    argocd.argoproj.io/hook: PreSync
    argocd.argoproj.io/hook-delete-policy: BeforeHookCreation
    argocd.argoproj.io/sync-wave: "1"         # wave 1 = AFTER the migration (wave 0)
spec:
  backoffLimit: 3
  ttlSecondsAfterFinished: 3600
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: seed
        image: myrepo/shop-backend:1.1
        command: ["npm", "run", "seed"]       # Laravel: ["php","artisan","db:seed","--force"]
        envFrom:
        - configMapRef:
            name: backend-config
        - secretRef:
            name: backend-secret
```

> ⚠️ Only keep the Argo CD annotations if the seeder is **idempotent**. Otherwise remove them and run it once by hand.

## The startup order
```
1. Postgres running
2. Migration Job  (build the shelves)  -> every deploy, safe (notebook)
3. Seeder Job     (first items)        -> once, or idempotent
4. Backend starts
5. Frontend starts
```
