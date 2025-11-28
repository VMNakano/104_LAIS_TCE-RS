#!/bin/bash

hdfs dfs -mkdir /data
hdfs dfs -put /mnt/data/sample_data/2020_sample.csv /data/

hdfs dfs -mkdir /tmp
hdfs dfs -mkdir -p /user/hive/warehouse
hdfs dfs -chmod g+w /tmp
hdfs dfs -chmod g+w /user/hive/warehouse

#Start Hive
# $HIVE_HOME/bin/schematool -dbType derby -initSchema
$HIVE_HOME/bin/hiveserver2 --hiveconf hive.server2.enable.doAs=false
