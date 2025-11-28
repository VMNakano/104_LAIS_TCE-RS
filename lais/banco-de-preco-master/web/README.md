# Web app

Aplicação web para utilização e testes das buscas através dos modelos que comunica com API Rest disponível em `/processing/src/api`.

Rode os seguintes comandos:
```
docker-compose build web
docker run -it -p 8092:80 --rm --name test tcers_web
```
Após executá-los, você será capaz de abrir a interface no link http://localhost:8092 .
Não esqueça que, para a aplicação funcionar, também será necessário ter a API rodando, seguindo as instruções do [README principal](https://github.com/Data-Science-Brigade/tce-rs#setup).

URL da api: `web/src/services/http.js:6`, `baseURL`
