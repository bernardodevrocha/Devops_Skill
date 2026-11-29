# Kubernetes — Segurança (RBAC, rede, Pod Security, Secrets)

## Índice
1. Pod Security Admission
2. RBAC
3. NetworkPolicy
4. Secrets
5. Cotas e limites por namespace
6. Políticas de admissão
7. Cluster e acesso
8. Auditoria e ferramentas

## 1. Pod Security Admission (PSA)

Rotule todo namespace de aplicação com o nível `restricted`:

```yaml
metadata:
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/warn: restricted
    pod-security.kubernetes.io/audit: restricted
```
O cluster recusa pods que rodam como root, com privilégios ou sem seccomp.
Se algo legado não passar, use `baseline` temporariamente **e registre o motivo**.

## 2. RBAC — menor privilégio

- Uma **ServiceAccount por aplicação**. Nunca use a `default`.
- `automountServiceAccountToken: false` se a app não chama a API do Kubernetes
  (a maioria não chama).
- Prefira `Role`/`RoleBinding` (namespace) a `ClusterRole`/`ClusterRoleBinding`.
- Liste verbos e recursos explicitamente. Evite `"*"`.
- **Nunca** vincule `cluster-admin` a apps ou a usuários do dia a dia.
- Verbos perigosos — exigem justificativa: `secrets: get/list/watch` (lê todos os
  segredos), `pods/exec`, `create pods` (pode criar pod privilegiado),
  `escalate`, `bind`, `impersonate`, `nodes/proxy`.
- Teste permissões: `kubectl auth can-i --list --as=system:serviceaccount:<ns>:<sa>`.

Exemplo mínimo (app que só lê um ConfigMap específico):
```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata: { name: minha-app-leitura, namespace: minha-app }
rules:
  - apiGroups: [""]
    resources: ["configmaps"]
    resourceNames: ["minha-app-config"]
    verbs: ["get"]
```

## 3. NetworkPolicy — rede fechada por padrão

Por padrão, **todo pod fala com todo pod** do cluster. Aplique:
1. **default-deny** de entrada e saída no namespace;
2. libere **DNS** (saída para kube-dns, UDP/TCP 53);
3. libere só os fluxos necessários (proxy do Gateway/Ingress → app; app → banco).

Template em `assets/k8s/networkpolicy.yaml`.

Atenção: NetworkPolicy só funciona se o CNI suportar (Calico, Cilium, Antrea, a
maioria dos clusters gerenciados com a opção ativada). Flannel puro **ignora**
silenciosamente — avise o usuário e verifique.

## 4. Secrets

Secrets do Kubernetes são só **base64, não criptografia**. Medidas:

- **Nunca commite Secret em YAML puro.** Opções para GitOps, por ordem de recomendação:
  1. **External Secrets Operator** — sincroniza do Vault / AWS / GCP / Azure.
  2. **Sealed Secrets** — criptografa com chave do cluster; o YAML selado pode ir pro Git.
  3. **SOPS** (com age ou KMS) — criptografa os valores no arquivo.
- Criptografia em repouso no etcd (`EncryptionConfiguration`) — em clusters
  gerenciados, ative a opção de KMS do provedor.
- RBAC restrito para `get/list` em secrets.
- Monte como volume, não variável de ambiente.
- Para criar um Secret manualmente sem deixar no histórico do shell:
  `kubectl create secret generic db --from-file=password=./secrets/db_password.txt`
  (o arquivo fica fora do Git).
- Nunca rode `kubectl get secret -o yaml` com o usuário olhando a tela/compartilhando.

## 5. Cotas e limites por namespace

```yaml
apiVersion: v1
kind: LimitRange
metadata: { name: padroes, namespace: minha-app }
spec:
  limits:
    - type: Container
      defaultRequest: { cpu: 100m, memory: 128Mi }
      default:        { memory: 512Mi }
---
apiVersion: v1
kind: ResourceQuota
metadata: { name: cota, namespace: minha-app }
spec:
  hard:
    requests.cpu: "4"
    requests.memory: 8Gi
    limits.memory: 16Gi
    pods: "50"
    services.loadbalancers: "0"   # bloqueia LoadBalancer acidental
    services.nodeports: "0"
```

## 6. Políticas de admissão (cluster maduro)

Para impor regras automaticamente (proibir `latest`, exigir limits, exigir imagens
assinadas, permitir só registros aprovados):
- **ValidatingAdmissionPolicy** (nativo, CEL) — sem instalar nada.
- **Kyverno** (políticas em YAML, mais simples) ou **OPA Gatekeeper** (Rego).
Sugira quando o usuário administra o cluster ou tem vários times.

## 7. Cluster e acesso

- Mantenha a versão do Kubernetes dentro do suporte (as 3 últimas minors).
- API server **não** exposto publicamente se possível (endpoint privado / lista de IPs).
- kubeconfig é credencial: nunca no Git, permissões `600`.
- Use contextos separados por ambiente e deixe produção visualmente distinta
  (ex.: `kubectx`, prompt colorido). Confirme o contexto antes de cada `apply`.
- Acesso humano via SSO/OIDC, com RBAC por grupo; evite certificados estáticos.
- Nós: atualizações automáticas, sem SSH aberto à internet.

## 8. Ferramentas de auditoria

| Ferramenta | O que faz |
|---|---|
| `kubeconform` | Valida schema dos YAML |
| `kube-linter` | Boas práticas/segurança nos manifests |
| `trivy config .` / `trivy k8s` | Misconfigurations + CVEs |
| `kubescape` | Frameworks NSA/CISA, MITRE |
| `kube-bench` | CIS Benchmark do cluster |
| `polaris` | Auditoria de boas práticas |

`scripts/validar.sh` roda as que estiverem instaladas.
