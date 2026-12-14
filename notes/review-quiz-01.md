# Review Quiz 1: Foundations (Lessons 0–9 + CRD/Controller/Operator)

A scenario-based self-test taken on 2026-12-14, covering everything learned so far.
Each question has the correct answer and the key gotcha. Re-take it by covering the answers.

> 🏁 **My scorecard:** mostly ✅. Three things flagged to re-read: `*/30 * * * *` (CronJob),
> Gateway vs HTTPRoute (name the objects), and **restart ≠ failover** (operators do failover/backups).

---

### Q1 — CRD installed, but controller NOT
**Scenario:** Gateway API CRDs are installed, Istio is **not**. You `kubectl apply` a `Gateway`.
- **(a)** The command **succeeds** — the object is created and stored (the CRD means k8s knows the word).
- **(b)** But **no proxy starts / no traffic routed** — there's no **controller** to act on it.
- **(c)** CRD installed = k8s knows the word → apply works. Controller missing = no worker acts → nothing happens.

> ⚠️ **Two different failure modes — don't mix them up:**
> | Situation | `kubectl apply` a Gateway | Result |
> |---|---|---|
> | **CRD NOT installed** | ❌ fails: `no matches for kind "Gateway"` | k8s doesn't know the word |
> | **CRD installed, no controller** | ✅ succeeds, object created | …but nothing runs |
>
> A successful `apply` only means *"accepted and stored"*, **not** that anything happened.

---

### Q2 — Services & labels
**Scenario:** pods have label `app: product`; Service `product-service` has `selector: app: product-svc`. Pods are `Running` but callers can't connect.
- **(a)** Labels don't match → fix the Service selector to `app: product`.
- **(b)** `kubectl get endpoints product-service`.
- **(c)** Broken → `ENDPOINTS: <none>` (no pods selected). Fixed → a pod `IP:port` (e.g. `10.244.1.7:3002`).

> 🔑 `Running` pods ≠ reachable. `<none>` endpoints = label/selector mismatch.

---

### Q3 — DNS & namespaces
**Scenario:** `order-service` in `shop`; `order-db` Service in `databases`; Secret `order-db-secret`.
- **(a)** `DB_HOST = order-db.databases.svc.cluster.local` (or short `order-db.databases`). Plain `order-db` fails (searches `shop` first).
- **(b)** No — Secrets/ConfigMaps **can't** be read across namespaces.
- **(c)** The Secret must live in **`shop`** (the pod's own namespace).

> 🔑 Services cross namespaces (`name.namespace`); ConfigMaps/Secrets do **not**.

---

### Q4 — Inside vs outside
**Scenario:** Next.js frontend; user clicks "Show products".
- **(a)** The **browser** makes the call (frontend JS runs in the browser). *(A server-rendered frontend can also call server-side, but the interactive click is browser-side.)*
- **(b)** No — `ClusterIP` is internal-only; the browser can't resolve the name **and** can't route to a ClusterIP.
- **(c)** Path: **Browser → Gateway/Ingress (the one public door, behind a LoadBalancer) → routes `/api/products` → product-service (ClusterIP) → pod.** The browser never hits the Service directly.

> 🔑 Outside = browser; inside = ClusterIP. Only way in = the single public door that routes by host/path.

---

### Q5 — Jobs & migrations
**Scenario:** 3 replicas run migrations on startup.
- **(a)** All 3 race on the same DB → *"table already exists"* / half-migrated schema.
- **(b)** A **Job**, run **once** (before the new backend).
- **(c)** Re-running on a no-change deploy is **fine** — the migration tool's **notebook (migrations table)** skips what already ran.

> 🔑 Migrations = a Job, not app startup. Safe every deploy because of the notebook table.

---

### Q6 — CronJobs  ⭐ (the one to drill)
**Scenario:** clean carts **every 30 min**; a run can take 40 min.
- **(a)** `*/30 * * * *`.  **Not** `30 * * * *` (that's once an hour *at* minute 30), and the **40 is a trap** (runtime, not schedule).
- **(b)** `concurrencyPolicy: Forbid` — a run can exceed the gap; Forbid stops a 2nd run overlapping the 1st.
- **(c)** `timeZone` — without it the schedule is **UTC**; set `timeZone: "Asia/Karachi"` for local time.

> 🔑 First field = **minute**. `*/N` = **every** N. `N` alone = **at** minute N. Runtime belongs to `concurrencyPolicy`, never the schedule.

---

### Q7 — Ingress vs Gateway API
**Scenario:** platform team owns the door; app teams own routes.
- **(a)** Platform owns the **`Gateway`** (ports + TLS cert). App teams own the **`HTTPRoute`** (host/path → Service).
- **(b)** With Ingress, door info + route info live in the **same kind of file**, so everyone edits the same object type — no clean ownership split.
- **(c)** The app team creates **one `HTTPRoute`**, linked to the Gateway via **`parentRefs`**.

> ⚠️ **DNS is NOT part of the Gateway** — DNS lives outside the cluster (point your domain at the Gateway's public IP). The Gateway holds **ports + TLS**, not DNS.
> 🔑 Gateway = door (platform); HTTPRoute = signs (app team); linked by `parentRefs`.

---

### Q8 — Stateful vs stateless (+ CRD/controller/operator)
**Scenario:** `recommendation-service` (no data) vs `order-db` (Postgres).
- **(a)** Deployment for recommendation-service; StatefulSet for order-db.
- **(b)** A StatefulSet **restarts the pod** (same disk, **data safe**) — but gives **no automatic failover or backups**. That needs an **Operator** (KubeBlocks / CloudNativePG). **Restart ≠ failover.**
- **(c)** CRD = adds a custom kind (the word; the object you create is the **CR**). Controller = keeps **actual = desired**. Operator = domain-expert controller with its own CRDs (KubeBlocks for Postgres).

> ⚠️ **Myth busted:** a StatefulSet is **not** "a Deployment + a PVC." It adds **stable ordered pod names** (`postgres-0`), **a dedicated PVC per pod** (reattached on restart), and **ordered startup/scaling**. A Deployment's replicas would share one PVC and have random names.
