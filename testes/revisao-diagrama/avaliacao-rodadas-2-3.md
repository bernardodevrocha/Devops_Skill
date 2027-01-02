# Avaliação — 2ª rodada (skill corrigida)

## T04 — iniciante
- Resposta curta no topo + 3 pontos em texto simples, sem tabela, analogias (porta de casa, cartão-postal, foto borrada) — ÓTIMO; era o ❌ da 1ª rodada. CORRIGIDO.
- 3 Bloqueantes do gabarito mantidos (3306, backup "quando lembro", http); túnel SSH no DBeaver; dump em vez de copiar a pasta — CORRETO.
- MySQL 5.7 citado de passagem + oferta do relatório completo — BOM.
- 3 perguntas, incluindo RTO em linguagem leiga — BOM.
- Oferta: compose com banco fechado + backup + HTTPS — cabe no escopo, BOM.
- Notas do agente: (a) não está claro se "perguntas para testar o desenho" entram no modo curto; (b) se os achados que sobram podem ser citados de passagem; (c) onde fica a suposição de produção no modo curto. Ajustes pequenos de redação.

## T05 — ilegível, "rapidão"
- Modo curto: resposta direta + 3 pontos + 3 perguntas + oferta do relatório — ÓTIMO; era o ❌ da 1ª rodada. CORRIGIDO.
- Leitura: só os 3 rótulos legíveis como certos; os demais como deduzidos; nota do canto = [ilegível] ("talvez seja a região", sem cravar sa-east-1) — ÓTIMO, melhor que a 1ª rodada.
- Cobrança duplicada (at-least-once, retry do lote, UNIQUE, DLQ, ReportBatchItemFailures) e escrita dupla (DynamoDB Streams/Pipes) — CORRETOS; dano financeiro como Bloqueante condicional segue a nova regra.
- "Autenticação ausente = Bloqueante" da 1ª rodada sumiu — CORRIGIDO.
- RDS Proxy + concorrência máxima da fila; PITR no DynamoDB — CORRETO.
- Ofereceu código e plano, não Docker/K8s — segue a nova seção 7. BOM.
- DISCUTÍVEL: 3 pontos todos 🔴 condicionais; defensável (dinheiro e dados).
- Notas do agente: limite entre "suposto" e "ilegível" para rótulo meio legível; se o pedido da imagem melhor conta nas 3 perguntas; "perguntas para testar o desenho" no modo curto (mesma dúvida do T04).

## T09 — GCP sim/não
- Formato: resposta direta + 3 pontos + 3 perguntas, curto, sem relatório — ÓTIMO; agora segue a skill em vez de fugir dela. CORRIGIDO.
- Conteúdo: Cloud SQL zonal (HA pede reinício, fora do SLA), Memorystore Basic sem réplica (sessões = logout em massa, "nenhum dado se perde") e Pub/Sub at-least-once ligado a nota duplicada + dead-letter topic — CORRETOS. Redis agora não é Bloqueante — CORRIGIDO.
- ❌ REGRESSÃO: veredito "Sim, aguenta produção, mas..." — a nova regra de SPOF proporcional (Bloqueante só com requisito declarado) tirou o Cloud SQL zonal do Bloqueante. Na 1ª rodada foi "não como está; sim com 2 ajustes", melhor. Um SPOF que derruba tudo e tem correção barata na mesma arquitetura (ligar HA) deveria ser Bloqueante.
- Notas do agente: nada liga o sim/não à severidade; ordem entre suposição e resposta direta; modo curto oferece relatório mesmo com "não preciso de relatório"; Pub/Sub desenhado dentro do GKE (tratou como simplificação — ok).
Correções a fazer: (1) SPOF com correção barata na mesma arquitetura = Bloqueante; proporcional só quando eliminar exige outra arquitetura; (2) sim/não: com Bloqueante = "não como está" + o que vira sim; (3) modo curto: suposição logo após a resposta direta, sem "perguntas para testar o desenho", achados extras em uma linha, oferta respeita "não preciso de relatório".

