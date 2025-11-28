# SIMULAÇÃO DO TREINAMENTO

Caso não esteja rodando dentro da rede TCE, é possível simular o treinamento. Para isto siga os passos abaixo:

1. Nesta simulação, o arquivo `sample_data/2020_sample.csv` é usado para treinar o algoritmo. Caso deseje fazer um teste mais realista, substitua este arquivo por um arquivo maior ou altere o script `hive-server/start-hive.sh`, adicionando comandos `hdfs dfs -put <caminho-para-arquivo-csv-desejado> /data/` para adicionar os arquivos desejados.

   Importante: Caso utilize outro arquivo para simular o treinamento, certifique-se de que as colunas do arquivo estão na ordem exata descrita pelo script `hive-server/create_table.hql`.

2. Em um terminal, inicialize o servidor Hive local:

```
docker-compose -f docker-compose-hive.yml build
docker-compose -f docker-compose-hive.yml up
```

OU, caso esteja em um sistema Unix, rode:

```
make up-hive
```

Esse comando irá inicializar vários containers relacionados (Hadoop namenode, Hadoop datanode, hive-metastore-postgresql, hive-metastore, hive-server).
Por padrão, estes comandos também subirão uma pequena amostra de dados para o Hadoop (localizada na pasta `sample_data/`).

3. Abra outro terminal e inicialize a tabela `sandbox_dsb.datatable` no servidor Hive:

```
docker-compose -f docker-compose-hive.yml exec hive-server bash -c "beeline -u jdbc:hive2://hive-server:10000 -f /opt/hive/scripts/create_table.hql;"
```

OU, caso esteja em um sistema Unix, rode:

```
make create-table
```

4. Rode o script para treinar o algoritmo com uma pequena amostra de dados:

```
docker-compose run --rm processing ipython3 scripts/train.py
```

OU

```
make train
```
