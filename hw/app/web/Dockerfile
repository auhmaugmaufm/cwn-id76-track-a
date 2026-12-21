FROM node:22-bookworm-slim
ENV NEXT_TELEMETRY_DISABLED=1 TZ=Asia/Bangkok
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build && chown -R node:node /app/.next
USER node
EXPOSE 3430
CMD ["npm","start"]
