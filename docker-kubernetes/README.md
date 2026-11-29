# Skill: docker-kubernetes

Skill para o Claude Code criar, revisar e corrigir configurações de Docker e
Kubernetes **seguras por padrão**, fazendo perguntas simples quando o usuário
não domina o assunto.

Primeira peça do fluxo DevOps (próximas: CI/CD, IaC, observabilidade).

## Estrutura

```
docker-kubernetes/
├── SKILL.md                     # fluxo, princípios e roteamento (sempre carregado)
├── references/                  # lido sob demanda, só o arquivo relevante
│   ├── descoberta.md            # roteiro de perguntas para iniciantes
│   ├── docker-dockerfile.md     # imagem, build, multi-stage, segredos no build
│   ├── docker-runtime.md        # docker run, daemon, rede, volumes, segredos
│   ├── docker-compose.md        # compose seguro, redes, healthchecks
│   ├── k8s-workloads.md         # Deployment, probes, recursos, Service/Gateway API
│   ├── k8s-seguranca.md         # PSA, RBAC, NetworkPolicy, Secrets, cotas
│   ├── k8s-operacao.md          # rollout, PDB, HPA, Kustomize/Helm, diagnóstico
│   └── checklist-revisao.md     # auditoria de arquivos existentes
├── assets/
│   ├── docker/                  # Dockerfiles (node, python, go, java), dockerignore, compose.yaml
│   └── k8s/                     # namespace, SA, deployment, service, gateway, ingress (alternativa), netpol, pdb, hpa, kustomization
└── scripts/
    └── validar.sh               # hadolint, trivy, kubeconform, kube-linter (se instalados)
```

## Instalação

Copie a pasta para o diretório de skills do Claude Code:

- Pessoal (todos os projetos): `~/.claude/skills/docker-kubernetes/`
- Só um projeto: `<projeto>/.claude/skills/docker-kubernetes/`

No Windows (PowerShell):
```powershell
Copy-Item -Recurse .\docker-kubernetes "$env:USERPROFILE\.claude\skills\"
```

## Requisitos da validação

`scripts/validar.sh` é um script **bash** (3.2 ou mais novo, então roda no bash
padrão do macOS). No Windows, rode pelo **Git Bash** ou pelo **WSL** — não funciona
no PowerShell nem no cmd. Ferramentas opcionais, usadas se instaladas: hadolint,
trivy, kubeconform, kube-linter e docker.

## Exemplos de uso

- "quero colocar meu projeto em docker"
- "revisa meu Dockerfile e o compose, acho que tá inseguro"
- "cria os manifests pra subir essa API no kubernetes com 3 réplicas"
- "o que é kubernetes? preciso disso pro meu site?"
