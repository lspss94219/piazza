## Run tests

```bash
python -m pytest
```


## Run with Docker

Image: `lspss94219/piazza:1.0.0` on Docker Hub (public).

### Configuration

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `JWT_SECRET` | yes | none | Key used to sign JWTs. The app refuses to start without it. |
| `DATABASE_URL` | no | `sqlite:////data/piazza.db` (set in the image) | SQLite file location. |
| `TOKEN_MINUTES` | no | `30` | JWT lifetime in minutes. |

Never commit a real `JWT_SECRET`. Keep the env file outside the repository.

### Run

```bash
# 1. Create an env file with a random secret
echo "JWT_SECRET=$(openssl rand -hex 32)" > ~/piazza.env
chmod 600 ~/piazza.env

# 2. Start the container (named volume keeps the SQLite data)
docker run -d --name piazza \
  -p 80:8000 \
  --env-file ~/piazza.env \
  -v piazza-data:/data \
  --restart unless-stopped \
  lspss94219/piazza:1.0.0

# 3. Check it
curl http://localhost/health
```

Swagger UI is at `http://<host>/docs`.

### Data persistence

The database is `/data/piazza.db` inside the container, stored in the `piazza-data` volume. Removing and recreating the container with the same volume keeps all data (verified on a GCP VM). The container runs as a non-root user (uid 1000).

### Build and publish

```bash
docker build -t lspss94219/piazza:1.0.0 .
docker push lspss94219/piazza:1.0.0
```


## Deploy to Kubernetes (GKE)

Manifests are in `k8s/`: `configmap.yaml`, `pvc.yaml`, `deployment.yaml`, `service.yaml`.

Design choices:
- 1 replica with the `Recreate` strategy, because SQLite is a single file with one writer.
- A PersistentVolumeClaim (1Gi) is mounted at `/data`; `fsGroup: 1000` lets the non-root container write to it.
- `JWT_SECRET` comes from a Kubernetes Secret created with `kubectl` and is never stored in the repository. `TOKEN_MINUTES` comes from a ConfigMap.
- A `LoadBalancer` Service exposes port 80 and forwards to container port 8000. Readiness and liveness probes use `/health`.

Versions: `1.0.0` is the first release; `1.1.0` only raises the API version shown in Swagger (used to test a rolling update).

### Deploy

```bash
gcloud services enable container.googleapis.com
gcloud container clusters create-auto piazza-cluster --region=europe-west2
gcloud container clusters get-credentials piazza-cluster --region=europe-west2

kubectl create secret generic piazza-secret \
  --from-literal=JWT_SECRET="$(openssl rand -hex 32)"
kubectl apply -f k8s/
kubectl get pods -w
kubectl get svc piazza        # wait for EXTERNAL-IP
curl http://<EXTERNAL-IP>/health
```

### Check persistence

```bash
kubectl delete pod -l app=piazza   # the Deployment starts a new Pod on the same PVC
kubectl get pods -w
```

Data created before the deletion is still returned by `GET /posts`.

### Update the image

Change the `image:` tag in `k8s/deployment.yaml` (for example to `lspss94219/piazza:1.1.0`), then:

```bash
kubectl apply -f k8s/
kubectl rollout status deployment/piazza
kubectl get deploy piazza -o wide
```

### Clean up

```bash
kubectl delete -f k8s/
kubectl delete secret piazza-secret
gcloud container clusters delete piazza-cluster --region=europe-west2
```