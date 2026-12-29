# Revisão de diagrama de arquitetura (imagem)

Use quando o usuário envia um **desenho da infra** (PNG, JPG, PDF, print de quadro,
export de draw.io/Excalidraw/Lucid/Miro) e pede para analisar, revisar ou auditar.
Faça uma **leitura cínica**: o diagrama mostra o caminho feliz; seu trabalho é achar
o que ele esconde — e o que só existe no desenho, não na infra.

A análise cobre a infra inteira (edge, rede, cloud, dados, identidade), não só
Docker/Kubernetes. Implementar correções segue o escopo da skill (seção 7).

## Índice
1. Ler a imagem: inventário antes de julgar
2. Teste de 3 minutos: o que o diagrama esconde
3. Roteiro por camada (A–F)
4. Traçar um fluxo e passar a caneta vermelha
5. Classificar os achados
6. Formato da resposta
7. Depois da revisão

## 1. Ler a imagem: inventário antes de julgar

- Imagem colada na conversa já está no contexto. Caminho de arquivo: abra com a
  ferramenta de leitura (aceita PNG, JPG e PDF). Se o projeto tiver a **fonte
  textual** do desenho (`.drawio`, `.excalidraw`, `.mmd`, `.puml`, `.svg`), leia
  também: os rótulos vêm exatos, sem erro de leitura.
- Monte o **inventário** do que está desenhado:
  - **Blocos**: cada componente com o rótulo escrito (ALB, RDS, Redis, "API"...) e
    o **provedor** de cada um (AWS, GCP, Azure, Contabo, Hetzner, on-premise...).
    Sem pista do provedor: registre "desconhecido" e leve para as perguntas.
  - **Setas**: origem → destino, com o que estiver escrito nelas (protocolo, porta).
    Seta que termina na borda de uma fronteira aponta para os blocos dentro dela.
  - **Fronteiras**: caixas de região, AZ, VPC, subnet, cluster, namespace, conta.
  - **Legenda** e notas.
- Transcreva só o que está escrito. Rótulo que você não consegue ler vira
  `[ilegível]` e gera um pedido de versão em resolução maior ou da fonte do desenho.
- Marque cada item em um de três estados — eles decidem o tom de cada achado:

| Estado | Significado | Como vira achado |
|---|---|---|
| **Mostrado** | está no desenho | afirmação direta ("o RDS está numa AZ só") |
| **Ausente** | o desenho não mostra; pode existir fora dele | achado condicional + pergunta ("não há DLQ no desenho; se não existir, ...") |
| **Suposto** | você inferiu por ícone, cor ou posição | dito como suposição ("pelo ícone, parece ElastiCache") |

- Se o repositório tiver IaC, manifests, compose ou security groups, compare com o
  desenho. **Divergência entre código e desenho é achado** por si só.
- Contexto que muda a severidade (é produção? dados reais? pode cair?): use o que o
  usuário já disse; se não disse, **assuma produção com dados reais**, declare a
  suposição no início da resposta e siga. Não trave a análise esperando respostas.

Feito quando: todo bloco, seta e fronteira visível está no inventário, cada um em um
dos três estados. O inventário completo é ferramenta de trabalho; na resposta ele
aparece só resumido (seção 6).

## 2. Teste de 3 minutos: o que o diagrama esconde

Passe pelos seis sinais antes de detalhar componente por componente:

| Sinal | O que procurar no desenho |
|---|---|
| **Fronteira de papel** | fronteira desenhada que não pode existir de verdade: caixa "VPC" envolvendo recursos de outro provedor (VPS Contabo + RDS da AWS), rede "privada" que na prática é IP público filtrado. Para cada par de provedores, pergunte por onde passa a seta entre eles: internet pública, VPN ou interconexão dedicada. Sem VPN desenhada, assuma internet pública. LB gerenciado de um provedor também não atravessa a fronteira: ALB/NLB da AWS só aceitam alvos de IP privado, nunca o IP público de uma VPS de outro provedor |
| **Seta muda** | seta sem protocolo, porta ou direção: não diz se é síncrono/assíncrono, se tem TLS, retry, nem quem inicia a conexão |
| **Fronteira de confiança ausente** | onde termina a internet pública, onde entra WAF/CDN, onde fica o NAT, onde começa a rede privada |
| **Estado disfarçado de stateless** | disco local, sessão em memória, fila em RAM, cron rodando em várias réplicas, cache sem TTL |
| **Sem caminho de falha** | se a AZ cair, o banco travar ou o broker ficar lento, qual é a "seta vermelha"? Só o caminho feliz está desenhado |
| **Dependência externa sem dono** | APIs de terceiros, webhooks, registry, KMS, DNS, provedor de identidade como caixinhas inocentes — muitas vezes são o SPOF de verdade |

