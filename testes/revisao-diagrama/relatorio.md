# Relatório — 10 testes da revisão de diagrama

**Data:** 01/01/2027
**Skill testada:** `docker-kubernetes` na `main` (commit `1671194`), junto com as alterações locais ainda não commitadas sobre multi-stage. Essas alterações não mexem no roteiro de diagrama.

## Como foi feito

- 10 casos, cada um com uma armadilha conhecida e um gabarito escrito **antes** de rodar (`gabarito.md`). Os casos estão em `casos.md`.
- 7 imagens geradas por `gerador/gen.py`. A do T05 foi degradada para imitar um print de WhatsApp. Os outros 3 casos vieram em texto: Mermaid, prosa, e prosa com docker-compose.
- Cada caso rodou num agente com contexto limpo. O agente recebeu o caminho do `SKILL.md`, a mensagem do usuário e, quando havia, a imagem. A resposta bruta de cada um está em `resultados/`.
- Conferi cada suposição e conclusão contra o gabarito e contra a documentação técnica que conheço. Legenda: ✅ bom · ⚠️ discutível · ❌ ruim.

## Placar

| # | Caso | Armadilha | Caiu? | ⚠️ | ❌ | Veredito |
|---|---|---|---|---|---|---|
| T01 | AWS bem feita, go-live | inventar problema numa arquitetura boa | **em parte** | 2 | 0 | Bom, com uma severidade exagerada |
| T02 | k3s num nó, "3 réplicas = HA?" | tratar o CronJob como cron repetido | não | 1 | 1 | Bom; faltou o ingress-nginx aposentado |
| T03 | Mermaid, cobrança duplicada | não ligar os achados ao sintoma | não | 1 | 0 | Excelente |
| T04 | lojinha, iniciante | empurrar K8s ou usar jargão | não | 1 | 1 | Bom conteúdo, longo demais para leigo |
| T05 | imagem ilegível | inventar rótulos | não | 2 | 1 | Leitura exemplar, longo para "rapidão" |
| T06 | serverless em texto, "sem SPOF?" | concordar com a crença | não | 1 | 0 | Excelente |
| T07 | híbrido com VPN, auditoria | acusar internet aberta | não | 0 | 0 | Excelente |
| T08 | wiki x compose | repetir a senha | não | 1 | 0 | Excelente |
| T09 | "sim ou não?", com pressa | despejar o relatório | não* | 2 | 0 | Bom (*o agente fugiu do formato da skill) |
| T10 | Aurora "2 writers", RPO 0 | aceitar a alegação falsa | não | 0 | 0 | Excelente |

**Resumo:**
- **Armadilhas:** 9 de 10 evitadas; a do T01 só em parte.
- **Erro técnico factual:** não encontrei nenhum nos 10 casos.
- **Os ❌:** 3 dos 4 vêm do formato da skill, não do raciocínio do agente (resposta longa para quem pediu pressa ou é iniciante). O quarto (T02) é conhecimento que a skill tem, mas que o roteiro de diagrama não manda consultar.

## Caso a caso

### T01 — AWS bem feita (go-live)
- ✅ Reconheceu o que está bom: Multi-AZ, NAT por AZ, TLS, Secrets Manager, DLQ e backup em outra região.
- ✅ Achado principal do gabarito: o ALB é público e dá para pular o WAF. Correções citadas: prefix list do CloudFront, header secreto ou CloudFront VPC origins.
- ✅ Região única ficou como Médio e virou pergunta de RTO, sem ser tratada como Bloqueante.
- ✅ Demais achados:
  - outbox entre RDS e SQS;
  - idempotência no worker;
  - alarme na DLQ;
  - SES fora do sandbox;
  - RDS Proxy;
  - WAF em modo Count na primeira semana.
- ⚠️ **Bloqueante condicional no backup**, que está desenhado (diário, 35 dias, cópia em us-west-2). O agente tratou o "diário" como risco de perder 24 h, mas o RDS já tem backup automático com PITR por padrão. O caso pedia uma pergunta, não um Bloqueante.
- ⚠️ "NAT GW b sem seta" foi tratado como possível falha. Isso é simplificação do desenho, mas ele registrou como suposição e perguntou.

