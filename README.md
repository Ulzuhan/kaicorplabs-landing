# kaicorplabs-landing

The KaiCorp Labs front page, [kaicorplabs.com](https://kaicorplabs.com), and the Arveil page,
as one container image: static files served by nginx.

| Path | What it is |
|---|---|
| `landing/` | kaicorplabs.com: the pages, `llms.txt`, `robots.txt`, `sitemap.xml`, screenshots and fonts |
| `arveil/` | arveil.kaicorplabs.com: the Arveil download site, in English, Spanish, French and German |
| `nginx/` | The virtual hosts: the front page, Arveil and its `/download` links, the `www.` and `qrforge.` redirects, and the hosts that only answer an explained 404 |
| `tests/rules.tsv` | What the image must answer, one request per row |
| `scripts/` | The checks CI runs, and the resolver of the previous release |

## Local preview and translations

Run these commands in the repository root with Python 3.

```sh
python3 scripts/build-site.py --write
python3 scripts/check-assets.py
python3 -m http.server 4173 --bind 127.0.0.1 --directory landing
```

Open [the English home page](http://127.0.0.1:4173/). Spanish, French and German
use `/es/`, `/fr/` and `/de/`. The language picker retains the current page.
The preview skips the live account session check. Links that open hosted apps
and account actions still lead to the actual services.

Edit `content/{en,es,fr,de}.json` for copy, `catalog.json` for service metadata,
and `scripts/render_landing.py` for shared markup. Keep the same keys across all
languages. Run the generator and include the resulting static HTML in the same
commit. The service index, project pages and language links work without JS.
The server error document in `landing/50x.html` is maintained separately.
The Arveil host has its own pages and styles. Edit copy and templates under `navigation/arveil/`, then run `npm run build` in `navigation/`.

## Product showcases

All nine product pages use the same screenshot viewer and layout under
`landing/assets/showcase/`. The directory selector uses all nine tools
from the catalog. For a new product, add its `STORY_ICONS` entry, artwork,
localized copy, position in `ORDER` and at least one use case in `CASES`.
Keep the regular links and the full directory usable without JavaScript.
The short labels ending in `.desc` also feed the shared app switcher.
For Labs, use `.catalog` for the tile and title, `portfolio.d_*` for the
featured description, `.use` for access and `.self` for hosting. The
`SETTINGS` values in `scripts/render_landing.py` illustrate individual
settings documented by each project. Check them against the source on
release and keep credentials and live origins out of the examples.

Choose a featured product directly with `/projects/?product=docdrop` or
`/projects/?product=qr-forge`. The default is TripPanel.

Screenshots use local demos with disposable data. TripPanel
uses the Philippines demo, including its existing Coron background. DocDrop
uses sample uploads. QR-Forge uses a fictional festival at a reserved example
domain. SecretDrop shows a masked, fictional one-time credential. LinkUp uses the reserved
go.example domain. TabUp shows expenses in Lisbon. Pixelforge compares the
sample headphones with their existing cutout. StatusDrop shows a simulated
incident on FORMA API. OneLeft displays a fictional library of 1,500 games.
Always label examples and preserve public access to the product pages.
Keep these examples separate from customer accounts and production files.

Capture both themes in all four languages. Export the desktop at 1440 × 966
and the phone at 780 × 1688 (390 × 844 CSS pixels at 2×). Also export a
720 × 483 WebP from the desktop original for the responsive thumbnail.
The viewer opens the full image on demand. Both formats are regular links
without scripting.
Keep the same task in both images. Describe the visible state in
`show.<slug>.alt` and its outcome in `preview.<slug>`.

Each indexed page has a localized 1200 × 630 JPEG for Open Graph and
Twitter cards. The optional authoring script uses Playwright with Chromium,
local fonts and the checked-in screenshots. It blocks external requests.
Run the following commands in an environment with those authoring dependencies.

```sh
node scripts/render-social.cjs es tabup  # one image
node scripts/render-social.cjs           # all locales and routes
python3 scripts/build-site.py --write
python3 -m unittest discover -s scripts/tests
```

Review the small previews and their alt text before committing the files.
Bump the version of any published image, script or stylesheet you replace.
Keep old URLs available because nginx caches these files for a year. Site
generation preserves sitemap dates on unchanged pages and on asset cache
key updates. A changed page receives the UTC date of the content build.

## Privacy and text indexes

Run `python3 scripts/build-site.py --write` after updating a translation.
The four `llms.txt` indexes are generated alongside the HTML. Both use the
same product descriptions, access rules, use cases and privacy paragraphs.
Keep a concise `.data` summary for each product. The detailed privacy
view takes `<slug>.policy.<topic>` in reading order and the heading from
`topic.<topic>`. TripPanel retains the existing `trip.policy.` prefix.
A direct link such as `/es/privacy/#linkup` opens the matching section.

The directory lists hosted tools. Games and Arveil have their own entry
points. The StatusDrop dashboard uses `/app` and the KaiCorp status
page uses `/`. The same distinction applies to the shared launcher and
the system status link. Check the generated files with
`python3 scripts/build-site.py --check` and `python3 scripts/check-assets.py`.

## Portfolio and deployment plans

Edit `scripts/commercial.py` for the home page, product explorer, use cases
and team planner. Translations live with the other site copy in `content/`.
Version the artwork, CSS and scripts under `landing/assets/portfolio/`
when updating a published asset. The social cards are 1200 × 630 JPEGs.

The homepage and the five guides under `/workflows/<case>/` share the same
examples. Edit `STEPS` in `scripts/commercial.py` when an action changes.
Each step identifies the tool and whether the visitor acts, an integration
prefills a value, a rule runs, or the visitor confirms a change. The text
indexes use the same instructions. All three steps are readable without
JavaScript, including the alternative event route in the disclosure.

Link to a particular step with `/workflows/group/#step-2`. For a direct
dynamic QR code, use `/workflows/events/#dynamic-2` or the homepage link
`/#how-events-dynamic-2`. Changing languages preserves the route and step.
A reload resets all simulated actions, including scan counts and balances.
The examples make no API calls or changes to any account.

The two sample posters encode `https://go.example/forma` and
`https://qr.example/r/forma`. Keep these fictional destinations when
regenerating them. The two studio photos come from the
[Pixelforge demo](https://github.com/Ulzuhan/pixelforge/tree/v0.12.5/src/images).
See [the accompanying license](scripts/LICENSE-pixelforge.txt).

The team planner offers the five workflows or a choice of individual tools.
A plan needs at least one tool. Team size and hosting can remain undecided.
The browser builds a trial checklist from the selected tools, their setup
notes and the localized instructions. Without JavaScript the page lists all
nine installation guides.

Selections travel in the URL fragment, including across language changes.
A shared link or a browser history entry can reveal those choices. For example,
`/es/for-teams/#case=events&tools=linkup,qr-forge` opens the editor, while
`/es/for-teams/#case=events&tools=qr-forge&view=plan` shows a dynamic QR trial.
The planner only accepts known options. When the tool set no longer matches
a workflow it drops that workflow's title and instructions. Use Edit or the
browser's Back button to revise the plan.

Copy and Save .txt use the same plain text and run only on request. There is
no submission, automated deployment or quote. The optional link to Hesperia
Labs opens the existing Spanish or English contact page in a new tab without
a referrer, fragment or query string. No plan, account or data is transferred.

Run `python3 -m unittest discover -s scripts/tests` after rebuilding.

## The image

Both `linux/amd64` and `linux/arm64` images use the same pinned Alpine base.
Each build upgrades the base packages and installs nginx from the signed
Alpine repository. Only the nginx configuration and public files are copied
from this repository. The process runs as uid 101 on port 8080. Test the
deployed profile with a read-only filesystem, dropped capabilities, no new
privileges and a single tmpfs at `/tmp`.

```sh
docker build -t kaicorplabs-landing .
docker run --rm --read-only --cap-drop ALL --security-opt no-new-privileges \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,mode=1777 -p 127.0.0.1:8080:8080 kaicorplabs-landing
curl -H 'Host: kaicorplabs.com' http://127.0.0.1:8080/
```

## What CI checks

On every pull request and push to `main`, on native amd64 and arm64 runners:

- the image builds and starts with a read-only root; `nginx -t` passes inside it;
- every row of `tests/rules.tsv` holds: a `curl` with that row's `Host` header gets the status,
  headers (security headers and caching included) and body it lists, for every virtual host;
- Trivy finds no fixable critical or high vulnerability;
- the previous release, then this one, then the previous release again each pass their own
  rules: what is deployed can always come back.

The pages are checked before any image is built. `scripts/build-site.py --check` checks the
localised pages, switcher, footer, sitemap and `?v=` hashes against their sources. It
stops on a page whose switcher or footer does not have the expected shape instead of skipping
it (only `landing/50x.html` carries neither). `scripts/check-assets.py` reads every page of both
hosts, `landing/` and `arveil/`: no inline style, neither attribute nor `<style>` block, in any
quoting; every `mailto:` inside `email_off`; every local asset present; every page in its
sitemap (unless `noindex`) and in `tests/rules.tsv`.

`scripts/check-rules.sh --coverage` also fails when a host or a `/download` link of the nginx
configuration has no row, so a configuration change comes with its rules. The rollback resolver
has its own unit tests.

## Publishing

A push to `main` publishes `:main` and `:sha-<short>`. A tag `vX.Y.Z` publishes the release:
each architecture is built once and pushed by digest, untagged; Trivy, the functional test and
the return test all read those pushed bytes. The multi-arch index is then checked to hold exactly
the two manifests that were scanned (the run's summary lists them), gets a build provenance
attestation, is verified against this workflow and commit, and only then is tagged `X.Y.Z`,
`X.Y`, `X` and `latest`.

Every image records the previous release it can return to in the label
`io.kaicorp.landing.rollback-image`: its exact digest, verified against its signed publication.
The first release has none, so the label is empty and the return test is skipped, said in the
run. `release/deploy.json` tells the deployment whether a release can roll out by itself
(`auto`) or waits for a person (`manual`, with a reason).

When a new Arveil client release is announced, `nginx/arveil/descargas.conf`,
`arveil/updates/clients-beta.json` and the `/download` rows of `tests/rules.tsv` change together.

The Arveil client release maintainer renews the signed announcement using the
[client release process](https://github.com/Ulzuhan/arveil/blob/main/docs/CLIENT_UPDATES.md).
Keep the original signed bytes. In `navigation/`, run `npm ci` and
`npm run check:feed` before generating the pages with `npm run build`. CI checks
the previous signed sequence on changes and requires more than seven days
before expiration. An unchanged announcement near or past its expiry gives a
warning on unrelated changes. Manual CI runs check freshness unconditionally.

The public verification key comes from the pinned build documented in
`navigation/arveil/feed.mjs`. Coordinate key changes with installed clients.
After publication compare the served bytes to the approved announcement and
check for updates from a beta installation. Keep the renewal issue open until
both checks pass.
