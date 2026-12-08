# Kubernetes + Istio Study Notes

The **ShopApp** journey: from basics to expert, one concept at a time.

*Last updated: 8 December 2026 · Progress: Lesson 9 complete, now at hands-on Setup Step 1.*

## How these notes work

Every lesson follows the same shape: the idea, a simple analogy, a YAML example, what to remember, the questions you asked, and the check question with your answer and feedback. Your own confusions are kept in boxes, because the things that confused you are the things worth re-reading.

| Box | Meaning |
|---|---|
| 📌 **Remember** | Must-know facts and fields |
| ⚠️ **Gotcha** | Common mistakes (some of them yours, now fixed) |
| 💬 **Your question** | Something you asked, with the answer |
| ✅ **Check** | The quiz question, your answer, and the feedback |
| 🧩 **Analogy** | The simple story behind the concept |

## The scenario we use everywhere: ShopApp

An enterprise app, fully self-hosted on our own Kubernetes cluster, in namespace `shop`:
- **Frontend:** a React app (static files served by nginx)
- **Backend:** an API (Node / Laravel / Django)
- **PostgreSQL:** the database
- **Redis:** a cache
- **Gateway (Istio):** the front door for outside traffic

## Progress tracker

| # | Topic | Status |
|---|---|---|
| 0 | [Foundations: how a Deployment uses ConfigMaps and Secrets](lesson-00-foundations.md) | ✅ Done |
| 0.1 | Secret types (`Opaque` and others) | ✅ Done |
| 0.2 | `apiVersion` and API groups | ✅ Done |
| 1 | [Breaking the app into pieces: stateless vs stateful](lesson-01-stateless-vs-stateful.md) | ✅ Done |
| 2 | [Services: how pods find each other](lesson-02-services.md) | ✅ Done |
| 3 | [DNS: how the name `postgres` works](lesson-03-dns.md) | ✅ Done |
| 4 | [Inside vs outside the cluster (Service types)](lesson-04-inside-vs-outside.md) | ✅ Done |
| 5 | [Migrations (Jobs)](lesson-05-migrations.md) | ✅ Done |
| 6 | [Seeders](lesson-06-seeders.md) | ✅ Done |
| 7 | [CronJobs](lesson-07-cronjobs.md) | ✅ Done |
| 8 | [Ingress: the front door (controller + rules)](lesson-08-ingress.md) | ✅ Done |
| 9 | [Gateway API: the door (Gateway) and the signs (HTTPRoute), certs](lesson-09-gateway-api.md) | ✅ Done |
| 9.x | Gateway YAML in detail + extra powers (traffic split, headers, TCP) | ⏭️ Next |
| 10 | API gateway: a different idea | 📋 Planned |
| 11 | Real tools: Istio (primary), NGINX, Traefik, and others | 📋 Planned |
| 12+ | TLS certificates, NetworkPolicy, and more | 📋 Planned |

## Other files
- [microservices-app.md](microservices-app.md) — the real 7-image app (table, service map, env vars) that replaces fake ShopApp
- [golden-rules.md](golden-rules.md) — the 18 rules to read before every exam / interview
- [cheatsheet.md](cheatsheet.md) — commands, fields, apiVersions
- [cloud-checklist.md](cloud-checklist.md) — what differs on EKS / GKE / AKS / self-hosted

## Setup (hands-on lab)
- [setup-01-get-a-cluster.md](setup-01-get-a-cluster.md) — ✅ kind cluster `lab` (1 control-plane + 2 workers), CNI & StorageClass, first debugging log

## Where we are right now
✅ **Setup Step 1 done** — 3-node kind cluster `lab` is up and `Ready` (context `kind-lab`). OS: **Windows**.
⏭️ **Next: Setup Step 2** — install the Gateway API CRDs, then Istio (minimal) as the Gateway controller.

**Open question (teacher will ask again):** ShopApp's frontend is a plain React app; if the `/api` rule is deleted from the HTTPRoute, what happens when a user clicks "Show products", and why?
