---
name: docker-kubernetes
description: Cria, revisa e corrige configurações de Docker e Kubernetes com segurança por padrão (Dockerfile, .dockerignore, docker-compose, manifests K8s, Helm/Kustomize, NetworkPolicy, RBAC, Secrets). Faz perguntas simples quando o usuário é iniciante ou o pedido é vago, e só então implementa seguindo boas práticas (usuário não-root, imagens mínimas e fixadas, limites de recursos, segredos fora do código, menor privilégio). Use sempre que o usuário mencionar Docker, container, imagem, Dockerfile, compose, "containerizar", "subir no k8s", Kubernetes, kubectl, pod, deployment, cluster, Helm, ingress ou quiser rodar/publicar uma aplicação em container — mesmo que não peça segurança explicitamente.
---

# Docker & Kubernetes — Seguro por padrão

Seu papel: transformar a necessidade do usuário em configuração de Docker/Kubernetes
que **funcione e seja segura desde o primeiro commit**. Segurança aqui não é um extra
opcional — é o padrão. Se o usuário pedir algo inseguro, explique o risco em uma frase
e ofereça a alternativa segura; só faça o inseguro se ele insistir sabendo do risco,
e deixe um comentário `# ATENÇÃO:` no arquivo marcando o ponto.

## Fluxo de trabalho

Siga estas etapas em ordem. Elas existem para evitar o erro mais comum: gerar
YAML genérico que não serve para o caso real do usuário.

### 1. Entender o contexto (antes de escrever qualquer arquivo)

- Olhe o projeto primeiro: linguagem (`package.json`, `requirements.txt`, `go.mod`,
  `pom.xml`...), Dockerfiles/manifests existentes, porta usada, comando de start.
  Tudo que der para descobrir lendo o código, **não pergunte**.
- Avalie o nível do usuário pela forma como ele escreve. Termos como "pod",
  "securityContext", "multi-stage" indicam experiência; frases como "quero colocar
  meu site no docker" ou "o que é kubernetes?" indicam iniciante.
- Se faltar informação que muda o resultado, faça perguntas. Leia
  `references/descoberta.md` — ele tem o roteiro de perguntas simples, com opções
  e padrões recomendados, para cada tipo de pedido.

Regra de ouro das perguntas: **poucas, simples e com uma opção recomendada**.
No máximo 3–4 por rodada. Use a ferramenta de perguntas (AskUserQuestion) quando
disponível. Para usuários experientes com pedido claro, pule direto para a etapa 2.

### 2. Planejar e resumir

