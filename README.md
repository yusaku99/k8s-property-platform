# k8s-property-platform
![CI](https://github.com/yusaku99/k8s-property-platform/actions/workflows/ci.yml/badge.svg)

Production-style Kubernetes deployment of a property listings API (FastAPI) backed by PostgreSQL.
Built as a hands-on DevOps project: containers, Helm, CI, GitOps, monitoring, IaC.

## Architecture

```
            Ingress (optional)
                  |
          Service: api (ClusterIP)
                  |
     Deployment: api (FastAPI, N replicas, HPA optional)
                  |  DB_HOST / secret
        Headless Service: db
                  |
     StatefulSet: postgres (1 replica) -> PVC (data)
```

## Quick start (Minikube)

```bash
minikube start
make deploy          # build image, load into minikube, helm install
make forward         # http://localhost:8080
curl localhost:8080/readyz
curl -X POST localhost:8080/listings -H 'Content-Type: application/json' \
  -d '{"title":"Condo near BTS","city":"Bangkok","price":3500000,"bedrooms":1}'
curl "localhost:8080/listings?city=Bangkok"
```

API docs: `http://localhost:8080/docs`

## Endpoints

| Method | Path | Notes |
|---|---|---|
| GET | `/healthz` | liveness (no DB) |
| GET | `/readyz` | readiness (DB reachable) |
| POST | `/listings` | create |
| GET | `/listings?city=&max_price=&limit=` | search |
| GET | `/listings/{id}` | fetch one |
| DELETE | `/listings/{id}` | delete |

## CI (GitHub Actions)

`test` + `helm-lint` -> build image -> Trivy scan (HIGH/CRITICAL) -> deploy to a kind cluster and smoke test -> push to GHCR (main only).

## Roadmap

- [x] Stage 1: API, Dockerfile, Helm chart (Deployment, StatefulSet, Service, probes, optional Ingress/HPA)
- [x] Stage 2: CI (test, lint, scan, kind smoke test, GHCR publish)
- [ ] Stage 3: GitOps CD with ArgoCD
- [ ] Stage 4: Prometheus/Grafana, PostgreSQL backup CronJob
- [ ] Stage 5: Terraform (GKE/VM), Ansible hardening

## Runbook (draft)

**Pod `Pending`:** `kubectl describe pod <pod>` -> check Events (insufficient resources, unbound PVC, taints).
**Pod `CrashLoopBackOff`:** `kubectl logs <pod> --previous`; check env/secret and DB connectivity.
**API not ready:** `kubectl get endpoints`; `kubectl exec -it <db-pod> -- pg_isready`.
**DB data survives pod deletion:** `kubectl delete pod <release>-property-platform-db-0`, the PVC remains and the pod reattaches.

## Notes

- DB credentials in `values.yaml` are dev defaults. Override with `--set postgres.auth.password=...` and move to an external secret manager in a later stage.
- Replace `OWNER` in `helm/property-platform/values.yaml` with your GitHub username/org for the GHCR image.
