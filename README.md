# Magento 2.4.9 Docker Environment

A local development environment for Magento Open Source 2.4.9, with Varnish in front like in production,
and separate Xdebug containers that are only used when you ask for them.

## New project

```bash
mkdir my-shop && cd my-shop
curl -fsSLO https://raw.githubusercontent.com/tkotosz/docker-magento/2.4.9/docker-compose.yml
curl -fsSLO https://raw.githubusercontent.com/tkotosz/docker-magento/2.4.9/.gitignore
docker compose run --rm install
docker compose up -d --wait
```

The project only needs `docker-compose.yml`: the images are pulled from Docker Hub (the `docker/` folder in this
repository is only for building them). The `.gitignore` is optional, see below.

`docker compose run --rm install` runs the one-off `install` service:
1. it starts the database, search, cache and queue services and waits until they are healthy,
2. it creates the Magento project in this folder, installs it and switches it to developer mode
   with admin 2FA disabled, then exits.

It refuses to run in a folder with an installed Magento (`app/etc/env.php`), so it can't overwrite a project.
In a folder that has a project's code but no database yet, it installs that code instead: see
[Existing code without a database](#existing-code-without-a-database). A plain `docker compose up` never runs it: until Magento is installed, the store shows
a page with these two commands.

`docker compose up -d --wait` then starts everything else.

### Install options

Anything you add after `install` is passed to `bin/magento setup:install` and overrides the defaults, for example:

```bash
docker compose run --rm install --language=de_DE --currency=EUR --timezone=Europe/Berlin \
    --admin-user=me --admin-password=secret123 --backend-frontname=backoffice
```

See `bin/magento setup:install --help` (in the console, after an install) for all options. The service hosts,
Varnish as full page cache, developer mode and disabled admin 2FA are what make this environment work, so keep
those as they are. To install another Magento version, such as a patch release, set `MAGENTO_VERSION`:

```bash
MAGENTO_VERSION=2.4.9-p1 docker compose run --rm install
```

Then open:
- Store: https://magento.localhost/
- Admin: https://magento.localhost/admin (user `admin`, password `admin123`)
- Mailpit (caught emails): http://localhost:8025
- RabbitMQ management: http://localhost:15672 (user and password `rabbit_magento`)

Browsers (Chrome, Firefox, Edge) send any `*.localhost` host name to your own machine, so the store opens
without a hosts file entry. Outside the browser it depends on the system: Linux with systemd usually resolves
`*.localhost` too, but on macOS and Windows tools such as curl or PHP on your machine may not. If you need
those, or use a host name that doesn't end in `.localhost`, add it to `/etc/hosts` (the installer prints the line):

```
127.0.0.1 magento.localhost
```

Avoid `.local` host names: `.local` is reserved for mDNS (Bonjour), which makes lookups slow or unreliable.

The `.gitignore` leaves out everything composer and Magento generate, plus local-only files
(`auth.json`, `.env`, `caddy-root.crt`, `docker-compose.override.yml`), so the project is ready for its own repository.

### Magento access keys

Composer needs your [Magento access keys](https://experienceleague.adobe.com/en/docs/commerce-operations/installation-guide/prerequisites/authentication-keys)
to download from repo.magento.com. Put them in `auth.json` in the project folder before running the install:

```json
{
    "http-basic": {
        "repo.magento.com": {
            "username": "<public key>",
            "password": "<private key>"
        }
    }
}
```

Without the file, composer asks for the keys during the install.

### Settings

`docker-compose.yml` reads these environment variables. You can also put them in a `.env` file
next to `docker-compose.yml`, which Docker Compose reads automatically.

| Variable | Default | Meaning |
|---|---|---|
| `PROJECT_HOST` | `magento.localhost` | Host name of the store: the https certificate is issued for it, and the install uses it for the base URL. Set it before the install; changing it later also needs a new base URL in Magento |
| `HTTP_PORT` | `80` | Host port for http (redirects to https) |
| `HTTPS_PORT` | `443` | Host port for https |
| `MAIL_UI_PORT` | `8025` | Host port for the Mailpit web UI |
| `QUEUE_UI_PORT` | `15672` | Host port for the RabbitMQ management UI |
| `BIND_ADDRESS` | `127.0.0.1` | Host address the ports listen on; `0.0.0.0` makes them reachable from your network |
| `APP_USER_ID`, `APP_GROUP_ID` | `1000` | Your user and group id, used when building the PHP images (`id -u`, `id -g`) |
| `MAGENTO_VERSION` | `2.4.9` | Magento version to install (used by the install) |
| `MAGENTO_REPOSITORY_URL` | `https://repo.magento.com/` | Composer repository for the `magento/*` packages (used by the install); `https://mirror.mage-os.org/` works without access keys |

The database and RabbitMQ credentials are defined once at the top of `docker-compose.yml`
(`x-database-credentials`, `x-queue-credentials`); the services and the installer both use them.

For example, if ports 80 and 443 are already used on your machine:

```bash
cat > .env <<'EOF'
PROJECT_HOST=my-shop.localhost
HTTP_PORT=8080
HTTPS_PORT=8443
EOF
docker compose run --rm install
docker compose up -d --wait
```

The store is then at https://my-shop.localhost:8443/.

## Existing code without a database

For a project's code without a database yet (a cloned open source project, a demo, a CI job), the same `install`
service installs it fresh: it runs `composer install` for the project's own `composer.json` instead of creating a new
project, then installs Magento as above.

```bash
cd my-project
curl -fsSLO https://raw.githubusercontent.com/tkotosz/docker-magento/2.4.9/docker-compose.yml
docker compose run --rm install
docker compose up -d --wait
```

`MAGENTO_VERSION` and `MAGENTO_REPOSITORY_URL` don't apply here: the project's `composer.json` decides both.

## Existing project

Add `docker-compose.yml` to your project, then point it at your database dump:

```bash
cd my-project
curl -fsSLO https://raw.githubusercontent.com/tkotosz/docker-magento/2.4.9/docker-compose.yml
curl -fsSL https://raw.githubusercontent.com/tkotosz/docker-magento/2.4.9/docker/env.php.sample -o app/etc/env.php
docker compose up -d --wait
docker compose exec console bash
composer install
zcat magento.sql.gz | sed -E 's/DEFINER=`[^`]+`@`[^`]+`//g' | mariadb -h database -u"$MARIADB_USER" -p"$MARIADB_PASSWORD" "$MARIADB_DATABASE"
mariadb -h database -u"$MARIADB_USER" -p"$MARIADB_PASSWORD" "$MARIADB_DATABASE" -e "update core_config_data set value='https://magento.localhost/' where path like '%/base_url';"
mariadb -h database -u"$MARIADB_USER" -p"$MARIADB_PASSWORD" "$MARIADB_DATABASE" -e "delete from core_config_data where path like 'admin/url/%';"
bin/magento setup:upgrade
bin/magento config:set system/full_page_cache/caching_application 2
bin/magento cache:flush
```

The console containers know the database credentials from `docker-compose.yml` (`$MARIADB_USER`,
`$MARIADB_PASSWORD`, `$MARIADB_DATABASE`), so these commands use whatever is defined there. The `sed` in the
import removes `DEFINER=` clauses: a production dump usually names a database user that doesn't exist here, and
without them the triggers are created for the `magento` user instead. If you use another host name or https
port, put that in the base URL (for example `https://my-shop.localhost:8443/`).

The downloaded `env.php` (`docker/env.php.sample` in this repository) already points to all the services below.
Replace its `crypt/key` with your project's key if your database has encrypted values.

If you keep your project's own `env.php` instead, these are the host names it needs:
`database` (db), `search` (OpenSearch), `cache` (cache and page cache), `session` (sessions),
`queue` (AMQP) and `http-cache` on port 80 (`http_cache_hosts`).

## Daily use

```bash
docker compose up -d --wait                       # start
docker compose stop                               # stop (keeps all data)
docker compose exec console bash                  # shell as appuser: composer, bin/magento, n98-magerun2
docker compose exec --user=root console bash      # the same container as root, e.g. to apk add a package
docker compose down --volumes                     # remove everything, including the database
```

The database, search index, sessions and message queues are kept in named volumes, so they survive
`docker compose down` (without `--volumes`).

Docker Compose names these volumes after the project folder (for example `my-shop_database-data`). If an
older Docker Compose project once used the same folder name and left a `database-data` volume behind, this
environment picks it up, and MariaDB fails to start on the old data. Check with `docker volume ls` and pick
another folder name, or set `COMPOSE_PROJECT_NAME` in `.env`.

Each service finds the next one through Docker's DNS (`proxy` → `http-cache` → `web` → `php`), so recreating
any of them needs no restart of the others. Varnish (`http-cache`) looks `web` up again every 10 seconds, so
right after `web` was recreated the store may answer "Backend fetch failed" for a few seconds.

## Services

Services are named after their role, not the product, so a project's `app/etc/env.php` and your commands keep
working when a product is replaced (as Redis was by Valkey).

How a request travels: `proxy` → `http-cache` → `web` → `php` (or `php-debug`).

`proxy` and `http-cache` together are the local stand-in for Fastly in production: TLS ends at the edge, then the
full page cache answers or passes the request on. Magento's Fastly module, Fastly's VCL and its purge API don't run
locally, so Magento talks to plain Varnish here, the setup Adobe supports outside Fastly.

| Service | Uses | Purpose |
|---|---|---|
| proxy | Caddy 2.11 | Listens on the http/https host ports, terminates TLS for `PROJECT_HOST` and passes requests to `http-cache` (Varnish can't do TLS itself). Redirects http to https. The official image, run with Caddy's built-in `reverse-proxy` command. |
| http-cache | Varnish 8.0 | Full page cache with Magento's VCL. Passes cache misses to `web` (set by `VARNISH_BACKEND_HOST` and `VARNISH_BACKEND_PORT`, so the image also works with other web servers). Skipped entirely when the `XDEBUG_SESSION` cookie is set. |
| web | nginx 1.30 | Web server. Sends PHP requests to `php`, or to `php-debug` when the `XDEBUG_SESSION` cookie is set. |
| php | PHP 8.5 (FPM) | FastCGI backend without Xdebug (fast). |
| php-debug | PHP 8.5 (FPM) + Xdebug | FastCGI backend with Xdebug. |
| database | MariaDB 12.3 | Database `magentodb` (user `magento` / `magento`, root password `root`). |
| search | OpenSearch 3.10 | Search engine. |
| cache | Valkey 9.0 | Cache backend (default cache and the page cache fallback). |
| session | Valkey 9.0 | Session storage. |
| queue | RabbitMQ 4.3 | Message queue for asynchronous operations. |
| mail | Mailpit 1.34 | Catches every email PHP sends; web UI on the mail UI port. |
| console | PHP 8.5 CLI | Shell as `appuser` with composer 2.10, n98-magerun2, the MariaDB client (`mariadb`), git. |
| console-debug | PHP 8.5 CLI + Xdebug | The same shell, with Xdebug. |

The versions follow the [Magento 2.4.9 system requirements](https://experienceleague.adobe.com/en/docs/commerce-operations/installation-guide/system-requirements).

## Xdebug

Xdebug connects to your IDE on port **9003** (the Xdebug 3 default).

`php-debug` and `console-debug` run the same images as `php` and `console`. Xdebug is installed in both
images but only loaded where `PHP_INI_SCAN_DIR` points PHP at its ini folder, which the two `-debug` services do
in `docker-compose.yml`. The normal containers don't load Xdebug at all, so they run at full speed.

### Web requests

Requests go to the debug PHP container only while the `XDEBUG_SESSION` cookie is set, and Varnish doesn't cache them,
so normal browsing stays fast. A browser extension such as
[Xdebug helper](https://chrome.google.com/webstore/detail/xdebug-helper/eadndfjplgieldjbigjakmdgkmoaaaoc)
sets and removes the cookie for you.

PhpStorm setup:
1. Settings → PHP → Debug: Xdebug port `9003`.
2. Settings → PHP → Servers: add a server named `_`, host `_`, port `80`, debugger Xdebug,
   tick "Use path mappings" and map the project root to `/app`.
   (PhpStorm can also create this for you on the first incoming connection.)

To debug:
1. Turn on "Debug" in the browser extension.
2. Click "Start Listening for PHP Debug Connections" in PhpStorm.
3. Reload the page.

### CLI

Run the command in the `console-debug` container instead of `console`:

```bash
docker compose exec console-debug bash
bin/magento <command>
```

## Trusted certificate

The `proxy` service ([Caddy](https://caddyserver.com/)) creates its own local certificate authority and issues the
certificate for `PROJECT_HOST` from it. Until your machine trusts that authority, the browser shows a warning.
Trust it once:

```bash
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt caddy-root.crt
```

Then add `caddy-root.crt` to your system's trusted authorities:

| System | Command |
|---|---|
| macOS | `sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain caddy-root.crt` |
| Windows (PowerShell as administrator) | `certutil -addstore -f ROOT caddy-root.crt` |
| Debian, Ubuntu | `sudo cp caddy-root.crt /usr/local/share/ca-certificates/ && sudo update-ca-certificates` |
| Arch, Manjaro, Fedora | `sudo trust anchor --store caddy-root.crt` |

Firefox, and Chrome on Linux, may keep their own list of authorities. If they still warn, import
`caddy-root.crt` in the browser's certificate settings (Authorities → Import, trust it for websites).
Restart the browser afterwards.

The authority is stored in the `proxy-data` volume, so it survives restarts and `docker compose down`. After
`docker compose down --volumes` Caddy creates a new one, which you need to trust again.

## Reaching the store from the containers

Inside the Docker network, `PROJECT_HOST` is the `proxy` service too, so code in the containers (like tests or
scripts in `console`) uses the same URL as the browser, `https://PROJECT_HOST:HTTPS_PORT/`. Magento's own URLs and
redirects then fit.

- **Names ending in `.localhost`, like the default `magento.localhost`:** curl, and PHP's curl extension, answer them
  with `127.0.0.1` without asking the network's DNS, so they can't connect. PHP's own streams (`file_get_contents()`,
  or Guzzle with its `StreamHandler`) do ask it. With curl, give the address yourself:
  `curl --resolve magento.localhost:443:$(getent hosts magento.localhost | cut -d' ' -f1) https://magento.localhost/`.
- **The certificate:** point the client at `caddy-root.crt` (see above), for example `curl --cacert caddy-root.crt`
  or Guzzle's `verify` option. Don't mount the `proxy-data` volume into other containers: it holds the authority's
  private key.

## SSH keys in the console

To install private packages over SSH, mount your keys in `docker-compose.override.yml`:

```yml
services:
  console:
    volumes:
      - ~/.ssh:/home/appuser/.ssh:ro

  console-debug:
    volumes:
      - ~/.ssh:/home/appuser/.ssh:ro
```

## Sharing the environment

`docker-compose.yml` on its own is a complete environment: put it in a project folder and run
`docker compose up -d --wait`. Docker Compose pulls the published images and never needs the `docker/` folder.
A fresh store needs nothing else either: the installer is part of the console image, so
`docker compose run --rm install` works with the compose file alone. That's why "New project" and "Existing
project" above only download it, instead of copying this repository into your project.

The published PHP images run as user id 1000. On a machine where the user id is different, build them
locally instead (see below), so files created in the containers belong to the right user.

## Building and publishing the images

To work on the images, clone this repository. The custom images are defined in `docker/`, and the services that
use them have both `build` and `image` in `docker-compose.yml`, so `docker compose build` builds them locally
under the same names.

Publishing is done by GitHub Actions (`.github/workflows/images.yml`), for amd64 and arm64 (Apple Silicon):
- **Pull requests** that change `docker/` build the images, without publishing.
- **Pushes to a version branch** (such as `2.4.9`) publish to Docker Hub when needed, see "Image tags" below.
- **"Run workflow"** in the GitHub Actions tab rebuilds and publishes a new build, for example to pick up
  security updates of the base images.

The workflow needs a Docker Hub access token with Read & Write permission, saved in the repository settings as
the secret `DOCKERHUB_TOKEN`.

There are four images: `http-cache`, `web`, `php` and `console`. The PHP ones are shared: `php-debug` uses the
`php` image, and `console-debug` and the `install` service use the `console` image. All other services run
official images unchanged.

Like the services, the images and their folders are named after their role: `docker/web` builds
`tkotosz/magento-dev-web` for the `web` service, and so on. Versions are only in the tags, so each image keeps
one Docker Hub repository across Magento versions. Which product version is inside (nginx 1.30, PHP 8.5, ...)
is in the `FROM` line of its Dockerfile and in the services table above.

### Image tags

Images are tagged `<Magento version>-<build number>`, for example `:2.4.9-1`. A published tag is never pushed again,
so a given `docker-compose.yml` always runs exactly the same images, and environments for other Magento versions
are never affected.

The build number is handled by CI, so you don't edit it by hand. When you push a change under `docker/`:
1. the workflow looks up the highest published `2.4.9-N` on Docker Hub and builds `2.4.9-(N+1)`,
2. publishes all images under that tag, so the whole environment shares one build number,
3. then commits the new tag into `docker-compose.yml` ("Publish images 2.4.9-2").

So after an image change, `git pull` once the workflow has finished. A tag that you set in `docker-compose.yml`
yourself and that isn't published yet is used as it is (that's also how the first `2.4.9-1` is published).
Changes outside `docker/` publish nothing. `.github/scripts/plan-image-release.py` has the exact rules.

Anyone with the updated `docker-compose.yml` gets the fix with a plain `docker compose up -d`: the new tag isn't
on their machine yet, so Docker Compose pulls it and recreates the affected containers.

### Your own user id

The PHP images run as `appuser` with user id 1000, so files created in the containers belong to user 1000 on
your machine. That's the first user account on most Linux systems and the default user in WSL, and Docker Desktop
on macOS maps file ownership to your Mac user anyway, so most people can use the published images as they are.

If `id -u` on your Linux machine says something else, build the PHP images with your ids. That needs the
`docker/` folder of this repository next to your `docker-compose.yml`. Put your ids in `.env`, so every later
build uses them too:

```bash
git clone --depth 1 --branch 2.4.9 https://github.com/tkotosz/docker-magento.git /tmp/docker-magento
cp -R /tmp/docker-magento/docker .
printf 'APP_USER_ID=%s\nAPP_GROUP_ID=%s\n' "$(id -u)" "$(id -g)" >> .env
docker compose build
```

Watch out: your local images have the same names as the published ones, and Docker Compose prefers pulling
them. After `docker compose pull`, or after updating to a `docker-compose.yml` with a new image tag, the
published images (user id 1000) replace your build. Run `docker compose build` again after either.