## 3. Roteiro por camada (A–F)

Aplique cada camada aos blocos e setas do inventário. Camada sem nenhum bloco no
desenho vira **um** achado agrupado (estado **ausente**), não um por item que falta:
"Observabilidade ausente: sem logs, métricas nem alertas".

**A. Entrada — DNS, CDN, edge, load balancer, Ingress/Gateway, API Gateway**
- Checar: redundância de DNS/edge; rate limit, WAF e terminação TLS em ponto claro;
  health check do balanceador que testa a aplicação (não um `200 OK` estático).
- Red flag: tráfego direto para IP público de instância/nó; nada contra burst/DDoS.

**B. Trânsito interno e rede — VPC, subnets, peering, Transit Gateway, NAT**
- Checar: separação de camadas (edge, app, dados, gestão); como sai o egress (NAT
  único = gargalo e conta alta); PrivateLink/endpoints para serviços gerenciados.
- Red flag: tudo na mesma subnet/VPC plana; `0.0.0.0/0` em regra sensível; tráfego
  de dados atravessando a internet pública.

**C. Compute — containers, Kubernetes, serverless, VMs**
- Checar: como escala (horizontal, por evento, por fila) e o limite de concorrência;
  isolamento entre cargas críticas, batch e multi-tenant.
- Red flag: instância única sem auto-healing; workers sem limite de CPU/memória;
  jobs agendados sem lock distribuído.

**D. Dados e mensageria — SQL, NoSQL, cache, filas, object storage**
- Checar: separação leitura/escrita, réplica promovível, connection pooling,
  partição/retenção. Em filas: DLQ, idempotência, ordem garantida onde precisa.
- Red flag: vários serviços no mesmo banco direto, sem contrato; cache sem fallback
  ou invalidação; fila sem dead-letter.

**E. Segurança, identidade e segredos**
- Checar: como serviços se autenticam entre si (mTLS, OIDC, IAM roles); onde ficam
  chaves e tokens e como são rotacionados.
- Red flag: credenciais estáticas; VPN/túnel legado sem segmentação; nenhuma trilha
  de auditoria no fluxo.

**F. Observabilidade e operação**
- Checar: logs, métricas e traces com coleta isolada da aplicação; como acontecem
  rollback, migration de schema e restore de backup.
- Red flag: nenhum componente de telemetria, alerta ou pipeline no desenho — em
  produção, isso é operar às cegas.

Feito quando: as seis camadas foram aplicadas e cada uma tem pelo menos um achado
ou um "ok" justificado pelo que está mostrado.

## 4. Traçar um fluxo e passar a caneta vermelha

**Trace de ponta a ponta.** Escolha 1–2 requisições reais que o desenho ou o projeto
sugerem (login, checkout, webhook recebido, job noturno) e percorra cada salto,
anotando: autenticação, protocolo/TLS, timeout, retry e onde o dado persiste.
Salto sem essa informação no desenho entra como **ausente**.

**Caneta vermelha.** Apague mentalmente, um de cada vez:
- uma AZ; a região inteira; um node pool;
- cada bloco com estado (banco primário, cache, broker/fila, storage);
- o NAT e cada dependência externa (DNS, KMS, registry, IdP, API de terceiro);
- a conexão entre provedores, quando houver mais de um.

Pule o que não existe nesta arquitetura (sem Kubernetes, não há node pool).

Dependências que todo sistema tem mesmo sem estarem desenhadas (DNS, registry de
imagens, onde ficam os segredos) também são cortadas, como **ausentes**.

Para cada corte: o que para de funcionar, e existe rota alternativa **desenhada**?
Sistema inteiro morre sem rota alternativa = **SPOF**.

