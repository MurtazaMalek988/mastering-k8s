# Lesson 2: Services — how pods find each other

**The problem:** pod IPs change every time a pod is recreated. If the backend uses `DB_HOST=10.244.1.7` and Postgres restarts with a new IP, the app goes down.

**The fix:** a **Service**, a fixed name that always finds the current pods using **labels**.

> 🧩 **Analogy:** A Service is a company **reception desk**. You don't need to know which desk Accounts sits at today. You call reception and say "connect me to Accounts".

```yaml
apiVersion: v1
kind: Service
metadata:
  name: postgres          # 👈 the fixed name (backend uses DB_HOST=postgres)
spec:
  selector:
    app: postgres         # 👈 send traffic to pods with this label
  ports:
  - port: 5432
```

**Bonus:** with several pods behind it (3 backend replicas), the Service spreads requests across them and skips dead ones.

> 📌 **Remember:** Pods talk to **Service names, never to pod IPs**. A Service finds its pods using **labels**.

> ✅ **Check:** Service has `selector: app: database`, the pod has label `app: postgres`. What's wrong?
> **Your answer:** Make them match: change either one.
> **Feedback:** **Correct.** But you typed `postgress` (two s's). Labels match exactly, so that typo would break it again.

> 🔧 **Debugging tip:**
> ```
> kubectl get endpoints postgres
> ```
> An IP like `10.244.1.7:5432` means the Service found the pod. `<none>` means the labels don't match.

> 💬 **Your question:** "Must the Service's `metadata.name` and the `app:` value be the same?"
> **Answer:** No. They're separate. `metadata.name` is the Service's own name (what other pods call). `selector` is which pods it finds. People often make them the same just to stay tidy.

```yaml
kind: Service
metadata:
  name: my-db              # 👈 backend uses DB_HOST=my-db
spec:
  selector:
    app: database          # 👈 must match the POD's label
```
