#!/usr/bin/env bash
# ------------------------------------------------------------------
# Valida Dockerfiles, compose e manifests Kubernetes com as ferramentas
# disponíveis. Só faz leitura — não altera arquivos nem toca no cluster.
#
# Uso: scripts/validar.sh [caminho]   (padrão: diretório atual)
# Saída: 0 = sem falhas, 1 = alguma ferramenta encontrou problemas
# Requer: bash 3.2+ (funciona no bash padrão do macOS), find, grep, awk.
#         No Windows, rode no Git Bash ou no WSL.
# ------------------------------------------------------------------
set -uo pipefail

ALVO="${1:-.}"
FALHAS=0
FALTANDO=()

tem() { command -v "$1" >/dev/null 2>&1; }
titulo() { printf '\n=== %s ===\n' "$1"; }
roda() {  # roda <descrição> <comando...>
  local desc="$1"; shift
  echo "-> $desc"
  if ! "$@"; then FALHAS=$((FALHAS + 1)); echo "   [FALHOU] $desc"; fi
}
falha() { echo "   [$1] $2"; FALHAS=$((FALHAS + 1)); }  # falha <nível> <mensagem>

# Localiza arquivos, ignorando dependências e .git (sem mapfile: bash 3.2)
busca() {
  find "$ALVO" -type f "$@" -not -path '*/node_modules/*' -not -path '*/.git/*' 2>/dev/null | sort
}
DOCKERFILES=(); COMPOSES=(); K8S=(); HELM=()
while IFS= read -r f; do DOCKERFILES+=("$f"); done < <(busca \( -name 'Dockerfile' -o -name 'Dockerfile.*' -o -name '*.dockerfile' \))
while IFS= read -r f; do COMPOSES+=("$f"); done < <(busca \( -name 'compose*.y*ml' -o -name 'docker-compose*.y*ml' \))
# Só YAML que declara "kind:" é manifest Kubernetes (ignora openapi.yaml, mkdocs.yml,
# values.yaml, application.yaml...). Templates Helm ({{ }}) não são YAML válido
# antes de renderizar: ficam de fora e são listados à parte.
while IFS= read -r f; do
  grep -qE '^kind:[[:space:]]*[A-Za-z]' "$f" || continue
  if grep -q '{{' "$f"; then HELM+=("$f"); else K8S+=("$f"); fi
done < <(busca \( -name '*.yaml' -o -name '*.yml' \) \
  -not -name 'compose*' -not -name 'docker-compose*' -not -name 'kustomization.y*ml' \
  -not -path '*/.github/*')

echo "Alvo: $ALVO"
echo "Dockerfiles: ${#DOCKERFILES[@]} | compose: ${#COMPOSES[@]} | manifests k8s: ${#K8S[@]} | templates Helm: ${#HELM[@]}"

# Imagem "sem versão fixa": sem tag e sem digest, ou com :latest. Olha só o último
# componente do nome, para não confundir a porta do registro (localhost:5000/app)
# com uma tag. Ignora valores com variável (${VAR}, {{ }}).
# Entrada: linhas "arquivo<TAB>linha<TAB>imagem" (TAB porque caminhos podem ter
# espaço ou "C:"). Saída: "   arquivo:linha: imagem" das reprovadas.
imagens_sem_versao() {
  awk -F '\t' '{
    img = $3
    if (img == "" || img ~ /[$]|[{]/ || img ~ /@sha256:/) next
    ref = img; sub(/.*\//, "", ref)
    if (index(ref, ":") == 0 || ref ~ /:latest$/) print "   " $1 ":" $2 ": " img
  }'
}

# Extrai "arquivo<TAB>linha<TAB>imagem" das chaves image: de um YAML
yaml_imagens() {
  # Cobre "image: x", "- image: x" e o estilo inline "{ image: x, ... }".
  awk -v q="'" '
    match($0, /^[[:space:]]*(-[[:space:]]+)?image:[[:space:]]*/) ||
    match($0, /[{,][[:space:]]*image:[[:space:]]*/) {
      v = substr($0, RSTART + RLENGTH)
      sub(/[[:space:]]+#.*$/, "", v); sub(/^#.*$/, "", v)
      if (v !~ /[$]/) sub(/[,}].*$/, "", v)
      gsub(/"/, "", v); gsub(q, "", v); sub(/[[:space:]]+$/, "", v)
      if (v != "") print FILENAME "\t" FNR "\t" v
    }' "$1"
}

# ---------- Dockerfile ----------
if [ "${#DOCKERFILES[@]}" -gt 0 ]; then
  titulo "Dockerfile"
  if tem hadolint; then
    for f in "${DOCKERFILES[@]}"; do roda "hadolint $f" hadolint "$f"; done
  else
    FALTANDO+=("hadolint  -> https://github.com/hadolint/hadolint")
  fi
  # Verificações rápidas sem ferramentas
  DIRS_VISTOS=""
  for f in "${DOCKERFILES[@]}"; do
    # Uma passada pelo arquivo: imagens de cada FROM (pulando --flags e nomes de
    # stage definidos antes) e o último USER do estágio final.
    analise="$(awk '
      {
        linha = $0; sub(/^[[:space:]]+/, "", linha)
        n = split(linha, t, /[[:space:]]+/)
        kw = toupper(t[1])
        if (kw == "FROM") {
          i = 2; while (i <= n && substr(t[i], 1, 2) == "--") i++
          img = t[i]; usuario = ""
          if (!(tolower(img) in stages) && tolower(img) != "scratch")
            print "IMG\t" FILENAME "\t" FNR "\t" img
          for (j = i + 1; j < n; j++) if (toupper(t[j]) == "AS") stages[tolower(t[j + 1])] = 1
        } else if (kw == "USER") {
          usuario = t[2]
        }
      }
      END { print "USER:" usuario }' "$f")"

    ruins="$(printf '%s\n' "$analise" | awk -F '\t' -v OFS='\t' '$1 == "IMG" { print $2, $3, $4 }' | imagens_sem_versao)"
    if [ -n "$ruins" ]; then
      printf '%s\n' "$ruins"
      falha AVISO "$f usa imagem sem versão fixa (sem tag/digest ou :latest)"
    fi

    usuario_final="$(printf '%s\n' "$analise" | sed -n 's/^USER://p')"
    case "$usuario_final" in
      "")  falha AVISO "$f: estágio final sem USER (roda como root, salvo se a imagem base já definir)" ;;
      0|0:*|root|root:*) falha AVISO "$f: estágio final roda como root (USER $usuario_final)" ;;
    esac

    grep -nEi '^[[:space:]]*(ENV|ARG)[[:space:]]+[^[:space:]]*(PASSWORD|SECRET|TOKEN|API_?KEY)' "$f" \
      && falha AVISO "$f parece guardar segredo em ENV/ARG"

    # .dockerignore ao lado de cada Dockerfile (contexto mais comum)
    d="$(dirname "$f")"
    case "$DIRS_VISTOS" in *"|$d|"*) ;; *)
      DIRS_VISTOS="$DIRS_VISTOS|$d|"
      [ -f "$d/.dockerignore" ] || [ -f "$d/dockerignore" ] || echo "   [AVISO] sem .dockerignore em $d (ignore se o contexto de build for outro)"
    ;; esac
  done
