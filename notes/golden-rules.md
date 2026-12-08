# Golden rules (read before every exam / interview)

1. **Plan first:** "If it restarts, do I lose anything?" No → Deployment. Yes → StatefulSet + PVC.
2. Judge a piece by its **job in your app, not by its name** (Redis cache vs Redis sessions).
3. **Never use pod IPs.** Use Service names.
4. Pods link to ConfigMaps/Secrets **by name**. Services/Deployments link to pods **by labels**.
5. Labels match **exactly**: `postgres` ≠ `postgress` ≠ `Postgres`.
6. `metadata.name` of a Service and its `selector` are **independent**.
7. **Services can be reached across namespaces** (`name.namespace`). **ConfigMaps and Secrets cannot**; they must be in the pod's namespace.
8. Default Service type is **ClusterIP** (internal only). Keep everything ClusterIP; one front door faces the internet.
9. The frontend's JavaScript runs in the **user's browser**, outside the cluster.
10. The database is **never public**.
11. One-time tasks = **Job**. Scheduled tasks = **CronJob**. Never run migrations inside every replica's startup.
12. Migration (with its notebook) runs on **every deploy, before the new backend**. Seeders must be **once-only or idempotent**.
13. CronJob: set `timeZone`, usually use `concurrencyPolicy: Forbid`, and `*/N` means "every N".
14. A LoadBalancer gets traffic **into** the cluster; an Ingress controller decides **where** it goes. One LoadBalancer in front of the controller, everything else ClusterIP.
15. Ingress = **rules + controller**. Rules alone do nothing; `ingressClassName` must match an existing IngressClass.
16. An Ingress only routes to Services in **its own namespace**. Longest matching path wins.
17. Gateway API = Ingress split in two: **Gateway** (door, platform team, once) + **HTTPRoute** (routes, app team, per app). Only the HTTPRoute references the Gateway (`parentRefs`).
18. **Certificates live on the door.** Switching to HTTPS changes **zero** app files. The TLS Secret lives in the Gateway's namespace.
