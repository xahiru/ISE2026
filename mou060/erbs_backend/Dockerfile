FROM node:24-bookworm-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends openssl \
    && rm -rf /var/lib/apt/lists/*

COPY --chown=node:node package.json package-lock.json ./
COPY --chown=node:node prisma ./prisma

RUN DATABASE_URL='postgresql://build:build@127.0.0.1:5432/build?schema=public' \
    DIRECT_URL='postgresql://build:build@127.0.0.1:5432/build?schema=public' \
    npm ci --include=dev

RUN DATABASE_URL='postgresql://build:build@127.0.0.1:5432/build?schema=public' \
    DIRECT_URL='postgresql://build:build@127.0.0.1:5432/build?schema=public' \
    npm run prisma:generate

COPY --chown=node:node src ./src

ENV NODE_ENV=production
ENV PORT=5000

EXPOSE 5000

USER node

CMD ["npm", "start"]
