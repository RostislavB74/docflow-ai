from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def write_file(rel_path: str, content: str) -> None:
    target = PROJECT_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))


def main() -> None:
    web_upstream = "http://web" + ":8000"
    write_file(
        "frontend/nginx.conf",
        f"""
server {{
    listen 80;
    server_name _;
    root /usr/share/nginx/html;
    index index.html;

    location / {{ try_files $uri $uri/ /index.html; }}
    location /api/ {{ proxy_pass {web_upstream}; proxy_set_header Host $host; proxy_set_header X-Real-IP $remote_addr; }}
    location /admin/ {{ proxy_pass {web_upstream}; proxy_set_header Host $host; proxy_set_header X-Real-IP $remote_addr; }}
    location /static/ {{ proxy_pass {web_upstream}; }}
    location /media/ {{ proxy_pass {web_upstream}; }}
}}
""",
    )
    write_file(
        "frontend/Dockerfile",
        """
FROM node:20-alpine AS builder
WORKDIR /app
COPY package.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
""",
    )
    write_file(
        "docker-compose.local.yml",
        """
services:
  db:
    image: postgres:16-alpine
    container_name: docflow-db-local
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${DB_NAME:-docflow_db}
      POSTGRES_USER: ${DB_USER:-docflow_user}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-docflow_secret_pass}
    ports:
      - "${HOST_DB_PORT:-5433}:5432"
    volumes:
      - docflow_pgdata_local:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER:-docflow_user} -d ${DB_NAME:-docflow_db}"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: docflow-redis-local
    restart: unless-stopped
    ports:
      - "${HOST_REDIS_PORT:-6380}:6379"

  web:
    build:
      context: ./backend
    container_name: docflow-web-local
    restart: unless-stopped
    env_file: .env
    ports:
      - "${HOST_WEB_PORT:-8001}:8000"
    volumes:
      - ./backend:/app
      - ${HOST_STORAGE_PATH:-D:/DocFlowStorage}:/app/storage
    extra_hosts:
      - "host.docker.internal:host-gateway"
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_started

  celery_worker:
    build:
      context: ./backend
    container_name: docflow-worker-local
    restart: unless-stopped
    command: celery -A settings worker -l info
    env_file: .env
    volumes:
      - ./backend:/app
      - ${HOST_STORAGE_PATH:-D:/DocFlowStorage}:/app/storage
    extra_hosts:
      - "host.docker.internal:host-gateway"
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_started

  celery_beat:
    build:
      context: ./backend
    container_name: docflow-beat-local
    restart: unless-stopped
    command: celery -A settings beat -l info
    env_file: .env
    volumes:
      - ./backend:/app
      - ${HOST_STORAGE_PATH:-D:/DocFlowStorage}:/app/storage
    extra_hosts:
      - "host.docker.internal:host-gateway"
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_started

  frontend:
    build:
      context: ./frontend
    container_name: docflow-frontend-local
    restart: unless-stopped
    ports:
      - "${HOST_FRONTEND_PORT:-3001}:80"
    depends_on:
      - web

volumes:
  docflow_pgdata_local:
""",
    )
    print("11_4: Nginx, frontend Dockerfile & docker-compose.local.yml updated.")


if __name__ == "__main__":
    main()