Feito quando: todo bloco com estado, toda dependência externa (desenhada ou
obrigatória) e toda conexão entre provedores foi cortada uma vez.

## 5. Classificar os achados

| Severidade | Significado |
|---|---|
| 🔴 **Bloqueante** (não sobe) | perda de dados possível, exposição pública indevida, SPOF sem failover, sem backup/restore |
| 🟠 **Alto** (corrigir antes do pico) | sem pooling ou rate limit, gargalo de NAT/egress, fila sem DLQ/idempotência, nenhuma observabilidade (sem logs, métricas nem alertas) |
| 🟡 **Médio / débito** | acoplamento forte, drift sem automação, tags e telemetria sem padrão |

Cada achado: **onde no desenho** (bloco ou seta, pelo rótulo) → problema → risco em
uma frase → correção, com o estado (mostrado/ausente/suposto).

Achado **ausente** ou **suposto** recebe a severidade que teria se confirmado,
escrito na forma condicional ("se não existe backup fora da região..."). Bloqueante
condicional fica reservado a **perda de dados** (backup, restore, réplica) e
**exposição pública**; as demais ausências ficam no máximo em Alto. Todo Bloqueante
condicional tem a confirmação nas perguntas de esclarecimento (seção 6).

Agrupe para o relatório caber numa leitura: achados com a mesma causa ou a mesma
correção viram um só. Mire em **até 10 achados**; passou disso, junte os Médios por
camada.

## 6. Formato da resposta

1. **Suposições e leitura**: contexto assumido (seção 1) e o que ficou `[ilegível]`.
   Inventário só resumido — o usuário conhece o próprio desenho.
2. **Fluxo traçado**: os saltos da requisição, com os buracos marcados.
3. **Caneta vermelha**: tabela `componente cortado | o que para | rota alternativa?`.
4. **Achados**, do Bloqueante ao Médio, no formato da seção 5: Bloqueantes em texto,
   Altos e Médios em tabela.
5. **Artefatos que não cabem no PNG**, só os que mudariam algum achado e que ainda
   não viraram pergunta de esclarecimento (cada pedido aparece em um lugar só):
   - RPO/RTO por fluxo crítico;
   - throughput/QPS e tamanho de payload (definem pool, partição e egress);
   - IaC, manifests e security groups reais (para conferir se o código bate com o desenho);
   - estratégia de deploy + migration (expand/contract, zero downtime).
6. **Perguntas**, em texto no fim (a análise já foi entregue; não use a ferramenta
   de perguntas aqui). Dois grupos, com limites próprios:
   - **Esclarecimento: até 3**, as respostas que mais mudariam os achados — primeiro
     as que confirmam um Bloqueante suposto ou ausente.
   - **Para quem desenhou: até 4**, adaptadas com os nomes dos blocos deste desenho.
     São parte do relatório (para o usuário levar ao time) e não contam no limite
     de perguntas por rodada do SKILL.md:
     - "Qual componente cai primeiro se o tráfego multiplicar por 10x em 2 minutos: <bloco> ou <bloco>?"
     - "Onde está o lock ou a idempotência se <webhook/evento> chegar duplicado?"
     - "Qual o tempo real de restore de um backup corrompido de <banco>, não só o failover da réplica?"
     - "Quanto disso custa parado, e quanto em egress/NAT/chamadas de API?"

Termos como SPOF, AZ, DLQ e idempotência: explique na primeira vez que aparecerem,
com uma analogia curta, a menos que o usuário já os use. Com uma mensagem curta
como "analisa essa arquitetura", o nível é desconhecido: explique.

## 7. Depois da revisão

Pergunte se o usuário quer aplicar as correções; só com o sim dele as etapas 2–5 do
SKILL.md (planejar, implementar, validar, entregar) entram em jogo. O que está no
escopo da skill você implementa com as outras referências: compose de cada servidor
e backup (`docker-compose.md`), probes, réplicas e PDB (`k8s-workloads.md`,
`k8s-operacao.md`), NetworkPolicy e RBAC (`k8s-seguranca.md`).

Fica como recomendação, sem gerar arquivos: balanceamento entre vários servidores,
VPN entre provedores, rede de cloud, NAT, WAF e IAM. Diga que a implementação fica
para a skill de IaC.
