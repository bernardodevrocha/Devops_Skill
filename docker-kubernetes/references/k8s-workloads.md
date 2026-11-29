# Kubernetes — Workloads (Deployment, Service, Gateway API/Ingress)

Templates em `assets/k8s/`. Todos já trazem `securityContext` restrito, probes e recursos.

## Índice
1. Organização e labels
2. Deployment: securityContext
3. Recursos (requests/limits)
4. Probes
5. Imagem
6. Configuração (ConfigMap/Secret)
7. Service, Gateway API e Ingress
8. Desligamento gracioso
9. Escolha do tipo de workload

## 1. Organização e labels

- **Um namespace por aplicação/ambiente** (`minha-app-prod`), nunca `default`.
- Labels recomendadas em todos os objetos:
  ```yaml
  app.kubernetes.io/name: minha-app
  app.kubernetes.io/instance: minha-app-prod
  app.kubernetes.io/version: "1.0.0"
  app.kubernetes.io/component: api
  app.kubernetes.io/part-of: minha-plataforma
  app.kubernetes.io/managed-by: kustomize
  ```
- O `selector` do Deployment é **imutável** — use só `name` + `instance`, nunca `version`.

## 2. securityContext (padrão "restricted")

```yaml
spec:
  automountServiceAccountToken: false   # app não fala com a API do K8s? então sem token
  serviceAccountName: minha-app
  securityContext:                      # nível do Pod
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    fsGroup: 10001
    seccompProfile: { type: RuntimeDefault }
  containers:
    - name: app
      securityContext:                  # nível do container
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        privileged: false
        capabilities: { drop: ["ALL"] }
```

- Se a app precisa escrever, monte `emptyDir` só no caminho necessário (`/tmp`, `/app/cache`).
- Nunca `hostNetwork`, `hostPID`, `hostIPC`, `hostPath` em workloads de aplicação.
- Para imagens distroless `:nonroot`, use `runAsUser: 65532`.

## 3. Recursos

```yaml
resources:
  requests: { cpu: 100m, memory: 128Mi }
  limits:   { memory: 512Mi }            # limite de CPU é opcional, ver abaixo
```
- **requests** = o que o scheduler reserva. Sem isso, o pod pode cair em nó lotado.
- **limit de memória sempre** — sem ele, um vazamento derruba o nó.
- **limit de CPU**: debatido. Causa throttling. Recomendação: defina se o cluster é
  compartilhado ou se o usuário quer previsibilidade; caso contrário, só request.
- Configure `LimitRange` e `ResourceQuota` no namespace (ver k8s-seguranca.md).
- Runtimes (JVM, Node) devem respeitar o limite: `-XX:MaxRAMPercentage=75`,
  `--max-old-space-size`.

## 4. Probes

| Probe | Pergunta | Se falhar |
|---|---|---|
| `startupProbe` | Já terminou de iniciar? | Mata após o limite (protege apps lentas) |
| `readinessProbe` | Pode receber tráfego? | Sai do Service (não reinicia) |
| `livenessProbe` | Travou? | Reinicia o container |

- A liveness **não deve checar dependências** (banco). Se o banco cair, todos os pods
  reiniciam em loop. Dependências vão na readiness, e com cuidado.
- Endpoints separados: `/healthz` (liveness), `/readyz` (readiness).

## 5. Imagem

- `image: registro/minha-app:1.0.0@sha256:<digest>` — nunca `latest`.
- `imagePullPolicy: IfNotPresent` com tag imutável (o digest garante).
- Registro privado: `imagePullSecrets` na ServiceAccount, não em cada Deployment.

## 6. Configuração

- **ConfigMap** para configuração não sensível; **Secret** para sensível.
- Prefira montar Secrets como **arquivo** (volume) em vez de variável de ambiente:
  variáveis vazam em logs de crash, `/proc` e ferramentas de debug.
- Marque `immutable: true` em ConfigMaps/Secrets versionados (ex.: `app-config-v3`) —
  mais seguro e alivia o API server. Kustomize gera nomes com hash automaticamente.
- Como guardar Secrets no Git com segurança: ver `k8s-seguranca.md`.

## 7. Service, Gateway API e Ingress

- Service `ClusterIP` por padrão. `NodePort`/`LoadBalancer` só com motivo — expõem
  diretamente.
- **Gateway API é o padrão** para expor a app (template `assets/k8s/gateway.yaml`:
  Gateway + HTTPRoute de redirect HTTP→HTTPS + HTTPRoute da app). **TLS obrigatório**:
  cert-manager + Let's Encrypt, com suporte a Gateway API habilitado no cert-manager.
- **Não use o `ingress-nginx`** (kubernetes/ingress-nginx): foi aposentado em
  março/2026 e não recebe mais correções de segurança. Se o cluster do usuário ainda
  o usa, avise do risco e proponha migrar para Gateway API
  (ferramenta `kubernetes-sigs/ingress2gateway`). As anotações
  `nginx.ingress.kubernetes.io/*` só valem para ele.
- Ingress tradicional (`assets/k8s/ingress.yaml`) só se o cluster já tem um
  controller **mantido** (Traefik, HAProxy, F5 NGINX Ingress Controller, da nuvem).
- Limite de tamanho de body e rate limit não são padronizados: configure na política
  do controller (ex.: `BackendTrafficPolicy` no Envoy Gateway) ou nas anotações do
  Ingress controller usado.
- Ajuste a NetworkPolicy `allow-gateway` ao namespace onde rodam os proxies do
  controller — senão o tráfego externo é bloqueado pelo default-deny.
- Para apps internas, não crie Gateway/Ingress público — use `port-forward` ou rede interna.

## 8. Desligamento gracioso

- `terminationGracePeriodSeconds: 30` (ajuste ao tempo de drenar requisições).
- A app deve tratar SIGTERM. Se o Gateway/Ingress demora a remover o pod, adicione
  `lifecycle.preStop` com um pequeno sleep — em distroless, sem shell, use o
  `sleep` nativo do K8s: `preStop: { sleep: { seconds: 5 } }` (K8s ≥ 1.30).

## 9. Qual workload usar

| Caso | Recurso |
|---|---|
| API/web sem estado | Deployment |
| Banco, fila, algo com identidade e disco próprio | StatefulSet (ou, melhor, serviço gerenciado da nuvem) |
| Agente em todo nó (logs, monitoramento) | DaemonSet |
| Tarefa única (migração) | Job |
| Tarefa agendada | CronJob (`concurrencyPolicy: Forbid`, `successfulJobsHistoryLimit`) |

Para iniciantes, recomende **banco gerenciado** em vez de rodar banco no cluster:
backup, upgrade e alta disponibilidade de banco no K8s são difíceis.
