# PHP images for the Magento dev environment.
#
# One chain of stages builds both kinds of PHP container; docker-compose.yml picks one with `target`:
# - target "fpm":     php-fpm (web requests)
# - target "console": php-fpm image plus dev tools, running `sleep infinity` so you can exec into it
#                     (the official php-fpm image already contains the full php command line)
#
# Xdebug is installed in both but not loaded: the -debug services in docker-compose.yml load it
# with PHP_INI_SCAN_DIR (see root/usr/local/etc/php/xdebug.d/xdebug.ini).
#
#   php:8.5-fpm-alpine
#    └─ base        required PHP extensions
#        └─ dev     Mailpit sendmail, appuser, Xdebug (not loaded), ini files
#            ├─ fpm
#            └─ console   + tools, composer, n98-magerun2

###########################################
## Base image for Magento:
## - install required php extensions
###########################################
FROM php:8.5-fpm-alpine AS base

# Install php extension installer tool
# See https://github.com/mlocati/docker-php-extension-installer
COPY --from=mlocati/php-extension-installer:2.13 /usr/bin/install-php-extensions /usr/local/bin/

# Install required PHP extensions (already compiled-in ones are skipped)
# See https://experienceleague.adobe.com/en/docs/commerce-operations/installation-guide/system-requirements
RUN install-php-extensions \
  bcmath \
  ctype \
  curl \
  dom \
  fileinfo \
  filter \
  ftp \
  gd \
  hash \
  iconv \
  intl \
  json \
  libxml \
  mbstring \
  openssl \
  pcre \
  pdo_mysql \
  simplexml \
  soap \
  sockets \
  sodium \
  spl \
  tokenizer \
  xmlwriter \
  xsl \
  zip \
  zlib

# Install additional PHP extensions
# - pcntl: parallel indexing
# - igbinary: faster cache serializer (Magento 2.4.9 configures it, and falls back to serialize() without it)
# - redis: faster Valkey client for cache and sessions
# - imagick: optional ImageMagick image adapter
# (OPcache is always built in since PHP 8.5)
RUN install-php-extensions \
  pcntl \
  igbinary \
  redis \
  imagick


#######################################
## Dev image:
## - send all mail to Mailpit
## - create appuser (host user id); php-fpm runs as appuser
## - install Xdebug without loading it
## - php and php-fpm configuration
#######################################
FROM base AS dev

# Use Mailpit's sendmail command for PHP's mail()
# The SMTP address comes from MP_SENDMAIL_SMTP_ADDR (set in docker-compose.yml)
# See https://mailpit.axllent.org/docs/install/sendmail/
COPY --from=axllent/mailpit:v1.34 /mailpit /usr/local/bin/mailpit
RUN echo 'sendmail_path = "/usr/local/bin/mailpit sendmail -t"' > /usr/local/etc/php/conf.d/sendmail.ini

# bash: the shell for appuser, also handy when you exec into any PHP container
RUN apk add --no-cache bash

# Create app user
ARG APP_USER_ID=1000
ARG APP_GROUP_ID=1000
RUN addgroup -g ${APP_GROUP_ID} appuser \
    && adduser -u ${APP_USER_ID} -G appuser -h /home/appuser -s /bin/bash -D appuser

# Install Xdebug, but remove the ini file that loads it everywhere:
# its own ini lives in /usr/local/etc/php/xdebug.d, which only the -debug services read
RUN install-php-extensions xdebug \
    && rm /usr/local/etc/php/conf.d/docker-php-ext-xdebug.ini

# Add configurations (php.ini, opcache, php-fpm pool, xdebug.d)
COPY root /


###################################################
## php-fpm image (target "fpm")
###################################################
FROM dev AS fpm

WORKDIR /app

EXPOSE 9000

# Runs php-fpm (the command of the official image)


###################################################
## Console image (target "console")
###################################################
FROM dev AS console

# Install additional tools
RUN apk add --no-cache \
    # mysql/mysqldump cli to reach the database container
    mariadb-client \
    # required for patch applies
    patch \
    git \
    # required for composer install
    zip \
    unzip \
    openssh-client

# Configure bash prompt
RUN echo 'export PS1="\u@\h:\w$ "' >> /home/appuser/.bashrc

# Owned by appuser so the composer-cache volume is writable
RUN mkdir -p /home/appuser/.cache/composer \
    && chown -R appuser:appuser /home/appuser/.cache

# Install composer
COPY --from=composer:2.10 /usr/bin/composer /usr/bin/composer

# Install n98-magerun2
RUN curl -fsSL -o /usr/local/bin/n98-magerun2 https://files.magerun.net/n98-magerun2.phar \
  && chmod +x /usr/local/bin/n98-magerun2 \
  && ln -s /usr/local/bin/n98-magerun2 /usr/local/bin/magerun2

# Add console configurations (no memory limit, magento-install script)
COPY root-console /

WORKDIR /app

# Work as appuser by default: `docker compose exec console bash` is appuser, root needs --user=root
USER appuser

# Keep the container running so you can exec into it (php-fpm is installed but never started)
CMD ["sleep", "infinity"]
