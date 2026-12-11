# The KaiCorp Labs front page: static files and their virtual hosts, served by nginx.
# Nothing is compiled; the image is the pinned base, its security fixes, and the paths below.
# It runs the way it is deployed: as uid 101, with every capability dropped, no new privileges,
# a read-only root filesystem and one tmpfs at /tmp, listening on 8080 (see scripts/image-test.sh).

FROM docker.io/library/nginx:alpine@sha256:7fc0fb4af7bf006aeb31aea88069976060f8f0a0a86b667126742cc17f4e31ae AS runtime

# The base is pinned by digest; Alpine's security fixes released since are applied on
# every build (and measured by Trivy before anything is published).
RUN apk upgrade --no-cache

# nginx.conf replaces the base's main configuration (unprivileged: no user switch, pid and
# temporary files in /tmp); kaicorplabs.conf replaces its default server. nginx/arveil/ is a
# directory because the Arveil host includes every *.conf in it.
COPY nginx/nginx.conf /etc/nginx/nginx.conf
COPY nginx/kaicorplabs.conf /etc/nginx/conf.d/default.conf
COPY nginx/snippets/ /etc/nginx/snippets/
COPY nginx/arveil/ /etc/nginx/arveil/
COPY landing/ /usr/share/nginx/landing/
COPY arveil/ /usr/share/nginx/arveil/

# The base user `nginx` (101:101). nginx starts directly: the base entrypoint's scripts edit
# configuration files at start-up, which a read-only root does not allow and this image does not need.
USER 101:101
EXPOSE 8080
ENTRYPOINT ["nginx", "-g", "daemon off;"]
