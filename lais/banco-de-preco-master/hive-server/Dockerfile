FROM bde2020/hive:2.3.2-postgresql-metastore


COPY create_table.hql /opt/hive/scripts/create_table.hql
COPY start-hive.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/start-hive.sh

EXPOSE 10000
EXPOSE 10002

CMD start-hive.sh
