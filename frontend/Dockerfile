FROM node:22-alpine AS base
WORKDIR /app

FROM base AS deps
COPY package.json package-lock.json* ./
RUN npm install

FROM deps AS dev
COPY . .
EXPOSE 3000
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
CMD ["node", "server.js"]
