# Frontend Dockerfile for PSBET Arena
FROM node:18-alpine

# Set working directory
WORKDIR /app

# Copy package files
COPY package.json yarn.lock* package-lock.json* ./

# Install dependencies
RUN if [ -f yarn.lock ]; then yarn install --frozen-lockfile; \
    elif [ -f package-lock.json ]; then npm ci; \
    else npm install; fi

# Copy application code
COPY . .

# Expose port
EXPOSE 3000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD node -e "require('http').get({host: '127.0.0.1', port: 3000, family: 4}, (r) => {if (r.statusCode !== 200) throw new Error(r.statusCode)})"

# Start development server
CMD ["npm", "start"]

