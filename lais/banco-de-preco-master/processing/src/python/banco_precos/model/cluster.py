"""(PYTHON) Sklearn classes to cluster vectorized datasets

ClusterHDBSCAN fits a hdbscan model


"""


import hdbscan
import numpy as np
import pandas as pd

from sklearn.base import BaseEstimator, TransformerMixin


class ClusterHDBSCAN(BaseEstimator, TransformerMixin):

    def __init__(self, min_cluster_size=10,
                 min_samples=1,
                 prediction_data=True,
                 core_dist_n_jobs=-1):
        self.min_cluster_size = min_cluster_size
        self.min_samples = min_samples
        self.prediction_data = prediction_data
        self.core_dist_n_jobs = core_dist_n_jobs

    def fit(self, X, y=None):
        model = hdbscan.HDBSCAN(min_cluster_size=self.min_cluster_size,
                                min_samples=self.min_samples,
                                prediction_data=self.prediction_data,
                                core_dist_n_jobs=self.core_dist_n_jobs)
        model.fit(X)

        self.model = model
        return self

    def transform(self, X, y=None):
        return NotImplementedError("Use ClusterHDBSCAN_object.labels_ to get labels for fitted data")
        # TODO: Implement in the future? https://hdbscan.readthedocs.io/en/latest/prediction_tutorial.html
