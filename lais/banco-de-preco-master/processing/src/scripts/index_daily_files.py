import os
import math
import joblib
import nltk

import pandas as pd

from impala.dbapi import connect
from sklearn.pipeline import Pipeline

from banco_precos.preprocessing.text import DSItemCleaner
from banco_precos.preprocessing.vectorizer import FastTextVectorizer

from banco_precos.model.pipelines import SimilarityPipelineLSH

from banco_precos.utils.utils import is_product
from banco_precos.utils.spark import initialize_job_spark
from banco_precos.utils.io import read_input_zipfile, read_vectorized_dataset

import joblib
from datetime import datetime, timedelta

# INPUT
DEFAULT_ZIPFILE = "/mnt/data/licitacon_2020_01_24.zip"

# INTERMEDIARY
DEFAULT_FILTERED_CSV_FILE = "/mnt/data/licitacon_produtos_filtrados.csv"
DEFAULT_FILTERED_PARQUET_FILE = "/mnt/data/licitacon_produtos_filtrados.parquet"
INTERMEDIARY_CSV_FILEPATH = "/mnt/data/intermediary_vectorized_dataset.csv"

# Indexed dataframe
DEFAULT_INDEXED_DATA_FILEPATH = "/mnt/data/indexed_data.csv"

# OUTPUT
SKLEARN_PIPELINE_FILEPATH = "/mnt/data/preprocess_pipeline.joblib"
OUTPUT_INDEXED_DATA = "/mnt/data/indexed_data.csv"

# Number of dimensions of Word Vectors
WV_SIZE = 16

TCE_HIVE_HOSTNAME = os.environ.get('TCE_HIVE_HOSTNAME')
TCE_HIVE_PORT = int(os.environ.get('TCE_HIVE_PORT'))
TCE_HIVE_USERNAME = os.environ.get('TCE_HIVE_USERNAME')
TCE_HIVE_PASSWORD = os.environ.get('TCE_HIVE_PASSWORD')
TCE_HIVE_DATABASE = os.environ.get('TCE_HIVE_DATABASE')
TCE_HIVE_TABLE = os.environ.get('TCE_HIVE_TABLE')

REQUIRED_COLS = ['ID_ITEM', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO', 'QT_ITENS',
                 'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                 'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO',
                 'NOME_MUNICIPIO', 'NOME', 'DS_OBJETO', 'TP_OBJETO', 'NATUREZA_DESPESA','SERVICO_AUDITORIA']


def read_from_hive(logger=None, last_date_read=None):
    if TCE_HIVE_HOSTNAME is None:
        raise ValueError("Unable to find TCE_HIVE_HOSTNAME env variable. Please check your .env file.")

    logger.info("Connecting to Hive: hive2://%s:%s" % (TCE_HIVE_HOSTNAME, TCE_HIVE_PORT))
    # check if is simulated environment
    if TCE_HIVE_HOSTNAME == 'hive-server':
        conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT, auth_mechanism='PLAIN')
    else:
        conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT)

    logger.info("Reading data from Hive to Pandas")
    # uncomment to use specific date
    # date = '2020-01-06 00:00:00'
    #date = (datetime.today() - timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')
    if last_date_read is None:
        date = (datetime.today() - timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')
    else:
        date = last_date_read

    sql_query = "SELECT %s FROM %s.%s WHERE DT_ABERTURA >" % (
        ",".join(REQUIRED_COLS), TCE_HIVE_DATABASE, TCE_HIVE_TABLE)

    sql_query = sql_query + "TO_DATE('%s')" % date

    logger.info("HQL Query: %s" % sql_query)
    df = pd.read_sql(sql_query, conn)

    # Convert all column names to upper case to match old format
    df.columns = [col.upper() for col in df.columns]
    df['DT_ABERTURA'] = pd.to_datetime(df['DT_ABERTURA'])

    logger.info("Number of records: %d" % df.shape[0])
    return df


def main():

    spark, logger = initialize_job_spark(package='scripts')
    spark.sparkContext.setLogLevel("INFO")

    nltk.download('rslp')

    # ---- 1. read indexed DF from disk ---- #
    indexed_data = pd.read_csv(DEFAULT_INDEXED_DATA_FILEPATH)
    last_date = indexed_data['DT_ABERTURA'].max()
    logger.info("Last item date found: %s" % (last_date))

    # ---- 2. Filter out only records that represent products ---- #
    logger.info("Reading and filtering data input")
    df = read_from_hive(logger=logger,last_date_read=last_date)

    if df.shape[0] == 0:
        logger.info("No new data was found")
        return None

    logger.info("Applying is_product rule")
    df['is_produto'] = df.apply(is_product, axis=1)

    filtered_df = df[df['is_produto']].copy()
    logger.info("Number of records: %d" % filtered_df.shape[0])

    # ---- 3. Read required data into a Pandas DataFrame ---- #
    logger.info("Reading filtered data input")
    filtered_df.set_index("ID_ITEM", inplace=True)
    filtered_df.index = filtered_df.index.astype(int)

    # ---- 4. Initialize preprocess pipeline ---- #
    preprocess_pipeline = joblib.load(SKLEARN_PIPELINE_FILEPATH)


    # ---- 5. Merge & Save transformed DF to disk ---- #
    logger.info("Transforming daily DataFrame")
    #filtered_df.to_csv('/mnt/data/fdf.csv')

    transformed_df = preprocess_pipeline.transform(filtered_df)
    transformed_df = transformed_df.rename(columns={0: '0',
                                                    1: '1',
                                                    2: '2',
                                                    3: '3',
                                                    4: '4',
                                                    5: '5',
                                                    6: '6',
                                                    7: '7',
                                                    8: '8',
                                                    9: '9',
                                                    10: '10',
                                                    11: '11',
                                                    12: '12',
                                                    13: '13',
                                                    14: '14',
                                                    15: '15',
                                                    })

    transformed_df = transformed_df.merge(filtered_df, on=['ID_ITEM','DS_ITEM_CLEAN'])
    logger.info("Saving updated DataFrame")
    indexed_data = indexed_data.append(transformed_df)
    indexed_data.to_csv(OUTPUT_INDEXED_DATA)
    #transformed_df.to_csv('/mnt/data/tdf.csv')

if __name__ == '__main__':
    main()
