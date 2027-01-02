# syntax=docker/dockerfile:1
# ---------------------------------------------------------------
# Go — binário estático em distroless/static (~2 MB de base), não-root
# Ajuste: GO_VERSION, caminho do main (./cmd/app), porta.
# Produção: fixe as imagens por digest (FROM imagem:tag@sha256:...).
# ---------------------------------------------------------------
# Versões revisadas em 2026-11 (Go suporta as 2 últimas majors: confira go.dev/doc/devel/release)
ARG GO_VERSION=1.27

FROM golang:${GO_VERSION} AS build
WORKDIR /src
# go.sum* : o build também funciona em projeto sem dependências externas
COPY go.mod go.sum* ./
RUN --mount=type=cache,target=/go/pkg/mod \
    go mod download && go mod verify
COPY . .
RUN --mount=type=cache,target=/go/pkg/mod \
    --mount=type=cache,target=/root/.cache/go-build \
    CGO_ENABLED=0 GOOS=linux \
    go build -trimpath -ldflags="-s -w" -o /out/app ./cmd/app

FROM gcr.io/distroless/static-debian13:nonroot AS runtime
LABEL org.opencontainers.image.description="minha-app" \
      org.opencontainers.image.source="https://github.com/ORG/REPO"
COPY --from=build /out/app /app
USER 65532:65532
EXPOSE 8080
# Dica: implemente "app healthcheck" no binário para usar HEALTHCHECK sem shell:
# HEALTHCHECK CMD ["/app", "healthcheck"]
ENTRYPOINT ["/app"]
