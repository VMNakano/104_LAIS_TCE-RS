import math
import argparse
import zipfile
import numpy as np
import pandas as pd
from fuzzywuzzy import fuzz

from sklearn.pipeline import Pipeline
from sklearn.metrics.pairwise import cosine_distances
from sklearn.metrics.pairwise import cosine_similarity

from pyspark.sql import SQLContext
from pyspark.sql.types import *
import pyspark.sql.functions as F

from banco_precos.preprocessing.text import DSItemCleaner
from banco_precos.preprocessing.vectorizer import FastTextVectorizer

from banco_precos.model.pipelines import SimilarityPipelineLSH
from banco_precos.utils.spark import initialize_job_spark
from banco_precos.utils.io import DataAggregator

# Hashing column Number
HASHING_COLUMN_NUMBER = 16

# Output
OUTPUT_DATASET_FILEPATH = "/mnt/data/predicted_data.csv"


def euclidean_distance(df, key, cols):
    return np.linalg.norm(df[cols].sub(key[cols].values), axis=1)


def main(spark, logger, product_string, sklearn_pipeline, indexed_data,
         distance_metric="Cosseno", similarity_threshold=0.01):

    logger.info("Preparing search query")
    product = [product_string]
    key = sklearn_pipeline.transform(pd.DataFrame({'DS_ITEM': product}))

    # ---- 5. Construction of final Dataframe with desired columns ---- #
    cols = [str(i) for i in range(HASHING_COLUMN_NUMBER)]

    key.columns = cols + ['DS_ITEM_CLEAN']

    if distance_metric == "Cosseno":
        indexed_data["distCol"] = cosine_distances(indexed_data[cols], key[cols])

    elif distance_metric == "Euclideana":
        indexed_data["distCol"] = euclidean_distance(indexed_data, key, cols)
    else:
        error_msg = "Distance Metric is invalid: %s. Possible metrics: \"Cosseno\" or \"Euclideana\""
        raise ValueError(error_msg % distance_metric)

    indexed_data["simCol"] = cosine_similarity(indexed_data[cols], key[cols])

    #items_found = indexed_data[indexed_data['distCol'] <= 0.50]
    items_found = indexed_data[indexed_data['simCol'] >= 0.50]
    #items_found = indexed_data


    if items_found.empty:
        items_found.string_searched_clean = None
    else:
        items_found.loc[:, 'string_searched_clean'] = key['DS_ITEM_CLEAN'][0]


    items_found = items_found.drop(cols, axis=1)
    # Return DF
    return items_found


def parse_arguments():
    parser = argparse.ArgumentParser(description='Parameters to predict')
    parser.add_argument('--product_string', required=False, default="", nargs='?', const=1,
                        type=str, help='String with the name of product to be searched')

    parser.add_argument('--product_filepath', required=False, default="", nargs='?', const=1,
                        type=str, help='Filepath containing Strings with the name of'
                        + 'product to be searched (One per line)')

    arguments = vars(parser.parse_args())

    if arguments.get("product_string") == '':
        arguments['product_string'] = None

    if arguments.get("product_filepath") == '':
        arguments['product_filepath'] = None

    return arguments


if __name__ == '__main__':

    spark, logger = initialize_job_spark(package='scripts')
    spark.sparkContext.setLogLevel("INFO")

    arguments = parse_arguments()

    product_string = arguments['product_string']
    product_filepath = arguments['product_filepath']

    logger.info('[PARAMETERS] product_string = %s' % product_string)
    logger.info('[PARAMETERS] product_filepath = %s' % product_filepath)

    files = DataAggregator(spark=spark, logger=logger)
    sklearn_pipeline = files.sklearn_pipeline
    indexed_data = files.indexed_data

    # Check if product string file exists
    final_df = []
    if product_filepath is None:
        logger.info('[EXECUTION] Executing single product string = %s' % product_string)
        final_df = main(spark=spark, logger=logger,
                        product_string=product_string,
                        sklearn_pipeline=sklearn_pipeline,
                        indexed_data=indexed_data)

    else:  # run for multiple product strings
        logger.info('[EXECUTION] Executing product strings contained in = %s' % product_filepath)
        f = open(product_filepath, "r")  # opening file containing strings
        product_string_list = f.read().splitlines()
        # TODO: Consider running this for loop in parallel (using Spark)
        for product_string_item in product_string_list:
            logger.info('[EXECUTION] Executing single product string = %s' % product_string_item)
            product_final_df = main(spark=spark, logger=logger,
                                    product_string=product_string_item,
                                    sklearn_pipeline=sklearn_pipeline,
                                    indexed_data=indexed_data)

            if product_string_list[0] == product_string_item:
                final_df = product_final_df
            else:
                final_df = pd.concat([final_df, product_final_df])

    output_msg = "Alguns exemplos de resultados:\n"
    sample_output_df = final_df[["ID_ITEM", "DS_ITEM", "distCol"]].head(10)
    logger.info(output_msg)
    logger.info(sample_output_df.to_string())

    final_df.to_csv(OUTPUT_DATASET_FILEPATH)

    logger.info('[SAVING] Saving complete on filepath = %s' % OUTPUT_DATASET_FILEPATH)
