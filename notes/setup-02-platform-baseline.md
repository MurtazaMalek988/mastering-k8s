# Setup Step 2: Platform baseline for kind-lab

The **one-time platform-team setup** that makes the cluster ready for the whole journey,
installed **one component at a time**. Install scripts live in `labs/00-platform/` so the
whole cluster is rebuildable later. Every script guards that the context is `kind-lab`
(a real OKE cloud cluster is also in the kubeconfig).

> 🧠 **Resource reality:** the whole cluster lives in an 8 GB WSL2 VM. Idle platform ≈ 2.5–3 GB;
> platform + full app ≈ 6–7 GB (tight but fits). Use demo-grade observability (Istio sample
> addons) and scale heavy components to 0 when idle. See [cloud-checklist.md](cloud-checklist.md).

Order: **1 Gateway API CRDs → 2 Istio → 3 LoadBalancer IPs → 4 metrics-server → 5 Observability → 6 cert-manager → 7 Helm → 8 Argo CD**.

---

## Component 1: Gateway API CRDs ✅

**What:** CRDs (Custom Resource Definitions) add **new kinds** to the Kubernetes API. These teach the cluster the words `GatewayClass`, `Gateway`, `HTTPRoute`, etc.

> 🧩 **Analogy:** adding **words to the cluster's dictionary**. Until "Gateway" is in the dictionary, nobody — not you, not Istio — can use it. (CRD = the dictionary word; **CR** = an actual object using that word, e.g. `main-gateway`.)

**Why first:** without the CRDs, `kubectl apply` of a Gateway says *"no matches for kind Gateway"*. And the controller (Istio, next) won't manage Gateways unless the CRDs already exist.

**Install (standard / GA channel), server-side:**
```bash
kubectl config current-context    # must be kind-lab
kubectl apply --server-side -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.5.1/standard-install.yaml
```
- `--server-side` avoids the *"metadata.annotations too long"* error these large CRD bundles cause with a normal client-side apply.
- **standard** channel = GA kinds. **experimental** channel adds `TCPRoute`/`UDPRoute` (+ alpha fields) — add it later only if needed.

**Verify:**
```bash
kubectl get crds | Select-String gateway     # expect several gateway.networking.k8s.io CRDs
kubectl get gatewayclass                      # empty until a controller (Istio) is installed
```

**Result on kind-lab (v1.5.1 standard channel):** 8 CRDs — `gatewayclasses`, `gateways`, `httproutes`, `referencegrants`, **plus** `grpcroutes`, `tlsroutes`, `backendtlspolicies`, `listenersets` (these graduated to GA by v1.5.1). `TCPRoute`/`UDPRoute` are still experimental-only.

> 🌍 **Three worlds:**
> - 💻 **Local (kind):** install yourself — kind ships no CRDs.
> - ☁️ **Cloud:** GKE may already have a *managed* Gateway controller + CRDs (`kubectl get crd | grep gateway` first — don't double-install). EKS/AKS ship nothing.
> - 🏢 **Self-hosted:** install yourself; you own the version + upgrades.

> 📌 **Remember:** Gateway API isn't built in — install CRDs **before** the controller. `--server-side` for big CRDs. standard = GA kinds; experimental = +TCP/UDP routes. CRD = defines a kind; CR = an object of that kind.

---

## Component 2: Istio ⏳ (in progress — paused here)

**Decision made:** install Istio with the **`ambient` profile** via `istioctl`, because it's the superset — ambient dataplane **+** sidecar still works + all Istio CRDs + the Gateway API controller (creates the `istio` GatewayClass). It's also memory-friendlier for the app (shared `ztunnel` per node instead of a sidecar per pod). Concept background: see [concept-crd-controller-operator.md](concept-crd-controller-operator.md) — Istio = a controller (`istiod`) that brings its own CRDs.

**Where we paused:**
- ✅ Decided on the ambient profile.
- ⏳ `istioctl` is **not yet installed** on the laptop. Install script ready: `labs/00-platform/02a-install-istioctl.ps1` (downloads latest Istio release, puts `istioctl` on PATH, keeps `samples/addons/` for later observability).

**Next session — resume here:**
1. Run `.\labs\00-platform\02a-install-istioctl.ps1`, then `istioctl version --remote=false`.
2. Confirm context is `kind-lab`, then install Istio: `istioctl install --set profile=ambient -y` (command to be reviewed together first).
3. Verify: `kubectl get pods -n istio-system`, `kubectl get gatewayclass` (should now show `istio`), `kubectl get crds | Select-String istio`.
4. Save the install as `labs/00-platform/02b-istio.ps1` and update cloud-checklist (Istio differs: cloud managed add-ons, self-hosted you run istiod).

> 🧩 **Open check question (warm-up for tomorrow):** With the Gateway API **CRD installed but Istio NOT**, you `kubectl apply` a `Gateway` object — does a real proxy start and route traffic? Why / why not?

