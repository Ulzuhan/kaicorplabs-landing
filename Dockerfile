# The KaiCorp Labs front page: static files and their virtual hosts, served by nginx.
# Nothing is compiled; the image is the pinned base, its security fixes, and the four
# paths below. It listens on port 80 and runs with a read-only root filesystem given
# tmpfs mounts for /var/cache/nginx, /run and /tmp (see scripts/image-test.sh).

FROM docker.io/library/nginx:alpine@sha256:7fc0fb4af7bf006aeb31aea88069976060f8f0a0a86b667126742cc17f4e31ae AS runtime

# The base is pinned by digest; Alpine's security fixes released since are applied on
# every build (and measured by Trivy before anything is published).
RUN apk upgrade --no-cache

# The configuration replaces the base's default server. nginx/arveil/ is a directory
# because the Arveil host includes every *.conf in it.
COPY nginx/kaicorplabs.conf /etc/nginx/conf.d/default.conf
COPY nginx/arveil/ /etc/nginx/arveil/
COPY landing/ /usr/share/nginx/landing/
COPY arveil/ /usr/share/nginx/arveil/
