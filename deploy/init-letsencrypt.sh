#!/usr/bin/env bash
# First-time HTTPS setup. Run once from the repository root on the server:
#   ./deploy/init-letsencrypt.sh
# It starts Nginx with a temporary self-signed certificate, asks Let's Encrypt
# for the real one over HTTP, then reloads Nginx.
set -euo pipefail

ENV_FILE=${ENV_FILE:-deploy/.env.prod}
COMPOSE=(docker compose --env-file "$ENV_FILE" -f docker/docker-compose.prod.yml)

[ -f "$ENV_FILE" ] || { echo "Missing $ENV_FILE (copy deploy/.env.prod.example)"; exit 1; }
# shellcheck disable=SC1090
set -a; . "$ENV_FILE"; set +a
: "${DOMAIN:?DOMAIN is not set}"
: "${LETSENCRYPT_EMAIL:?LETSENCRYPT_EMAIL is not set}"

live="/etc/letsencrypt/live/$DOMAIN"

if "${COMPOSE[@]}" run --rm --entrypoint sh certbot -c "test -s $live/fullchain.pem && ! grep -q 'temporary' $live/README.tmp 2>/dev/null"; then
  echo "A certificate for $DOMAIN already exists. Nothing to do."
  exit 0
fi

echo "Creating a temporary certificate for $DOMAIN"
"${COMPOSE[@]}" run --rm --entrypoint sh certbot -c "
  mkdir -p $live &&
  openssl req -x509 -nodes -newkey rsa:2048 -days 1 \
    -keyout $live/privkey.pem -out $live/fullchain.pem -subj /CN=localhost &&
  echo temporary > $live/README.tmp"

echo "Starting the stack"
"${COMPOSE[@]}" up -d --build nginx

echo "Removing the temporary certificate"
"${COMPOSE[@]}" run --rm --entrypoint sh certbot -c "rm -rf /etc/letsencrypt/live/$DOMAIN /etc/letsencrypt/archive/$DOMAIN /etc/letsencrypt/renewal/$DOMAIN.conf"

staging=()
[ "${LETSENCRYPT_STAGING:-0}" = "1" ] && staging=(--staging)

echo "Requesting a Let's Encrypt certificate"
"${COMPOSE[@]}" run --rm --entrypoint certbot certbot certonly --webroot -w /var/www/certbot \
  "${staging[@]}" --email "$LETSENCRYPT_EMAIL" -d "$DOMAIN" \
  --rsa-key-size 4096 --agree-tos --non-interactive

"${COMPOSE[@]}" exec nginx nginx -s reload
"${COMPOSE[@]}" up -d
echo "Done: https://$DOMAIN"
