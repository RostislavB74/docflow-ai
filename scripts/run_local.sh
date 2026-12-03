#!/usr/bin/env bash
set -e
cd "\$(dirname "\$0")/.."
docker compose -f docker-compose.local.yml up -d
echo "DocFlow AI started -> Portal: http://localhost:3001 | Admin: http://localhost:8001/admin/"
