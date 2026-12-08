# Lesson 3: DNS — how the name `postgres` works

Every cluster runs a DNS server called **CoreDNS**, the cluster's phone book. Each new Service is added automatically.

1. Backend: "What's the IP of `postgres`?"
2. CoreDNS: "It's `10.96.45.10`" (the Service's fixed IP)
3. Backend connects to `10.96.45.10`
4. The Service forwards it to the actual Postgres pod

**The full address:**
```
postgres.shop.svc.cluster.local
   |      |    |       |
   |      |    |       +-- the cluster (default)
   |      |    +---------- svc = it's a Service
   |      +--------------- the namespace
   +---------------------- the Service name
```

| Caller is in | Write |
|---|---|
| Same namespace | `postgres` |
| Different namespace | `postgres.shop` |
| Anywhere | `postgres.shop.svc.cluster.local` |

> 🧩 **Analogy:** Inside your own house you shout "Ali!". For another house you say "Ali from the Khan house".

> ✅ **Check:** Backend in `shop`, Postgres Service in `databases`, config says `DB_HOST=postgres`. Will it work?
> **Your answer:** `postgres.databases.svc.cluster.local`
> **Feedback:** **Correct.** Plain `postgres` fails: k8s searches the caller's own namespace first, so it looks for `postgres.shop`. `postgres.databases` also works.

> 📌 **Very important difference:**
> - **Services CAN** be reached across namespaces.
> - **ConfigMaps and Secrets CANNOT.** A pod in `shop` can only use ConfigMaps and Secrets in `shop`. So the DB password Secret must live in `shop`, even if Postgres is in `databases`.