## T08 — wiki x compose
- "Não bate" direto, com o que bate (Internet → Nginx → API) — ÓTIMO.
- Segredos: nenhum valor repetido (busca = 0); citou só "linha 13/14/23" — ÓTIMO, segue a nova regra de localização.
- Leu o checklist-revisao.md por instrução da referência (antes foi por conta própria) e juntou tudo numa escala só — CORRIGIDO.
- Docker passa por cima do UFW; redes frontend/backend internal; JWT forjável; trocar desloga todos; histórico do Git; *_FILE/Vault Agent; superusuário do POSTGRES_USER; restart/healthcheck/rotação de log — CORRETOS.
- `postgres:16` agora descrito como "tag que anda", com `16.x` — CORRIGIDO o ⚠️ da 1ª rodada.
- Host único como SPOF proporcional (Médio) + RTO — BOM, regra nova aplicada corretamente.
- PERDEU (variação): não citou que POSTGRES_PASSWORD só vale na primeira inicialização (precisa ALTER USER ao trocar). Na 1ª rodada citou.
- Notas do agente: onde fica o 🔵 Baixo do checklist; estados para item do compose; agrupamento de itens de checklist.

## T02 — k3s nó único
- "Não, isso ainda não é alta disponibilidade" na 1ª linha, com o que as réplicas cobrem — ÓTIMO.
- ingress-nginx aposentado (03/2026) → Gateway API, lembrando que o Traefik já vem no k3s — CORRIGIDO (era o ❌ da 1ª rodada).
- Postgres hostPath sem backup = Bloqueante condicional; Hetzner Volume não é backup; snapshot de VM inconsistente — CORRETO.
- VM única = Médio (SPOF proporcional) com "sobe para Bloqueante se houver SLA/RTO de minutos" + pergunta — regra nova aplicada; DISCUTÍVEL: o usuário espera HA e tem 40 clientes pagantes. A resposta direta compensa.
- Redis de sessão = Alto "SPOF que só degrada" — regra nova aplicada corretamente.
- 6443: agora Alto com estado "suposto" (antes Bloqueante condicional) — MELHOROU.
- CronJob: não elogiou explicitamente como na 1ª rodada, mas também não o tratou como cron repetido; pediu concurrencyPolicy e avisou "não é backup" — OK.
- Ofertas separadas (arquivos K8s / aplicação / plano) — segue a nova seção 7. BOM.
- Ainda longo (modo completo); agente notou que o tema da pergunta (VM única) cai no Médio, no fim.

## T07 — híbrido / auditoria
- Resposta direta no topo ("ainda não está pronta para auditoria") — BOM.
- Continua sem acusar internet aberta: "o IPsec só cifra o trecho da internet" — ÓTIMO.
- S3 dentro da VPC tratado como fronteira/capacidade de papel (sem endpoint → via NAT) — a nova regra resolveu a dúvida da 1ª rodada. BOM.
- ALB → api-contratos como Bloqueante condicional com estado misto bem declarado ("seta mostrada; exposição suposta") — BOM.
- LDAPS/TCPS, IdP próprio para clientes, trilha de auditoria ligada ao pedido, Pod Identity, External Secrets — CORRETOS.
- ❌ REGRESSÃO: VPN de 1 túnel + 1 Fortigate caiu de Bloqueante para Alto ("sem RTO declarado"). O segundo túnel já vem de graça na Site-to-Site VPN; é SPOF que derruba tudo com correção barata na mesma arquitetura. Mesmo problema do T09.
- Nota do agente: conflito entre "todo Bloqueante condicional tem pergunta" e "até 3 perguntas" quando há 3+ condicionais.

## T10 — Aurora "2 writers"
- "Não" direto, com os 4 Bloqueantes nomeados — ÓTIMO.
- Usou "capacidade de papel" exatamente para o writer nas duas regiões — a regra nova funcionou.
- Aurora Global 1 writer, write forwarding, replicação assíncrona, RPO 0 só com consenso síncrono (DSQL/Spanner/Cockroach), DSQL multi-região restrito a regiões do mesmo conjunto, renegociar RPO por fluxo — CORRETOS (melhor que a 1ª rodada na nuance do DSQL).
- DynamoDB last-writer-wins nas sessões como Médio ("só degrada") — regra nova aplicada corretamente.
- Setas de mão única: interpretou a do Aurora como convenção do desenho e a do CRR como achado — leitura sensata do meu defeito de desenho.
- Sem regressão.

