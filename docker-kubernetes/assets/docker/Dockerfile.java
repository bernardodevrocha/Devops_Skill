# syntax=docker/dockerfile:1
# ---------------------------------------------------------------
# Java (Maven/Spring Boot) — build com JDK, runtime distroless Java, não-root
# Ajuste: versão do Java, nome do jar, porta. Para Gradle, troque o stage de build.
# Versões revisadas em 2026-11: Java 25 (LTS), Debian 13. Build e runtime com a mesma major.
# Produção: fixe as imagens por digest (FROM imagem:tag@sha256:...).
# ---------------------------------------------------------------
FROM maven:3.9-eclipse-temurin-25 AS build
WORKDIR /src
COPY pom.xml .
RUN --mount=type=cache,target=/root/.m2 mvn -B -q dependency:go-offline
COPY src ./src
RUN --mount=type=cache,target=/root/.m2 mvn -B -q package -DskipTests \
 && cp target/*.jar /app.jar

FROM gcr.io/distroless/java25-debian13:nonroot AS runtime
LABEL org.opencontainers.image.description="minha-app" \
      org.opencontainers.image.source="https://github.com/ORG/REPO"
WORKDIR /app
COPY --from=build /app.jar ./app.jar
USER 65532:65532
EXPOSE 8080
# A JVM respeita o limite de memória do container com MaxRAMPercentage
ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=75 -XX:+ExitOnOutOfMemoryError"
# Sem HEALTHCHECK: não há shell nem cliente HTTP nesta imagem. No K8s use httpGet;
# no Compose, ver references/docker-dockerfile.md, seção 6.
# Entrypoint da imagem já é "java -jar"
CMD ["app.jar"]
