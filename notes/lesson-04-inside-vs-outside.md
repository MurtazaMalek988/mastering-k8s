# Lesson 4: Inside vs outside the cluster (Service types)

> 🧠 **The one idea:** Some things must be reachable from outside the cluster and some must stay inside. **Keep as much inside as possible, and let outside traffic in through only one front door.**

## Service types

| Type | Who can reach it | Used for |
|---|---|---|
| `ClusterIP` (default) | Inside the cluster only | Almost everything: backend, DB, cache |
| `NodePort` | Outside, via `nodeIP:30000-32767` | Testing |
| `LoadBalancer` | Outside, via a real external IP | The one front door. Self-hosted needs MetalLB to provide IPs. |

> 🧩 **Analogy:** The cluster is an office building. `ClusterIP` is an internal extension ("dial 204"). People outside need the building's public number.

## The key insight: the frontend code runs in the browser

> 🧩 **The restaurant story:**
> - **Step 1:** You open `shop.com`. The frontend pod gives your browser the HTML/JS files, like a waiter handing you a menu. Its job is done.
> - **Step 2:** You click "Show products". The JavaScript **on your laptop** asks the backend. You place the order with the kitchen.
> - **Step 3:** The backend asks Postgres, the storeroom. Customers never enter the storeroom.
> - **One entrance:** instead of separate doors for menus and orders, there's one receptionist (the gateway) who sends you to the right place.

| Piece | Who talks to it | Reachable from outside? |
|---|---|---|
| Frontend | Your laptop (files) | Yes, through the gateway |
| Backend | Your laptop (data) | Yes, through the gateway |
| Postgres | Only the backend | **Never** |

```
Your laptop
    |
    v
[ Istio Ingress Gateway ]   <- the ONLY public thing (LoadBalancer)
    |
    +-- shop.com/       -> frontend Service (ClusterIP)
    +-- shop.com/api    -> backend Service  (ClusterIP)
                                |
                                v
                          postgres (ClusterIP)
                          redis    (ClusterIP)
```

> ✅ **Check 1:** Which pieces should be ClusterIP, and why should Postgres never be public?
> **Your answer:** Frontend-to-backend and backend-to-DB as ClusterIP; expose the frontend with a LoadBalancer; NodePort for testing.
> **Feedback: 🟡 Partly correct.** (1) The browser calls the **backend**, not the frontend pod. (2) Don't give the frontend its own LoadBalancer. All four are ClusterIP, and **only the gateway is public**. Postgres must never be public because it holds all the data: attackers could guess passwords or exploit bugs.

> 💬 **Your question:** "But some companies don't want to expose their backend."
> **Answer:** The browser needs some path to data. "Not exposing the backend" means the browser never talks to it directly; a middleman carries the request (like a waiter going into the kitchen for you).

| Pattern | Flow | Notes |
|---|---|---|
| **A. Backend behind the gateway** | Browser → gateway → backend | Very common, simple. **We use this for ShopApp.** |
| **B. Backend fully hidden** | Browser → frontend server → backend | Needs a frontend with server code (Next.js, Nuxt, or nginx proxying `/api`). A static-only React app can't do this. |

In **both** patterns, Postgres is always hidden.

> ✅ **Check 2:** Why does `http://backend:8080` work for the frontend server but not the browser?
> **Your answer:** Because of CoreDNS, the phone book.
> **Feedback: Correct.** Two walls stop the browser: (1) it can't find the name (no access to CoreDNS), and (2) even with the IP, a ClusterIP is internal only.
