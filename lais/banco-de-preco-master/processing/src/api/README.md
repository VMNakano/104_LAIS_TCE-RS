# API

Para simular a API, abra o container `processing` e inicialize o servidor Flask:

```
docker-compose build
docker-compose run --rm --service-ports processing ipython3 /mnt/code/api/main.py
```

Abra um outro terminal e submeta a query desejada com curl:

```
curl -i -H "Content-Type: application/json" -X POST -d '{"item_description":"açúcar cristal 5kg"}' http://localhost:5000/search
```

Veja os resultados em JSON na sua tela.

# Documentação API

A documentação da API será gerada automaticamente pela lib `apidoc` no build do container processing e gerar arquivos estáticos a serem mantidos na pasta `docs/api`.

Através da lib `http-server` a documentação será servida na porta 9090:

```
docker-compose build processing
docker-compose run -p 9090:9090 --rm processing http-server --port=9090 docs/api
```

É recomendado atualizar, quando necessário, a URL final de acesso a API no arquivo `/processing/src/api/apidoc.json` (linha 6) para refletir o endereço correto de acesso ao serviço.