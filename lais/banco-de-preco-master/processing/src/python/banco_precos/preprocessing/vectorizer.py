"""Custom Transformers that vectorize text data

Transformers implemented in this module convert original columns to numerical vectors,
 whether by remapping to latent vectors or by reducing dimensionality

  Usage example outside a pipeline:

  from banco_precos.preprocessing.vectorizer import FastTextVectorizer

  fasttext_vec = FastTextVectorizer(input_col='DS_ITEM_CLEAN')
  fasttext_vec.fit(df) # Make sure df has the input column
  fasttext_vec.transform(df) # Check out the result

"""

import numpy as np
import pandas as pd

from umap import UMAP
from tqdm import tqdm
from gensim.models import Word2Vec, FastText

from sklearn.base import BaseEstimator, TransformerMixin


class FastTextVectorizer(BaseEstimator, TransformerMixin):
    """ Convert string column to latent vectors of a specified size and apply a custom weighting rule

    Usage Example:

        from banco_precos.preprocessing.vectorizer import FastTextVectorizer

        fasttext_vec = FastTextVectorizer(input_col='DS_ITEM_CLEAN')
        fasttext_vec.fit(df) # Make sure df has the input column
        fasttext_vec.transform(df) # Check out the result

    """

    def __init__(self, input_col='DS_ITEM_CLEAN',
                 size=16, apply_weights=True, min_count=30,
                 min_n=3, max_n=5, iter=10,
                 bucket=1000000, workers=-1):
        self.input_col = input_col
        self.size = size
        self.min_count = min_count
        self.min_n = min_n
        self.max_n = max_n
        self.iter = iter
        self.bucket = bucket
        self.workers = workers
        self.apply_weights = apply_weights

    def fit(self, X, y=None):
        """Train a gensim.FastText model to the words in the input data
        """
        input = X[self.input_col].apply(lambda x: x.split()).values.tolist()

        model = FastText(input,
                         size=self.size,
                         min_count=self.min_count,
                         min_n=self.min_n,
                         max_n=self.max_n,
                         iter=self.iter,
                         workers=self.workers,
                         bucket=self.bucket)
        self.model = model
        return self

    def transform(self, X, y=None):
        """ Produce sentence embeddings for the text in the input data

        Each word of the input data is first converted to numerical vectors as per the pre-trained FastText model.
        Then, a custom weighting rule is applied to take an average of the vectors.

        The weighting scheme prioritizes the order in which the words appear as well as some other aspects of the content.
        For example, words made of digits have a smaller weight regardless of where it falls in the string.

        Note: this is legacy code
        """

        sentences = X[self.input_col].apply(lambda x: x.split())

        # TODO: Vectorize this for loop
        doc_vectors = {}
        for id, sent in enumerate(tqdm(sentences)):
            # dando peso maior pras primeiras palavras, peso decrescente ateh o final, numeros com mesmo peso da primeira palavra:
            if len(sent) == 0:
                doc_vectors[id] = np.zeros(self.size,)
            elif len(sent) == 1:
                doc_vectors[id] = self.model[sent[0]]
            elif len(sent) > 1:
                if self.apply_weights:
                    pesos = np.array(range(len(sent))[::]) + 1

                    # agora com pesos 1/x - tem que ser na ordem 1,2,...,
                    # os menores numeros dao maiores pesos - decai menos que exponencial, que eh muito brusca a queda.
                    pesos = 1 / pesos
                    
                    #pesos = list([40,40,40,30,30,30,20,20,10,10,5,5,5,5,3,2,1])

                    #pesos = list([10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10])


                    media = []
                    divisao = 0
                    counter = 0
                    for word in sent:
                        if word.isdigit():
                            # nova abordagem: se eh digit, atribui peso NO 3/4 da faixa entre o peso da primeira e da ultima palavra.
                            # Mesmo peso pra todos os numeros, mais importante que palavras do fim, menos importante que palavras do inicio.
                            
                            media.append(self.model.wv[word] * ((pesos[0] + pesos[-1]) * (1 / 4)))
                            divisao += ((pesos[0] + pesos[-1]) * (1 / 4))
                            
                            #media.append(self.model.wv[word] * pesos[counter])
                            #divisao += pesos[counter]

                            #media.append(self.model.wv[word] * pesos[0])
                            #divisao += pesos[0]
                            
                            #media.append(self.model.wv[word] * 1)
                            #divisao += 1
                        else:
                            media.append(self.model.wv[word] * pesos[counter])
                            divisao += pesos[counter]
                            
                            #media.append(self.model.wv[word] * 1)
                            #divisao += 1
                            
                        counter += 1
                    doc_vectors[id] = np.array(media).sum(axis=0) / divisao  # media de tudo
                else:
                    media = [self.model.wv[word] for word in sent]
                    doc_vectors[id] = np.array(media).sum(axis=0) / len(media)

        doc_vectors = pd.DataFrame(doc_vectors).T
        doc_vectors = doc_vectors.set_index(X.index)
        doc_vectors[self.input_col] = X[self.input_col]
        return doc_vectors


class UMAPReducer(BaseEstimator, TransformerMixin):

    def __init__(self, n_components=12, n_neighbors=15, metric='cosine', verbose=False):
        self.n_components = n_components
        self.n_neighbors = n_neighbors
        self.metric = metric
        self.verbose = verbose

    def fit(self, X, y=None):
        for col in X.columns:
            X[col] = X[col].astype(np.float32)

        model = UMAP(n_components=self.n_components,
                     metric=self.metric,
                     n_neighbors=self.n_neighbors,
                     verbose=self.verbose)
        model.fit(X)
        self.model = model
        return self

    def transform(self, X, y=None):
        transformed_array = self.model.transform(X)
        transformed_df = pd.DataFrame(transformed_array,
                                      index=X.index,
                                      columns=['umap_dim%03d' % n for n in range(self.n_components)])
        return transformed_df
