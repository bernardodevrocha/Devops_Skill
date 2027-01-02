# docker-kubernetes

> **"Qual a melhor forma de montar a infra da minha aplicação?"**
>
> Ninguém responde isso sem antes entender o que você precisa. Esta skill faz exatamente isso.

Skill para o [Claude Code](https://claude.com/claude-code). Em vez de despejar um `Dockerfile` e um YAML genérico,
ela **pergunta sobre a sua necessidade** (quem usa, quanto pode cair, o que não pode se perder), **recomenda a
infra proporcional** ao seu caso e entrega tudo **seguro desde o primeiro commit**.

---

## 😖 A dor

Quando alguém pergunta *"como eu coloco isso no ar?"*, normalmente acontece uma destas coisas:

| O que costuma acontecer | O que isso custa |
|---|---|
| **Copia um tutorial** de Docker/K8s sem saber se serve para o seu caso | funciona na máquina de quem escreveu; quebra na sua |
| **Exagero**: sobe um cluster Kubernetes para um site com 1 serviço | semanas de complexidade, custo e manutenção sem nenhum ganho |
| **Improviso**: `docker run` num servidor, container como root, banco com porta aberta | primeira varredura de bot na internet e o servidor é deles |
| **Senha no código**, no `ENV` ou no Git | vazou; remover do arquivo não basta, ela continua no histórico |
| **Sem limite de recursos**, sem health check, 1 réplica só | um pico de acesso derruba tudo e ninguém é avisado |
| **Descobre o problema em produção** | e aplica o conserto no cluster errado |

O problema de fundo não é "não saber escrever YAML". É **não saber o que pedir**: o iniciante não tem vocabulário
para descrever a necessidade, e quem tem pressa aceita a primeira resposta que compila.

---

## 💡 O que a skill faz diferente

Ela começa **pela sua necessidade, não pela ferramenta**. Antes de escrever qualquer arquivo, lê o seu projeto
(para não perguntar o que dá para descobrir) e faz **no máximo 3–4 perguntas simples, sempre com uma opção
recomendada** e a saída *"não sei, escolha por mim"*.

### Exemplo real do fluxo

> **Você:** qual a melhor forma de montar a infra pra essa aplicação?
>
> **Claude:** *(lê o repositório: API em Node, usa Postgres e `JWT_SECRET`)*
> Antes de sugerir qualquer coisa, preciso entender o que você precisa:
>
> 1. **Quem vai usar?** só eu / pessoas da minha empresa / qualquer um na internet
> 2. **Se a aplicação cair por alguns minutos, qual o impacto?** tudo bem, é teste / atrapalha, mas me viro / não pode ficar fora do ar
> 3. **Se os dados do banco forem perdidos, o que acontece?** nada, são de teste / dá para refazer com esforço / são dados reais
> 4. **Vai ter picos de acesso ou crescer rápido?** não / talvez / sim, preciso que escale sozinho
>
> **Você:** qualquer um na internet, atrapalha mas me viro, dados reais, sem picos
>
> **Claude:** Pelo que você descreveu, **Docker Compose num servidor único** resolve, e Kubernetes
> seria complexidade sem ganho para o seu caso. Vou montar: app + Postgres com volume persistente, HTTPS na frente,
> senhas fora do código e do Git, banco **sem porta exposta**, app sem permissão de administrador e
> **backup diário enviado para fora do servidor, com o passo a passo de restauração**.
> **Limite honesto:** se o servidor cair, a aplicação fica fora até ele voltar. Se isso virar problema, o próximo
> passo é Kubernetes gerenciado.

Se a resposta fosse *"não pode ficar fora do ar"*, a skill **não te deixa com um servidor único**: ela explica
que ele é um ponto único de falha e recomenda várias réplicas, PodDisruptionBudget e probes (ou banco gerenciado
quando os dados são reais). **A infra sai da necessidade, não do gosto da ferramenta.**

### Cada resposta muda o resultado

| Você responde… | A skill decide… |
|---|---|
| "Qualquer um na internet" | HTTPS obrigatório, só o proxy exposto; no K8s, Gateway API com TLS |
| "Só eu, no meu computador" | tudo publicado só em `127.0.0.1` |
| "Não pode ficar fora do ar" | avisa que servidor único não atende; 2+ réplicas, probes, PDB e atualização sem derrubar nada |
| "Quero que aumente sozinho com muito acesso" | HPA com requests/limits calibrados |
| "Os dados são reais" | volume persistente, banco isolado, **backup fora do servidor com restore testado** (ou banco gerenciado) |
| "Uso senhas e tokens" | secrets montados como arquivo, fora do código, da imagem e do Git |
| "Não sei" | o padrão seguro, e ela diz qual escolheu e por quê |
| "Só preciso rodar localmente" | Compose. **Ela não empurra Kubernetes.** |

---

## 🛡️ Segurança é o padrão, não um extra

Você não precisa pedir. Todo arquivo gerado já nasce com:

- **Container sem root** e sistema de arquivos somente leitura
- **Imagem mínima, com versão fixada** (nunca `latest`)
- **Segredos fora do código, da imagem e do Git**
- **Menor privilégio**: sem `privileged`, sem `docker.sock`, `cap_drop: ALL`
- **Limites de CPU/memória** para um container não derrubar a máquina
- **Rede fechada por padrão**: só o necessário fica exposto
- **Health checks** para o orquestrador saber quando reiniciar

Se você pedir algo inseguro, ela explica o risco **em uma frase**, oferece a alternativa e, só se você insistir,
faz, deixando um `# ATENÇÃO:` no arquivo.

### Proteção contra o erro clássico
- Pede **confirmação** antes de `kubectl delete/apply`, `helm upgrade`, `docker system prune`, `docker push`
- Mostra **em qual cluster você está** (`kubectl config current-context`) antes de qualquer `kubectl`
- Prefere `kubectl diff` e `--dry-run=server` antes do `apply`
- **Nunca imprime segredos** no terminal

---

## 🔍 Já tem infra? Ela audita

*"Revisa meu Dockerfile e o compose, acho que tá inseguro."* O resultado vem priorizado, com
`arquivo:linha → risco → correção`:

| Severidade | Exemplos |
|---|---|
| 🔴 **Crítico** | segredo commitado, `privileged: true`, `docker.sock` montado, banco exposto na internet, `cluster-admin` |
| 🟠 **Alto** | roda como root, sem limites de recurso, imagem `latest`, sem NetworkPolicy |
| 🟡 **Médio** | sem probes/healthcheck, sistema de arquivos gravável, sem PDB |
| 🔵 **Baixo** | labels, organização, cache de build |

Achou um segredo real no Git? Ela avisa: **remover do arquivo não basta**, é preciso **trocar o segredo**.

---

## 🖼️ Só tem o desenho? Ela analisa o diagrama

Mande um print, PNG, PDF ou export do draw.io/Excalidraw e peça *"analisa essa arquitetura"*. Ela faz uma
**leitura cínica**: o diagrama mostra o caminho feliz, e ela procura o que ele esconde.

1. **Inventário antes de julgar**: transcreve blocos, setas e fronteiras, e separa o que está **mostrado**, o que
   está **ausente** do desenho (vira pergunta, não acusação) e o que é **suposição**. Rótulo ilegível não é chutado.
2. **Teste de 3 minutos**: fronteira desenhada que não existe de verdade (ex.: VPS de um provedor "dentro" da VPC
   de outro), setas sem protocolo, fronteira de confiança ausente, estado disfarçado de stateless, falta de caminho
   de falha, dependências externas sem dono.
3. **Roteiro por camada**: entrada, rede, compute, dados e mensageria, identidade e segredos, observabilidade.
4. **Trace + caneta vermelha**: percorre uma requisição real salto a salto e "apaga" uma AZ, o banco, o cache, o
   NAT e cada dependência externa para achar os **SPOFs**.
5. **Relatório** com achados 🔴 Bloqueante / 🟠 Alto / 🟡 Médio, os artefatos que não cabem no PNG (RPO/RTO, QPS,
   IaC real, estratégia de migration) e **perguntas para quem desenhou**, com os nomes dos componentes do seu
   diagrama.

Se o repositório tiver IaC, manifests ou compose, ela compara com o desenho: **divergência também é achado**.
A análise cobre a infra inteira; a implementação das correções segue o escopo Docker/Kubernetes.

---

## 🚀 Instalação

Copie a pasta para o diretório de skills do Claude Code:

| Escopo | Destino |
|---|---|
| Pessoal (todos os projetos) | `~/.claude/skills/docker-kubernetes/` |
| Só um projeto | `<projeto>/.claude/skills/docker-kubernetes/` |

```powershell
# Windows (PowerShell)
Copy-Item -Recurse .\docker-kubernetes "$env:USERPROFILE\.claude\skills\"
```
```bash
# macOS / Linux
cp -r ./docker-kubernetes ~/.claude/skills/
```

Não há comando para decorar: a skill é acionada sozinha quando você fala de Docker, container, compose,
Kubernetes, `kubectl`, deploy, quer "subir/publicar uma aplicação" ou manda um diagrama de arquitetura para analisar.

### Frases que ativam

- "qual a melhor forma de montar a infra pra essa aplicação?"
- "como eu coloco isso no ar?" / "preciso de kubernetes?"
- "quero colocar meu projeto em docker"
- "vale a pena usar multi-stage nesse projeto? minha imagem está enorme"
- "revisa meu Dockerfile e o compose, acho que tá inseguro"
- "analisa esse diagrama da nossa arquitetura, onde estão os pontos únicos de falha?" *(com a imagem anexada)*
- "cria os manifests pra subir essa API no kubernetes com 3 réplicas"
- "o que é kubernetes? preciso disso pro meu site?"

---

## 📦 Por dentro

Para quem quer saber como funciona (quem só quer usar pode parar aqui).

```
docker-kubernetes/
├── SKILL.md                     # fluxo, princípios e roteamento (sempre carregado)
├── references/                  # lidos sob demanda, só o relevante ao pedido
│   ├── descoberta.md            # roteiro de perguntas sobre a necessidade
│   ├── decisao-infra.md         # da necessidade à recomendação (Compose x K8s, HA, backup)
│   ├── analise-multistage.md    # dependências, serviços, build x runtime: multi-stage compensa?
│   ├── docker-dockerfile.md     # imagem, build, multi-stage, segredos no build
│   ├── docker-runtime.md        # docker run, daemon, rede, volumes, segredos
│   ├── docker-compose.md        # compose seguro, redes, healthchecks
│   ├── k8s-workloads.md         # Deployment, probes, recursos, Service/Gateway API
│   ├── k8s-seguranca.md         # PSA, RBAC, NetworkPolicy, Secrets, cotas
│   ├── k8s-operacao.md          # rollout, PDB, HPA, Kustomize/Helm, diagnóstico
│   ├── checklist-revisao.md     # auditoria de arquivos existentes
│   └── revisao-diagrama.md      # análise de diagrama/imagem de arquitetura
├── assets/                      # templates já endurecidos
│   ├── docker/                  # Dockerfiles (node, python, go, java, static), dockerignore,
│   │                            # compose.yaml, compose.proxy.yaml, Caddyfile, nginx.conf
│   └── k8s/                     # namespace, SA, deployment, service, gateway, ingress,
│                                # networkpolicy, pdb, hpa, kustomization
└── scripts/
    └── validar.sh               # hadolint, trivy, kubeconform, kube-linter
```

**Fluxo em 5 etapas:** entender (lê o projeto e pergunta o essencial) → planejar (resume o que vai criar e por
quê) → implementar (templates endurecidos, adaptados ao projeto) → validar → entregar (comandos exatos e próximos
passos).

### Validação automática

`scripts/validar.sh [caminho]` é **somente leitura**: não altera arquivos nem toca no cluster. Usa
[hadolint](https://github.com/hadolint/hadolint), `docker compose config`,
[kubeconform](https://github.com/yannh/kubeconform), [kube-linter](https://github.com/stackrox/kube-linter) e
[trivy](https://trivy.dev) (misconfiguração e segredos vazados), os que estiverem instalados. Se faltar algum, ele
diz qual (com link) e a skill cai para a revisão manual com o checklist.

> É um script **bash** (3.2+). No Windows, use **Git Bash** ou **WSL**. Não funciona no PowerShell nem no cmd.

---

## 🗺️ Roadmap DevOps

Primeira peça de um fluxo maior. Por enquanto fora do escopo (a skill faz o mínimo e avisa):

- [x] Docker e Kubernetes seguros
- [ ] CI/CD (build, assinatura de imagem, deploy)
- [ ] IaC (Terraform e infraestrutura de cloud)
- [ ] Observabilidade (métricas, logs, alertas)
