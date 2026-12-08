# Lesson 1: Breaking the app into pieces (stateless vs stateful)

Before writing any YAML, ask one question about each piece:

> 🧠 **The planning question:** "If this thing dies and restarts, do I lose anything?"

| Piece | Lose anything on restart? | Type | k8s object |
|---|---|---|---|
| Frontend | No (files are in the image) | Stateless | Deployment |
| Backend | No (data lives in the DB) | Stateless | Deployment |
| PostgreSQL | Yes, everything | Stateful | StatefulSet + disk (PVC) |

> 🧩 **Analogy:**
> - A **Deployment's** pods are disposable cups: throw one away, grab a new one.
> - A **StatefulSet's** pod is your own coffee mug: it has your name on it, and when it comes back it gets the same disk back.

> ✅ **Check:** Redis used only as a cache (5-minute product lists; if empty, the backend reads Postgres again). Stateless or stateful?
> **Your answer:** Stateless, because all real data is in the DB and Redis can be refilled.
> **Feedback:** **Correct.** Deployment is fine.

> ⚠️ **Gotcha:** Judge a piece by its **job in your app, not by its name**. The same Redis storing login sessions or a job queue would be **stateful** (StatefulSet + disk).