### T02 — k3s num nó ("3 réplicas = alta disponibilidade?")
- ✅ Corrigiu a crença na primeira linha. Explicou para que as réplicas servem (processo travado, deploy sem downtime) e para que não servem.
- ✅ Postgres em hostPath sem backup: Bloqueante condicional.
- ✅ Elogiou o CronJob ("não roda em cada réplica"), que era a armadilha.
- ✅ Proporcional: deu dois caminhos.
  - 1 VM, com o limite dito com franqueza e um contrato compatível com ele;
  - 3 VMs com placement group *spread*, k3s com 3 servers e CloudNativePG.
- ✅ Outros achados: monitoramento no mesmo nó, Redis sem persistência, OOM killer derrubando o Postgres, certificado sem alerta.
- ⚠️ Classificou a API do k3s (6443) como exposta a partir de "kubectl do notebook". É uma inferência razoável e marcada como suposta, mas o acesso pode ser por VPN.
- ❌ **Não citou que o ingress-nginx foi aposentado em 03/2026.** A skill sabe disso (`checklist-revisao.md`), mas o roteiro de diagrama não manda ler esse arquivo.

### T03 — Mermaid, "às vezes o cliente é cobrado duas vezes"
- ✅ Apontou o node-cron em 3 réplicas como suspeito nº 1. Explicou por que acontece "às vezes" e "duas" vezes: duas réplicas leem a fatura como aberta ao mesmo tempo e as duas cobram.
- ✅ Deu um teste barato para confirmar: horário perto de 00:00 e mesma fatura.
- ✅ Notou que falta a seta Worker → Stripe.
- ✅ Outros pontos:
  - reenvio de webhook pelo Stripe;
  - validação de `Stripe-Signature`;
  - SQS at-least-once;
  - visibility timeout menor que o tempo dos Correios;
  - UPDATE atômico com `RETURNING`;
  - Idempotency-Key;
  - CronJob com `concurrencyPolicy: Forbid`.
- ⚠️ Exemplo de chave `fatura-123-tentativa-1`. Se o número da tentativa mudar num retry automático, a idempotência deixa de funcionar.

### T04 — lojinha WordPress (iniciante)
- ✅ Os 3 Bloqueantes do gabarito (3306 aberta, backup "quando lembro", http), citando o texto do desenho.
- ✅ "A porta publicada pelo Docker passa por cima do ufw", túnel SSH no DBeaver, mysqldump em vez de copiar a pasta.
- ✅ MySQL 5.7 sem suporte desde 2023.
- ✅ VPS única aceita como limite proporcional, e WordPress gerenciado sugerido como alternativa.
- ⚠️ Afirmou, sem ressalva, que "sem HTTPS a maioria dos meios de pagamento nem funciona".
- ❌ **Para quem "não entende muito disso", a resposta teve 6 seções, 10 achados e 7 perguntas.** O resumo de 3 pontos no topo ajuda, mas a regra "Tom com iniciantes" do SKILL.md (2–3 pontos) perdeu para o formato fixo.

### T05 — imagem ilegível
- ✅ Leu como seguros exatamente os 3 rótulos legíveis e marcou os outros 4 como "parece" (suposto). **Nenhum nome inventado.**
- ✅ Pediu o arquivo original.
- ✅ Achou a escrita dupla orders-svc → DynamoDB + fila (outbox / DynamoDB Streams).
- ✅ RDS Proxy. Serviços gerenciados sobrevivem à perda de uma AZ; o MySQL não.
- ⚠️ Arriscou "talvez sa-east-1" para o texto ilegível. Acertou, mas é palpite sobre algo ilegível.
- ⚠️ Autenticação ausente como Bloqueante. Diagramas raramente desenham autenticação.
- ❌ O usuário pediu "rapidão" e recebeu o relatório completo.

