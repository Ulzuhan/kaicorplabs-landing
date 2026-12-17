# Static sites served by nginx. Both architectures use the same Alpine branch
# and its signed packages. Every build upgrades the pinned base before scanning.
FROM alpine:3.25@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc AS runtime

RUN apk -U upgrade --no-cache \
 && apk add --no-cache nginx \
 && mkdir -p /var/log/nginx \
 && ln -sf /dev/stdout /var/log/nginx/access.log \
 && ln -sf /dev/stderr /var/log/nginx/error.log

# All enabled virtual hosts are selected by our main configuration.
COPY nginx/nginx.conf /etc/nginx/nginx.conf
COPY nginx/kaicorplabs.conf /etc/nginx/conf.d/default.conf
COPY nginx/snippets/ /etc/nginx/snippets/
COPY nginx/arveil/ /etc/nginx/arveil/
COPY landing/ /usr/share/nginx/landing/
COPY arveil/ /usr/share/nginx/arveil/

# Keep the deployed numeric identity, read-only root and graceful nginx stop.
USER 101:101
EXPOSE 8080
STOPSIGNAL SIGQUIT
ENTRYPOINT ["nginx", "-g", "daemon off;"]