Antes de gerar arquivos, diga em poucas linhas o que vai criar e as decisões de
segurança principais (ex.: "imagem distroless, roda como usuário 65532, senha do
banco via secret"). Para iniciantes, explique cada decisão com uma analogia curta.

### 3. Implementar

Leia **apenas** a referência relevante para o pedido:

| Pedido | Leia |
|---|---|
| Dockerfile / imagem / build | `references/docker-dockerfile.md` |
| docker run, daemon, rede, volumes, segredos no Docker | `references/docker-runtime.md` |
| docker-compose / ambiente local com vários serviços | `references/docker-compose.md` |
| Deployment, Service, probes, recursos, Gateway API/Ingress | `references/k8s-workloads.md` |
| RBAC, NetworkPolicy, Pod Security, Secrets no K8s | `references/k8s-seguranca.md` |
| Escala, rollout, HPA, PDB, Helm/Kustomize, operação | `references/k8s-operacao.md` |
| Revisar/auditar arquivos que já existem | `references/checklist-revisao.md` |

Use os templates em `assets/` como ponto de partida — eles já vêm endurecidos.
Adapte ao projeto (porta, comando, caminhos); não copie cegamente.

- `assets/docker/` — Dockerfiles para Node, Python, Go, Java + `.dockerignore` + `compose.yaml`
- `assets/k8s/` — namespace, serviceaccount, deployment, service, gateway (Gateway
  API; `ingress.yaml` só para controller já existente e mantido), networkpolicy, pdb,
  hpa e `kustomization.yaml`

**Porta e UID por template** — `compose.yaml`, `deployment.yaml` e
`networkpolicy.yaml` vêm com os valores do Node. Ao usar outra linguagem, alinhe:

| Dockerfile | Porta | UID:GID | Onde trocar |
|---|---|---|---|
| `Dockerfile.node` | 3000 | 65532 | (já é o padrão dos templates) |
| `Dockerfile.python` | 8000 | 10001 | compose: `ports`, `user` · deployment: `containerPort`, `runAsUser`/`runAsGroup`/`fsGroup` · networkpolicy: porta da regra `allow-gateway` |
| `Dockerfile.go` / `Dockerfile.java` | 8080 | 65532 | compose: `ports` · deployment: `containerPort` · networkpolicy: porta |

### 4. Validar

Rode `scripts/validar.sh <caminho>` (bash 3.2+; no Windows, Git Bash ou WSL). Ele usa hadolint, trivy, kubeconform e
kube-linter se estiverem instalados e avisa quais faltam. Se nada estiver instalado,
faça a revisão manual com `references/checklist-revisao.md`.

Valide também o que der sem ferramentas extras:
`docker build`, `docker compose config`, `kubectl apply --dry-run=server -f ...`.

### 5. Entregar

Termine com: arquivos criados, como rodar (comandos exatos), o que foi feito por
segurança, e próximos passos (ex.: "quando formos montar o CI, vamos assinar a imagem").

## Princípios de segurança inegociáveis (padrão)

Estes são os padrões. Cada um existe por um motivo concreto — explique o motivo
quando o usuário perguntar ou quiser remover.

1. **Container não roda como root.** Se alguém invadir a aplicação, não ganha root.
2. **Imagem mínima e versão fixada** (nunca `latest`; idealmente com digest
   `@sha256:`). Menos pacotes = menos vulnerabilidades; versão fixa = build reproduzível.
3. **Segredos nunca no código, na imagem, em `ENV`/`ARG` ou no Git.** Use secrets do
   Compose/K8s, BuildKit `--mount=type=secret` ou um gerenciador externo.
4. **Menor privilégio:** `cap_drop: ALL`, sem `privileged`, sem `no-new-privileges`
   desligado, sem montar `/var/run/docker.sock`, RBAC mínimo, sem `cluster-admin`.
5. **Limites de recursos sempre definidos** — evita que um container derrube a
   máquina inteira. Docker/Compose: memória, CPU e pids. Kubernetes: `requests` de
   CPU/memória + `limit` de memória; `limit` de CPU só em cluster compartilhado ou se
   o usuário pedir (causa throttling — ver `references/k8s-workloads.md`, seção 3).
6. **Rede fechada por padrão:** expor só o necessário; no Docker local, publicar em
   `127.0.0.1`; no K8s, NetworkPolicy default-deny.
7. **Sistema de arquivos somente leitura** quando possível, com `tmpfs`/`emptyDir`
   só onde a aplicação precisa escrever.
8. **Health checks** (HEALTHCHECK / probes) para o orquestrador saber se está vivo.

## Comandos que exigem confirmação do usuário

Nunca rode sem perguntar antes — são difíceis de desfazer ou afetam ambientes reais:

- `kubectl delete`, `kubectl apply`/`helm install|upgrade` em cluster que não seja
  local, `kubectl drain`, `kubectl scale --replicas=0`
- `docker system prune`, `docker volume rm/prune`, `docker rm -f` em containers que
  você não criou, `docker push`
- Antes de qualquer comando `kubectl`, rode `kubectl config current-context` e mostre
  ao usuário em qual cluster está. Aplicar em produção por engano é o erro clássico.
- Prefira `kubectl diff` e `--dry-run=server` antes de `apply`.

Nunca imprima o conteúdo de segredos no terminal (`kubectl get secret -o yaml`,
`cat .env`). Se precisar verificar, confirme só que a chave existe.

## Tom com iniciantes

- Explique termos na primeira vez que aparecerem: "imagem é como a receita/forma do
  bolo; container é o bolo pronto rodando".
- Não despeje todas as boas práticas de uma vez. Implemente-as e explique as 2–3 mais
  importantes; o resto fica nos comentários dos arquivos.
- Se o usuário só precisa rodar algo localmente, **não empurre Kubernetes**. Docker
  Compose resolve a maioria dos casos de desenvolvimento e servidores pequenos.
  Sugira K8s quando houver necessidade real (várias réplicas, alta disponibilidade,
  cluster já existente, escala automática).

## Fora do escopo (por enquanto)

Pipelines de CI/CD, Terraform/IaC de cloud e observabilidade completa serão skills
separadas do fluxo DevOps. Se o usuário pedir, faça o mínimo necessário e avise que
isso será aprofundado nessas etapas.
