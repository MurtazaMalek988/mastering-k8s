# Platform baseline for `kind-lab`

The **one-time platform-team setup** that makes the cluster ready for the whole
journey. Install **one component at a time**, in order. Each component has its own
script here so the whole cluster can be rebuilt later in one go.

> 🛟 **Safety:** every script first confirms the kubectl context is **`kind-lab`**
> (a real Oracle **OKE** cloud cluster is also in this kubeconfig — never install into it by accident).

## Components (in order)

| # | Component | Script | What it gives us |
|---|---|---|---|
| 1 | Gateway API CRDs | `01-gateway-api-crds.*` | Teaches the cluster the words `Gateway` / `HTTPRoute` |
| 2 | Istio | `02-istio.*` | The gateway controller + the service mesh for later lessons |
| 3 | LoadBalancer IPs | `03-loadbalancer.*` | Real external IPs locally (cloud-provider-kind / MetalLB) |
| 4 | metrics-server | `04-metrics-server.*` | `kubectl top`, and the data HPA needs |
| 5 | Observability | `05-observability.*` | Prometheus, Grafana, Kiali, Jaeger (demo-grade addons) |
| 6 | cert-manager | `06-cert-manager.*` | Automatic TLS certificates |
| 7 | Helm | (laptop tool) | Package manager for k8s apps |
| 8 | Argo CD | `08-argocd.*` | GitOps continuous delivery |

## Resource reality (16 GB laptop → 8 GB WSL2 VM)
The whole cluster lives in an **8 GB** WSL2 VM (`.wslconfig`: memory=8GB, 4 CPU, swap=8GB).
Idle platform ≈ 2.5–3 GB; full platform + full app ≈ 6–7 GB (tight but fits).
Habits that keep it stable:
- Observability = **Istio sample addons** (single-pod), not kube-prometheus-stack.
- Use `lab-down` to scale heavy components to 0 when not in a lesson; `lab-up` to wake them.
- Close heavy Windows apps before big sessions (host had only ~2 GB free at setup).
- Watch **C:** free space (WSL image store); `docker system prune` occasionally.

## Rebuild the whole platform later
Run the scripts in number order from a shell where `kubectl` points at `kind-lab`:
```
labs/00-platform/01-gateway-api-crds   ->  08-argocd
```
(Scripts are added here as we complete each component.)
