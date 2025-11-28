"""Wrap around standard functions and sklearn pipelines

Classes in this module are meant to help create sklearn Pipelines more easily.

"""

import pandas as pd

from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import StandardScaler


class RemoveDuplicatedTransformer(BaseEstimator, TransformerMixin):

    def __init__(self, columns=None):
        if columns is None:
            raise ValueError("Param columns cannot be None.")

        if type(columns) == str:
            self.columns = [columns]
        elif type(columns) == list:
            self.columns = columns
        else:
            raise ValueError("Param columns has invalid type: %s" % type(columns))

    def fit(self, X, y=None):
        return self

    def transform(self, X, y=None):
        return X.drop_duplicates(subset=self.columns)


class StandardScalerDF(StandardScaler):
    """Modified StandardScaler to change default params and return DataFrame
    """

    def __init__(self, copy=True, with_mean=True, with_std=True):
        super().__init__(copy, with_mean, with_std)

    def fit(self, X, y=None):
        return super().fit(X)

    def transform(self, X, y=None):
        transformed_array = super().transform(X)
        transformed_df = pd.DataFrame(transformed_array,
                                      index=X.index,
                                      columns=X.columns)
        return transformed_df
