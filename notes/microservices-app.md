# The real microservices app (your 7 images)

This replaces the fake ShopApp pieces with your own images from Docker Hub
(`malekmurtaza48/istio-*`). Everything here was found by **inspecting the images**
(config + source inside them), not guessed.

- **Stack:** a pnpm **monorepo** (`/app/apps/<service>`). Backends are **NestJS 11** (`node dist/main.js`); the frontend is **Next.js 15** (`next start`).
- **Arch:** all images are **linux/amd64** (native on Windows/Intel; needs emulation on Apple Silicon).
- **Built:** July 2026, from a `docker-compose` project named `istio` (v5.0.2) — the compose labels are still on the images.
- **Inter-service calls:** plain **HTTP (`fetch`)** via a shared `fetchWithTracing` helper. **No Redis, no message broker** (no RabbitMQ/Kafka). Good: the mesh will see clean HTTP.
- **Databases:** **PostgreSQL**, one database **per service** (Prisma). Only 3 of the 7 services have a DB.
- **Health probes:** every backend exposes **`GET /health`** (liveness) and **`GET /ready`** (readiness). The frontend is a Next.js server.

## Service table

| Image | Role | Port | Has DB? | Needs (env) | Depends on |
|---|---|---|---|---|---|
| `istio-frontend` | Next.js web UI | **3100** | No | `GATEWAY_URL` (default `http://gateway:3000`) | gateway |
| `istio-gateway` | **App/API gateway** (BFF) — proxies `/api/*`, verifies JWT | **3000** | No | `AUTH_SERVICE_URL`, `PRODUCT_SERVICE_URL`, `ORDER_SERVICE_URL`, `RECOMMENDATION_SERVICE_URL`, `JWT_SECRET`, `CORS_ORIGIN` | auth, product, order, recommendation |
| `istio-auth-service` | Register/login, issues JWT | **3001** | **Yes** `AUTH_DATABASE_URL` | `JWT_SECRET`, `JWT_EXPIRES_IN` (def `1d`) | its Postgres (User table) |
| `istio-product-service` | Product catalogue | **3002** | **Yes** `PRODUCT_DATABASE_URL` | — | its Postgres (Product table) |
| `istio-order-service` | Create/list orders | **3003** | **Yes** `ORDER_DATABASE_URL` | `PRODUCT_SERVICE_URL`, `PAYMENT_SERVICE_URL` | product, payment, its Postgres (Order, OrderItem) |
| `istio-payment-service` | **Simulated** payments (`POST /payments/charge`) | **3004** | No | `PAYMENT_LATENCY_MS` (def 0), `PAYMENT_FAILURE_RATE` (def 0) | nothing (internal only) |
| `istio-recommendation-service` | Product recommendations | **3005** | No | `PRODUCT_SERVICE_URL`, `VERSION` (def `v1`) | product |

> ⚠️ **`istio-gateway` is NOT Istio's ingress gateway.** It's **your own NestJS application/API gateway** (a BFF): `@Controller('api')`, proxies to the microservices, verifies JWT. Later, Istio's *ingress gateway* is a separate, infrastructure thing that sits **in front** of this app gateway. Two different "gateways" — don't confuse them.

## Gateway routing (what `/api/*` maps to)

| Public path (through gateway) | → downstream service + path | Auth required? |
|---|---|---|
| `/api/auth/*` | `AUTH_SERVICE_URL` + `/auth/*` | No |
| `/api/products/*` | `PRODUCT_SERVICE_URL` + `/products/*` | No |
| `/api/orders/*` | `ORDER_SERVICE_URL` + `/orders/*` | **Yes (JWT)** |
| `/api/recommendations/*` | `RECOMMENDATION_SERVICE_URL` + `/recommendations/*` | No |

**Auth flow:** the gateway verifies the JWT (signed by auth-service with the **shared `JWT_SECRET`**) and forwards the user id to order-service in a header (`@app/shared` `USER_ID_HEADER`); order-service has a guard that requires it. So `JWT_SECRET` must be **the same** on gateway and auth-service.

**Note:** `payment-service` is **not** exposed through the gateway — it's internal, called only by order-service. (In our old ShopApp language: payment is like Postgres — never public.)

## Service map (who calls whom)

```
Browser
   |
   v
 frontend (Next.js :3100)
   |  GATEWAY_URL
   v
 gateway (:3000)  --verifies JWT, routes /api/*-->
   |          |              |                 |
   v          v              v                 v
 auth      product         order        recommendation
 (:3001)   (:3002)         (:3003)          (:3005)
   |          |            |     |              |
   v          v            v     v              | (calls product)
 [Auth DB] [Product DB]  [Order DB]  payment ---+--> product (:3002)
                                     (:3004, internal, no DB)
```

Stateful (need a disk / StatefulSet): **auth DB, product DB, order DB** (3 Postgres).
Stateless (Deployment): **frontend, gateway, auth, product, order, payment, recommendation** (the app pods themselves).

## How this maps to the lessons / roadmap
- **Deployments vs StatefulSet:** 7 app Deployments + 3 Postgres StatefulSets (+ PVCs).
- **Services + DNS:** each gets a ClusterIP Service; the env URLs (`http://gateway:3000`, etc.) are just Service names — Lesson 2/3 in action.
- **ConfigMaps/Secrets:** non-secret URLs/ports in ConfigMaps; `JWT_SECRET` and DB passwords in Secrets. `JWT_SECRET` shared by gateway + auth.
- **Migrations (Jobs):** 3 Prisma `migrate deploy` Jobs (auth, product, order) before those backends start.
- **Probes:** `/health` (liveness) + `/ready` (readiness) on every backend.
- **Gateway API / Istio ingress:** one public door → frontend (and the app-gateway's `/api`).
- **Istio traffic management (later):** `recommendation-service` has a `VERSION` env + `/version` endpoint → perfect for **canary / traffic splitting**. `payment-service` has `PAYMENT_FAILURE_RATE` + `PAYMENT_LATENCY_MS` → perfect for **fault injection, retries, timeouts, circuit breaking**.

## Still to confirm by hand (when we deploy)
- Exact DB URL format Prisma expects (`postgresql://user:pass@host:5432/db?schema=public`).
- Whether the Next.js frontend also makes **browser-side** calls to the gateway (would need the gateway publicly reachable too), or only server-side. We'll see when it runs.
- Whether auth-service runs `prisma migrate deploy` itself on boot or needs a separate migration Job (we'll run it and read logs).
