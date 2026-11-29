# Roteiro de descoberta — perguntas simples

Objetivo: entender o que o usuário quer **sem exigir que ele saiba o vocabulário**.
Pergunte em linguagem do dia a dia, sempre com opções e uma recomendada.

## Princípios

- **Descubra lendo antes de perguntar.** Linguagem, porta, comando de start e
  dependências quase sempre estão no código.
- **No máximo 3–4 perguntas por rodada.** Comece pelas que mais mudam o resultado.
- **Toda pergunta tem uma opção "(Recomendado)"** e uma saída "não sei — escolha por
  mim". Se o usuário responder "não sei", use o padrão seguro e diga qual escolheu.
- **Uma frase de contexto** antes de perguntar algo técnico: diga *por que* importa.
- Se o pedido já for claro e o usuário for experiente, não pergunte — implemente.
- **Não repita pergunta já respondida** em outra rodada (ex.: quem acessa e réplicas,
  se já saiu da rodada de necessidade).

## Rodada 0 — Nível de familiaridade (só se não estiver claro)

> "Para eu explicar no nível certo: você já usou Docker antes?"
- Nunca usei — me explique no caminho
- Já usei um pouco (rodei containers, `docker run`)
- Uso no dia a dia

Ajuste o tom e a quantidade de explicação conforme a resposta.

## Rodada 1 — A necessidade (quando o pedido é aberto)

Use esta rodada **no lugar da seguinte** quando o usuário pergunta "qual a melhor
forma de montar a infra / colocar no ar / hospedar?" ou ainda não escolheu a
ferramenta. Ele não precisa saber o que é Compose ou Kubernetes: ele precisa
dizer **o que o negócio precisa**. As perguntas e o que cada resposta decide estão
em `decisao-infra.md` (leia antes de perguntar). Resumo:

> "Quem vai usar a aplicação?"
- Só eu / pessoas da minha empresa / qualquer um na internet

> "Se ela cair por alguns minutos, qual o impacto?"
- Nada, é teste / atrapalha, mas me viro / perco clientes ou dinheiro, não pode cair

> "Se os dados do banco forem perdidos, o que acontece?"
- Nada, são de teste / dá para refazer com esforço / são dados reais, não podem se perder

> "Vai ter picos de acesso ou crescer rápido?"
- Não / talvez, dá para ajustar na mão / sim, preciso que escale sozinho

Com as respostas, **recomende a infra proporcional** (tabela de decisão em
`decisao-infra.md`), explique por que não o mais complexo e diga o limite honesto da
recomendação. Só depois passe às rodadas seguintes para o que faltar.

## Rodada 1b — O objetivo (quando o usuário já sabe o que quer)

> "O que você quer conseguir no final?"
- Rodar minha aplicação no meu computador sem instalar tudo na mão **(→ Docker/Compose)**
- Colocar minha aplicação num servidor/VPS **(→ Compose em produção)**
- Publicar num cluster Kubernetes (já tenho ou vou ter um) **(→ K8s)**
- Revisar/deixar mais seguro o que eu já tenho **(→ checklist-revisao.md)**

Se o usuário escolher K8s mas o caso for pequeno (um serviço, uma máquina), explique
com honestidade que Compose resolve com muito menos complexidade, e deixe ele decidir.

## Rodada 2 — A aplicação (só o que não deu para descobrir no código)

> "Sua aplicação precisa de mais alguma coisa para funcionar?"  (multiSelect)
- Banco de dados (Postgres, MySQL, Mongo...)
- Cache/fila (Redis, RabbitMQ...)
- Guardar arquivos enviados por usuários (uploads)
- Nada disso

> "Quem vai acessar a aplicação?"
- Só eu, no meu computador **(Recomendado para dev → publicar em 127.0.0.1)**
- Pessoas da minha rede/empresa
- Qualquer pessoa na internet **(→ precisa de HTTPS: proxy no Compose, Gateway API no K8s)**

> "A aplicação usa senhas, chaves de API ou tokens?"
- Sim **(→ vamos guardar como segredo, fora do código)**
- Não
- Não sei **(→ procure no código por `password`, `secret`, `token`, `API_KEY`, `.env`)**

