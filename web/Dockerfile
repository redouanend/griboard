# syntax=docker/dockerfile:1
# B0d: production image of the site (Next.js `standalone`), built by the CI
# (.github/workflows/images.yml), never on the VPS (4 GB of memory).
#   docker build -t griboard-web web
FROM node:24-bookworm-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci --no-audit --no-fund
COPY . .
# /api/* is routed by Caddy in production; the rewrite of next.config.ts (fixed at build time)
# still points at the API service for a request that would reach Next directly
# SEC1: GRIBOARD_ENV=production closes the /dev/* pages (404), read by next.config.ts at build
ENV NEXT_STANDALONE=1 \
    NEXT_TELEMETRY_DISABLED=1 \
    GRIBOARD_ENV=production \
    API_INTERNAL_URL=http://api:8000
RUN npm run build

FROM node:24-bookworm-slim
WORKDIR /app
ENV NODE_ENV=production \
    GRIBOARD_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0 \
    PORT=3000
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
COPY --from=build --chown=node:node /app/public ./public
USER node
EXPOSE 3000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
    CMD ["node", "-e", "fetch('http://127.0.0.1:3000/').then(r=>process.exit(r.ok?0:1),()=>process.exit(1))"]
CMD ["node", "server.js"]
