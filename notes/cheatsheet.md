# Exam cheat sheet (commands, fields, apiVersions)

## Fastest way to generate YAML
```bash
kubectl create configmap my-config --from-literal=APP_COLOR=blue
kubectl create secret generic my-secret --from-literal=DB_PASSWORD=pass123
kubectl create deployment my-app --image=nginx --replicas=2 --dry-run=client -o yaml > d.yaml
kubectl expose deployment my-app --port=80 --target-port=80 --dry-run=client -o yaml > svc.yaml
kubectl create job shop-migrate --image=myrepo/shop-backend:1.1 --dry-run=client -o yaml -- npm run migrate > job.yaml
kubectl create cronjob db-backup --image=postgres:16 --schedule="0 2 * * *" --dry-run=client -o yaml -- pg_dump ... > cj.yaml
kubectl create ingress shop-ingress --class=nginx --rule="shop.com/api*=backend:8080" --dry-run=client -o yaml > ing.yaml
```

## Finding fields and checking things
```bash
kubectl explain pod.spec.containers.envFrom     # field names when you forget
kubectl explain cronjob.spec --recursive | less
kubectl api-resources                           # every kind + its apiVersion
kubectl get endpoints <svc>                     # did the Service find pods?
kubectl get jobs -n shop
kubectl logs job/<name> -n shop
kubectl wait --for=condition=complete job/<name> --timeout=300s
```

## apiVersion quick table

| Kind | apiVersion |
|---|---|
| Pod, Service, ConfigMap, Secret, Namespace, PVC | `v1` |
| Deployment, StatefulSet, ReplicaSet, DaemonSet | `apps/v1` |
| Job, CronJob | `batch/v1` |
| Ingress, NetworkPolicy | `networking.k8s.io/v1` |
| Gateway, HTTPRoute, GatewayClass | `gateway.networking.k8s.io/v1` (install CRDs first) |

## Job / CronJob fields

| Field | Remember |
|---|---|
| `restartPolicy` | Must be `Never` or `OnFailure` (not `Always`) |
| `backoffLimit` | How many retries |
| `ttlSecondsAfterFinished` | Auto-cleanup of finished Jobs |
| `schedule` | 5 boxes: min hour day month weekday |
| `timeZone` | Default is usually UTC |
| `concurrencyPolicy` | `Allow` / `Forbid` / `Replace` |
| `jobTemplate` | The Job inside a CronJob |

## ConfigMap / Secret field paths

| What | Field path |
|---|---|
| All keys as env | `envFrom` → `configMapRef` / `secretRef` → `name` |
| One key as env | `env` → `valueFrom` → `configMapKeyRef` / `secretKeyRef` → `name`, `key` |
| As files | `volumes` → `configMap.name` **or** `secret.secretName`, plus `volumeMounts` → `name`, `mountPath` |
