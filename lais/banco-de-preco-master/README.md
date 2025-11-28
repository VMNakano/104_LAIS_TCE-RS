# tce-rs
Tribunal de Contas do Estado do Rio Grande do Sul

## Escopo 01: Sobrepreço de produtos em licitações

Identificar sobrepreços de produtos em licitações com base nos dados do LicitaCon.


## Dados

- Os dados do projeto podem ser encontrados na pasta [Dados Banco de Precos](https://drive.google.com/drive/folders/1ID0Sj64h-_CGkcM4oTLFQg9XXs7Yv1hr)

### Setup


1. Se ainda não tiver, crie o arquivo `.env` na raiz do projeto. Há um template no arquivo `.env.example`.

2. Garanta que as variáveis do `.env` estejam configuradas corretamente. Preste um atenção especial ao parâmetro `DATA_VOLUME`, que deve indicar um caminho absoluto no computador onde
os dados do projeto estão armazenados. Exemplo: se a pasta de dados ficará no diretório `/home/user/dados-banco-precos`, configure `DATA_VOLUME=/home/user/dados-banco-precos`

3. De build nos containers:

```
docker-compose build
```

4. Faça download do arquivo `tce-banco-precos-modelos-20200207.zip` [(link)](https://drive.google.com/drive/u/0/folders/1ID0Sj64h-_CGkcM4oTLFQg9XXs7Yv1hr) e descompacta para a pasta de dados do projeto (caminho indicado no `DATA_VOLUME`). Este zip contém três arquivos/diretórios importantes:

- `preprocess_pipeline.joblib`: Pipeline Machine Learning para pre-processamento dos textos
- `indexed_data.csv`: Dados indexados para facilitar a busca
- `dist.zip`: projeto javascript que contém o frontend da aplicação

5. Descompacte o arquivo dist.zip para alguma pasta desejada ou coloque-a em um servidor HTTP com as portas de acesso devidamente configuradas. Esta pasta contém os arquivos HTML e javascript que podem ser abertos no navegador.


### Visualizar a busca

Para visualizar e validar os resultados dos algoritmos:

1. Suba o servidor da API:

```
docker-compose up processing
```

Aguarde até a mensagem de que o servidor está ativo e escutando requisições `0.0.0.0:5000`.

2. Caso o frontend e a API estejam em máquinas diferentes, abra o arquivo `index.js` e substitua todas as ocorrências da URL `localhost:5000` pela URL da máquina onde a API está rodando.

3. Acesse o index.html do projeto pelo navegador e efetue as buscas, aplicando os filtros desejados.

4. Para acessar a página de resultados aleatórios, acesse a página: `file://<caminho-pra-pasta-dist>/dist/index.html#/Random` ou `http://<IP da aplicação web>/index.html#/Random`, caso a aplicação esteja hospedada em um servidor HTTP.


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

## Indexação de novos dados

O treinamento do algoritmo não precisa ocorrer todos os dias, uma frequência de treinamento de uma vez por mês deve ser suficiente.

Entretanto, se o treinamento não for feito todos os dias, é preciso indexar **diariamente** os novos dados de produtos licitados que chegam via Licitacon. Para isto, configure um cron job para que o script abaixo seja executado todos os dias:

```
docker-compose run --rm processing ipython3 scripts/index_daily_files.py
```

Esse script irá ler os dados recebido no dia anterior (via Hive), aplicar o pre-processamento e o modelo ML pre-treinado à estes dados e salvá-los já indexados no arquivo `${DATA_VOLUME}/indexed_data.csv`. Isto permitirá que a API e a interface web do projeto sempre estejam atualizados e mostrem os registros mais recentes nas buscas.

## API e Interface Web

Para visualizar e validar os resultados dos algoritmos:

1. Suba o servidor da API:

```
docker-compose up processing
```

Aguarde a mensagem de que o servidor está ativo e escutando requisições `0.0.0.0:5000`.

2. Para subir a interface web localmente, rode:

```
docker-compose up web
```

3. Caso o frontend e a API estejam em máquinas diferentes, abra o arquivo `index.js` e substitua todas as ocorrências da URL `localhost:5000` pela URL da máquina onde a API está rodando.

4. Acesse a página do projeto pelo navegador (`http://<IP da aplicação web>/index.html` ou `file://<caminho-pra-pasta-dist>/dist/index.html`) e efetue as buscas, aplicando os filtros desejados.

5. Para acessar a página de resultados aleatórios, acesse a página: `file://<caminho-pra-pasta-dist>/dist/index.html#/Random` ou `http://<IP da aplicação web>/index.html#/Random`, caso a aplicação esteja hospedada em um servidor HTTP.


## Como executar os notebooks?

1. Instale o Docker. Instruções para [Ubuntu](https://www.digitalocean.com/community/tutorials/how-to-install-and-use-docker-on-ubuntu-18-04) e [Windows](https://docs.docker.com/docker-for-windows/install/)

2. Instale o [Docker Compose](https://docs.docker.com/compose/install/), caso não tenha sido instalado junto com o Docker.

3. Crie um arquivo `.env` com o conteúdo do arquivo de exemplo (`.env.example`)

- Este arquivo contém parâmetros e configurações de portas TCP que serão utilizados pelo Docker
- O parâmetro mais importante é o `DATA_VOLUME`, que indica a pasta no seu computador onde os dados (.csv, .zip etc) estão armazenados.

4. Dê build no projeto:

```console
cd <pasta do projeto>
docker-compose build
```

5. Suba o servidor Jupyter:

```console
docker-compose up
```

6. Acesse a URL que aparecerá no console.
