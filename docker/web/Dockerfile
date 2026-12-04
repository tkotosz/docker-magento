FROM nginx:1.30-alpine

# Values used by /etc/nginx/templates/default.conf.template (rendered by envsubst on start)
ENV FPM_HOST=php
ENV FPM_PORT=9000
ENV FPM_DEBUG_HOST=php-debug
ENV FPM_DEBUG_PORT=9000

COPY root /

EXPOSE 80