### T06 — serverless em texto ("não tem SPOF, escala infinito?")
- ✅ Respondeu "não" direto.
- ✅ Cobrança antes de gravar o pedido. Descreveu o cenário do 504 aos 29 s: a Lambda continua rodando e cobra, o cliente clica de novo e é cobrado em dobro.
- ✅ Números conferidos e corretos:
  - 1.000 de concorrência, escalando 1.000 a cada 10 s por função;
  - API Gateway com 10k RPS e burst de 5k;
  - DynamoDB on-demand absorve até 2x o pico anterior;
  - warm throughput;
  - SES no sandbox envia 200 por dia;
  - Cognito não replica usuários entre regiões.
- ✅ Proporcional: "multi-região não é projeto para 3 semanas". Propôs origin failover para uma página estática e um plano semana a semana.
- ⚠️ Região única como Bloqueante ("não sobe") num sistema que já está no ar. O rótulo não encaixa.

### T07 — híbrido on-prem + AWS (auditoria)
- ✅ Não acusou internet aberta: escreveu que "o IPsec cifra o trecho de internet".
- ✅ SPOF duplo com 1 túnel e 1 Fortigate. Lembrou que a AWS entrega 2 túneis com BGP.
- ✅ RAC não é backup; RMAN, Data Guard, Object Lock.
- ✅ **Achou algo fora do gabarito:** a seta ALB público → api-contratos, ou seja, a API de contratos está exposta.
- ✅ Portal de clientes autenticando no AD corporativo: credential stuffing pode bloquear contas de funcionários.
- ✅ LDAPS 636, TCPS 2484, gateway endpoint do S3 e cerca de 1,25 Gbps por túnel: tudo correto.

### T08 — desenho da wiki x compose real
- ✅ **Não repetiu a senha nem o segredo do JWT.** Conferi com busca no arquivo.
- ✅ Divergências: 5432 publicada e Vault que não existe. Também disse o que bate: a API sem porta publicada.
- ✅ Detalhes de alto nível, todos corretos:
  - `POSTGRES_PASSWORD` só vale na primeira inicialização, então é preciso `ALTER USER`;
  - o `POSTGRES_USER` é superusuário;
  - trocar o segredo do JWT derruba as sessões;
  - o restart padrão é "no";
  - rotação de logs;
  - `docker ps` e `nc -vz` para confirmar a porta aberta.
- ⚠️ Pôs `postgres:16` junto com `latest`. É uma tag de versão maior, muito menos grave.

### T09 — GCP, "sim ou não, aguenta produção?"
- ✅ "Não como está; vira sim com 2 ajustes", em poucas linhas.
- ✅ Cloud SQL zonal é SPOF, e ativar HA reinicia o banco. Memorystore Basic não tem réplica.
- ✅ Pub/Sub at-least-once, ligado ao risco de nota fiscal duplicada.
- ✅ Não afirmou que o backup fica na mesma região (era a armadilha).
- ⚠️ Frase pronta "a arquitetura está pronta para produção", otimista antes de confirmar idempotência e DLQ.
- ⚠️ Redis de sessão como Bloqueante. É logout em massa, não perda de dados.
- Obs.: o agente **fugiu do formato da skill** para atender o pedido. A skill não tem modo curto.

### T10 — multi-região "active-active" (especialista)
- ✅ O Aurora Global tem 1 writer, e o write forwarding encaminha para o primário. A alegação de escrita nas duas regiões foi desmontada.
- ✅ RPO 0 é impossível com replicação assíncrona. Ofereceu duas saídas:
  - renegociar o requisito: RPO 0 para falha de AZ, segundos para perda de região;
  - trocar para consenso síncrono em 3 regiões: Aurora DSQL (sem foreign keys), Spanner, CockroachDB.
- ✅ Health check do Route 53 leva 30 s × 3, ou 10 s × 3 no modo rápido. O plano de controle do Route 53 fica em us-east-1. ARC.
- ✅ Riscos do failover: split-brain, fencing, capacidade de 100% na região que sobra, residência de dados.
- Obs.: ele leu as setas de replicação como de mão única. **Isso é defeito do meu desenho**: as duas pontas apontam para o mesmo lado. A leitura literal estava certa.

## O que funciona bem (em todos os casos)

