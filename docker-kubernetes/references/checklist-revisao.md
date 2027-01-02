# Checklist de revisão (arquivos existentes)

Use ao auditar Dockerfile, compose ou manifests que o usuário já tem.

## Como reportar

Classifique cada achado e apresente em tabela, do mais grave ao menos grave:

| Severidade | Significado |
|---|---|
| 🔴 Crítico | Exposição imediata: segredo vazado, `privileged`, docker.sock, porta de banco aberta na internet, `cluster-admin` |
| 🟠 Alto | Roda como root, sem limites de recurso, imagem `latest`, sem NetworkPolicy |
| 🟡 Médio | Sem probes/healthcheck, FS gravável, sem PDB, sobra de build na imagem final |
| 🔵 Baixo | Labels, organização, cache de build |

Para cada achado: **arquivo:linha → problema → risco em uma frase → correção**.
Depois pergunte se o usuário quer que você aplique as correções (todas ou por
severidade). Se encontrar um segredo real commitado, avise que **trocar o segredo**
é obrigatório — remover do arquivo não basta, ele continua no histórico do Git.
Senha de banco (`POSTGRES_PASSWORD`, `MYSQL_ROOT_PASSWORD`...) só vale na primeira
inicialização do volume: com o volume já criado, trocar a variável não troca a
senha. Troque no banco (`ALTER USER ... PASSWORD`) e depois na variável.

## Dockerfile
- [ ] Imagem base com versão fixa (ideal: digest), oficial/verificada, mínima
- [ ] Imagem final sem sobra de build (compiladores, SDK, `devDependencies`, pacotes
      `-dev`); havendo sobra, multi-stage (veredito em `analise-multistage.md`)
- [ ] `USER` numérico não-root
- [ ] Sem segredos em `ENV`, `ARG`, `COPY` ou camadas
- [ ] `.dockerignore` existe e cobre `.git`, `.env*`, chaves, `node_modules`
- [ ] Lockfile + instalação determinística (`npm ci`, hashes)
- [ ] `COPY` em vez de `ADD`; sem `curl | sh`
- [ ] `CMD`/`ENTRYPOINT` em formato exec
- [ ] `HEALTHCHECK` (se a imagem permitir)
- [ ] Limpeza de cache do gerenciador de pacotes na mesma camada

## Compose / docker run
- [ ] Sem `privileged`, docker.sock, `network_mode: host`
- [ ] `cap_drop: [ALL]` (app), `no-new-privileges`
- [ ] `read_only` + `tmpfs` onde possível
- [ ] Limites de CPU/memória/pids
- [ ] Portas publicadas em `127.0.0.1` ou atrás de proxy; banco sem `ports:`
- [ ] Segredos via `secrets:` / `_FILE`, `.env` fora do Git
- [ ] `healthcheck` + `depends_on: condition: service_healthy`
- [ ] Redes separadas, backend `internal: true`
- [ ] Versões fixas de todas as imagens; sem `version:` obsoleto

## Kubernetes
- [ ] Namespace próprio com label PSA `restricted`
- [ ] `runAsNonRoot`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`,
      `capabilities.drop: [ALL]`, `seccompProfile: RuntimeDefault`
- [ ] Sem `hostNetwork/hostPID/hostIPC/hostPath/privileged`
- [ ] ServiceAccount dedicada, `automountServiceAccountToken: false` se não usa API
- [ ] RBAC mínimo, sem `*`, sem `cluster-admin`
- [ ] `requests` (CPU/memória) e limite de memória; limite de CPU só se o cluster é compartilhado
- [ ] startup/readiness/liveness probes (liveness sem checar dependências)
- [ ] Imagem com tag imutável/digest, sem `latest`
- [ ] Secrets não commitados em texto (Sealed/External Secrets/SOPS), montados como volume
- [ ] NetworkPolicy default-deny + liberações explícitas (e CNI que suporta)
- [ ] Exposição pública (Gateway API/Ingress) com TLS e controller mantido — `ingress-nginx` foi aposentado em 03/2026 (sem correções de segurança)
- [ ] Com HPA: Deployment sem `spec.replicas` fixo
- [ ] ≥ 2 réplicas + PDB + topologySpread em produção
- [ ] Labels `app.kubernetes.io/*`; selector sem `version`
- [ ] Service `ClusterIP` (NodePort/LoadBalancer justificados)

## Busca rápida de problemas (grep)

```bash
grep -rnE "privileged: *true|docker\.sock|hostNetwork: *true|:latest|cluster-admin" .
grep -rnEi "(password|secret|token|api_?key)\s*[:=]\s*['\"]?[A-Za-z0-9/+_-]{8,}" . --exclude-dir=.git
```
O segundo comando pode ter falsos positivos — confira antes de alarmar o usuário,
e **não reproduza o valor encontrado** na resposta; cite só arquivo e linha.
