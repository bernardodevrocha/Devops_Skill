# Build x runtime — o multi-stage compensa?

Rode esta análise antes de escrever ou revisar um Dockerfile. O veredito sai do que o
projeto mostra, não da linguagem nem do template.

A palavra central é **sobra**: tudo o que precisa entrar na imagem para **construir** a
aplicação e não é preciso para **executá-la**.

## Índice
1. Serviços
2. Dependências
3. Imagem de build e imagem de runtime
4. Veredito
5. Custo: disco e memória
6. Medir
7. Como relatar

## 1. Serviços

Liste tudo o que a aplicação precisa ter rodando. Fontes: compose e manifests
existentes, scripts de start, `Procfile`, pastas de um monorepo e variáveis de conexão
(`DATABASE_URL`, `REDIS_URL`, `AMQP_URL`...).

| Tipo | Exemplo | O que fazer |
|---|---|---|
| De terceiros | banco, cache, fila, proxy | imagem oficial com versão fixa; fora desta análise |
| Código próprio | API, front-end, outro serviço do monorepo | uma análise completa (seções 2 a 4) para cada um |
| Mesma imagem, outro comando | worker, cron, migration | reaproveita a imagem; confira se ele precisa de algo a mais no runtime |

Worker na mesma imagem: desligue o `HEALTHCHECK` HTTP herdado (`healthcheck:
disable: true` no compose), senão ele fica `unhealthy`. Se só ele precisa de um binário
pesado (`ffmpeg`, Chromium), use uma imagem só. Se o outro serviço é exposto à
internet, separe em dois `--target` sobre um estágio comum: o arquivo passa a ter mais
de um `FROM`, mesmo sem sobra.

Pronto quando todo serviço tiver um tipo.

## 2. Dependências

Para cada serviço de código próprio, classifique cada dependência: **build**,
**runtime** ou **os dois**.

| Ecossistema | Onde olhar | Sinais de que há sobra |
|---|---|---|
| Node | `package.json` (`dependencies`, `devDependencies`, `scripts`), lockfile | script `build` (TypeScript, bundler); módulo nativo (`bcrypt`, `sharp`, `node-gyp`) |
| Python | `requirements.txt`, `pyproject.toml` | pacote sem wheel, que compila no install |
| Go | `go.mod`, `import "C"` | sempre: o SDK não vai para o runtime. Com CGO, o runtime precisa da libc |
| Java | `pom.xml`, `build.gradle` | sempre: JDK e Maven/Gradle no build, só a JVM no runtime |
| Front-end estático | saída do build (`dist/`, `build/`) sem servidor próprio | sempre: o Node só constrói; quem executa é um servidor web |
| Outros | manifesto de pacotes da linguagem | as mesmas perguntas: compila? gera artefato? tem ferramenta só de desenvolvimento? |

Olhe também o que o manifesto de pacotes não conta:

- **Pacotes de sistema:** o pacote `-dev` é de build; a biblioteca correspondente é de
  runtime (`libpq-dev` → `libpq5`).
- **Binários externos** chamados pelo código (`subprocess`, `exec`): `ffmpeg`,
  Chromium, ImageMagick, `git`. São de runtime.
- **Arquivos lidos em execução:** templates, estáticos, migrations, certificados.
- **Classificação errada:** um import de produção que está em `devDependencies` quebra
  a aplicação quando as dependências de desenvolvimento são removidas.

**Sem lockfile:** avise o usuário e dê o comando que o gera antes do primeiro build
(`npm install --package-lock-only`, ou o equivalente da linguagem). O Dockerfile
continua instalando pelo lockfile. Em Python, `requirements.txt` com versões exatas
serve; para travar também as indiretas, `pip-compile --generate-hashes`.

Se já existe Dockerfile, leia cada `FROM`, `RUN` e `COPY` e marque o que chega à imagem
final sem ser de runtime.

## 3. Imagem de build e imagem de runtime

Monte duas listas: o que o **build** usa e o que o **runtime** usa. A lista de runtime
escolhe a base final:

