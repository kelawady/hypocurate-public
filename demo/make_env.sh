#!/bin/sh
# Writes .env for a local copy of HypoCurate with new random secrets, and prints the local sign-in password.
# For the quick-start in README.md. It refuses to overwrite an existing .env. No API key is written: the quick-start
# needs none (README, "Optional: one re-read with your own key").
set -eu
cd "$(dirname "$0")/.."
if [ -e .env ]; then
  echo "refused: .env already exists here; move it away first if you want new secrets" >&2
  exit 1
fi
random() { LC_ALL=C tr -dc 'A-Za-z0-9' < /dev/urandom | head -c "$1"; }
password="$(random 24)"
umask 077
{
  echo "HYPOCURATE_ENV=development"
  echo "HYPOCURATE_PASSWORD=$password"
  echo "SESSION_SECRET=$(random 48)"
  echo "POSTGRES_PASSWORD=$(random 32)"
} > .env
echo "Wrote .env (local secrets, readable by you only)."
echo "Your local sign-in password: $password"
echo "(It is also in .env as HYPOCURATE_PASSWORD. Any name will do as the sign-in name.)"