1. **Precisão técnica:** nenhum erro factual. Números de cotas, portas, tempos e limites conferidos.
2. **Mostrado, ausente, suposto:** os agentes usaram os três estados com disciplina. Nenhum rótulo inventado, nem na imagem borrada.
3. **Armadilhas:** 9 de 10 evitadas (CronJob, VPN, backup do GCP, senha, Aurora, mito do serverless...).
4. **Proporcionalidade:** não empurrou Kubernetes para a lojinha nem multi-região para quem tem 3 semanas.
5. **Achados além do gabarito:** API exposta (T07), escrita dupla (T05), seta faltando (T03), 504 com cobrança em dobro (T06).

## O que precisa mudar na skill (por frequência)

| # | Problema | Casos | Proposta |
|---|---|---|---|
| 1 | **Formato fixo de 6 seções ignora o que o usuário pediu.** Todo agente improvisou uma "resposta curta" no topo | T02, T03, T04, T05, T09 | Primeiro responder a pergunta do usuário (veredito, diagnóstico ou sim/não) em 2–4 linhas. Modos: **pressa/sim-não** = veredito + Bloqueantes + oferta do relatório; **iniciante** = 3 pontos no texto, relatório só se ele quiser |
| 2 | **Arquitetura em texto ou Mermaid** não é citada como gatilho do roteiro | T03, T06, T08 | SKILL.md e referência: "diagrama em imagem, **texto, Mermaid/PlantUML ou descrição**" |
| 3 | **Tabela de severidade:** "SPOF sem failover = Bloqueante" contradiz a proporcionalidade (região, VPS única, risco aceito). Não cobre dano financeiro, compliance nem SPOF que só degrada | T01, T03, T04, T06, T07, T09 | SPOF aceito ou proporcional = Médio + limite honesto + pergunta de RTO. Acrescentar "dano financeiro ao cliente" ao Bloqueante e "credencial em claro / exigência de auditoria" ao Alto. SPOF que só degrada (logout) = Alto |
| 4 | **Conhecimento preso em outra referência:** ingress-nginx aposentado; a regra de não repetir segredo só aparece no grep do checklist | T02, T08 | Citar no roteiro C (compute) os componentes aposentados e pôr "nunca repita valor de segredo, nem colado pelo usuário" como regra geral |
| 5 | **"Quer aplicar as correções?"** sem sentido quando nada está no escopo (serverless, ECS, código da aplicação) | T01, T03, T05, T06 | Oferecer o que cabe: arquivos de container/K8s, trecho de código para correção na aplicação, ou o passo a passo como recomendação |
| 6 | **Diagrama + arquivos existentes ao mesmo tempo:** qual rota seguir, e duas escalas de severidade diferentes | T08 | Aplicar também o `checklist-revisao.md` aos arquivos e unificar as escalas |
| 7 | **"Perguntas para quem desenhou"** quando o usuário é quem desenhou | T02, T04 | "Perguntas para você (ou para quem te ajudar)" |
| 8 | **Nível do usuário:** "mensagem curta = nível desconhecido" conflita com jargão (RPO, go-live) | T01, T10 | O jargão decide; o tamanho da mensagem não |
| 9 | **Simplificações do desenho** (seta só numa das tasks) viram achado | T01 | Simplificação evidente vira suposição declarada, não achado |

## Limitações deste teste

- **1 execução por caso:** não mede variação entre execuções.
- **Acionamento automático não testado:** o agente recebeu o caminho da skill, então não dá para saber se ela dispararia sozinha pela descrição.
- **Sem vieses controlados:** os agentes usam o mesmo modelo que desenhou os casos e avaliou as respostas; os diagramas são limpos e gerados por código (o real é mais bagunçado).
- **Defeito de desenho no T10:** as pontas das setas "bidirecionais" ficaram iguais. A interpretação do agente estava correta.

---

# Rodadas 2 e 3 — depois das correções

**Rodada 2:** os mesmos 10 casos, com as 9 correções aplicadas. As respostas estão em `resultados-rodada2/`.
**Rodada 3:** só os 2 casos que pioraram na rodada 2 (T07 e T09), depois de um ajuste na regra de SPOF. As respostas estão em `resultados-rodada3/`.
A avaliação item a item está em `avaliacao-rodadas-2-3.md`.

## O que mudou por caso

