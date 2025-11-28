"""(Mixed PYSPARK + Python) Functions and classes to read and write files related to pipelines of the project
"""

import joblib
import zipfile
import pandas as pd

from pyspark.sql.types import StructField, StructType, IntegerType, FloatType, StringType
from pyspark.ml.pipeline import PipelineModel

DEFAULT_INPUT_ZIPFILE = '/mnt/data/licitacon_produtos_filtrados.zip'
DEFAULT_INPUT_CSV_FILE = 'licitacon_produtos_filtrados.csv'

# Pipelines
DEFAULT_SKLEARN_PIPELINE_FILEPATH = "/mnt/data/preprocess_pipeline.joblib"
DEFAULT_PYSPARK_PIPELINE_FILEPATH = "/mnt/data/lsh_pipeline"

# Indexed dataframe
DEFAULT_INDEXED_DATA_FILEPATH = "/mnt/data/indexed_data.csv"


def read_input_zipfile(zip_filename=DEFAULT_INPUT_ZIPFILE, csv_filename=DEFAULT_INPUT_CSV_FILE):
    zf = zipfile.ZipFile(zip_filename)

    str_cols = ['NATUREZA_DESPESA', 'DS_OBJETO', 'DS_ITEM',
                'DS_TP_OBJETO', 'TP_OBJETO',
                'DT_ABERTURA', 'DT_REF_VALOR_ESTIMADO']
    dtypes = {col: 'str' for col in str_cols}

    df_produtos = pd.read_csv(zf.open(csv_filename), dtype=dtypes, low_memory=False)
    return df_produtos


def read_vectorized_dataset(spark, filename, n_cols):
    """ Read CSV dataset produced by sklearn pipeline

    Vectorized dataset has a fixed structure:
        - 1st column:           the index column
        - 2nd - nth columns:    the columns representing the dense vector produced by the sklearn pipeline

    Parameters
    ----------
    spark: SparkSession
        A SparkSession object capable of reading disk files
    filename: str
        Path to disk where the vectorized dataset is saved
    n_cols: int
        Number of columns that represent the numerical vectors of the dataset.
        In the current implementation, n_cols correspond to size parameter in FastTextVectorizer

    Returns
    -------
    PySpark DataFrame
        Vectorized Dataset parsed by Spark

    """

    # Build schema
    fields = [StructField('ID_ITEM', IntegerType(), False)]
    feature_cols = ['%d' % i for i in range(n_cols)]
    fields.extend([StructField(col, FloatType(), False) for col in feature_cols])
    fields.extend([StructField('DS_ITEM_CLEAN', StringType(), False)])
    schema = StructType(fields)

    df = spark.read.schema(schema).option("header", "true").csv(filename)

    return df


class DataAggregator:
    """Stores datasets and pre-trained pipelines required to predict new data
    """

    def __init__(self, spark, logger=None,
                 filepath_sklearn_model=DEFAULT_SKLEARN_PIPELINE_FILEPATH,
                 filepath_indexed_data=DEFAULT_INDEXED_DATA_FILEPATH):
        """Reads filepaths and loads data as attributes of RequiredData object

        Attributes:
            sklearn_model_filepath (str):   Filepath to where the pre-processing pipeline is stored (sklearn)
            DEFAULT_INDEXED_DATA_FILEPATH (str):    Filepath to where indexed data is stored (.parquet)

        """

        self.filepath_sklearn_model = filepath_sklearn_model
        self.filepath_indexed_data = filepath_indexed_data

        self._load_datasets(spark, logger)

    def _load_datasets(self, spark, logger):
        # ---- 1. Loading pipelines ---- #
        if logger:
            logger.info("Loading sklearn pipeline")
        self.sklearn_pipeline = joblib.load(self.filepath_sklearn_model)

        # ---- 2. Loading indexed DataFrame ---- #
        if logger:
            logger.info("Loading indexed DataFrame")
        self.indexed_data = pd.read_csv(self.filepath_indexed_data)
