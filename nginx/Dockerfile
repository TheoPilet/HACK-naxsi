ARG NGINX_VERSION=1.27.4

# --- Étape 1 : compilation du module dynamique NAXSI -------------------------
FROM nginx:${NGINX_VERSION}-alpine AS builder

ARG NGINX_VERSION
ARG NAXSI_VERSION=1.6

RUN apk add --no-cache \
      build-base pcre2-dev zlib-dev openssl-dev linux-headers \
      libxml2-dev libxslt-dev gd-dev geoip-dev git curl

WORKDIR /src

# Sources nginx exactement à la même version que l'image finale
RUN curl -fsSL "https://nginx.org/download/nginx-${NGINX_VERSION}.tar.gz" | tar -xz

# Sources NAXSI (fork maintenu)
RUN git clone --depth 1 --recurse-submodules --branch "${NAXSI_VERSION}" \
      https://github.com/wargio/naxsi.git /src/naxsi

# Compilation : uniquement le module, avec les mêmes options que l'image amont
RUN cd "nginx-${NGINX_VERSION}" \
 && ./configure --with-compat --add-dynamic-module=/src/naxsi/naxsi_src \
 && make -j"$(nproc)" modules

# --- Étape 2 : image finale --------------------------------------------------
FROM nginx:${NGINX_VERSION}-alpine

ARG NGINX_VERSION

COPY --from=builder \
     /src/nginx-${NGINX_VERSION}/objs/ngx_http_naxsi_module.so \
     /etc/nginx/modules/ngx_http_naxsi_module.so

# Règles de base NAXSI livrées avec les sources
COPY --from=builder /src/naxsi/naxsi_rules/naxsi_core.rules \
     /etc/nginx/naxsi_core.rules

RUN apk add --no-cache curl
