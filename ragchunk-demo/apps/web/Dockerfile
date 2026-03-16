FROM node:18-alpine

WORKDIR /app

ENV NODE_ENV=production

# Copy package files
COPY package.json package-lock.json ./

# Install dependencies
RUN npm ci

# Copy application
COPY . .

# Build production assets
RUN npm run build

# Expose port
EXPOSE 3000

# Run production server
CMD ["npm", "run", "start"]

