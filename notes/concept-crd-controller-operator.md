# Concept: CRD vs Controller vs Operator (and why DBs aren't Deployments)

This came up while installing Istio ("is Istio a new CRD?"). It's the single most
important idea for understanding Istio, cert-manager, Argo CD, and operators later.

## Every k8s feature = a NOUN + a DOER
- **NOUN** = the thing you declare in YAML (a *kind* / resource).
- **DOER** = a **controller**: a small program in a loop that *makes the noun real* and keeps it that way ("keep reality matching what you asked for").

You already use this with Deployments:
```
You create a Deployment     ← the NOUN (you declare "I want 3 pods")
        │
        ▼
Deployment controller       ← the DOER (built into k8s), makes a ReplicaSet
        │
        ▼
ReplicaSet controller       ← makes the Pods; if one dies, makes a new one
```

> ⚠️ **The thing that confused me:** the **object** and its **controller** often share a name.
> `Deployment` (the YAML object you write) is **not** the same as the *Deployment controller*
> (hidden software that acts on it). Object = order slip; controller = the cook.

| You create this OBJECT (noun) | A CONTROLLER (doer) watches it… | …and makes |
|---|---|---|
| Deployment | Deployment controller | a ReplicaSet |
| ReplicaSet | ReplicaSet controller | Pods |
| Pod | *(kubelet runs it)* | the containers |

**A Pod is NOT a controller** — it's the final result, the thing that runs your container. Controllers live in the control plane (`kube-controller-manager` on the control-plane node). You only ever touch the objects.

## The three words

| Term | Plain meaning | One word |
|---|---|---|
| **CRD** | adds a **brand-new noun** k8s didn't ship with (`Gateway`, `VirtualService`, `Certificate`) | the **word** |
| *(object / CR)* | an actual thing you declare using that word (`main-gateway`) | the **order slip** |
| **Controller** | the **doer** — watches a noun and acts. **Built-in** (Deployment) or **added** (istiod) | the **worker** |
| **Operator** | a **custom controller bundled with its own CRDs**, encoding how to run one specific app | the worker who **brought his own words** |

- An **Operator IS a controller**, but **not every controller is an operator** (built-in ones aren't add-ons).
- **Istio** = `istiod` (the controller/worker) that arrives carrying its own CRDs (`VirtualService`, `Gateway`, `PeerAuthentication`…) — operator-style.
- This is why `kubectl get gatewayclass` is **empty** after installing only the CRDs: the *words* exist, but **no worker has arrived**. Installing Istio = the worker arrives.

> 🔑 **One-liner:** **CRD** = the new word · **object/CR** = the thing you declare with it · **controller** = the worker that makes it real · **operator** = a controller that shows up carrying its own words, for one specific app.

---

## 🎬 Scenario with all three: a self-healing Postgres

You want a Postgres with 3 copies that heals itself. Plain k8s only knows `StatefulSet`/`Pod`/`Service` — it has **no idea** what a "self-healing Postgres cluster" is. So you install the **CloudNativePG operator**. Two things appear:
1. A new **CRD** — a noun `Cluster` (`kind: Cluster`). Now kubectl knows the *word* (nothing running yet).
2. A pod starts — the operator's brain, a **controller** watching for `Cluster` objects.

You `kubectl apply` 4 lines (`kind: Cluster`, `instances: 3`). By itself that's just an **object** on the board. The **controller** notices it and does the heavy lifting: creates 3 Postgres pods, wires replication, picks a primary, makes Services, and at 3 a.m. when the primary crashes it **promotes a replica automatically**. Because it arrived **with its own CRD** and carries Postgres expertise, the whole package is an **Operator**.

---

## "Can't we just make Postgres a Deployment so it self-heals?"

A Deployment **does** self-heal — but only the **pod**, and for a database that's the wrong kind. There are **two levels** of self-heal:

| Level | Meaning | Who does it |
|---|---|---|
| **1 — pod** | pod crashed → start a fresh pod | **Deployment** *or* **StatefulSet** |
| **2 — database** | primary died → promote a replica, keep replication, backups, no data loss | **Operator only** |

**Reason A — data & identity (Lesson 1 again):** Deployment pods are disposable cups — random names, **no guaranteed same disk**. Scale to 2+ and they fight over the same `ReadWriteOnce` volume → **corruption**. So DBs use a **StatefulSet + PVC** (coffee mug: stable name `postgres-0`, own disk, ordered start).

**Reason B — k8s has zero Postgres knowledge:** even a StatefulSet **only restarts pods**. It can't promote a primary, set up replication, or back up. That database brain isn't in Kubernetes — an **Operator** supplies it.

> 🧩 **Analogy:** A StatefulSet is a **building with a generator** (power cuts → generator restarts the pod, same disk). An **Operator** is a **trained on-site engineer** who promotes the backup server, reroutes traffic, and keeps backups. The generator can't do the engineer's job.

**What we do:** lab/learning → a **single StatefulSet Postgres** is fine (pod self-heals, data safe). Production HA → a **Postgres Operator** (CloudNativePG), which is Phase 4.

> 📌 **Remember:** Deployment/StatefulSet self-heal = *restart the pod*. Operator self-heal = *keep the whole app healthy (failover, replication, backups)*. Databases use **StatefulSet, not Deployment**, for stable identity + per-pod disk.
