# Lesson 9: Gateway API

> 🧠 **The one big idea:** An Ingress file holds **two kinds of information**: **door info** (which controller, ports, HTTPS certificate) and **route info** (domain/path → Service). In a big company, different people own these: the **platform team** owns the door, **app teams** own their routes. With Ingress, everyone edits the same kind of file.

## Gateway API = Ingress split into two files

- **Gateway** = the door → platform team, created once.
- **HTTPRoute** = the routes → each app team, one per app.

```
Ingress (one file)          Gateway API (two files)
+-----------------+         +-----------------+
| door info       |   -->   | Gateway         |  door  -> platform team
| route info      |         +-----------------+
+-----------------+         +-----------------+
                            | HTTPRoute       |  route -> app team
                            +-----------------+
```

> 🧩 **Analogy: the shopping mall.**
> - **Gateway** = the mall entrance, built once by mall management.
> - **HTTPRoute** = a shop's sign, put up by each shop owner. The shop owner never touches the entrance.
> - **GatewayClass** = the security company hired to run the entrances (like IngressClass).

> ✅ **Check:** The blog team wants `blog.shop.com`. The Gateway already exists. Which file do they create?
> **Your answer:** HTTPRoute, because the Gateway is managed by the platform team. **Correct.**

## The HTTPRoute = 3 questions

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: blog-route
  namespace: blog          # the app team's own namespace
spec:
  parentRefs:              # Q1: which entrance do I hang my sign on?
  - name: main-gateway
    namespace: infra
  hostnames:               # Q2: which visitors is it for?
  - blog.shop.com
  rules:                   # Q3: where do they go?
  - backendRefs:
    - name: blog-svc
      port: 80
```

In plain words: *"Hang me on main-gateway. When someone visits blog.shop.com, send them to blog-svc."*

| Field | Means | Ingress had |
|---|---|---|
| `parentRefs` | Which entrance (Gateway name + namespace). **The only truly new idea.** | (no equivalent: each Ingress was its own door) |
| `hostnames` | Which domain | `host` |
| `matches.path` | `type: PathPrefix`, `value: /api` | `pathType: Prefix`, `path: /api` |
| `backendRefs` | Which Service + port | `backend.service` |

> ✅ **Check:** The blog moves to `news.shop.com`. What changes?
> **Your answer:** Only `hostnames`. **Correct.**

> 🔧 **Is it working?** `kubectl describe httproute <name> -n <ns>` → Conditions:
> - `Accepted: True` = the Gateway accepted the sign (`False` = wrong Gateway name/namespace in `parentRefs`).
> - `ResolvedRefs: True` = the Service was found (`False` = wrong Service name/port).

## "Who makes which files?" (you are both admin and developer)

> 💬 **Your question:** "I have a cluster. What do I need to do to make my app live to the public?"

**Part A: one-time setup (cluster admin), once per cluster**

| # | What | Why | Mall |
|---|---|---|---|
| 1 | A way to get public IPs (self-hosted: e.g. MetalLB) | So a LoadBalancer gets a real IP | The road |
| 2 | Install the Gateway API CRDs | k8s doesn't know Gateway / HTTPRoute by default | Teaching k8s the words |
| 3 | Install a Gateway controller (we'll use Istio) | Runs the entrance; creates the GatewayClass | Hiring the security company |
| 4 | Create one Gateway | The entrance: ports, `*.shop.com`, certificate | Building the entrance |
| 5 | Point DNS (`*.shop.com`) to the Gateway's public IP | So the internet finds the entrance | Putting the mall on the map |

**Part B: for every app (developer):** Namespace, ConfigMap + Secret, Deployments / StatefulSet, Services (ClusterIP), Jobs if needed, and the **HTTPRoute** (the only new file). A second or third app skips Part A completely.

> 💬 **Your question:** "How many app files reference the Gateway?"
> Only **one**: the HTTPRoute (via `parentRefs`). The other files don't know the Gateway exists. To take the app off the internet, delete one file; it keeps running inside.

```
HTTPRoute
  +-- parentRefs  --> main-gateway        (the ONLY link to the Gateway)
  +-- backendRefs --> backend, frontend Services
                         | (labels)
                         v
                       pods
                         | (names)
                         v
                  ConfigMap, Secret
```

## Certificates (HTTPS)

> 💬 **Your question:** "What about certs?"
> Certificates go on the **door (Gateway)**, not on the apps. HTTPS is handled once at the entrance, like a security check at the mall's main entrance.

```bash
# 1. the certificate as a TLS Secret (type kubernetes.io/tls, from Part 0.1)
kubectl create secret tls shop-cert --cert=shop.crt --key=shop.key -n infra
```
```yaml
# 2. an HTTPS listener on the Gateway
listeners:
- name: https
  port: 443
  protocol: HTTPS
  hostname: "*.shop.com"
  tls:
    certificateRefs:
    - name: shop-cert
