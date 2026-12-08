# Lesson 5: Migrations (Jobs)

> 🧩 **Analogy: the cupboard.** The database is an empty cupboard. A **migration** builds or changes the **shelves** (tables, columns). It doesn't put anything on them.
> - Version 1.0: build a "products" shelf. Version 1.1: add a "discount" section to it.

**Why not run it when the backend starts?** With 3 replicas, all 3 pods would build the same shelf at the same time: "table already exists" errors or a half-changed DB.

> 🧩 **Analogy:** Hire one **carpenter**, once. He builds the shelves and leaves. Then the 3 workers start. In k8s, the carpenter is a **Job**.

| | Deployment | Job |
|---|---|---|
| Purpose | Keep running forever | Do one task, then stop |
| When it finishes | k8s restarts it | Marked `Completed` |
| Example | Backend API | Migration |

> 💬 **Your question:** "With CI/CD or Argo CD, will the migration run on every deployment?"
> **Answer:** Yes, and that's safe. Every migration tool keeps a **notebook table** in the DB listing which migrations already ran. Each run only applies what's not ticked yet; if nothing is new, it does nothing.
> ```
> Notebook (migrations table)
> [x] 001 - build products shelf
> [x] 002 - build users shelf
> [x] 003 - add discount section
> ```

> ✅ **Check:** A release only fixes a button typo (no DB change). The migration Job still runs. What happens?
> **Your answer:** It runs but makes no change to the DB.
> **Feedback: Correct,** and that's not a problem. Always running it means you never forget.

## Reference YAML: migration Job (with Argo CD hook)

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: shop-migrate
  namespace: shop
  annotations:
    argocd.argoproj.io/hook: PreSync                          # run BEFORE the app updates
    argocd.argoproj.io/hook-delete-policy: BeforeHookCreation # delete old Job first
    argocd.argoproj.io/sync-wave: "0"                         # wave 0 = runs first
spec:
  backoffLimit: 3                  # retry up to 3 times
  ttlSecondsAfterFinished: 3600    # auto-delete after 1 hour
  template:
    spec:
      restartPolicy: Never         # Job needs Never or OnFailure
      initContainers:
      - name: wait-for-db
        image: postgres:16
        command: ["sh", "-c", "until pg_isready -h postgres -p 5432; do echo waiting for db; sleep 2; done"]
      containers:
      - name: migrate
        image: myrepo/shop-backend:1.1        # SAME image as the backend
        command: ["npm", "run", "migrate"]    # Laravel: ["php","artisan","migrate","--force"]
        envFrom:
        - configMapRef:
            name: backend-config              # DB_HOST, DB_PORT, DB_NAME
        - secretRef:
            name: backend-secret              # DB_USER, DB_PASSWORD
```

> 📌 **Remember:**
> - Use the **same image as the backend**; only the command changes. Migration files always match the code version.
> - Order on every release: migration Job → wait for `Completed` → update the backend.
> - Argo CD: `argocd.argoproj.io/hook: PreSync` runs it first.

**Without Argo CD (plain kubectl / CI pipeline):**
```bash
kubectl apply -f migrate-job.yaml
kubectl wait --for=condition=complete job/shop-migrate -n shop --timeout=300s
kubectl apply -f backend-deployment.yaml
kubectl get jobs -n shop                  # COMPLETIONS 1/1 when done
kubectl logs job/shop-migrate -n shop     # see the output
```
