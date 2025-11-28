"""(PYSPARK) Custom PySpark Pipelines to search for similar items

Pipelines implemented in this module take a vectorized dataset as input and produce a Spark model
  that can be used later.

  Usage example outside a pipeline:

  from banco_precos.pipelines import SimilarityPipelineLSH

  similarity_pipeline = SimilarityPipelineLSH()
  similarity_model = similarity_pipeline.fit(df)
  similarity_model.transform(df) # Checkout the output column
"""

import warnings

from pyspark import keyword_only
from pyspark.ml.base import Transformer, Param, Params, TypeConverters
from pyspark.ml.pipeline import Pipeline
from pyspark.ml.feature import MinHashLSH, BucketedRandomProjectionLSH
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.param.shared import HasOutputCol


class SimilarityPipelineLSH(Pipeline, HasOutputCol):

    nCol = Param(Params._dummy(), "nCol",
                 "Number of columns of input dataset",
                 typeConverter=TypeConverters.toInt)

    bucketLength = Param(Params._dummy(), "bucketLength",
                         "Bucket length for LSH. The higher the number the"
                         + "rate of false negatives goes down.",
                         typeConverter=TypeConverters.toFloat)

    numHashTables = Param(Params._dummy(), "numHashTables",
                          "Number of hash Tables of LSH",
                          typeConverter=TypeConverters.toInt)

    intermediaryColumn = Param(Params._dummy(), "intermediaryColumn",
                               "Column produced by VectorAssembler",
                               typeConverter=TypeConverters.toString)

    @keyword_only
    def __init__(self, **kwargs):
        kwargs = self._input_kwargs
        super(SimilarityPipelineLSH, self).__init__()

        if 'nCol' not in kwargs:
            warnings.warn("n_col not set, pipeline will assume default dimension = 16")
        self._setDefault(nCol=16)
        self._setDefault(intermediaryColumn="vector_features")
        self._setDefault(outputCol="lsh_buckets")
        self._setDefault(bucketLength=0.0001)
        self._setDefault(numHashTables=5)
        self.setParams(**kwargs)

        feature_cols = ['%d' % i for i in range(self.getNCol())]

        vector_assembler = VectorAssembler(inputCols=feature_cols,
                                           outputCol=self.getIntermediaryColumn())
        lsh_alg = BucketedRandomProjectionLSH(inputCol=self.getIntermediaryColumn(),
                                              outputCol=self.getOutputCol(),
                                              bucketLength=self.getbucketLength(),
                                              numHashTables=self.getnumHashTables())

        self.setStages(value=[vector_assembler, lsh_alg])

    def setParams(self, **kwargs):
        self._set(**kwargs)

    def setIntermediaryColumn(self, value):
        return self._set(intermediaryColumn=value)

    def getIntermediaryColumn(self):
        return self.getOrDefault(self.intermediaryColumn)

    def setNCol(self, value):
        return self._set(nCol=value)

    def getNCol(self):
        return self.getOrDefault(self.nCol)

    def setbucketLength(self, value):
        return self._set(bucketLength=value)

    def getbucketLength(self):
        return self.getOrDefault(self.bucketLength)

    def setnumHashTables(self, value):
        return self._set(numHashTables=value)

    def getnumHashTables(self):
        return self.getOrDefault(self.numHashTables)
