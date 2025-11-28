FROM tbaltrushaitis/ubuntu-nodejs:latest as build-stage
USER root

WORKDIR /mnt/code/web

COPY package*.json ./

RUN npm install

COPY . .

RUN npm run build

FROM nginx:stable-alpine as production-stage
COPY --from=build-stage /mnt/code/web/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
