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