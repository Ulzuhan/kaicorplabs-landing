# Changelog

## 1.2.3 — 2026-12-08

- The 404 host no longer answers for `account.kaicorplabs.com`. KaiCorp Account serves that
  address itself, its `/admin` included. A request that names it here now gets the default
  server, which closes the connection, like any other host this image does not serve. `tabup.` keeps its 404 for `/admin` and `/api/admin`, and the rules
  that covered `/` and `/api/` through `account.` now go through `tabup.`.

No change to the pages or to the other hosts.

## 1.2.2 — 2026-12-06

- The sitemap dates every page by its last change. 1.2.1 changed all thirteen pages, and the
  sitemap still dated them 2 and 3 December.

No change to the pages, the virtual hosts' rules or the other responses.

## 1.2.1 — 2026-12-05

- TripPanel is linked like every other service: the home page card, the site switcher and the
  footer open `trippanel.kaicorplabs.com`, and the card shows its host, details and source.
  Its project page leads with "Open TripPanel", keeps the sample trip as a second action and drops
  "Create a trip", which TripPanel's own front page offers. The account page asks for access to it
  like the rest.
- The footer lists the same seven services, in the switcher's order, on every page: eight pages
  were missing LinkUp.

## 1.2.0 — 2026-12-04

- TripPanel joins the project catalog. Its page at `/projects/trippanel/` opens the sample Philippines
  itinerary and starts a private trip through KaiCorp Account. The home page, `/projects/`, the site
  switcher, the account and privacy pages, the sitemap and `llms.txt` point to the same entry points.
- Four HTTP rules cover the project page and its two destinations, the canonical redirect with its
  query string, and the desktop and mobile screenshots.

## 1.1.0 — 2026-12-04

- nginx runs unprivileged, so the image starts under the deployment's hardening: every capability
  dropped, no new privileges, a read-only root and one tmpfs at `/tmp`. It runs as uid 101 with no
  `user` switch, keeps its pid and temporary files in `/tmp` and listens on 8080 instead of 80.
  `nginx/nginx.conf` replaces the base's main configuration with those changes only;
  `port_in_redirect off` keeps absolute redirects as they were. 1.0.0 needs root and port 80, so it
  is never deployed.
- CI runs every image with that hardening and checks it runs as uid 101. The return test runs the
  previous release under the runtime contract of its own commit.

No change to the content, the virtual hosts' rules or the responses.

## 1.0.0 — 2026-12-04

First release from this repository: the site content, nginx configuration and image build moved here.
