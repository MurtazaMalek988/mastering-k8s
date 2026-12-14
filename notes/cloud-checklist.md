# Cloud checklist: what differs from local (kind)

I have **no cloud access right now**. All hands-on is local (kind). This file is my future guide: for each platform, what changes versus the laptop, and what a pro checks first. We fill it in as lessons go.

> 🧩 **The mental model:** on kind everything is fake-but-free. On a cloud, four things become *real* (and some cost money): **LoadBalancers**, **storage**, **identity (IAM)**, and **DNS/certs**. Most "it worked locally but not on cloud" problems live in those four.

---

## Quick comparison table

| Topic | 💻 Local (kind) | ☁️ AWS EKS | ☁️ Google GKE | ☁️ Azure AKS | 🏢 Self-hosted (kubeadm) |
|---|---|---|---|---|---|
| **LoadBalancer IP** | None by default; use MetalLB or `cloud-provider-kind`, or `port-forward` | AWS LB Controller → NLB/ALB (cloud load balancer) | Google Cloud LB (automatic) | Azure LB (automatic) | You install MetalLB (or kube-vip) yourself |
| **Default storage** | `standard` (local-path, `rancher.io/local-path`) | `gp2`/`gp3` EBS (CSI driver) | `standard`/`pd-balanced` (PD CSI) | `managed-csi` (Azure Disk) | You install a CSI driver / provisioner |
| **Volume scope** | Node-local | EBS = single-AZ (zonal) | PD = zonal | Disk = zonal | Depends on backend (NFS, Ceph...) |
| **Identity / IAM** | None | IRSA (IAM Roles for Service Accounts) / Pod Identity | Workload Identity | Workload Identity / Managed Identity | You wire your own (none built-in) |
| **DNS** | `/etc/hosts` + port-forward | Route 53 + ExternalDNS | Cloud DNS + ExternalDNS | Azure DNS + ExternalDNS | Your own DNS (bind/pihole/registrar) |
| **Certificates** | self-signed / mkcert | cert-manager + Let's Encrypt, or ACM | cert-manager, or Google-managed certs | cert-manager, or App Gateway certs | cert-manager + Let's Encrypt (DNS-01) |
| **Control plane** | container on your laptop | managed (AWS), you pay hourly | managed (Google) | managed (Azure, free tier for CP) | **you run and upgrade it** |
| **Nodes** | docker containers | EC2 or Fargate | GCE VMs or Autopilot | VMSS VMs | your bare-metal / VMs |

---

## "A pro checks first" — per platform

### 💻 Local (kind)
- `kubectl config current-context` is `kind-lab` before applying anything.
- No LoadBalancer IP will appear unless MetalLB / cloud-provider-kind is installed — otherwise the Service stays `<pending>`; use `port-forward`.
- local-path storage is **node-local**: a PVC is tied to the node; fine for single-node labs, surprises in multi-node.

### ☁️ AWS EKS
- Is the **AWS Load Balancer Controller** installed? Without it, `type: LoadBalancer` falls back to the in-tree Classic LB (or nothing).
- Is the **EBS CSI driver** add-on installed and given an IAM role? Without it, PVCs stay `Pending`.
- **IRSA / Pod Identity** set up so pods can call AWS APIs (S3, etc.) without baked-in keys?
- EBS volumes are **zonal** — a pod can only reattach in the same AZ. Watch topology spread.
- Cost: NAT gateways, NLBs, and EBS all bill hourly. Tear down.

### ☁️ Google GKE
- **Autopilot vs Standard**: Autopilot manages nodes (and blocks some low-level settings); Standard gives you node pools.
- Workload Identity enabled for pod → GCP API access.
- LoadBalancer Services provision a Google LB automatically (regional vs global matters).
- PD volumes are **zonal** (or regional PD if configured).

### ☁️ Azure AKS
- Control plane is free; you pay for nodes.
- `managed-csi` (Azure Disk, zonal) vs `azurefile-csi` (shared, RWX).
- Workload Identity / Managed Identity for pod → Azure resources.
- Check the networking plugin: **kubenet vs Azure CNI** (CNI gives pods real VNet IPs).

### 🏢 Self-hosted (kubeadm, bare metal)
- **You own everything the cloud did for free:** control-plane HA, etcd backups, upgrades, certificates rotation.
- No LoadBalancer unless **MetalLB** (L2 or BGP) or kube-vip is installed.
- No storage unless you install a CSI/provisioner (local-path, NFS, Rook/Ceph, Longhorn).
- No cloud DNS — you point a real domain / internal DNS at the MetalLB IP.
- Certificates: cert-manager with **DNS-01** (works without a public IP) or HTTP-01 (needs reachable :80).

---

## Platform baseline: how each component differs on cloud/self-hosted

### 1. Gateway API CRDs
| | Notes |
|---|---|
| 💻 Local (kind) | Install yourself: `kubectl apply --server-side -f .../standard-install.yaml`. Nothing ships with kind. |
| ☁️ EKS | Nothing pre-installed — you install the CRDs **and** a controller (Istio, or AWS Gateway API Controller for VPC Lattice). |
| ☁️ GKE | GKE offers a **managed** Gateway controller; CRDs may already be present (`kubectl get crd \| grep gateway`). Don't double-install. |
| ☁️ AKS | Not default; install CRDs + controller yourself (or use App Routing addon). |
| 🏢 Self-hosted | Install CRDs yourself; you own the version and upgrades. Use the **standard** channel unless you need TCPRoute/TLSRoute/UDPRoute (experimental channel). |

> 🔎 **A pro checks first:** `kubectl get crd | grep gateway.networking.k8s.io` — see if the platform already provides them before installing, to avoid version clashes. Pin a version; use `--server-side` for large CRDs.

### 2. Istio
| | Notes |
|---|---|
| 💻 Local (kind) | `istioctl install --set profile=ambient`. ztunnel/CNI run fine on kind; readiness can exceed the 5-min wait on low RAM (install is idempotent — re-run). |
| ☁️ EKS | Works; watch the **AWS VPC CNI** — Istio CNI must chain with it. Some use Istio's add-on via EKS add-ons / Helm. Ambient needs a compatible CNI. |
| ☁️ GKE | GKE offers **managed Istio = Anthos Service Mesh (ASM)**; or self-manage with istioctl/Helm. Dataplane v2 (Cilium) interplay to check. |
| ☁️ AKS | **Istio-based service mesh add-on** is available managed; or self-install. |
| 🏢 Self-hosted | You run and upgrade istiod yourself (use **revisions** for canary upgrades). You own CNI compatibility. |

> 🔎 **A pro checks first:** which CNI is in use (Istio CNI must chain with it), whether a **managed** mesh (ASM/AKS add-on) is preferred over self-managed, and plan upgrades via **revisions** (`istioctl install --revision`). Prod install is usually Helm or a pinned profile, not `demo`.

## Simulate-cloud-locally notes
- **LoadBalancer IPs locally:** MetalLB or `cloud-provider-kind` give kind Services a real-looking external IP. Say clearly it's fake, but the YAML is identical to cloud.
- **Multi-node locally:** kind with 1 control-plane + 2 workers mimics topology spread / node affinity behaviour.

*(This file grows as we reach Phase 5 of the roadmap.)*