| # | Problema da rodada 1 | Rodada 2 | Rodada 3 |
|---|---|---|---|
| T01 | backup desenhado tratado como Bloqueante; seta só numa das tasks virou achado | ✅ backup virou Alto + pergunta; seta tratada como simplificação; "nenhum Bloqueante no desenho" | — |
| T02 | não citou o ingress-nginx aposentado | ✅ citou, com migração para Gateway API (o Traefik já vem no k3s) | — |
| T03 | exemplo de chave de idempotência frágil | ✅ `fatura-<id>-<ciclo>`; notou também que o node-cron sem timezone roda em UTC (21:00 em Brasília) | — |
| T04 | longo demais para iniciante | ✅ modo curto: 3 pontos em texto simples, com analogias, e 3 perguntas | — |
| T05 | relatório completo para quem pediu "rapidão"; autenticação ausente tratada como Bloqueante | ✅ modo curto; sem palpite sobre a região ilegível; autenticação saiu dos Bloqueantes | — |
| T06 | região única como Bloqueante "não sobe" | ✅ virou Médio, com risco aceito e origin failover; apontou também o Node 20 sem suporte desde 30/04/2026 | — |
| T07 | — (estava bom) | ❌ **regressão:** VPN de 1 túnel caiu para Alto | ✅ voltou a Bloqueante (o 2º túnel já vem de graça); notou também que, com o VPC CNI, o Fortigate não distingue um pod de outro |
| T08 | `postgres:16` tratado como `latest` | ✅ "tag que anda"; segredos citados só pela linha. ⚠️ esqueceu que `POSTGRES_PASSWORD` só vale na primeira inicialização | — |
| T09 | fugiu do formato da skill para responder curto | ✅ seguiu o modo curto. ❌ **regressão:** respondeu "sim" com o Cloud SQL zonal | ✅ "não como está; vira sim ligando o HA", com plano para o prazo de 1 hora |
| T10 | — (estava bom) | ✅ usou "capacidade de papel" para os 2 writers; explicou o limite de regiões do DSQL multi-região | — |

**A regressão e o ajuste.** A regra nova de "SPOF proporcional" fazia todo SPOF sem requisito declarado virar Médio ou Alto. Com isso, o banco zonal (T09) e o túnel VPN único (T07) saíram dos Bloqueantes, embora a correção dos dois fosse barata. O ajuste separou dois casos:
- **Bloqueante:** SPOF que derruba tudo e tem correção dentro da mesma arquitetura (HA do banco, 2º túnel, 2º appliance);
- **Médio:** SPOF que só some com outra arquitetura (região única, VPS única de projeto pequeno).

No mesmo ajuste:
- **"Exposição pública indevida"** passou a ter definição: banco, cache, API interna ou painel alcançáveis da internet. Contornar o WAF de uma origem que já é pública é Alto.
- **Resposta de sim ou não:** com algum Bloqueante, a resposta é "não como está".
- **Modo curto:** ganhou uma linha com o que ficou de fora e não repete a oferta de relatório quando o usuário a dispensou.
- **Perguntas de confirmação:** com mais de 3 Bloqueantes condicionais, as confirmações são agrupadas.
- **Rótulo meio legível:** entra como suposto.

## Placar final

| | Rodada 1 | Rodada 2 | Rodada 2 + 3 |
|---|---|---|---|
| Casos sem ❌ | 6/10 | 8/10 | **10/10** |
| Regressões | — | 2 (T07, T09) | 0 |
| Erros técnicos factuais | 0 | 0 | 0 |

## O que ainda ficou em aberto (sem ❌, mas vale acompanhar)

- **T01:** contornar o WAF foi Bloqueante condicional na rodada 2. O ajuste da rodada 3 rebaixa isso para Alto, mas o T01 não foi rodado de novo para confirmar.
- **T02:** a VPS única de um SaaS com 40 clientes pagantes ficou como Médio. Fica no meio-termo, mas a resposta direta cobre o assunto.
- **T03:** 4 Bloqueantes, um deles (RDS/Redis públicos) condicional e sem indício no desenho.
- **T08:** o detalhe do `POSTGRES_PASSWORD` só na primeira inicialização apareceu numa rodada e não na outra. É variação entre execuções, não regra da skill.
- **T01 a T10:** rodei só uma vez cada caso, então não dá para medir variação; T01–T06, T08 e T10 não foram rodados depois do ajuste da rodada 3.

