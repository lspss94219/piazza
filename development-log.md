## Milestone 1 – Initial setup (2026-12-14)

- **Work completed:** Set up the project structure, virtual environment, dependencies, README and a /health endpoint.
- **Decision / problem:** The first push failed with a 403 error because my Mac was signed in to a different GitHub account. I fixed the credentials for the remote.
- **Commits:** https://github.com/lspss94219/piazza/commit/b0c0c92


## Milestone 2 – Application development (2026-12-14)

- **Work completed:** Added data models, JWT authentication, post creation and browsing, reactions, comments, expiry checks and most-active ranking. Tested them manually through /docs.
- **Decision / problem:** Like counts and status are calculated on request instead of stored, to avoid inconsistent data. Validation errors do not repeat the input, so passwords are not exposed.
- **Commits:**
- https://github.com/lspss94219/piazza/commit/d0575bc (data models)
- https://github.com/lspss94219/piazza/commit/7a2c394 (authentication)
- https://github.com/lspss94219/piazza/commit/95cc022 (posts)
- https://github.com/lspss94219/piazza/commit/e1abbcd (interactions and ranking)


## Milestone 3 – Automated testing (2026-12-15)

- **Work completed:** Added 12 unit tests and 69 API tests covering TC01–TC20 and the extra cases, plus a test matrix and saved output. All 81 passed.
- **Decision / problem:** Each test uses its own temporary database and a controllable clock, so tests do not depend on order or waiting.
- **Commits:** https://github.com/lspss94219/piazza/commit/cc5e98308053e2d3f40e9f8f917c8309fcb7a2f8


## Milestone 4: Containerisation and VM deployment (2026-12-15)

- **Commits:**
- https://github.com/lspss94219/piazza/commit/8200bbf
- https://github.com/lspss94219/piazza/commit/f594464

- **What I did**
- Wrote a Dockerfile (python:3.14-slim, non-root uid 1000, SQLite in `/data`, config through environment variables) and a `.dockerignore`.
- Docker Desktop would not open on my Mac, so I built and pushed the image on a GCP VM (Ubuntu 24.04, e2-small) and published `lspss94219/piazza:1.0.0` to Docker Hub.
- Ran the container on the VM with `--env-file` and a named volume, and checked `/health` and `/docs` from my Mac through the VM's external IP.
- Removed and recreated the container with the same volume; the test post (id 1, same `created_at`) was still there.

- **Decisions**
- JWT secret is never in the image or repo; it is read from an env file on the VM.
- Explicit version tag (`1.0.0`) instead of `latest`.

- **Problems**
- Docker Desktop failed to open, so I changed the build location to a VM.


## Milestone 5: Kubernetes deployment on GKE (2026-12-15)

**Commits:**
- https://github.com/lspss94219/piazza/commit/6251033 Kubernetes manifests
- https://github.com/lspss94219/piazza/commit/e9c85f1 version 1.1.0 and image tag update
- https://github.com/lspss94219/piazza/commit/1d3dabb README Kubernetes instructions

**What I did**
- Created a GKE Autopilot cluster (europe-west2) and deployed Piazza with a Deployment (1 replica, Recreate), a LoadBalancer Service, a 1Gi PVC mounted at `/data`, a ConfigMap and a Secret for `JWT_SECRET` (created with kubectl, not committed).
- Verified `/health` and `/docs` through the external IP, registered a user and created a post.
- Deleted the Pod; the Deployment created a new one on the same PVC and the post was still returned.
- Raised the API version to 1.1.0, built and pushed `lspss94219/piazza:1.1.0`, and updated the Deployment. The Swagger version changed from 0.1.0 to 1.1.0, the earlier post kept its id and `created_at`, and a new post got id 2.
- Deleted the Deployment, Service, PVC, Secret and the cluster afterwards, and checked that no forwarding rules, addresses or PVC disks remained.

**Decisions**
- 1 replica and Recreate because SQLite allows one writer.
- `fsGroup: 1000` so the non-root container can write to the volume.
- Secret created imperatively so no key appears in the repository.

**Problems**
- The first Pod stayed Pending for about two minutes while Autopilot created a node.
- The VM's Docker Hub login had expired, so the first push was denied; I logged in again with an access token and pushed.
- After reloading Swagger the old responses and my login were gone and I thought the data was lost. A new post received id 2, which showed post 1 still existed, and `GET /posts` returned both.