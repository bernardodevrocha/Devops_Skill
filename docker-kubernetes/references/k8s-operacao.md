# Kubernetes — Operação (rollout, escala, disponibilidade, empacotamento)

## 1. Estratégia de rollout

```yaml
spec:
  replicas: 2
  revisionHistoryLimit: 5
  strategy:
    type: RollingUpdate
    rollingUpdate: { maxSurge: 1, maxUnavailable: 0 }   # nunca fica abaixo do desejado
```
- Combine com `readinessProbe` — sem ela, o rollout manda tráfego para pod não pronto.
- Acompanhe: `kubectl rollout status deploy/minha-app -n <ns>`.
- Reverter: `kubectl rollout undo deploy/minha-app -n <ns>` (confirme com o usuário
  em produção).
- Migrações de banco: rode como `Job` antes do rollout, com mudanças compatíveis
  com a versão anterior (expand/contract).

## 2. Alta disponibilidade

- **Mínimo 2 réplicas** em produção.
- **PodDisruptionBudget** — impede que manutenção de nós derrube todas as réplicas:
  `minAvailable: 1` (ou `maxUnavailable: 1`). Template em `assets/k8s/pdb.yaml`.
  Cuidado: PDB com `minAvailable` igual ao número de réplicas **trava** drains.
- **Espalhe as réplicas** entre nós e zonas:
  ```yaml
  topologySpreadConstraints:
    - maxSkew: 1
      topologyKey: kubernetes.io/hostname
      whenUnsatisfiable: ScheduleAnyway
      labelSelector: { matchLabels: { app.kubernetes.io/name: minha-app } }
  ```
- `priorityClassName` para workloads críticos em clusters compartilhados.

## 3. Escala automática

- **HPA** (Horizontal Pod Autoscaler) por CPU/memória — exige `requests` definidos
  e metrics-server instalado. Template em `assets/k8s/hpa.yaml`.
- **Com HPA, tire `spec.replicas` do Deployment.** Se o campo ficar no manifest, cada
  `kubectl apply` devolve o Deployment ao valor fixo e desfaz a escala (ex.: deploy no
  pico derruba de 8 para 2 réplicas até o HPA reagir). No Kustomize, use o patch
  pronto (comentado) em `assets/k8s/kustomization.yaml`, de preferência só no overlay
  de produção:
  ```yaml
  patches:
    - target: { kind: Deployment, name: minha-app }
      patch: |-
        - op: remove
          path: /spec/replicas
  ```
- **Migrando um Deployment que já existe** (passo único, confirme com o usuário): o
  `kubectl apply` lembra que `replicas` estava no último manifest aplicado e, ao ver
  que sumiu, o **remove** — o Deployment cai para o padrão de **1 réplica**. Antes do
  primeiro apply sem o campo, tire-o da anotação de último apply:
  `kubectl apply edit-last-applied deployment/minha-app -n <ns>` (apague
  `spec.replicas`, salve). Com server-side apply (`--server-side`), siga
  "Migrating Deployments and StatefulSets to horizontal autoscaling" na documentação
  oficial do Kubernetes.
- Configure `behavior.scaleDown.stabilizationWindowSeconds` (ex.: 300) para não
  oscilar.
- Escala por fila/eventos: KEDA. Ajuste de requests: VPA em modo `Off`
  (só recomendação) para descobrir valores reais.
- Não use HPA e VPA no mesmo recurso (CPU/memória) ao mesmo tempo.

## 4. Empacotamento: Kustomize x Helm

| | Kustomize | Helm |
|---|---|---|
| Quando | Sua própria app, poucos ambientes | Distribuir para terceiros, apps de terceiros |
| Curva | Baixa, YAML puro, já vem no `kubectl` | Templates Go, mais poder e complexidade |
| Recomendação | **Padrão para iniciantes** | Para instalar softwares (controller do Gateway, cert-manager...) |

Estrutura Kustomize recomendada:
```
k8s/
├── base/                # templates de assets/k8s
│   └── kustomization.yaml
└── overlays/
    ├── dev/kustomization.yaml    # 1 réplica, recursos menores
    └── prod/kustomization.yaml   # HPA (+ patch que remove replicas), PDB, imagem com digest
```
- Comandos: `kubectl kustomize k8s/overlays/prod` (ver resultado),
  `kubectl diff -k k8s/overlays/prod`, `kubectl apply -k k8s/overlays/prod`.

Helm com segurança:
- Fixe a versão do chart (`--version`), revise `values.yaml` antes de instalar.
- `helm template` + `kubeconform`/`trivy config` antes de `helm install`.
- Use `helm upgrade --install --atomic --wait` (reverte sozinho se falhar).
- Não coloque segredos em `values.yaml` versionado.

## 5. GitOps (próximo passo do fluxo DevOps)

Argo CD ou Flux aplicam o que está no Git — mais seguro que `kubectl apply` manual,
pois ninguém precisa de credencial de admin no notebook. Mencione como evolução,
será tratado na skill de CI/CD.

## 6. Observabilidade mínima

- Logs em **stdout/stderr** (o K8s coleta); nunca em arquivo dentro do container.
- Logs estruturados (JSON), **sem segredos nem dados pessoais**.
- Exponha métricas (`/metrics` Prometheus) se possível.

## 7. Comandos de diagnóstico (seguros, só leitura)

```bash
kubectl config current-context
kubectl get pods -n <ns> -o wide
kubectl describe pod <pod> -n <ns>          # eventos: ImagePullBackOff, OOMKilled...
kubectl logs <pod> -n <ns> --previous       # logs da execução que caiu
kubectl get events -n <ns> --sort-by=.lastTimestamp
kubectl top pods -n <ns>                    # requer metrics-server
kubectl debug -it <pod> -n <ns> --image=busybox:1.37 --target=app   # container efêmero p/ distroless
```

Erros comuns e causa provável:
| Sintoma | Causa |
|---|---|
| `ImagePullBackOff` | Nome/tag errado ou falta `imagePullSecret` |
| `CrashLoopBackOff` | App falha ao iniciar — ver `logs --previous` |
| `OOMKilled` | Limite de memória baixo ou vazamento |
| `CreateContainerConfigError` | Secret/ConfigMap referenciado não existe |
| Pod `Pending` | Sem recursos no cluster ou PVC não vinculado |
| `container has runAsNonRoot and image will run as root` | Imagem sem `USER` numérico |
| `Read-only file system` | Falta `emptyDir` no caminho onde a app escreve |

## 8. Backup e dados

- **Banco gerenciado da nuvem** (com backup automático, recuperação a um ponto no
  tempo e réplica) é a recomendação padrão para dados reais. Banco dentro do
  cluster exige StatefulSet, backup, upgrade e failover por sua conta.
- Se o banco ficar no cluster: use o operador mantido do banco (ex.: CloudNativePG
  para Postgres) com backup para armazenamento de objetos, ou `CronJob` de dump com
  `concurrencyPolicy: Forbid` enviando para fora do cluster.
- Volumes persistentes (PVC): snapshots do provedor (`VolumeSnapshot`) ou uma
  ferramenta de backup de cluster como Velero. Snapshot no mesmo disco não é backup.
- **Teste o restore** em um namespace descartável. Defina com o usuário quanto de
  dado ele aceita perder (`decisao-infra.md`, seção 4).
- Não coloque credenciais de backup em texto no Git: use Secret externo.