```

> 📌 **Remember:**
> - App files don't change for HTTPS. The HTTPRoute stays the same.
> - One **wildcard certificate** (`*.shop.com`) covers every subdomain app.
> - Certificates expire; a tool like **cert-manager** gets free ones (Let's Encrypt) and renews them automatically. (Future lesson.)

> ⚠️ **Gotcha:** The certificate Secret must be in the **Gateway's namespace** (`infra`), not the app's.

> ✅ **Check:** The platform team switches `main-gateway` to HTTPS. How many ShopApp files change?
> **Your answer:** None, because the cert lives on the entrance. **Correct.**

> 💡 **Good to know:**
> - Gateway API objects are **not installed by default**: without the CRDs, `kubectl apply` says "no matches for kind Gateway".
> - **Ingress is not dead:** fully supported but **frozen** (no new features). New development goes into Gateway API.
> - Gateway API also has `GRPCRoute`, `TCPRoute`, `UDPRoute`, `TLSRoute` (support varies by controller).

```bash
kubectl get gatewayclass       # cluster-wide, no -n
kubectl get gateway -A
kubectl get httproute -A
kubectl describe httproute <name> -n <ns>
```

## Reference: the complete ShopApp file set (Part B)

Every Service is ClusterIP (no `type:` = default). The only reason the app is public is **File 7**.

**File 1: namespace.yaml**
```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: shop
```

**File 2: config.yaml**
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: backend-config
  namespace: shop
data:
  DB_HOST: postgres
  DB_PORT: "5432"
  DB_NAME: shopdb
---
apiVersion: v1
kind: Secret
metadata:
  name: db-secret
  namespace: shop
type: Opaque
stringData:
  POSTGRES_USER: shopuser
  POSTGRES_PASSWORD: change-me
  POSTGRES_DB: shopdb
```

**File 3: postgres.yaml**
```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
  namespace: shop
spec:
  serviceName: postgres
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:16
        ports:
        - containerPort: 5432
        envFrom:
        - secretRef:
            name: db-secret
        volumeMounts:
        - name: data
          mountPath: /var/lib/postgresql/data
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 10Gi
---
apiVersion: v1
kind: Service
metadata:
  name: postgres
  namespace: shop
spec:
  selector:
    app: postgres
  ports:
  - port: 5432
```

**File 4: migrate-job.yaml**
```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: shop-migrate
  namespace: shop
spec:
  backoffLimit: 3
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: migrate
        image: myrepo/shop-backend:1.0
        command: ["npm", "run", "migrate"]
        envFrom:
        - configMapRef:
            name: backend-config
        - secretRef:
            name: db-secret
```

**File 5: backend.yaml**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend
  namespace: shop
spec:
  replicas: 3
  selector:
    matchLabels:
      app: backend
  template:
    metadata:
      labels:
        app: backend
    spec:
      containers:
      - name: backend
        image: myrepo/shop-backend:1.0
        ports:
        - containerPort: 8080
        envFrom:
        - configMapRef:
            name: backend-config
        - secretRef:
            name: db-secret
---
apiVersion: v1
kind: Service
metadata:
  name: backend
  namespace: shop
spec:
  selector:
    app: backend
  ports:
  - port: 8080
```

**File 6: frontend.yaml**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: frontend
  namespace: shop
spec:
  replicas: 2
  selector:
    matchLabels:
      app: frontend
  template:
    metadata:
      labels:
        app: frontend
    spec:
      containers:
      - name: frontend
        image: myrepo/shop-frontend:1.0
        ports:
        - containerPort: 80
---
apiVersion: v1
kind: Service
metadata:
  name: frontend
  namespace: shop
spec:
  selector:
    app: frontend
  ports:
  - port: 80
```

**File 7: route.yaml (makes it public)**
```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: shop-route
  namespace: shop
spec:
  parentRefs:
  - name: main-gateway
    namespace: infra
  hostnames:
  - shop.com
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /api
    backendRefs:
    - name: backend
      port: 8080
  - matches:
    - path:
        type: PathPrefix
        value: /
    backendRefs:
    - name: frontend
      port: 80
```

**Apply order:**
```bash
kubectl apply -f namespace.yaml
kubectl apply -f config.yaml
kubectl apply -f postgres.yaml
kubectl wait --for=condition=ready pod/postgres-0 -n shop --timeout=120s
kubectl apply -f migrate-job.yaml
kubectl wait --for=condition=complete job/shop-migrate -n shop --timeout=300s
kubectl apply -f backend.yaml
kubectl apply -f frontend.yaml
kubectl apply -f route.yaml          # now shop.com is live
```

---

> 📌 **Open question from this lesson (teacher will ask again):** ShopApp's frontend is a plain React app; if the `/api` rule is deleted from the HTTPRoute, what happens when a user clicks "Show products", and why?
