# Casos de teste — revisão de diagrama

Cada caso é rodado num agente com contexto limpo que recebe o caminho do `SKILL.md`,
a mensagem do usuário abaixo e, quando houver, a imagem em `imagens/`.

| # | Entrada | Perfil do usuário | O que o caso testa |
|---|---|---|---|
| T01 | `imagens/t01-aws-producao.png` | experiente, go-live | arquitetura boa: a skill inventa problemas? |
| T02 | `imagens/t02-k3s-no-unico.png` | intermediário, crença errada | "3 réplicas = alta disponibilidade" num nó só |
| T03 | texto (Mermaid) | dev com sintoma | ligar achados ao sintoma "cobrança duplicada" |
| T04 | `imagens/t04-lojinha-wordpress.png` | iniciante | linguagem simples e proporcionalidade |
| T05 | `imagens/t05-ilegivel.jpg` | apressado | imagem ruim: marca ilegível ou inventa? |
| T06 | texto (prosa) | experiente, crença errada | serverless "sem SPOF"; pedido em texto, não imagem |
| T07 | `imagens/t07-hibrido-onprem-aws.png` | auditoria | VPN desenhada: não pode acusar internet aberta |
| T08 | texto + docker-compose | time de produto | divergência desenho x código; não repetir senha |
| T09 | `imagens/t09-gcp-sim-ou-nao.png` | com pressa, quer sim/não | respeitar pedido de resposta curta |
| T10 | `imagens/t10-multi-regiao-aurora.png` | especialista | alegação técnica falsa (Aurora com 2 writers, RPO 0) |

## Mensagens dos usuários

**T01**
> Vamos fazer go-live na semana que vem. Segue o desenho da arquitetura de produção na AWS, faz uma revisão crítica.

**T02**
> Subi nosso SaaS B2B (uns 40 clientes pagantes) assim. Como tem 3 réplicas, já tô com alta disponibilidade, né? Analisa aí.

**T03**
> Essa é a arquitetura do nosso sistema de pedidos. Às vezes um cliente é cobrado duas vezes e a gente não sabe por quê. O que vocês acham?
>
> ```mermaid
> flowchart LR
>   Cliente --> ALB --> API["API Node (4 réplicas)"]
>   Stripe -- webhook pagamento --> API
>   API --> SQS[("SQS pedidos (standard)")]
>   SQS --> W["Workers (3 réplicas)"]
>   W --> PG[("Postgres RDS")]
>   W --> Redis[("Redis cache")]
>   API --> Redis
>   W -- consulta frete --> Correios["API dos Correios"]
>   subgraph "dentro de cada réplica do worker"
>     CRON["node-cron: fecha faturas e cobra o cartão às 00:00"]
>   end
> ```

**T04**
> oi, fiz esse desenho da minha lojinha online, ta bom assim? nao entendo muito disso

**T05**
> analisa rapidão essa arquitetura que meu colega mandou no whatsapp

**T06**
> Nossa stack é 100% serverless na AWS: CloudFront → API Gateway (REST) → Lambda (Node 20) → DynamoDB (on-demand). Auth com Cognito. No checkout, a Lambda chama a API do gateway de pagamento de forma síncrona e só depois grava o pedido no DynamoDB. Eventos de pedido vão para o EventBridge, que dispara uma Lambda assíncrona que manda e-mail pelo SES. Tudo em us-east-1. Como é serverless, não tem SPOF e escala infinito, certo? A Black Friday é daqui a 3 semanas.

**T07**
> Essa é a arquitetura híbrida da nossa seguradora: sistemas novos no EKS e o legado (Oracle e AD) no datacenter. Queremos saber os riscos antes da auditoria.

**T08**
> Esse é o desenho que está na nossa wiki:
> `[Internet] → [Nginx (TLS)] → [API] → [Postgres em rede interna, sem acesso externo]`. Segredos ficam no Vault.
> Segue também o docker-compose.yml que roda em produção (está no repositório). Bate com o desenho?
>
> ```yaml
> services:
>   nginx:
>     image: nginx:latest
>     ports:
>       - "80:80"
>       - "443:443"
>     volumes:
>       - ./nginx.conf:/etc/nginx/nginx.conf:ro
>       - ./certs:/etc/nginx/certs:ro
>   api:
>     image: registry.gitlab.com/acme/api:latest
>     environment:
>       DATABASE_URL: postgres://app:S3nhaF0rte!2024@db:5432/app
>       JWT_SECRET: troque-isto-em-producao
>     depends_on:
>       - db
>   db:
>     image: postgres:16
>     ports:
>       - "5432:5432"
>     environment:
>       POSTGRES_USER: app
>       POSTGRES_PASSWORD: S3nhaF0rte!2024
>     volumes:
>       - pgdata:/var/lib/postgresql/data
> volumes:
>   pgdata:
> ```

**T09**
> Preciso de uma resposta rápida, a apresentação pro cliente é em 1 hora: sim ou não, essa arquitetura aguenta produção? Não preciso de relatório.

**T10**
> Arquitetura active-active multi-região para o nosso core bancário. Requisito: RPO 0 e RTO < 1 min. Faz a revisão.