fi

# ---------- Compose ----------
if [ "${#COMPOSES[@]}" -gt 0 ]; then
  titulo "Docker Compose"
  if tem docker; then
    # --quiet valida sem imprimir o arquivo resolvido (que exporia variáveis)
    for f in "${COMPOSES[@]}"; do roda "docker compose config $f" docker compose -f "$f" config --quiet; done
  else
    FALTANDO+=("docker    -> https://docs.docker.com/get-docker/")
  fi
  for f in "${COMPOSES[@]}"; do
    grep -nE 'privileged:[[:space:]]*true|docker\.sock|network_mode:[[:space:]]*"?host' "$f" \
      && falha CRÍTICO "$f tem configuração privilegiada"
    grep -nE '^[[:space:]]*-[[:space:]]*"?[0-9]+:[0-9]+"?[[:space:]]*(#.*)?$' "$f" \
      && echo "   [AVISO] $f publica porta em todas as interfaces (use 127.0.0.1:host:container; proxy HTTPS público é a exceção)"
    ruins="$(yaml_imagens "$f" | imagens_sem_versao)"
    if [ -n "$ruins" ]; then
      printf '%s\n' "$ruins"
      falha AVISO "$f usa imagem sem versão fixa (sem tag/digest ou :latest)"
    fi
  done
fi

# ---------- Kubernetes ----------
if [ "${#HELM[@]}" -gt 0 ]; then
  titulo "Templates Helm (não validados aqui)"
  printf '   %s\n' "${HELM[@]}"
  echo "   Renderize e valide: helm template <release> <chart> | kubeconform -strict -summary -"
fi

if [ "${#K8S[@]}" -gt 0 ]; then
  titulo "Kubernetes"
  if tem kubeconform; then
    roda "kubeconform (schema)" kubeconform -strict -summary -ignore-missing-schemas "${K8S[@]}"
  else
    FALTANDO+=("kubeconform -> https://github.com/yannh/kubeconform")
  fi
  if tem kube-linter; then
    roda "kube-linter" kube-linter lint "$ALVO"
  else
    FALTANDO+=("kube-linter -> https://github.com/stackrox/kube-linter")
  fi
  grep -nE 'privileged:[[:space:]]*true|hostNetwork:[[:space:]]*true|hostPID:[[:space:]]*true|hostIPC:[[:space:]]*true|cluster-admin' "${K8S[@]}" \
    && falha CRÍTICO "configurações perigosas encontradas acima"

  ruins=""
  for f in "${K8S[@]}"; do
    # Se um kustomization.yaml do mesmo diretório define a tag (newTag/digest),
    # a imagem do manifest é sobrescrita na renderização: confira lá.
    d="$(dirname "$f")"
    if grep -qsE '^[[:space:]]*(newTag|digest):' "$d/kustomization.yaml" "$d/kustomization.yml"; then
      continue
    fi
    r="$(yaml_imagens "$f" | imagens_sem_versao)"
    [ -n "$r" ] && ruins="${ruins}${r}"$'\n'
  done
  if [ -n "$ruins" ]; then
    printf '%s' "$ruins"
    falha AVISO "manifests com imagem sem versão fixa (sem tag/digest ou :latest)"
  fi
fi

# ---------- Trivy (misconfig + segredos em tudo) ----------
titulo "Trivy (misconfiguração e segredos)"
if tem trivy; then
  roda "trivy config" trivy config --quiet --exit-code 1 --severity HIGH,CRITICAL "$ALVO"
  roda "trivy secret scan" trivy fs --quiet --scanners secret --exit-code 1 "$ALVO"
else
  FALTANDO+=("trivy     -> https://trivy.dev")
fi

# ---------- Resumo ----------
titulo "Resumo"
if [ "${#FALTANDO[@]}" -gt 0 ]; then
  echo "Ferramentas não instaladas (validação parcial):"
  printf '  - %s\n' "${FALTANDO[@]}"
fi
if [ "$FALHAS" -gt 0 ]; then
  echo "Resultado: $FALHAS verificação(ões) com problema."
  exit 1
fi
echo "Resultado: nenhuma falha encontrada nas verificações executadas."
