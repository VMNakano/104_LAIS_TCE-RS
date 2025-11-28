# Pyspark image from https://hub.docker.com/r/datasciencebrigade/pyspark-image
FROM datasciencebrigade/pyspark-image:1.2

COPY conf/jars/* $SPARK_HOME/jars/
COPY conf/hadoop/ $HADOOP_CONF_DIR/

WORKDIR /mnt/code


COPY ./src .

RUN apt-get -y install curl
RUN curl -sL https://deb.nodesource.com/setup_12.x  | bash -
RUN apt-get -y install gcc g++ libsasl2-modules libsasl2-dev sasl2-bin nodejs
RUN npm install apidoc http-server -g
RUN mkdir docs && mkdir docs/api
RUN apidoc -i api -o docs/api


COPY requirements.txt requirements.txt
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

CMD ["bash"]

EXPOSE 5000 9090

