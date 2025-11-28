# Serviço processing

Esse container contêm todos o código-fonte e scripts necessários para rodar os algoritmos que identificam sobrepreço.

## Scripts

Abaixo, seguem algumas instruções de como rodar o workflow completo e de como testar/validar as saídas.

### Setup


1. Se ainda não tiver, crie o arquivo `.env` na raiz do projeto. Há um template no arquivo `.env.example`.

2. Garanta que as variáveis do `.env` estejam configuradas corretamente.

Preste atencial especial ao parâmetro `DATA_VOLUME`, que deve indicar um caminho absoluto no computador onde
os dados do projeto estão armazenados.

3. De build nos containers:

```
docker-compose build
```

4. Faça download do arquivo `tce-banco-precos-modelos-20200207.zip` [(link)]() e descompata para a pasta de dados do projeto (caminho indicado no `DATA_VOLUME`). Este zip contém três arquivos/diretórios importantes:

- preprocess_pipeline.joblib: Pipeline Machine Learning para pre-processamento dos textos
- indexed_data.csv: Dados indexados para facilitar a busca
- dist.zip: projeto javascript que contém o frontend da aplicação

5. Descompacte o arquivo dist.zip para alguma pasta desejada ou coloque-a em um servidor HTTP com as portas de acesso devidamente configuradas. Esta pasta contém os arquivos HTML e javascript que podem ser abertos no navegador.


### Visualizar a busca

Para visualizar e validar os resultados dos algoritmos:

1. Suba o servidor da API:

```
docker-compose up processing
```

Aguarde até a mensagem de que o servidor está ativo e escutando requisições `0.0.0.0:5000`.

2. Caso o frontend e a API estejam em máquinas diferentes, abra o arquivo `index.js` e substitua todas as ocorrências da URL `localhost:5000` pela URL da máquina onde a API está rodando.

3. Acesse o index.html do projeto pelo navegador e efetue as buscas, aplicando os filtros desejados

4. Para acessar a página de resultados aleatórios, acesse a página: `http://<IP do servidor>/index.html/Random`


## Treinamento do modelo

Siga os passos abaixo caso seja necessário retreinar o algoritmo:

1. Faça download dos dados mais recentes a partir do [GDrive do projeto](https://drive.google.com/drive/u/0/folders/1ID0Sj64h-_CGkcM4oTLFQg9XXs7Yv1hr). A versão atual é o zip: `licitacon_2020_01_24.zip`, com dados compilados do Licitacon de 2016 até 24/01/2020.

2. Coloque este arquivo zip dentro da pasta de dados do projeto (indicado pela variável `DATA_VOLUME`)

3. Rode o treinamento com o comando abaixo:

```
docker-compose run --rm processing ipython3 scripts/train.py
```

O treinamento dura em torno de 20 minutos, e irá gerar dois arquivos:
- preprocess_pipeline.joblib: Pipeline Machine Learning para pre-processamento dos textos
- indexed_data.csv: Dados indexados para facilitar a busca

Estes arquivos são consultados pela API.
