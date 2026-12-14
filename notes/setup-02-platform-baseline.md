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

## Component 2: Istio (ambient profile) ✅

**Why ambient:** it's the superset — ambient dataplane **+** sidecar injection still works + all Istio CRDs + the Gateway API controller (creates the `istio` GatewayClass). Also memory-friendlier for the app (shared `ztunnel` per node instead of a sidecar per pod). Concept: see [concept-crd-controller-operator.md](concept-crd-controller-operator.md) — Istio = a controller (`istiod`) that brings its own CRDs.

**Install the CLI (Windows plumbing):** `labs/00-platform/02a-install-istioctl.ps1` (downloads latest Istio release, puts `istioctl` on PATH, keeps `samples/addons/` for later observability). Then:
```bash
istioctl version --remote=false
```

**Install Istio (command found in the Istio ambient docs):**
```bash
kubectl config current-context                               # must be kind-lab
istioctl install --set profile=ambient --skip-confirmation   # --skip-confirmation == -y
```
Installs 4 pieces: **Istio core**, **istiod** (brain), **istio-cni** (DaemonSet, 1/node), **ztunnel** (DaemonSet, 1/node).

**Verify:**
```bash
kubectl get pods -n istio-system       # istiod + istio-cni-node x3 + ztunnel x3, all Running
kubectl get gatewayclass               # now shows `istio` (was empty before!)
kubectl get crds | Select-String istio # virtualservices, destinationrules, peerauthentications, ...
```

> 🐞 **Debugging log — "ztunnel ... resources not ready after 5m0s: context deadline exceeded"**
> - **Symptom:** install printed ✔ core, ✔ CNI, ✔ istiod, then `✘ Ztunnel ... context deadline exceeded`.
> - **What I checked:** `kubectl get pods -n istio-system` → **all pods, including ztunnel, were `1/1 Running`** (AGE older than the error).
> - **Cause:** not a failure — istioctl only **waits 5 minutes** for readiness; on the 8 GB laptop the ztunnel image pull + startup took longer, so istioctl gave up *waiting* while the pods kept coming up fine.
> - **Fix:** re-run `istioctl install --set profile=ambient --skip-confirmation` — it's **idempotent**, finished instantly, showed all ✔ *Installation complete*.
> - **Lesson:** a `✘ ... context deadline exceeded` is a **wait-timeout, not the real state**. Always confirm with `kubectl get pods`. And `istioctl install` is idempotent — safe to re-run.

> 📌 **Remember:** profile = preset bundle. `ambient` = istiod + istio-cni + ztunnel (ambient **and** sidecar both usable). Installing Istio filled the `istio` GatewayClass → the controller for the `Gateway` word has arrived. `istioctl install` is idempotent.

---

## Component 3: Local LoadBalancer IPs — MetalLB ✅

**Why:** on kind there's no cloud, so a `Service` of `type: LoadBalancer` sits at `EXTERNAL-IP: <pending>` forever. MetalLB hands out real IPs locally, so `type: LoadBalancer` works like on a cloud.

**Why MetalLB (not cloud-provider-kind):** MetalLB is the actual tool used on **bare-metal/self-hosted** (real job + exam skill) and it brings its own CRDs (`IPAddressPool`, `L2Advertisement`) — reinforcing CRD→CR. cloud-provider-kind is simpler but kind-only.

**Install (doc-driven, from https://metallb.io/installation/):**
```bash
kubectl apply -f https://raw.githubusercontent.com/metallb/metallb/<version>/config/manifests/metallb-native.yaml
kubectl get pods -n metallb-system     # controller + speaker (DaemonSet) + frr-k8s (FRR variant)
```

**Configure the IP pool (hand-written CRs, `labs/00-platform/03-metallb-pool.yaml`):** two objects —
- `IPAddressPool` → the IPs MetalLB may give out, **must be from the node network**. Found the kind subnet with `docker network inspect kind -f "{{range .IPAM.Config}}{{.Subnet}} {{end}}"` → `172.18.0.0/16`. Used a high slice `172.18.255.200-172.18.255.250`.
- `L2Advertisement` → announces the pool over L2/ARP (empty `spec` = all pools; `ipAddressPools: [first-pool]` = just that one). **Both are needed** — pool without advertisement = IPs known but never announced.

```bash
kubectl apply -f labs/00-platform/03-metallb-pool.yaml
kubectl get ipaddresspool -n metallb-system
# Test: kubectl create deployment lb-test --image=nginx
#       kubectl expose deployment lb-test --port=80 --type=LoadBalancer
#       kubectl get svc lb-test     ->  EXTERNAL-IP = 172.18.255.200 (not <pending>!)
#       kubectl delete deploy,svc lb-test
```

> ⚠️ **Windows:** the pool IPs live on the Docker network inside WSL2, so they usually **aren't curl-able from Windows**. The IP *assignment* proves MetalLB works; for real browser access we still use `kubectl port-forward`.

### 🐞 Debugging log (a rich one)
- **Wrong namespace:** `kubectl get pods -n metallb` → *"No resources found in metallb namespace"*. The namespace is **`metallb-system`** (check `kubectl get ns`). `No resources found` usually = wrong `-n`, not a failed install.
- **Speaker stuck `ContainerCreating`:** `kubectl describe pod` → **read Events by Age (a timeline)**: an *early* `FailedMount: secret "memberlist" not found` (a startup race — the MetalLB **controller** auto-creates that secret; the speaker retried until it existed) followed by a *later* `Pulling image` that was still going. Diagnosis: not broken, just a **slow image pull** on one node (each kind node has its own image cache). Lesson: `ContainerCreating` + newest event `Pulling` = patience; `+ FailedMount` as newest = real mount problem.
- **Pod stuck `Terminating`:** deleting the half-created pod hung in `Terminating` (graceful stop can't finish on a never-started container). Fixed with `kubectl delete pod <name> -n metallb-system --grace-period=0 --force`. The **DaemonSet** then recreated a fresh pod (actual→desired), which started fast (image now cached). ⚠️ Force-delete is safe for DaemonSet/Deployment pods, **not** StatefulSet (risk of split identity/data).
- **Manifest review:** my file had the doc's example range `192.168.1.x` (wrong — must be the kind `172.18.x` subnet) and **two `L2Advertisement` objects with the same name** (conflict — keep one).

> 📌 **Remember:** `type: LoadBalancer` needs an IP provider; kind has none → MetalLB. Pool IPs must be on the node network. L2 mode = `IPAddressPool` + `L2Advertisement` (both). A LoadBalancer Service also allocates a NodePort under the hood. MetalLB lives in `metallb-system`.

