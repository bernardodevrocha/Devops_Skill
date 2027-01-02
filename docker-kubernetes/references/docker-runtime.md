# Docker em execução — host, rede, volumes e segredos

## 1. Rodando um container com segurança

Comando base endurecido (adapte). No Git Bash, rode antes `export MSYS_NO_PATHCONV=1`,
ou `/tmp` vira um caminho do Windows e o comando falha:

```bash
docker run -d --name minha-app \
  --user 10001:10001 \
  --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  --cap-drop ALL \
  --security-opt no-new-privileges:true \
  --memory 512m --cpus 1.0 --pids-limit 200 \
  --restart unless-stopped \
  -p 127.0.0.1:8080:8080 \
  --health-cmd "..." \
  minha-app:1.0.0
```

| Flag | Por quê |
|---|---|
| `--user` | Garante não-root mesmo se a imagem esqueceu `USER` |
| `--read-only` + `--tmpfs` | Invasor não consegue gravar binários; só `/tmp` é gravável |
| `--cap-drop ALL` | Remove privilégios do kernel; adicione só o necessário com `--cap-add` |
| `no-new-privileges` | Bloqueia escalada via setuid/sudo |
| `--memory/--cpus/--pids-limit` | Evita que um container derrube o host (inclusive fork bomb) |
| `-p 127.0.0.1:...` | **Docker ignora o firewall (ufw)** ao publicar portas; sem o IP, a porta fica aberta na internet |

### Nunca, sem justificativa forte e explícita do usuário
- `--privileged` — equivale a dar root no host.
- `-v /var/run/docker.sock:/var/run/docker.sock` — quem controla o socket controla o host.
- `--network host`, `--pid host`, `--ipc host` — removem o isolamento.
- Montar `/`, `/etc`, `/root` ou o home do usuário.
- `--cap-add SYS_ADMIN` / `NET_ADMIN` sem entender o motivo.

## 2. Segredos

Ordem de preferência:
1. **Gerenciador externo** (Vault, AWS Secrets Manager, Doppler, 1Password) — produção.
2. **Docker/Compose secrets** — montados como arquivo em `/run/secrets/<nome>`, não
   aparecem em `docker inspect`.
3. **Arquivo `.env` fora do Git** — aceitável para dev local. Coloque `.env` no
   `.gitignore` e versione só um `.env.example` sem valores reais.

Evite `-e SENHA=...` na linha de comando: fica no histórico do shell e em `docker inspect`.
Prefira que a aplicação leia `*_FILE` (ex.: `DB_PASSWORD_FILE=/run/secrets/db_password`) —
padrão suportado pelas imagens oficiais (postgres, mysql, mariadb).

## 3. Rede

- Crie redes próprias (`docker network create app-net`); a rede `bridge` padrão não
  tem DNS entre containers e mistura tudo.
- Banco de dados e serviços internos **não publicam porta** (`-p`) — a app acessa pelo
  nome do container na rede interna.
- Redes `--internal` não têm saída para a internet: ótimo para bancos.

## 4. Volumes e dados

- **Volumes nomeados** para dados persistentes (bancos). Bind mounts (`./pasta:/x`)
  só para dev (código com hot-reload) e, se possível, `:ro`.
- Faça backup de volumes antes de qualquer operação destrutiva. `docker volume rm`
  e `docker compose down -v` **apagam os dados** — sempre confirme com o usuário.
- Volume **não é backup** (some junto com o disco). Para dados reais, veja a seção
  "Backup" em `docker-compose.md`.

## 5. Host e daemon

Recomendações quando o usuário administra o servidor:
- Mantenha Docker Engine atualizado.
- Considere **Docker rootless** ou **userns-remap** (`/etc/docker/daemon.json`:
  `"userns-remap": "default"`) — root no container vira usuário comum no host.
- `daemon.json` útil:
  ```json
  {
    "live-restore": true,
    "no-new-privileges": true,
    "log-driver": "local",
    "log-opts": { "max-size": "10m", "max-file": "3" },
    "icc": false
  }
  ```
  `icc: false` bloqueia comunicação entre containers na bridge padrão; logs com
  limite evitam encher o disco.
- O grupo `docker` equivale a root: só adicione usuários confiáveis.
- **Nunca exponha a API do Docker (porta 2375) na rede.** Se precisar de acesso
  remoto, use SSH (`DOCKER_HOST=ssh://user@host`) ou TLS mútuo na 2376.
- Rode o Docker Bench for Security para auditar o host: `docker/docker-bench-security`.

## 6. Limpeza segura

- `docker image prune` (só imagens sem tag) é seguro.
- `docker system prune -a --volumes` **apaga volumes e todas as imagens não usadas** —
  só com confirmação explícita, mostrando antes `docker system df`.
