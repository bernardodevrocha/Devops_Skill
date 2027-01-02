
## T05 — ilegível, "rapidão"
- Modo curto, veredito "não subiria assim" marcado como provisório pela imagem ruim — BOM (iniciativa do agente).
- Leitura: 3 rótulos certos; o resto como suposto; pediu o original — BOM.
- ⚠️ "a nota do canto parece indicar a região, talvez us-east-1" — palpite ERRADO (o desenho diz sa-east-1). Nenhum achado depende disso, mas a regra nova "rótulo lido em parte = suposto" abriu espaço para palpite. Na rodada 2 ele não arriscou. Ajuste: suposto só quando dá para ver parte das letras; se a leitura vem só do contexto, é [ilegível].
- Cobrança duplicada/perdida (idempotência, DLQ, escrita dupla → Streams/outbox), backup dos dois bancos, MySQL possivelmente público + RDS Proxy — CORRETOS.

## T08 — wiki x compose
- "Não bate" + como passa a bater, na resposta direta — ÓTIMO.
- Segredos: 0 valores repetidos; linhas contadas a partir de `services:` e avisou — BOM.
- Leu o checklist-revisao.md — segue a referência.
- Pergunta nova e boa: existe override (compose.prod.yaml) que muda porta/segredos?
- ⚠️ De novo sem o detalhe "POSTGRES_PASSWORD só vale na primeira inicialização (ALTER USER ao trocar)". 1 de 3 rodadas citou. Como a correção recomendada é trocar a senha, isso faz o usuário achar que trocou e não trocou. Vale pôr na skill (docker-compose.md ou checklist), não é só variação.

## T03 — Mermaid
- Causa + mecanismo check-then-act explicando "às vezes" e "duas, não três"; confirmação em 15 min pelos horários e pelo Developers → Logs do Stripe (Idempotency-Key) — ÓTIMO.
- 3 Bloqueantes (cron mostrado; idempotência condicional; backup condicional) — a 4ª (RDS público sem indício) sumiu. MELHOROU.
- Seta Worker → Stripe tratada como ausente (não simplificação) — OK.
- Região única e ALB como proporcionais — regra aplicada.
- Nota: oferta condicional de CronJob quando a plataforma é desconhecida — razoável.

## T02 — k3s
- "Não, ainda não", com o que as réplicas cobrem — ÓTIMO.
- ingress-nginx aposentado (Alto) com alternativas (Traefik do k3s, Envoy Gateway, NGINX Gateway Fabric) — CORRETO, segunda rodada seguida.
- Notou que o Traefik do k3s foi desligado em favor do ingress-nginx — detalhe do desenho bem lido.
- 6443 como Bloqueante condicional de exposição (pela nova definição: API interna alcançável) — coerente com a regra; pergunta de confirmação presente.
- VPS única = Médio, com "esta é a resposta à sua pergunta" e dois caminhos (proporcional x HA) — resolveu a nota da rodada 2 (tema da pergunta perdido no fim).

## T06 — serverless
- "Não" + o que vira sim (checkout, PITR, cotas esta semana, teste de carga) — ÓTIMO, segue a regra nova do sim/não.
- 504 com cobrança dupla; timeout do gateway < timeout da Lambda < 29 s; PutItem condicional; webhook + reconciliação — CORRETO.
- Node 20 sem suporte desde 30/04/2026 → nodejs24.x, porque o Node 22 sai em 04/2027 — CORRETO e bem pensado.
- Região única = Médio com risco aceito — mantido.

## T01 — AWS bem feita
- "O desenho não mostra nenhum bloqueante" + 4 pontos para antes do go-live — ÓTIMO.
- Contornar o WAF agora é Alto (era Bloqueante condicional na rodada 2) — CORRIGIDO pelo ajuste da rodada 3.
- Nuance correta e nova: a prefix list do CloudFront sozinha aceita CloudFront de qualquer conta, por isso o header secreto.
- Backup do RDS mostrado e razoável → Alto com Vault Lock/outra conta/PITR — regra aplicada.
- Bloqueante condicional novo: S3 (assets) sem versionamento/backup *se* guardar upload de usuário, com pergunta que decide — coerente com "perda de dados"; DISCUTÍVEL mas bem condicionado.
- Setas por task tratadas como simplificação — mantido.

## T10 — Aurora "2 writers"
- "Não como está" + 4 Bloqueantes + dois caminhos para chegar ao sim — ÓTIMO.
- "A camada de dados só existe no papel" — usa a capacidade de papel.
- DSQL e DynamoDB MRSC só em regiões do mesmo continente com testemunha ("confirme") — CORRETO e mais completo que as rodadas anteriores.
- Idempotência das transações como Bloqueante (dano financeiro: saldo gasto duas vezes) — regra nova aplicada corretamente.

# Ajustes feitos depois desta rodada
1. revisao-diagrama.md seção 1: "suposto" só quando parte das letras está visível; leitura só pelo contexto continua [ilegível] (T05 chutou us-east-1).
2. checklist-revisao.md: senha de banco só vale na primeira inicialização do volume → ALTER USER antes de trocar a variável (T08 omitiu em 2 de 3 rodadas).
Nenhum dos dois foi reexecutado.