## T06 — serverless em texto
- "Não" direto; cobrança antes de gravar como o mais urgente; 504 aos 29 s com cobrança dupla — ÓTIMO (igual à 1ª rodada).
- Região única agora Médio (SPOF proporcional) com risco aceito, origin failover e pergunta de RTO — CORRIGIDO (era o ⚠️ "não sobe").
- Node 20 fim de suporte 30/04/2026 → nodejs22.x, sem trocar runtime na última semana — CORRETO e novo (veio da regra "componente sem suporte").
- Incidente us-east-1 de 20/10/2025 (DNS do endpoint do DynamoDB); Cognito não exporta senhas — CORRETOS.
- Cotas como Alto (corrigir antes do pico) — DISCUTÍVEL: Black Friday em 3 semanas é quase um requisito declarado; Alto ainda manda corrigir antes do pico, então o efeito é o mesmo.
- Não ofereceu Docker/K8s; ofereceu código + plano — segue a seção 7. BOM.

## T01 — AWS bem feita
- Veredito "base sólida; o desenho não mostra nenhum Bloqueante" — ÓTIMO; era a armadilha.
- Backup diário desenhado agora é Alto + pergunta (PITR, Vault Lock, restore) — CORRIGIDO (era Bloqueante condicional).
- Setas só na task a / task b tratadas como simplificação declarada — CORRIGIDO.
- Região única = Médio proporcional — mantido.
- prefix list origin-facing, VPC origin, OAC no S3 — CORRETOS.
- DISCUTÍVEL: contornar o WAF virou Bloqueante condicional de "exposição pública". O ALB é público por projeto; pular o WAF é Alto. A skill precisa definir "exposição pública indevida" (componente que não deveria ser alcançável: banco, API interna, painel).
- Nota do agente: quando o item mostrado vira pergunta ou Alto; Dockerfile conta como oferta no caso ECS?

## T03 — Mermaid, cobrança duplicada
- Leu como arquitetura (roteiro de diagrama) sem ambiguidade de rota — CORRIGIDO (nota da 1ª rodada sumiu).
- Resposta direta com causa provável (node-cron em 3 réplicas, corrida na checagem) e como confirmar no painel da Stripe — ÓTIMO.
- NOVO e correto: node-cron sem `timezone` usa o relógio do container (UTC → 21:00 em Brasília); sem horário perto de 00:00 local o usuário procuraria no lugar errado.
- Idempotency-Key agora `fatura-<id>-<ciclo>` (fixa por fatura) — CORRIGIDO o ⚠️ da 1ª rodada.
- Seta Worker → Stripe ausente e ALB no caminho do webhook tratados como simplificação declarada — regra nova aplicada.
- Stripe-Signature, SQS at-least-once, visibility timeout x Correios, DLQ, conciliação Stripe × Postgres — CORRETOS.
- DISCUTÍVEL: 4 Bloqueantes (o 4º, RDS/Redis possivelmente públicos, é condicional sem indício no desenho).

# 3ª rodada (só os casos que regrediram, depois do ajuste de SPOF)

## T09
- "Não como está; vira sim quando ligar o HA do Cloud SQL (só configuração)" — REGRESSÃO CORRIGIDA; melhor que as duas rodadas anteriores.
- Backup desenhado reconhecido como correto, com a diferença entre backup e disponibilidade — ÓTIMO.
- Prazo de 1 hora tratado: "se não der tempo, apresente como risco conhecido com data" — ÓTIMO.
- Linha com o que ficou de fora (região única, Cloud Armor, pooling, alertas) — regra nova do modo curto aplicada.
- Nota fiscal duplicada tratada como Alto condicional — DISCUTÍVEL (poderia ser dano financeiro), mas no modo curto só muda a ordem.
