""" Utilitarian functions and classes to handle Spark objects
"""

import os
import sys
import pyspark

from pyspark.sql import SparkSession

LOGGER_PREFIX = 'tce.banco_precos'


def initialize_job_spark(package=None):
    """Initializes a Job on the PySpark environment
    Params:
        package (str): Name of the package that will appear in all Spark monitoring tools

    Returns:
        spark
            A SparkContext object
        logger
            A Spark Logger object
    """

    script_name = os.path.basename(sys.argv[0])
    job_name = '.'.join([package, script_name])

    # Minimal Configuration PySpark
    config = pyspark.SparkConf().setAll([('spark.executor.memory', '3g'),
                                         ('spark.executor.cores', '3'),
                                         ('spark.cores.max', '3'),
                                         ('spark.driver.memory', '3g')])

    sc = pyspark.SparkContext(appName=job_name, conf=config)
    spark = SparkSession(sc)

    log4jLogger = spark.sparkContext._jvm.org.apache.log4j
    logger = log4jLogger.LogManager.getLogger('%s.%s' % (LOGGER_PREFIX, job_name))

    return spark, logger