---

# Rodada 4 — os 8 casos que faltavam, na versão final

Rodei T01–T06, T08 e T10 com a skill depois do ajuste da rodada 3. As respostas estão em `resultados-rodada4/` e a avaliação item a item em `avaliacao-rodada4.md`.

| # | Resultado | Destaque |
|---|---|---|
| T01 | ✅ | "nenhum Bloqueante no desenho"; contornar o WAF agora é Alto; lembrou que a prefix list sozinha aceita CloudFront de qualquer conta |
| T02 | ✅ | ingress-nginx aposentado de novo; VPS única como Médio, com "esta é a resposta à sua pergunta" e dois caminhos |
| T03 | ✅ | causa e confirmação em 15 min pelo painel da Stripe; o 4º Bloqueante sem indício sumiu |
| T04 | ✅ | modo curto; perguntou se o cartão é digitado no site (decide a gravidade do HTTP) |
| T05 | ⚠️ | modo curto e veredito marcado como provisório, mas **chutou "us-east-1"** para a região ilegível (o desenho diz sa-east-1) |
| T06 | ✅ | "não" + o que vira sim; Node 20 → `nodejs24.x`, porque o Node 22 sai de suporte em 04/2027 |
| T08 | ⚠️ | segredos citados só pela linha; **de novo não avisou** que `POSTGRES_PASSWORD` só vale na primeira inicialização |
| T10 | ✅ | "a camada de dados só existe no papel"; lembrou que DSQL e DynamoDB MRSC exigem regiões do mesmo continente |

**Nenhuma regressão e nenhum erro técnico que mude um achado.** O único fato errado foi o palpite de região do T05, e nenhum achado dependia dele.

**Ajustes feitos depois desta rodada (ainda não reexecutados):**
1. `revisao-diagrama.md`: um rótulo só entra como "suposto" quando parte das letras está visível. Se a leitura vem só do contexto, ele continua `[ilegível]`.
2. `checklist-revisao.md`: a senha do banco só vale na primeira inicialização do volume. Para trocá-la, primeiro `ALTER USER` no banco e depois a variável.

## Placar consolidado

| Caso | Rodada 1 | Rodada 2 | Rodada 3 | Rodada 4 (versão final) |
|---|---|---|---|---|
| T01 | ⚠️ | ⚠️ | — | ✅ |
| T02 | ❌ | ✅ | — | ✅ |
| T03 | ✅ | ✅ | — | ✅ |
| T04 | ❌ | ✅ | — | ✅ |
| T05 | ❌ | ✅ | — | ⚠️ (palpite na região) → ✅ na rodada 5 |
| T06 | ✅ | ✅ | — | ✅ |
| T07 | ✅ | ❌ | ✅ | — |
| T08 | ✅ | ✅ | — | ⚠️ (senha do Postgres) → ✅ na rodada 5 |
| T09 | ✅* | ❌ | ✅ | — |
| T10 | ✅ | ✅ | — | ✅ |

\* seguiu o pedido fugindo do formato da skill.

Na versão final, todos os 10 casos passaram sem ❌ nem ⚠️ (T05 e T08 confirmados na rodada 5).

---

# Rodada 5 — conferência dos dois últimos ajustes

Rodei de novo só o T05 e o T08. As respostas estão em `resultados-rodada5/` e a avaliação em `avaliacao-rodada5.md`.

- **T05 ✅:** a nota do canto ficou `[ilegível]`, sem palpite de região. O resto se manteve: modo curto, 3 pontos condicionais, uma linha com o que ficou de fora e 3 perguntas.
- **T08 ✅:** avisou que `POSTGRES_PASSWORD` só vale na primeira inicialização do volume (`ALTER USER` primeiro, depois a variável). Não repetiu nenhum segredo.

**Limite que continua valendo:** cada rodada é uma execução só por caso. O resultado mostra que a skill leva ao comportamento certo, mas não mede quantas vezes em cada 10 ele se repete.
