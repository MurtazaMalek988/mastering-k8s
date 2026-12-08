# Part 0: Foundations

Covers three small foundation topics: **0** how a Deployment uses ConfigMaps/Secrets, **0.1** Secret types, **0.2** `apiVersion` / API groups.

---

## 0. How does k8s know which ConfigMap or Secret belongs to a Deployment?

> 💬 **Your question:** "I implemented pods, deployments, replica sets, config maps and secrets, but how does k8s know that these secrets and config maps are part of this specific deployment?"

**The answer:** the ConfigMap and Secret know **nothing** about your Deployment. The Deployment points to them **by name**. When the pod starts, k8s looks up that name **in the same namespace** and pulls in the data.

> 🧩 **Analogy:** It's like a phone contact. The ConfigMap is a person with a name. Your Deployment's pod template has that name saved. When the pod starts, k8s "calls" that name.

```yaml
# Step 1: create them, each with a NAME
apiVersion: v1
kind: ConfigMap
metadata:
  name: my-config          # 👈 remember this name
data:
  APP_COLOR: blue
---
apiVersion: v1
kind: Secret
metadata:
  name: my-secret          # 👈 remember this name
type: Opaque
stringData:
  DB_PASSWORD: pass123
```

```yaml
# Step 2: the Deployment uses those NAMES
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  replicas: 2
  selector:
    matchLabels:
      app: web             # 👈 link A (labels)
  template:
    metadata:
      labels:
        app: web           # 👈 link A (must match the selector)
    spec:
      containers:
      - name: nginx
        image: nginx
        envFrom:
        - configMapRef:
            name: my-config    # 👈 link B (by name)
        - secretRef:
            name: my-secret    # 👈 link B (by name)
```

### The two kinds of links in Kubernetes

| Link | How | Used for | Why |
|---|---|---|---|
| **By name** | `name: my-config` | Pod → ConfigMap / Secret | "I want this one specific thing." There is only one object with that name. |
| **By label** | `selector` + `labels` | Deployment → Pods, Service → Pods | "I want everyone in this group." Pods come and go with random names, so names can't be used. |

> 🧩 **Analogy:**
> - By name: "Ali, come here." There's exactly one Ali.
> - By label: "Everyone wearing a red badge, come here." The teacher doesn't know how many there are or their names.

> ⚠️ **Gotcha:** If the name is wrong (`wrong-name`), the pod gets stuck with `CreateContainerConfigError`. The ConfigMap or Secret **must be in the same namespace** as the pod.

### The 3 ways to use a ConfigMap or Secret in a pod

**1. All keys become environment variables**
```yaml
envFrom:
- configMapRef:
    name: my-config        # for a Secret: secretRef
```

**2. One specific key becomes one environment variable**
```yaml
env:
- name: COLOR
  valueFrom:
    configMapKeyRef:       # for a Secret: secretKeyRef
      name: my-config
      key: APP_COLOR
```

**3. Mounted as files (a volume)**
```yaml
spec:
  containers:
  - name: nginx
    image: nginx
    volumeMounts:
    - name: cfg-vol
      mountPath: /etc/config     # each key becomes a file here
  volumes:
  - name: cfg-vol
    configMap:
      name: my-config            # for a Secret: secret: / secretName: my-secret
```

> ⚠️ **Gotcha (very common in the exam):** A ConfigMap volume uses `configMap: name:` but a Secret volume uses `secret: secretName:`. **Different field names.**

> 📌 **Remember: fields**
>
> | What | Field path |
> |---|---|
> | All keys as env | `envFrom` → `configMapRef` / `secretRef` → `name` |
> | One key as env | `env` → `valueFrom` → `configMapKeyRef` / `secretKeyRef` → `name`, `key` |
> | As files | `volumes` → `configMap.name` or `secret.secretName`, plus `volumeMounts` → `name`, `mountPath` |
> | Deployment ↔ Pod link | `selector.matchLabels` must equal `template.metadata.labels` |

---

## 0.1 Secret types: what is `type: Opaque`?

> 💬 **Your question:** "In secrets you mentioned `type: Opaque`. What's this?"

`Opaque` means a normal, general-purpose secret holding your own key-value data. "Opaque" means k8s doesn't look inside or check it. It is the **default**: if you leave out `type`, you get `Opaque`.

| Type | Used for | Create command |
|---|---|---|
| `Opaque` | Your own data (passwords, keys) | `kubectl create secret generic` |
| `kubernetes.io/tls` | HTTPS certificates (needs `tls.crt` and `tls.key`) | `kubectl create secret tls` |
| `kubernetes.io/dockerconfigjson` | Login for pulling images from a private registry | `kubectl create secret docker-registry` |
| `kubernetes.io/service-account-token` | Token for a ServiceAccount | Usually created for you |

> 📌 **Remember:** 90% of the time it's `Opaque` via `kubectl create secret generic`. The `generic` keyword = `Opaque`. The `kubectl create secret` command sets the type for you.

---

## 0.2 apiVersion: why `v1`, `apps/v1`, `batch/v1`?

> 💬 **Your question:** "Somewhere we put `batch/v1`, somewhere `v1`, somewhere `app/v1`. I'm confused."

k8s objects are sorted into departments called **API groups**. `apiVersion` tells k8s which department handles your YAML.

```
apiVersion: apps/v1
             |    |
             |    +-- version (v1 = stable)
             +------- department (API group)
```

| apiVersion | Department | Objects |
|---|---|---|
| `v1` | Core (the original basics, no group name) | Pod, Service, ConfigMap, Secret, Namespace, PersistentVolumeClaim |
| `apps/v1` | Apps: keep apps running | Deployment, StatefulSet, ReplicaSet, DaemonSet |
| `batch/v1` | Batch: run and finish | Job, CronJob |
| `networking.k8s.io/v1` | Networking | Ingress, NetworkPolicy |

> ⚠️ **Gotcha (yours):** It's `apps/v1` with an **s**, not `app/v1`.

> 📌 **Remember: how to find it when you forget**
> - `kubectl explain deployment | head -3` shows GROUP and VERSION.
> - `kubectl api-resources` lists everything.
> - `kubectl create ... --dry-run=client -o yaml` fills it in for you.

> ✅ **Check:** ConfigMap? StatefulSet? CronJob?
> **Your answer:** `v1`, `apps/v1`, `batch/v1`. **All correct.**
