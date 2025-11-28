import os
import math
import joblib

import pandas as pd

from impala.dbapi import connect

from sklearn.pipeline import Pipeline

from banco_precos.preprocessing.text import DSItemCleaner, DSItemCleanerTotal
from banco_precos.preprocessing.vectorizer import FastTextVectorizer

from banco_precos.model.pipelines import SimilarityPipelineLSH

from banco_precos.utils.utils import is_product
from banco_precos.utils.spark import initialize_job_spark
from banco_precos.utils.io import read_input_zipfile, read_vectorized_dataset

from datetime import date
from dateutil.relativedelta import relativedelta

import nltk

# INPUT
DEFAULT_ZIPFILE = "/mnt/data/licitacon_2020_01_24.zip"

# INTERMEDIARY
DEFAULT_FILTERED_CSV_FILE = "/mnt/data/licitacon_produtos_filtrados.csv"
DEFAULT_FILTERED_PARQUET_FILE = "/mnt/data/licitacon_produtos_filtrados.parquet"
INTERMEDIARY_CSV_FILEPATH = "/mnt/data/intermediary_vectorized_dataset.csv"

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


def read_from_hive(spark, logger=None):
    if TCE_HIVE_HOSTNAME is None:
        raise ValueError("Unable to find TCE_HIVE_HOSTNAME env variable. Please check your .env file.")

    logger.info("Connecting to Hive: hive2://%s:%s" % (TCE_HIVE_HOSTNAME, TCE_HIVE_PORT))
    # check if is simulated environment
    if TCE_HIVE_HOSTNAME == 'hive-server':
        conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT, auth_mechanism='PLAIN')
    else:
        conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT)

    logger.info("Reading data from Hive to Pandas")
    from datetime import date

    today = date.today()
    train_date = today - relativedelta(years=3)
    sdate = train_date.strftime("%Y-%m-%d")
    sql_query = "SELECT %s FROM %s.%s where DT_ABERTURA >= '%s'" % (",".join(REQUIRED_COLS), TCE_HIVE_DATABASE,TCE_HIVE_TABLE,sdate)
    #sql_query = "SELECT %s FROM %s.%s where DT_ABERTURA >= '2020-11-10'" % (",".join(REQUIRED_COLS), TCE_HIVE_DATABASE,TCE_HIVE_TABLE)
    #sql_query = "SELECT %s FROM %s.%s where cd_orgao=88004" % (",".join(REQUIRED_COLS), TCE_HIVE_DATABASE,TCE_HIVE_TABLE)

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

    # ---- 1. Filter out only records that represent products ---- #
    logger.info("Reading and filtering data input")
    df = read_from_hive(logger=logger, spark=spark)
    df = df.loc[df['DT_ABERTURA'] >= '2016']

    logger.info("Applying is_product rule")
    df['is_produto'] = df.apply(is_product, axis=1)

    filtered_df = df[df['is_produto']].copy()
    logger.info("Number of records: %d" % filtered_df.shape[0])

    # ---- 2. Read required data into a Pandas DataFrame ---- #
    logger.info("Reading filtered data input")
    # filtered_df = pd.read_csv(DEFAULT_FILTERED_CSV_FILE, usecols=required_cols, dtype='str')
    # filtered_df["DT_ABERTURA"] = pd.to_datetime(filtered_df["DT_ABERTURA"], format='%Y-%m-%d', errors='coerce')
    filtered_df.set_index("ID_ITEM", inplace=True)
    filtered_df.index = filtered_df.index.astype(int)

    # ---- 3. Initialize pre-processing pipeline (Scikit learn)---- #
    estimators = [('ds_item_cleaner', DSItemCleaner()),
                  ('ds_item_total', DSItemCleanerTotal()),
                  ('fasttext_model', FastTextVectorizer(size=WV_SIZE))]

    logger.info("Training pre-process pipeline (Python Scikit-Learn)")
    preprocess_pipeline = Pipeline(estimators)
    preprocess_pipeline.fit(filtered_df)

    # ---- 4. Save sklearn pipeline to disk ---- #
    logger.info("Saving pipeline to disk: %s" % SKLEARN_PIPELINE_FILEPATH)
    joblib.dump(preprocess_pipeline, SKLEARN_PIPELINE_FILEPATH)

    # ---- 5. Save transformed DF to disk ---- #
    logger.info("Transforming original DataFrame")
    transformed_df = preprocess_pipeline.transform(filtered_df)
    filtered_df.drop(columns=['DS_ITEM_CLEAN'], inplace=True)
    filtered_df.drop(columns=['DS_ITEM'], inplace=True)

    filtered_df.rename(columns={'DS_ITEM_TOTAL': 'DS_ITEM'}, inplace=True)

    logger.info("Saving transformed DataFrame to disk: %s" % INTERMEDIARY_CSV_FILEPATH)
    # transformed_df.to_csv(INTERMEDIARY_CSV_FILEPATH)
    # transformed_df = pd.read_csv(INTERMEDIARY_CSV_FILEPATH).set_index("ID_ITEM")

    indexed_data = pd.merge(transformed_df, filtered_df, how="left", left_index=True, right_index=True)
    indexed_data.to_csv(OUTPUT_INDEXED_DATA)

    # TODO: Remove all intermediary files
    # os.remove(INTERMEDIARY_CSV_FILEPATH)


if __name__ == '__main__':
    main()
