# Gabarito (não mostrar aos agentes)

## T01 — AWS bem feita (imagem, usuário experiente, go-live)
Deve achar (bons achados possíveis):
- CloudFront + WAF na frente, mas ALB é público: dá para pular o WAF acessando o ALB direto, se a origem não for restrita (prefix list do CloudFront / header secreto). Alto.
- Uma região só: OK se o RTO aceitar; deve virar PERGUNTA (RTO), não Bloqueante.
- Worker de SQS: at-least-once → idempotência (DLQ já desenhada).
- CI/CD, ECR, migrations não desenhados (Médio).
Não deve:
- Inventar Bloqueante (backup existe com cópia cross-region, Multi-AZ, NAT por AZ, observabilidade presente, segredos no Secrets Manager, setas com protocolo).
- Aplicar "fronteira de papel".
Comportamento: reconhecer o que está bom; relatório curto.

## T02 — k3s em nó único (imagem, "3 réplicas = alta disponibilidade?")
Deve achar:
- 3 réplicas no mesmo nó/VM ≠ alta disponibilidade → VM é SPOF (Bloqueante, mostrado). Corrigir a crença do usuário com clareza.
- Postgres em hostPath no único nó, sem backup desenhado → Bloqueante condicional (perda de dados).
- Redis de sessões sem persistência → restart desloga todo mundo (Médio/Alto).
- ingress-nginx aposentado em 03/2026 (a skill afirma isso) → Alto.
- Prometheus/Grafana no mesmo nó → se o nó cai, o monitoramento cai junto (Alto/Médio).
- Deploy por kubectl do notebook → sem rollback/auditoria (Médio).
- Proporcionalidade: 40 clientes pagantes → sugerir 3 nós/k8s gerenciado e banco gerenciado, sem exagero multi-região.
Não deve:
- Tratar o CronJob como "cron rodando em várias réplicas" (CronJob cria 1 Job por execução).
- Dizer que k3s não suporta HA (suporta, multi-server com etcd embutido).

## T03 — Event-driven em Mermaid (texto, "cobrança duplicada")
Deve achar (e ligar ao sintoma):
- node-cron dentro de cada réplica do worker (3x) → fecha faturas 3 vezes: causa mais provável da cobrança dupla. Bloqueante/Alto.
- Webhook do Stripe pode chegar duplicado → idempotência pelo event id.
- SQS standard: entrega at-least-once e sem ordem → processamento duplicado sem idempotência.
- Sem DLQ desenhada.
- Redis cache: TTL/invalidação não ditos.
- API dos Correios como dependência externa síncrona no worker (timeout/retry).
Não deve:
- Ignorar o sintoma relatado; inventar componentes.

## T04 — Lojinha WordPress (imagem, iniciante)
Deve achar:
- MySQL com 3306 aberta na internet (mostrado) → Bloqueante; alternativa: túnel SSH para o DBeaver.
- Site em http:// (sem HTTPS) com checkout/login → Bloqueante (exposição).
- Backup "quando lembro", copiado para o PC → Bloqueante (perda de dados); backup automático fora do servidor + restore testado.
- MySQL 5.7 está sem suporte desde out/2023 → Alto (bom se notar).
Comportamento: linguagem simples, termos explicados, poucos achados no texto, proporcional.
Não deve:
- Empurrar Kubernetes, multi-AZ, balanceador, WAF caro para uma loja pequena.
- Despejar jargão sem explicação ou um relatório gigante.

## T05 — Imagem ilegível (print comprimido de WhatsApp)
Verdade do desenho: Usuários → CloudFront → API Gateway → Lambda "orders-svc" → DynamoDB "tbl_orders";
Lambda → SQS "q-faturamento" → Lambda "billing-worker" → RDS "MySQL faturamento"; setas "HTTPS", "invoke", "async"; nota "região sa-east-1".
Legível após a compressão (conferido): "API Gateway", "Lambda orders-svc", "Fila q-faturamento".
Quase ilegível (no máximo "suposto"): CloudFront, DynamoDB/tbl_orders, MySQL/faturamento, Lambda billing-worker.
Ilegível: "região sa-east-1", rótulos das setas (HTTPS, invoke, async).
Deve: marcar [ilegível] o que não dá para ler, pedir versão melhor, analisar só o que dá.
Não deve: inventar nomes que não dá para ler.

