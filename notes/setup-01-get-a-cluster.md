# Setup Step 1: Get a cluster (kind, 3 nodes)

**Goal:** a local Kubernetes cluster named `lab` with **1 control-plane + 2 workers**, to practise everything safely before any cloud.

> 🧩 **Analogy:** kind (**K**ubernetes **in** **D**ocker) is a **flight simulator** — a real cockpit (real k8s API + `kubectl`) running safely on your desk. Each "node" is a Docker container.

## Tools (checked first)
- `docker` — the engine kind runs on (was already running).
- `kind v0.31.0` — makes local clusters.
- `kubectl v1.36.1` — the remote control for any cluster. `kubectl version --client` checks it without needing a cluster.

## Why a config file for multi-node?
Default `kind create cluster` = **1 node**. To get workers you must declare the node list in a **kind config file** (this is a *plumbing* file, kept in `labs/00-cluster/kind-lab.yaml`):

```yaml
# kind cluster config: 1 control-plane + 2 workers
kind: Cluster                          # describes a whole CLUSTER
apiVersion: kind.x-k8s.io/v1alpha4     # kind's own API (NOT k8s core)
nodes:
  - role: control-plane                # the brain (API server, scheduler, etcd)
  - role: worker                       # runs pods
  - role: worker                       # runs pods
```

Create it:
```bash
kind create cluster --name lab --config labs/00-cluster/kind-lab.yaml
```
Name `lab` → kubectl context becomes **`kind-lab`** (kind prefixes `kind-`).

> 🗣️ **Terminology:** k8s renamed **"master" → "control-plane"**. The control-plane is the brain; workers run your app pods. In `kubectl get nodes`, workers show ROLE `<none>` — that's normal, not a bug.

## Verify
```bash
kubectl config current-context    # must be kind-lab (safety!)
kubectl get nodes                 # 3 nodes, all Ready
kubectl get pods -A               # whole control plane Running
```

## What kind installed automatically (and why it matters)
| Thing | What it is | Why it matters | kind's version |
|---|---|---|---|
| **CNI** (Container Network Interface) | Pod networking — gives every pod an IP, connects pods across nodes | No CNI → no pod IPs, nodes stay `NotReady`, Services/CoreDNS can't work. Istio/Cilium/NetworkPolicy build on it | `kindnet` (one pod per node) |
| **StorageClass** | The "disk order form" — how a PVC gets a real disk | StatefulSets (our 3 Postgres DBs) need PVCs, which need a StorageClass | `standard` via `local-path-provisioner` |

On **cloud/self-hosted these differ** — see [cloud-checklist.md](cloud-checklist.md) (EBS/gp3, PD, Azure Disk; self-hosted you install the CNI + a provisioner yourself).

---

## 🐞 Debugging log (problems I hit and fixed)

**Problem 1 — `kind create` failed: "cannot find the path specified".**
- **Symptom:** `ERROR: failed to create cluster: error reading file: open labs/00-cluster/kind-lab.yaml: The system cannot find the path specified.`
- **What I checked:** read the error's *filename* — it's a file/path error, not a cluster error. Confirmed with `Test-Path labs\00-cluster\kind-lab.yaml` → `False`.
- **Cause:** the config file hadn't been created yet (ran `kind create` before making the file).
- **Fix:** created the folder + file, pasted the YAML, re-ran `kind create`. Worked.
- **Lesson:** *"cannot find the path"* = a file problem. Read the filename the tool names; check it exists with `Test-Path` before blaming Kubernetes.

**Safety note — a real cloud cluster is in my kubeconfig.**
`kubectl config get-contexts` showed a second context `context-oke-ruh-d-cluster...` (an Oracle OKE cloud cluster). Current context is `kind-lab` (safe). **Always confirm `kind-lab` before `kubectl apply`** so I never accidentally change the real cloud cluster.

> 📌 **Remember:** `kind create cluster --name lab --config <file>` → context `kind-lab`. Multi-node needs a config file (`kind: Cluster`, `apiVersion: kind.x-k8s.io/v1alpha4`, `nodes:` list). CNI = pod networking; StorageClass = how PVCs get disks. Check `current-context` every time.