| O runtime precisa de | Base final |
|---|---|
| Só um binário estático | `distroless/static` ou `scratch` |
| Interpretador/JVM e bibliotecas da própria linguagem | com sobra ou exposta à internet: `distroless/<runtime>`; senão `<runtime>-slim` |
| Bibliotecas de sistema, binários externos ou shell no start | `<runtime>-slim` |
| Só servir arquivos | `nginxinc/nginx-unprivileged` (`assets/docker/Dockerfile.static`) |

Quando o runtime executa a linguagem do build (Node, Python, Java), os dois estágios
usam a **mesma major**; havendo extensão nativa, também a **mesma distro/libc**
(compilada em glibc falha em musl). Binário estático e site estático dispensam as duas
regras. Em Python, fique no `slim` mesmo exposto: o distroless traz o Python da distro,
que pode ser de outra versão.

Com servidor web pronto, mantenha o usuário não-root da própria imagem (no
`nginx-unprivileged`, UID 101 na porta 8080).

Pronto quando cada dependência da seção 2 estiver em uma das listas (ou nas duas) e a
base final tiver uma justificativa de uma linha.

## 4. Veredito

Por serviço, na ordem:

1. **Há sobra** (compilador, SDK, pacote `-dev`, `devDependencies` usadas pelo build,
   código-fonte que vira outro artefato) → **multi-stage**.
2. **Sem sobra, com base final distroless** → **multi-stage**, porque ela não tem shell
   nem gerenciador de pacotes para instalar as dependências.
3. **Sem sobra, com base final `slim`** → **estágio único**. Caso típico: Node ou Python
   sem build e sem módulo nativo.

Ferramenta de desenvolvimento que o build não usa (testes, lint) fica fora pela própria
instalação (`npm ci --omit=dev`, `requirements-dev.txt` separado), sem segundo estágio.

O estágio único mantém o mesmo endurecimento: base fixada, usuário não-root,
`.dockerignore` e instalação pelo lockfile. Diga ao usuário por que o segundo estágio
não traria ganho.

## 5. Custo: disco e memória

Multi-stage reduz **disco, registro, tempo de download e superfície de ataque**. A RAM
da aplicação rodando continua a mesma: ela depende do runtime, do número de workers e
das opções da JVM ou do Node. Trate essa conta à parte
(`k8s-workloads.md`, seção 3, e os limites do compose).

O veredito da seção 4 vem da sobra. O custo decide **onde construir** e **qual base**:

| Custo | O que conferir |
|---|---|
| Disco a cada deploy | camadas iguais são reaproveitadas, então pesa o que muda: instale dependências antes de copiar o código; em Java, considere o jar em camadas |
| Cache de build | estágios intermediários e cache mounts ocupam disco onde o build roda. Veja com `docker system df`; limpar (`docker builder prune`) exige confirmação |
| Memória do build | `npm run build`, Maven e compilação nativa podem estourar a RAM de um servidor pequeno: construa no CI ou na sua máquina e o servidor só baixa a imagem |
| Depuração | distroless não tem shell: diga isso a quem é iniciante, junto com o comando de logs |

Se o código não mostrar **onde a imagem é construída** e isso mudar a recomendação,
pergunte, junto com o disco e a RAM do servidor. Padrão para "não sei": construir fora
do servidor.

## 6. Medir

Com o Docker disponível, meça antes (se já há Dockerfile) e depois:

```bash
docker image ls <imagem>     # tamanho da imagem
docker history <imagem>      # tamanho de cada camada
docker system df             # disco total, incluindo cache de build
```

Compare a imagem final com **o que o runtime precisa**: a base mais o artefato e as
dependências de produção (em site estático, servidor web mais `dist/`). Uma diferença
grande é sobra ou lixo do contexto: ache a camada no `docker history`.

Sem Docker para rodar, escreva "tamanho não medido". Tamanho e economia só entram na
resposta quando saem de uma medição.

## 7. Como relatar

Antes de escrever o Dockerfile, mostre uma linha por serviço:

| Serviço | Sobra do build | Runtime precisa de | Veredito | Base final |
|---|---|---|---|---|
| api (TypeScript) | compilador TS, `devDependencies` | Node, `node_modules` de produção, `dist/` | multi-stage | distroless Node |
| worker (Python puro) | nada | Python, pacotes do `requirements.txt` | estágio único | `python` slim |

Depois, em uma ou duas linhas: o ganho esperado, o custo que importa neste caso e, se
mediu, o antes e depois.
