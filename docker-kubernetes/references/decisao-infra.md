# Decisão de infra — da necessidade à recomendação

Use quando o usuário faz uma **pergunta aberta** ("qual a melhor forma de montar a
infra?", "como coloco isso no ar?", "preciso de Kubernetes?") ou ainda não escolheu
a ferramenta. A regra: **a infra sai da necessidade, não da ferramenta que você
conhece melhor.** Pergunte primeiro, recomende depois, implemente por último.

## Índice
1. As perguntas de necessidade
2. Tabela de decisão
3. Quando o servidor único não basta
4. Dados: quanto se pode perder
5. Como apresentar a recomendação

## 1. As perguntas de necessidade

Faça só as que o código não respondeu, no máximo 4 por rodada, em linguagem do dia
a dia, com opção recomendada e "não sei — escolha por mim" (ver `descoberta.md`).

| # | Pergunta | Opções | Por que importa |
|---|---|---|---|
| 1 | **Quem vai usar?** | só eu · pessoas da minha empresa · qualquer um na internet | define exposição, HTTPS e quanto a segurança pesa |
| 2 | **Se a aplicação cair por alguns minutos, qual o impacto?** | nada, é teste · atrapalha, mas me viro · perco clientes/dinheiro, não pode cair | decide se servidor único basta ou se precisa de redundância |
| 3 | **Se os dados do banco forem perdidos, o que acontece?** | nada, são de teste · dá para refazer com esforço · são dados reais, não podem se perder | decide volume, backup e se compensa banco gerenciado |
| 4 | **Vai ter picos de acesso ou crescer rápido?** | não, uso estável · talvez, mas dá para ajustar na mão · sim, preciso que escale sozinho | decide se escala automática (HPA) tem algum sentido |

Pergunta extra, só se a resposta 3 for "dados reais": **"Quanto de dados você aceita
perder: 1 dia, 1 hora, quase nada?"** — define a frequência do backup (seção 4).

Pergunta extra quando o caminho apontar para Kubernetes: **"Quem vai operar isso no
dia a dia?"** Kubernetes sem alguém que o entenda vira risco, não proteção.

## 2. Tabela de decisão

| Necessidade | Recomendação | O que a skill entrega |
|---|---|---|
| Teste ou desenvolvimento local | **Compose local** | `compose.yaml` publicado em `127.0.0.1`, banco em rede interna |
| Uso interno ou pequeno, pode cair alguns minutos | **Compose em 1 servidor (VPS)** | Compose + proxy HTTPS, `restart: unless-stopped`, limites, **backup** |
| Público na internet, dados reais, pode cair alguns minutos | **Compose em 1 servidor + backup testado** (ou banco gerenciado) | idem + rotina de backup e restore verificada |
| **Não pode ficar fora do ar** | **Servidor único NÃO atende** — ver seção 3 | Kubernetes com ≥ 2 réplicas, probes, PDB, topologySpread e ≥ 2 nós |
| Picos de acesso, precisa escalar sozinho | **Kubernetes com HPA** (ou plataforma que escala) | Deployment sem `replicas` fixo + `hpa.yaml` |
| Já tem cluster Kubernetes | **Kubernetes** | manifests endurecidos, Kustomize, NetworkPolicy |
| "Não sei" | **Compose** (menor complexidade) e diga por quê | explique o que faria subir para Kubernetes depois |

Regras para escolher:
- **Na dúvida, o mais simples que atenda a necessidade.** Complexidade desnecessária
  também é um risco (mais coisa para configurar errado, vigiar e pagar).
- Não recomende Kubernetes para 1 serviço em 1 máquina sem requisito de
  disponibilidade ou escala. Diga isso com honestidade, e deixe o usuário decidir.
- Se o usuário já escolheu a ferramenta e a escolha não atende a necessidade dele
  (ex.: Compose num único servidor para algo que não pode cair), **diga em uma frase
  qual é a lacuna**, ofereça a alternativa e respeite a decisão.

## 3. Quando o servidor único não basta

Um servidor é um **ponto único de falha**: se ele cair, tudo cai. `restart: unless-stopped`
reinicia o container, mas **não** protege contra falha da máquina, do disco ou do
provedor, nem permite atualizar sem uma janela de indisponibilidade.

Para "não pode ficar fora do ar", seja honesto sobre o que cada caminho dá:

| Caminho | Dá alta disponibilidade? | Observação |
|---|---|---|
| Compose em 1 VPS | **Não** | aceitável só se o usuário toleraria o downtime (pergunta 2) |
| 2+ servidores com balanceador | Parcial | dados continuam sendo o ponto difícil |
| **Kubernetes gerenciado** (≥ 2 nós, ≥ 2 réplicas, PDB) | **Sim** para a aplicação | recomendado quando há equipe/disposição para operar |
| Plataforma gerenciada (PaaS) | Sim | **fora do escopo desta skill** — cite como opção, mas não gere os arquivos |

Em qualquer caminho, a disponibilidade da aplicação não vale muito se o **banco** é
único. Recomende **banco gerenciado** (com réplica e backup do provedor) quando os
dados são reais e o sistema não pode cair. Veja `k8s-workloads.md` (seção 9).

## 4. Dados: quanto se pode perder

| "Aceito perder…" | Backup mínimo |
|---|---|
| tudo (dados de teste) | nenhum; avise que é por escolha dele |
| até 1 dia | dump diário, enviado para **fora do servidor** |
| até 1 hora | dump de hora em hora, ou banco gerenciado com recuperação a um ponto no tempo |
| quase nada | **banco gerenciado** com PITR/réplica; backup em servidor único não garante isso |

Sempre: backup **fora da máquina** (disco do servidor não é backup), com **restore
testado** pelo menos uma vez — backup que nunca foi restaurado é uma suposição.
Como fazer: `docker-compose.md` (seção "Backup") e `k8s-operacao.md` (seção 8).

## 5. Como apresentar a recomendação

Antes de criar arquivos, diga em poucas linhas:

1. **O que você entendeu** da necessidade ("qualquer um na internet, pode cair
   alguns minutos, dados reais").
2. **O que recomenda e por quê** ("Compose em 1 servidor com HTTPS e backup diário").
3. **Por que não o mais complexo** ("Kubernetes não traria ganho aqui").
4. **O limite honesto** ("se o servidor cair, fica fora até voltar; se isso virar
   problema, o próximo passo é X").
5. As decisões de segurança principais.

Se a necessidade apontar algo que a skill não implementa (PaaS, multi-servidor com
balanceador, CI/CD), diga isso claramente em vez de forçar Docker/Kubernetes.
