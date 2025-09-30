# Build stage
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build  # creates /app/dist

# Serve stage
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
RUN printf "server { \n\
  listen 80; \n\
  server_name _; \n\
  root /usr/share/nginx/html; \n\
  location / { try_files \$uri /index.html; } \n\
}" > /etc/nginx/conf.d/default.conf
EXPOSE 80