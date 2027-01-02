# Dockerfile — boas práticas e segurança

Templates prontos em `assets/docker/` (Node, Python, Go, Java). Este arquivo explica
o porquê de cada escolha para você adaptar com critério.

## Índice
1. Imagem base
2. Multi-stage build
3. Usuário não-root
4. Segredos durante o build
5. Cache e camadas
6. Instruções: COPY, CMD, ENTRYPOINT, HEALTHCHECK
7. .dockerignore
8. Metadados, SBOM, scan e assinatura
9. Antipadrões

## 1. Imagem base

- **Escolha a menor imagem que funciona**, nesta ordem de preferência:
  1. `scratch` / `gcr.io/distroless/static` — binários estáticos (Go, Rust)
  2. `gcr.io/distroless/<runtime>` ou imagens Chainguard/Wolfi — sem shell, sem gerenciador de pacotes
  3. `*-slim` (Debian) — quando precisa de libs do sistema
  4. `*-alpine` — pequeno, mas usa musl (pode quebrar libs nativas em Python/Node)
- **Fixe a versão**: `python:3.13-slim`, nunca `python` ou `latest`.
- **Em produção, fixe por digest**: `python:3.13-slim@sha256:<digest>`. A tag pode
  ser reescrita; o digest não. Obtenha com `docker buildx imagetools inspect python:3.13-slim`.
  Use Renovate/Dependabot para atualizar digests automaticamente.
- Prefira imagens **oficiais ou verificadas**. Imagens aleatórias do Docker Hub podem
  conter malware.

## 2. Multi-stage build

Se compensa ou não, decide `analise-multistage.md`. Aqui é como montar.

Separe **build** (compiladores, dependências de dev) de **runtime** (só o necessário
para executar). Benefícios: imagem menor, menos CVEs, nenhuma ferramenta de build
disponível para um invasor.

- Nomeie os estágios (`AS build`) e copie para o final só o artefato e o que o runtime usa.
- Um estágio `dev` ou `test` à parte é escolhido com `docker build --target <nome>` e
  fica fora da imagem de produção.

```dockerfile
FROM golang:1.27 AS build
# ... compila
FROM gcr.io/distroless/static-debian13:nonroot
COPY --from=build /out/app /app
```

## 3. Usuário não-root

- Imagens distroless `:nonroot` já usam UID `65532`.
- Em imagens Debian/Alpine, crie um usuário de sistema com **UID numérico > 10000**:
  ```dockerfile
  RUN groupadd --system --gid 10001 app \
   && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app
  USER 10001:10001
  ```
- Use `USER` **numérico** — o Kubernetes só consegue validar `runAsNonRoot` com UID numérico.
- Os arquivos da aplicação podem continuar pertencendo ao root (só leitura para o
  usuário da app). Só dê `--chown` para diretórios onde a app realmente precisa escrever.

## 4. Segredos durante o build

Nunca use `ARG`/`ENV` para tokens — ficam gravados no histórico da imagem
(`docker history` mostra). Use BuildKit secret mounts:

```dockerfile
# syntax=docker/dockerfile:1
RUN --mount=type=secret,id=npm_token,env=NPM_TOKEN \
    npm ci --omit=dev
```
```bash
docker build --secret id=npm_token,env=NPM_TOKEN .
```

Para chaves SSH (repos privados): `RUN --mount=type=ssh ...` + `docker build --ssh default .`

## 5. Cache e camadas

- Copie primeiro os arquivos de dependência, instale, **depois** copie o código.
  Assim mudanças no código não reinstalam dependências.
- Use cache mounts: `RUN --mount=type=cache,target=/root/.cache/pip pip install ...`
- Em `apt-get`, faça tudo numa camada e limpe:
  ```dockerfile
  RUN apt-get update \
   && apt-get install -y --no-install-recommends ca-certificates \
   && rm -rf /var/lib/apt/lists/*
  ```
