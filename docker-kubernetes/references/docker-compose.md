# Docker Compose — boas práticas e segurança

Template completo (app + Postgres) em `assets/docker/compose.yaml`.

## Estrutura

- Nome do arquivo: `compose.yaml` (o padrão atual). A chave `version:` é **obsoleta**
  — não inclua.
- Defina `name:` no topo para nomear o projeto de forma previsível.
- Separe ambientes com override: `compose.yaml` (base) + `compose.override.yaml`
  (dev, carregado automaticamente) + `compose.prod.yaml`
  (`docker compose -f compose.yaml -f compose.prod.yaml up -d`).
- Em dev, `develop.watch` substitui bind mounts manuais para hot-reload.

## Segurança por serviço (padrão)

```yaml
services:
  app:
    user: "10001:10001"
    read_only: true
    tmpfs: [/tmp]
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    deploy:
      resources:
        limits: { cpus: "1.0", memory: 512M, pids: 200 }
    ports: ["127.0.0.1:8080:8080"]
    restart: unless-stopped
```

- **Imagens de terceiros** (postgres, redis...) às vezes precisam de capabilities
  na inicialização (CHOWN, SETUID, SETGID, DAC_OVERRIDE, FOWNER). Para elas, mantenha
  `no-new-privileges` e limites; aplique `cap_drop: [ALL]` + `cap_add` mínimo só se
  testar e funcionar.
- **Fixe versões** de todas as imagens (`postgres:18.7-alpine`, não `postgres`).
- **Postgres 18+** mudou o local dos dados: monte o volume em `/var/lib/postgresql`
  (não em `/var/lib/postgresql/data`). Atualizar de major (17 → 18) exige
  `pg_upgrade` ou dump/restore — trocar só a tag não migra os dados.

## Segredos

```yaml
services:
  app:
    environment:
      DB_PASSWORD_FILE: /run/secrets/db_password
    secrets: [db_password]
secrets:
  db_password:
    file: ./secrets/db_password.txt   # no .gitignore!
```

- Segredos ficam em `/run/secrets/<nome>` dentro do container, não em variáveis.
- Variáveis não sensíveis podem ir em `.env` (lido automaticamente para interpolação
  `${VAR}`). Versione `.env.example`, nunca `.env`.
- Gere senhas fortes: `openssl rand -base64 32 > secrets/db_password.txt`.
- Garanta `secrets/` e `.env` no `.gitignore` **e** no `.dockerignore`.

## Redes

```yaml
networks:
  frontend: {}
  backend:
    internal: true   # sem acesso à internet, sem portas publicadas
```

- Banco/cache só na rede `backend`, sem `ports:`.
- App em `frontend` e `backend`.
- **Acessar o banco do host em dev:** só adicionar `ports:` **não funciona** — o
  Docker ignora, sem erro, a publicação de portas de um container que está apenas
  em redes `internal`. Ligue o banco também a uma rede comum, só no
  `compose.override.yaml` (dev), nunca no arquivo de produção:
  ```yaml
  # compose.override.yaml — só dev
  services:
    db:
      ports: ["127.0.0.1:5432:5432"]
      networks: [backend, dev]   # "dev" não é internal: permite publicar a porta
  networks:
    dev: {}
  ```
  Efeito colateral: em dev o banco ganha saída para a internet por essa rede.
  Confira com `docker compose ps` — a coluna de portas deve mostrar
  `127.0.0.1:5432->5432/tcp`, não só `5432/tcp`.

## Ordem de inicialização e saúde

```yaml
depends_on:
  db:
    condition: service_healthy
```
Sem `healthcheck` no serviço dependido, `depends_on` só espera o container *iniciar*,
não ficar *pronto* — causa erros de conexão na subida.

Exemplos de healthcheck:
- Postgres: `["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]`
- Redis: `["CMD", "redis-cli", "ping"]`
- MySQL: `["CMD", "mysqladmin", "ping", "-h", "127.0.0.1"]`

(`$$` escapa o `$` para o Compose não interpolar.)

## Volumes

- Volumes nomeados para dados (`db-data:/var/lib/postgresql` no Postgres 18+).
- `docker compose down` mantém volumes; `down -v` **apaga** — confirme com o usuário.

## Produção com Compose (servidor único)

- Coloque um reverse proxy com HTTPS automático (Caddy ou Traefik) na frente; só ele
  publica 80/443.
- Configure rotação de logs (`logging: { driver: local, options: { max-size: 10m } }`).
- Use `restart: unless-stopped` e imagens com tag de versão (não `build:` no servidor;
  construa no CI e faça `pull`).
- Valide antes de subir: `docker compose config` (mostra o arquivo final resolvido —
  cuidado: ele **exibe valores de variáveis**; não cole a saída em lugares públicos).
