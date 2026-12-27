[EnergyIQ](../README.md) › [Docs](README.md) › Deployment

# Deploying to Alibaba Cloud

This puts EnergyIQ on one ECS server behind Nginx with a free Let's Encrypt certificate.
Images can be built on the server, or built by GitHub Actions and pulled from Alibaba
Container Registry (ACR).

```
Internet ──443──> Nginx ──/api/──> backend:8000 (FastAPI)
                        └──/────> frontend:3000 (Next.js)
           Certbot renews the certificate every 12 hours
```

## 1. Create the server

1. **ECS instance**: Ubuntu 24.04, 2 vCPU / 4 GiB is enough (`ecs.c7.large` or a
   burstable `ecs.t6`), 40 GiB disk. Pick a region near your users and the AI provider;
   for Qwen, an international region such as Singapore avoids extra latency.
2. **Security group**: allow inbound TCP 22 (your IP only), 80 and 443 (everyone).
   Do not open 3000 or 8000.
3. **Domain**: add an A record for your domain (e.g. `energyiq.example.com`) pointing
   at the instance's public IP. Wait until `dig +short energyiq.example.com` shows it.
   Servers in mainland China regions need an ICP filing before ports 80/443 serve a domain;
   regions outside mainland China don't.

## 2. Prepare the server

```bash
ssh root@<server-ip>
curl -fsSL https://get.docker.com | sh
adduser --disabled-password deploy && usermod -aG docker deploy
su - deploy
git clone https://github.com/<you>/EnergyIQ.git /opt/energyiq   # or copy the files
cd /opt/energyiq
```

(Run `git clone` as root and `chown -R deploy /opt/energyiq` if `deploy` can't write to `/opt`.)

## 3. Configure

```bash
cp backend/.env.example backend/.env
cp deploy/.env.prod.example deploy/.env.prod
nano backend/.env        # Supabase keys, GEMINI_API_KEY or QWEN_API_KEY, AI_PROVIDER
nano deploy/.env.prod    # DOMAIN, LETSENCRYPT_EMAIL, NEXT_PUBLIC_SUPABASE_*
chmod 600 backend/.env deploy/.env.prod
```

`ENVIRONMENT=production`, `FRONTEND_URL` and `TRUSTED_PROXY_COUNT=1` are set by the
compose file. In production the API docs are off and a synthetic solar model is refused.

If you trained a solar model, copy it to `ml/models/solar_xgb.joblib`; it is mounted into
the backend, so no rebuild is needed (restart the backend after copying).

## 4. Start with HTTPS

```bash
./deploy/init-letsencrypt.sh
```

The first run builds both images on the server (a few minutes), starts Nginx with a
temporary certificate, gets the real one from Let's Encrypt and reloads. Set
`LETSENCRYPT_STAGING=1` while testing to avoid Let's Encrypt rate limits, then set it back
to 0, delete the staging certificate with
`docker compose --env-file deploy/.env.prod -f docker/docker-compose.prod.yml run --rm --entrypoint rm certbot -rf /etc/letsencrypt/live /etc/letsencrypt/archive /etc/letsencrypt/renewal`
and run the script again.

Check it: open `https://<domain>`, and `curl https://<domain>/api/v1/health`.

Day-to-day commands (from `/opt/energyiq`):

```bash
alias dc='docker compose --env-file deploy/.env.prod -f docker/docker-compose.prod.yml'
dc ps                      # status
dc logs -f backend         # logs
git pull && dc up -d --build   # update by building on the server
```

## 5. Optional: build in GitHub Actions and pull from ACR

Building on a small server is slow; the `Deploy` workflow builds the images in GitHub,
pushes them to ACR and tells the server to pull them.

1. **ACR**: in the Container Registry console, create a Personal (free) or Enterprise
   instance, a namespace (e.g. `energyiq`), and set a registry password. The registry
   address looks like `registry.<region>.aliyuncs.com` (or your Enterprise instance's
   domain). Use the VPC address on the server if it is in the same region.
2. **Server**: `docker login <registry>` once as the `deploy` user, and in
   `deploy/.env.prod` set `REGISTRY=<registry>/<namespace>`.
3. **GitHub** → Settings → Environments → create `production`, then add:
   - Variables: `ACR_REGISTRY`, `ACR_NAMESPACE`, `DOMAIN`, optionally
     `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `ECS_APP_DIR`
     (default `/opt/energyiq`).
   - Secrets: `ACR_USERNAME`, `ACR_PASSWORD`, `ECS_HOST`, `ECS_USER` (`deploy`),
     `ECS_SSH_KEY` (a private key whose public key is in the server's
     `~deploy/.ssh/authorized_keys`), `ECS_KNOWN_HOSTS` (output of
     `ssh-keyscan <server-ip>`).
4. Actions → **Deploy** → Run workflow. It builds, pushes with the commit SHA as the tag,
   checks out that commit on the server, pulls, restarts and checks `/api/v1/health`.

To roll back, run the workflow again with an older commit SHA as the tag.

## Notes

- **Backups**: user data lives in Supabase (enable its backups). The server keeps only
  certificates and the optional model file.
- **IPv6**: the Nginx config listens on IPv4. If your instance has IPv6, add
  `listen [::]:80;` and `listen [::]:443 ssl;` to `deploy/nginx/default.conf.template`.
- **Supabase auth redirect**: add `https://<domain>/auth/callback` in Supabase →
  Authentication → URL configuration.
- **Costs**: an ECS c7.large plus a public IP and ACR Personal is the whole bill; Let's
  Encrypt is free.
