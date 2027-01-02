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
- Gere senhas fortes, em hexadecimal para caberem numa URL. Em bash:
  `openssl rand -hex 32 > secrets/db_password.txt`. No PowerShell (`>` do 5.1 grava
  UTF-16 e estraga a senha):
  ```powershell
  New-Item -ItemType Directory -Force secrets | Out-Null
  $bytes = New-Object byte[] 32
  [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
  [IO.File]::WriteAllText("$PWD\secrets\db_password.txt", ([BitConverter]::ToString($bytes) -replace '-').ToLower())
  ```
- No Linux, o secret é montado com as permissões do host e o UID do container precisa
  lê-lo: `chmod 700 secrets && chmod 644 secrets/*`.
- Garanta `secrets/` e `.env` no `.gitignore` **e** no `.dockerignore`.

### App que só lê uma variável (`DATABASE_URL`)

O valor com senha fica fora de `environment:` e `env_file:`, que aparecem no
`docker inspect`. Guarde-o num secret e use, nesta ordem:

1. **A app passa a ler o arquivo** (`DATABASE_URL_FILE`): a opção mais limpa. Muda o
   código, então pergunte antes.
2. **Mecanismo do runtime**, sem mudar código:
   - Node 20.6+: o secret contém a linha `DATABASE_URL=postgresql://app:SENHA@db:5432/app`.
     Em distroless (o entrypoint já é `node`):
     `command: ["--env-file=/run/secrets/database_env", "dist/server.js"]`.
     Em `node:slim`, comece a lista por `"node"`.
   - Spring Boot: `SPRING_CONFIG_IMPORT=configtree:/run/secrets/` e o secret montado
     com `target: spring.datasource.password`.
3. **Imagem com shell** (`slim`, alpine):
   ```yaml
   command: ["sh", "-c", "export DATABASE_URL=\"$$(cat /run/secrets/database_url)\" && exec gunicorn --bind 0.0.0.0:8000 src.main:app"]
   ```

Distroless sem mecanismo próprio (Go, por exemplo) só resolve pela opção 1.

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
- Postgres: `["CMD-SHELL", "pg_isready -h 127.0.0.1 -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]`
- Redis: `["CMD", "redis-cli", "ping"]`
- MySQL: `["CMD", "mysqladmin", "ping", "-h", "127.0.0.1"]`

(`$$` escapa o `$` para o Compose não interpolar.)

## Volumes

- Volumes nomeados para dados (`db-data:/var/lib/postgresql` no Postgres 18+).
- `docker compose down` mantém volumes; `down -v` **apaga** — confirme com o usuário.

## Produção com Compose (servidor único)

- Coloque um reverse proxy com HTTPS automático na frente; só ele publica 80/443.
  Template: `assets/docker/compose.proxy.yaml` + `Caddyfile`.
- Configure rotação de logs (`logging: { driver: local, options: { max-size: 10m } }`).
- Use `restart: unless-stopped` e imagens com tag de versão (não `build:` no servidor;
  construa no CI e faça `pull`).
- Valide antes de subir: `docker compose config` (mostra o arquivo final resolvido —
  cuidado: ele **exibe valores de variáveis**; não cole a saída em lugares públicos).
- **Um servidor é ponto único de falha:** `restart` reinicia o container, não protege
  contra falha da máquina ou do disco. Se o usuário disse que a aplicação não pode
  cair, veja `decisao-infra.md` (seção 3) antes de seguir com Compose.

## Backup

Com Compose em servidor, **volume não é backup** (some junto com o disco). Se há
dados reais, entregue uma rotina de backup, não só o volume. Escolha a frequência
pelo quanto o usuário aceita perder (`decisao-infra.md`, seção 4).

Postgres (ajuste serviço, usuário e banco; o do template é `db`, `app`, `app`):
Os comandos abaixo valem em bash e PowerShell: o arquivo é gravado dentro do container
e copiado, porque `>` e `<` no PowerShell 5.1 corrompem o dump binário. No Git Bash,
rode antes `export MSYS_NO_PATHCONV=1`.

```bash
# Backup (formato custom, compacto e restaurável seletivamente)
docker compose exec -T db pg_dump -U app -Fc -f /tmp/backup.dump app
docker compose cp db:/tmp/backup.dump ./backup-AAAA-MM-DD.dump
docker compose exec -T db rm /tmp/backup.dump

# Restore — DESTRUTIVO (sobrescreve o banco): confirme com o usuário antes
docker compose cp ./backup-AAAA-MM-DD.dump db:/tmp/restore.dump
docker compose exec -T db pg_restore -U app -d app --clean --if-exists /tmp/restore.dump
```

Em cron ou systemd (Linux), a data no nome sai com `$(date +%F-%H%M)`.
- Agende (cron ou systemd timer), **envie a cópia para fora do servidor**
  (armazenamento de objetos, outro servidor) e defina por quantos dias manter.
- O arquivo de backup contém **todos os dados**: permissão `600`, fora do Git e
  idealmente criptografado antes de sair da máquina.
- **Teste o restore** em um banco descartável ao menos uma vez e depois
  periodicamente. Backup nunca restaurado é uma suposição, não uma garantia.
- Uploads de usuários em volume: copie o volume (`docker run --rm -v VOLUME:/dados:ro
  -v "$PWD":/backup alpine tar czf /backup/uploads.tgz -C /dados .`) e trate igual.
- Não imprima nem cole o conteúdo do dump no terminal ou na conversa.
