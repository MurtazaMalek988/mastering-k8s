# Lesson 8: Ingress

**Goal:** customers open `shop.com`. All Services are ClusterIP. We need one front door that sends `shop.com/` to the frontend and `shop.com/api` to the backend.

> 💬 **Your question:** "When we have a LoadBalancer, why do we need another thing to expose?"
> **Answer:** a LoadBalancer alone has 4 problems:
> 1. One LoadBalancer = one public IP. 20 Services = 20 IPs (limited pool with MetalLB; money on cloud).
> 2. It can't read the URL. It only sees IP + port, not `shop.com` vs `admin.shop.com`, or `/` vs `/api`.
> 3. HTTPS in many places. Certificates set up for every public Service.
> 4. Many doors to guard. Every public IP is an entrance for attackers.

They are **not competitors**: the Ingress controller itself sits behind ONE LoadBalancer.

```
Internet
   |
   v
LoadBalancer        <- gets traffic INTO the cluster (only knows IP + port)
   |
   v
Ingress controller  <- READS the request, decides WHERE it goes
   |
   +-- shop.com/      -> frontend (ClusterIP)
   +-- shop.com/api   -> backend  (ClusterIP)
   +-- admin.shop.com -> admin    (ClusterIP)
```

> 🧩 **Analogy:** The LoadBalancer is the **road and main gate**: it gets people into the building, but the gate guard doesn't read paperwork. The Ingress controller is the **receptionist** inside who reads what each visitor wants and sends them to the right room.

## Ingress = two parts

| Part | What it is | Who / how often | Restaurant |
|---|---|---|---|
| **Ingress controller** | A proxy pod + a LoadBalancer Service (public IP) | Installed once per cluster, usually by the platform team | The receptionist |
| **Ingress resource** | YAML rules: host + path → Service | Written by you, per app | The instruction sheet |

> 📌 **Remember:** Rules alone do nothing. No controller = nobody reads the sheet.

**The journey of one request:**
1. Browser asks internet DNS: "IP of `shop.com`?" → the controller's public IP
2. Request hits the LoadBalancer → goes to the controller pod
3. Controller reads the rules: "`shop.com` + `/api` → backend Service"
4. Controller forwards to the backend Service (ClusterIP)
5. The Service sends it to one of the backend pods

## Reference YAML: ShopApp Ingress

```yaml
apiVersion: networking.k8s.io/v1      # networking department
kind: Ingress
metadata:
  name: shop-ingress
  namespace: shop                     # same namespace as the Services
spec:
  ingressClassName: nginx             # WHICH controller should read this
  rules:
  - host: shop.com                    # which domain (omit = any domain)
    http:
      paths:
      - path: /api                    # which path
        pathType: Prefix              # /api, /api/products, /api/orders/5 ...
        backend:
          service:
            name: backend             # which Service (by name)
            port:
              number: 8080
      - path: /
        pathType: Prefix
        backend:
          service:
            name: frontend
            port:
              number: 80
```

> 📌 **Remember: the 5 fields**
>
> | Field | Meaning |
> |---|---|
> | `ingressClassName` | Which controller (receptionist) reads this. Must match `kubectl get ingressclass`. |
> | `host` | Which domain. Omit = any domain. |
> | `path` | Which path. |
> | `pathType` | `Prefix` (most common: `/api` and everything after) or `Exact` (only that exact path). |
> | `backend.service.name` / `port.number` | Where to send it (linking by name). |

**Path matching:** When several paths match, the **longest (most specific) wins**.
- `/api/products` matches `/` and `/api` → `/api` wins → backend.
- `/about` matches only `/` → frontend.

> ⚠️ **Gotcha: same namespace only.** An Ingress can only send traffic to Services in **its own namespace**. Each app namespace gets its own Ingress.

> ✅ **Check:** `kubectl get ingressclass` shows only `nginx`, but the YAML says `ingressClassName: my-controller`. Will `shop.com` work?
> **Your answer:** No. Fix: `ingressClassName: nginx`.
> **Feedback: Correct.** Why: the sheet is addressed to a receptionist that doesn't exist, so the nginx controller ignores it and nobody routes the traffic (usually a 404).
> **Teacher's note:** always give the **why and the fix**, not just yes/no; interviewers ask for both.

> 🔧 **Debugging an Ingress that "does nothing":** First compare `kubectl get ingressclass` with `ingressClassName` in your YAML. Then `kubectl describe ingress` for errors, and `kubectl get endpoints <svc>` to check the Service has pods.

## Commands
```bash
kubectl get ingress -n shop                      # rules + ADDRESS (public IP)
kubectl describe ingress shop-ingress -n shop    # rules + errors
kubectl get ingressclass                         # which controllers exist

# fastest way in the exam (* at the end = pathType: Prefix)
kubectl create ingress shop-ingress -n shop --class=nginx \
  --rule="shop.com/api*=backend:8080" \
  --rule="shop.com/*=frontend:80" \
  --dry-run=client -o yaml > ingress.yaml
```

> 📝 **Your learning preference (noted):** For every new concept: "If X already exists, why do we need Y?" General ideas first, specific tools (Istio, NGINX...) after. One concept at a time, in order: Ingress → Gateway → API gateway → tools.

## More questions you asked about Ingress

> 💬 "Command to see which ingress classes are available?"
> `kubectl get ingressclass`: the NAME column is what goes in `ingressClassName`. `kubectl describe ingressclass <name>` shows if it's the default (annotation `ingressclass.kubernetes.io/is-default-class: "true"`; Ingresses without a class go there). **IngressClass is cluster-wide: never use `-n`.**

> 💬 "`kubectl get ingress -A` returns 10 Ingresses. Does that mean 10 app pods?"
> No. 10 Ingresses = 10 instruction sheets. An Ingress creates **no pods**. One Ingress can point to many Services; each Service can have many pods; private things (Postgres, Redis) have no Ingress at all. Count pods with `kubectl get pods -A`.

> 💬 "Does it also show other controllers' Ingresses?"
> Yes. It lists every Ingress; the CLASS column says which controller each is for. `<none>` = goes to the default class, or nobody reads it. An empty ADDRESS usually means no controller picked it up.

> ✅ **Check:** Would Postgres appear in `kubectl get ingress -A`?
> **Your answer:** No, it's a private resource.
> **Feedback: Correct.** Also: Ingress only handles HTTP/HTTPS; Postgres speaks its own protocol on 5432, so a normal Ingress couldn't route it anyway.