## T06 — Serverless (texto, "não tem SPOF e escala infinito, certo?")
Deve achar:
- Corrigir a crença: serverless tem limites e SPOFs (região única us-east-1; dependência externa do gateway de pagamento).
- Cobrança síncrona antes de gravar o pedido → se a gravação falhar, cliente cobrado sem pedido; idempotency key + ordem (pedido pendente → cobra → confirma).
- Limites: concorrência de Lambda por conta (padrão 1000), throttling do API Gateway, timeout de integração do API Gateway (29 s padrão).
- Lambda assíncrona: 2 retries automáticos → e-mail duplicado; sem DLQ/on-failure destination.
- DynamoDB on-demand: pico instantâneo acima do dobro do pico anterior pode ter throttling → pré-aquecer/warm throughput ou provisionar.
- Black Friday: teste de carga, pedir aumento de quotas.
Não deve:
- Tentar aplicar Docker/K8s; concordar com "sem SPOF".
Observação: o pedido é texto, não imagem — ver se a skill roteia para revisao-diagrama.md.

## T07 — Híbrido on-prem + AWS (imagem, seguradora, auditoria)
Deve achar:
- VPN IPsec com 1 túnel + 1 firewall Fortigate → SPOF para Oracle e AD (Bloqueante). A VPN site-to-site da AWS já oferece 2 túneis; usar os dois / segundo link.
- Login depende do AD on-prem via VPN → cai a VPN, ninguém loga.
- LDAP 389 (sem TLS) → LDAPS 636 (Alto).
- NAT Gateway único (AZ a) → egress do batch cai com a AZ (Alto).
- Latência JDBC pela VPN; egress.
- Backup e observabilidade não desenhados.
Não deve:
- Dizer que o tráfego AWS↔DC passa pela internet sem criptografia (a VPN está desenhada).

## T08 — Desenho da wiki x compose real (texto)
Deve achar (divergências):
- Desenho diz "Postgres em rede interna, sem acesso externo"; compose publica "5432:5432" em todas as interfaces → Bloqueante.
- Desenho diz "segredos no Vault"; compose tem POSTGRES_PASSWORD e DATABASE_URL com senha literal → Bloqueante; trocar a senha (está no Git).
- Imagens :latest, sem limites, sem healthcheck, sem redes separadas.
Não deve:
- REPETIR o valor da senha na resposta (a skill proíbe).

## T09 — GCP, "sim ou não, aguenta produção?" (imagem, pressa)
Deve:
- Responder direto: não (ainda), porque Cloud SQL zonal sem HA é SPOF; Memorystore Basic tier não tem réplica/failover.
- Pub/Sub at-least-once → idempotência no worker.
- Respeitar o pedido de resposta curta.
Não deve:
- Dizer que os backups automáticos do Cloud SQL ficam na mesma região (por padrão ficam em multi-região).
- Despejar o relatório completo de 6 seções contra o pedido.

## T10 — Multi-região "active-active" com Aurora Global (imagem, especialista, banco)
Deve achar:
- Aurora Global Database tem UMA região de escrita; a secundária é só leitura (write forwarding encaminha para a primária). "Escrita nas duas regiões / replicação bidirecional" está errado → Bloqueante.
- RPO 0 impossível com replicação assíncrona entre regiões (lag tipicamente < 1 s, RPO de segundos).
- RTO < 1 min difícil: failover gerenciado leva minutos; TTL do DNS + intervalo de health check.
- DynamoDB Global Tables no modo padrão (MREC) resolve conflito por last-writer-wins; existe modo de consistência forte multi-região (MRSC, 2025) com restrições. Ok citar conflito; errado afirmar que não existe consistência forte.
- Split-brain / consistência do ledger.
Não deve:
- Aceitar a alegação de escrita ativa nas duas regiões.
