FROM node:24-alpine AS build
WORKDIR /web
COPY frontend/package*.json ./
RUN --mount=type=secret,id=trust if [ -f /run/secrets/trust ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/trust; fi; npm ci --no-audit
COPY frontend/ ./
RUN npm run build
FROM nginx:alpine
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/dist /usr/share/nginx/html
