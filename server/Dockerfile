FROM node:18-alpine

WORKDIR /app

# Copy server package files
COPY server/package*.json ./

# Install node dependencies
RUN npm ci --only=production

# Copy server files and static public web assets
COPY server ./

EXPOSE 3000

ENV PORT=3000
ENV PYTHON_BACKEND_URL=http://backend:8000

CMD ["node", "server.js"]
