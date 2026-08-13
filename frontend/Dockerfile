FROM node:22-alpine AS base
WORKDIR /app

FROM base AS deps
COPY package.json package-lock.json* ./
# `npm ci` (no `npm install`) para una imagen reproducible: instala
# exactamente lo que dice package-lock.json, nunca resuelve ni actualiza
# versiones por su cuenta (Fase 15 — revisión de Docker de producción).
RUN npm ci

FROM deps AS dev
COPY . .
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget --spider -q http://localhost:3000/ || exit 1
CMD ["npm", "run", "dev"]

FROM deps AS builder
COPY . .
RUN npm run build

FROM base AS runner
ENV NODE_ENV=production
RUN addgroup --system --gid 1001 happyface && adduser --system --uid 1001 happyface
COPY --from=builder /app/public ./public
COPY --from=builder --chown=happyface:happyface /app/.next/standalone ./
COPY --from=builder --chown=happyface:happyface /app/.next/static ./.next/static
USER happyface
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget --spider -q http://localhost:3000/ || exit 1
CMD ["node", "server.js"]