## Rodada 3 — Só para Kubernetes

Explique antes: "Kubernetes é um 'gerente' que roda várias cópias da sua aplicação
em várias máquinas e substitui as que caírem."

> "Onde fica (ou vai ficar) o cluster?"
- No meu computador, para aprender (kind, minikube, k3d, Docker Desktop) **(Recomendado para começar)**
- Na nuvem gerenciado (EKS, GKE, AKS, DigitalOcean...)
- Servidores próprios
- Não sei ainda

> "Quantas cópias da aplicação devem rodar ao mesmo tempo?"
- 1 — é só para teste
- 2 ou mais — não pode ficar fora do ar **(Recomendado para produção)**
- Quero que aumente sozinho quando tiver muito acesso **(→ HPA)**

> "Você já usa alguma ferramenta para organizar os arquivos do Kubernetes?"
- Não — use arquivos YAML simples **(Recomendado: Kustomize, já vem no kubectl)**
- Helm
- Outra (qual?)

## Rodada 4 — Ambiente/registro (quando for publicar imagem)

> "Onde a imagem vai ser guardada para o servidor/cluster baixar?"
- Docker Hub
- Registro da nuvem (ECR, GCR/Artifact Registry, ACR, GHCR)
- Ainda não sei **(→ deixe um placeholder `REGISTRO/` e explique)**

## Respostas "não sei" → padrões seguros

| Pergunta | Padrão |
|---|---|
| Quem acessa | Só local (`127.0.0.1`) |
| Impacto de cair | Tolera alguns minutos fora do ar (servidor único, `restart: unless-stopped`); avise o limite |
| Dados do banco | **Tratar como reais**: volume nomeado + rotina de backup fora do servidor + restore testado |
| Picos de acesso | Sem escala automática; dá para ajustar na mão |
| Réplicas | 2 em prod, 1 em dev |
| Recursos | K8s: requests 100m CPU / 128Mi + limit de memória 512Mi (limit de CPU só em cluster compartilhado); Compose: 1 CPU / 512M / 200 pids — ajustar depois |
| Banco | Postgres oficial, versão fixada, volume nomeado |
| Segredos | Arquivo fora do Git (`secrets/`, no `.gitignore`) ou Secret do K8s |
| Ferramenta K8s | Kustomize |
| Imagem base | distroless/slim conforme a linguagem |

## Exemplo de boa interação (iniciante)

Usuário: "quero colocar meu projeto em docker"

1. Lê o repositório → descobre Node 22, `npm start`, porta 3000, usa `DATABASE_URL`.
2. Pergunta (uma rodada só):
   - "Você quer rodar só no seu computador ou também num servidor?"
   - "Vi que o projeto usa um banco (`DATABASE_URL`). Quer que eu já suba um Postgres junto?"
3. Resume: "Vou criar um Dockerfile que gera uma imagem pequena e roda sem
   permissões de administrador, e um compose com app + Postgres. A senha do banco
   fica num arquivo separado que não vai para o Git."
4. Implementa, valida, explica como rodar.

## Exemplo de boa interação (pergunta aberta sobre infra)

Usuário: "qual a melhor forma de montar a infra pra essa aplicação?"

1. Lê o repositório → API Node, usa Postgres e `JWT_SECRET`.
2. Pergunta sobre a **necessidade**, não sobre a ferramenta (uma rodada só):
   quem vai usar, qual o impacto de cair uns minutos, o que acontece se os dados
   forem perdidos, onde pretende rodar.
3. Usuário: "qualquer um na internet, atrapalha mas me viro, dados reais, num VPS".
4. Recomenda: "Compose em um servidor, com HTTPS na frente, banco sem porta exposta,
   senhas fora do Git e **backup diário enviado para fora do servidor**. Kubernetes
   não traria ganho para o seu caso. Limite: se o servidor cair, a aplicação fica
   fora até ele voltar; se isso virar problema, o próximo passo é X."
5. Implementa, valida e explica como rodar **e como restaurar o backup**.
