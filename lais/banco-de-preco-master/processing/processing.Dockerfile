# Pyspark image from https://hub.docker.com/r/datasciencebrigade/pyspark-image
FROM scm.tce.rs.gov.br/datasciencebrigade/pyspark-image:1.2

COPY conf/jars/* $SPARK_HOME/jars/
COPY conf/hadoop/ $HADOOP_CONF_DIR/

WORKDIR /mnt/code

COPY src/python/banco_precos ./banco_precos
COPY src/api ./api
COPY src/scripts ./scripts

RUN curl -sL https://deb.nodesource.com/setup_12.x  | bash -
RUN apt-get -y install gcc g++ libsasl2-modules libsasl2-dev sasl2-bin nodejs
RUN npm install apidoc http-server -g
RUN mkdir docs && mkdir docs/api
RUN apidoc -i api -o docs/api

COPY requirements.txt requirements.txt
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

CMD ["ipython3", "/mnt/code/api/main.py"]

EXPOSE 5000 9090
