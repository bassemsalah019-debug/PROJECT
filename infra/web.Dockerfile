# FaultLens web image (Next.js). Dev-oriented for the local stack; a multi-stage
# production build (next build -> standalone) is added when we deploy.
FROM node:22-alpine

WORKDIR /app/apps/web

# Install deps first for layer caching.
COPY apps/web/package.json apps/web/package-lock.json* ./
RUN npm install

# App source.
COPY apps/web ./

ENV NEXT_TELEMETRY_DISABLED=1
EXPOSE 3000
CMD ["npm", "run", "dev"]