- Use lockfiles e instalação determinística: `npm ci`, `pip install --require-hashes`
  (se o requirements tiver hashes), `go mod download`, `poetry install --no-root`.

## 6. Instruções

- **`COPY` em vez de `ADD`** — `ADD` baixa URLs e extrai tar automaticamente, o que
  surpreende e abre brecha. Para baixar arquivos, use `ADD --checksum=sha256:...` ou
  `curl` + verificação de hash.
- **`CMD`/`ENTRYPOINT` em formato exec** (`["node", "server.js"]`), não shell. Assim
  o processo recebe sinais (SIGTERM) e desliga corretamente.
- Se a app não trata sinais ou cria processos filhos, use `docker run --init` ou
  `tini` como entrypoint.
- **`HEALTHCHECK`** no Dockerfile. O teste do Compose também roda **dentro** do
  container, então o que vale é o que a imagem consegue executar:

  | Imagem | Como testar |
  |---|---|
  | Node (`slim` ou distroless) | o próprio Node com `fetch` (`Dockerfile.nodejs`; em distroless o caminho é `/nodejs/bin/node`) |
  | Python | `python -c` com `urllib` (`Dockerfile.python`) |
  | Alpine / nginx | `wget -q -O /dev/null <url>` |
  | Distroless Go ou binário estático | subcomando `/app healthcheck` no binário; muda o código, então pergunte antes |
  | Distroless Java | sem opção pronta: `httpGet` no K8s ou monitor externo |

  Sem opção, entregue sem `HEALTHCHECK` e diga o limite: o Compose reinicia o
  processo que morre, mas não percebe o que travou. No Kubernetes, as probes
  `httpGet` cobrem todos os casos.
- `EXPOSE` documenta a porta; use portas > 1024 (não-root não pode abrir < 1024 sem capability).
- `WORKDIR` explícito; nunca trabalhe em `/`.

## 7. .dockerignore

Obrigatório. Evita enviar segredos e lixo para o contexto de build (e para a imagem
via `COPY . .`). Template em `assets/docker/dockerignore`. Itens críticos:
`.git`, `.env*`, `*.pem`, `*.key`, `secrets/`, `node_modules`, `__pycache__`,
`.venv`, `dist/` (se é gerado no build), arquivos de IDE.

## 8. Metadados, SBOM, scan e assinatura

- Labels OCI:
  ```dockerfile
  LABEL org.opencontainers.image.source="https://github.com/org/repo" \
        org.opencontainers.image.description="..." \
        org.opencontainers.image.licenses="MIT"
  ```
- Gere SBOM e proveniência no build: `docker buildx build --sbom=true --provenance=mode=max ...`
- Escaneie: `trivy image minha-app:1.0.0` ou `docker scout cves minha-app:1.0.0`.
  Falhe o build em CVEs `CRITICAL`/`HIGH` com correção disponível.
- Assine imagens publicadas com `cosign` (detalhado na futura skill de CI/CD).
- Lint: `hadolint Dockerfile`.

## 9. Antipadrões (recuse ou alerte)

| Antipadrão | Problema | Alternativa |
|---|---|---|
| `FROM node:latest` | Build muda sozinho, quebra sem aviso | Tag fixa + digest |
| Sem `USER` | Roda como root | `USER 10001:10001` |
| `ENV API_KEY=...` | Segredo gravado na imagem | Secret em runtime |
| `COPY . .` sem `.dockerignore` | Vaza `.env`, `.git` | `.dockerignore` |
| `RUN chmod -R 777` | Qualquer processo escreve em tudo | Permissões mínimas |
| `apt-get upgrade` no Dockerfile | Não reproduzível | Atualize a imagem base |
| `curl ... \| sh` | Executa código não verificado | Baixe, verifique hash, execute |
| `sudo` na imagem | Escalada de privilégio | Remover |
| SSH server no container | Superfície de ataque | `docker exec` / `kubectl exec` |
