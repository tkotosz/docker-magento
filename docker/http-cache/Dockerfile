# The official varnish image with Magento's VCL (see the comment at the top of default.vcl)
FROM varnish:8.0

# Where cache misses go; override them with environment variables to use this image with another web server
ENV VARNISH_BACKEND_HOST=web
ENV VARNISH_BACKEND_PORT=80

COPY default.vcl /etc/varnish/default.vcl
