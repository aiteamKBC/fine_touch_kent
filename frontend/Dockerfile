# One-shot build image (spec §19.2 `frontend-build`): builds the SPA and copies
# dist/ to the shared `webroot` volume and dist/index.html into the backend
# templates volume as spa_shell.html. The compose wiring is done in Phase 8.
FROM node:24-alpine

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .

CMD ["sh", "-c", "npm run build && rm -rf /webroot/* && cp -r dist/. /webroot/ && cp dist/index.html /shell/spa_shell.html"]
