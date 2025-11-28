"""Custom Transformers that operate on text

Transformers implemented in this module pre-process string columns to prepare the text
 for vectorization later.

  Usage example outside a pipeline:

  from banco_precos.preprocessing.text import DSItemCleaner

  ds_item_cleaner = DSItemCleaner(number_words=16)
  df = ds_item_cleaner.transform(df)
  df['DS_ITEM_CLEAN'] # Checkout the output column
"""

import re
import string
import unidecode

import pandas as pd
from abydos.phonetic import SoundexBR

from sklearn.base import BaseEstimator, TransformerMixin

import nltk

FIRST_WORDS_TO_SECOND = ['rolo','mini','aparelho','cloridrato','carbonato','sulfato','maleato','brometo','cloreto']


GENERIC_FIRST_WORDS = ['caixa', 'jogo', 'kit', 'conjunto',
                       'item', 'it', 'cjt', 'conj', 'conjt',
                       'jg', 'kt', 'de', 'para']

MEASURE_UNITS = ['x', 'mm', 'm', 'cm', 'ml', 'g', 'mg', 'kg',
                 'unidade', 'unidades', 'polegada', 'polegadas',
                 'grama', 'gramas', 'gb', 'mb', 'l', 'litro', 'litros',
                 'mts', 'un', 'mgml', 'w', 'hz', 'v', 'gr', 'lt', 'lts',
                 'lonas', 'cores', 'mcg']


# TODO: BaseEstimator might not be necessary
class DSItemCleaner(BaseEstimator, TransformerMixin):
    """Cleans field DS_ITEM for vectorization

        Attributes:
            number_words (str):           Longer text will be cut and only the first N words (= number_words) will be kept
            generic_first_words (list):   List of words that will be removed if appearing as the first word in the text
            measure_units (list):         List of measure units to be removed if appearing as the first word in the text

        Usage Example:

            from banco_precos.preprocessing.text import DSItemCleaner

            ds_item_cleaner = DSItemCleaner(number_words=16)
            df = ds_item_cleaner.transform(df)
            df['DS_ITEM_CLEAN'] # View column created
    """

    def __init__(self,
                 number_words=16,
                 generic_first_words=GENERIC_FIRST_WORDS,
                 measure_units=MEASURE_UNITS,
                 input_col='DS_ITEM',
                 output_col='DS_ITEM_CLEAN'):
        self.number_words = number_words
        self.measure_units = measure_units
        self.generic_first_words = generic_first_words
        self.input_col = input_col
        self.output_col = output_col


    def fit(self, X, y=None):
        return self

    def transform(self, X, y=None):

        pd.options.mode.chained_assignment = None  # default='warn'
        remove_words = ['contratacao de empresa para prestacao',
                              'de empresa especializada',
                              'empresa especializada',
                              'contratacao de empresa',
                              'prestacao de servicos',
                              'prestacao de servico',
                              'de servicos',
                              'servicos de',
                              'prestacao de',
                              'empresa para',
                              'de empresa para',
                              'de servicos de',
                              'servico de',
                              'para prestacao',
                              'para prestacao de',
                              'do municipio',
                              'municipal de',
                              'municipio de',
                              'aquisicao de',
                              'aquisicao emergencial de',
                              'contratacao de',
                              'de empresa',
                              'de servico',
                              'registro de precos']

        remove_if_start = [ 'serviços',
                            'equipamento hospitalar ses',
                            'equipo',
                            'livro',
                            'med. veterinario',
                            'mobiliário para laboratório',
                            'oftalmológicos',
                            'sinalética',
                            'sistema',
                            'software',
                            'veículo de serviço',
                            'veículo serviço',
                            'veículo serviço tipo',
                            'anestesico',
                            'anestésico',
                            'anestésicos',
                            'anestésico local',
                            'antihipertensivo',
                            'antihistam¿ico',
                            'antihistamínico',
                            'antiarritmicos',
                            'antibacteriano',
                            'anticonvulsivante',
                            'anticorpo monoclonal',
                            'antidepressivo',
                            'antidiab¿ico',
                            'antidiabético',
                            'antiesclerose',
                            'antifungico',
                            'antihelmintico',
                            'antiinflamat¿io',
                            'antiinflamatório',
                            'antilipemico',
                            'antiparkinsonianos',
                            'antiprotozoario',
                            'antipsic¿ico',
                            'antipsicótico',
                            'antitrombocitos',
                            'antiviral',
                            'antiácido',
                            'medicamento',
                            'medicamento oft¿mico',
                            'medicamento oftálmico',
                            'medicamento trato respirat¿io',
                            'medicamento trato respiratório',
                            'medicamento urin¿io',
                            'medicamento urinário',
                            'meio cultura',
                            'meio de cultura',
                            'padrao agrotoxico',
                            'compra de',
                            'compra']

        items = X[self.input_col].astype(str)
        punctuation_list = set(list(string.punctuation))


        # Remove isolated punctuation
        DS_ITEM_CLEAN = [' '.join([word for word in re.sub(r'(^)' + '|(^)'.join(remove_if_start), '',item.lower()).split() if word.lower() not in punctuation_list])
                         for item in items]


        DS_ITEM_CLEAN = pd.Series(DS_ITEM_CLEAN, name='DS_ITEM_CLEAN', index=X.index)

        # Remove number of ISO, NBR, portaria, decreto, etc...
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'(![A-Za-z]| )((art(.)?|nr|nbr|abnt|iso|isso|din|rdc|portaria(s)?|resolucao|decreto(s)?|proposta de emenda parlamentar|lei|instrução)( )(.\w*.)?(n°|no|nº|n.º|n.o|no\.)?( )?((([0-9]+)(\/|\.|-)?([0-9]*)?(\/|-|\.|\:)?([0-9]*)?)))', r' ', x))

        # Inserts a space after / and - to avoid words such as: csolucao (c/solucao), ptexto (p-texto)
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'/|-', r' ', x))


        # Remove punctuation
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: x.translate(str.maketrans('', '', string.punctuation)))

        # Lowercase
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: x.lower())

        # Remove generic expression in start of description
        DS_iTEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'(^)' + '|(^)'.join(remove_if_start), '', x))

        # Remove Stopwords
        DS_iTEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub('|'.join(remove_words), '', x))

        # Splits measure units by inserting a space after number+letter (ex.: 500ml vs 100ml vs 500mg)
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'(\d{1})(\D)', r'\1 \2', x))

        # Inserts space after letter+number ex.:c100 pc50
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'(\D{1})(\d)', r'\1 \2', x))

        # Clears out duplicated spaces
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r' +', r' ', x))

        # Remove accents:
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: unidecode.unidecode(x))

        # If the first word is a number,  put it at the end (reference numbers)
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)

        # Remove zeros from numbers (ex: 02 litros,  05,  etc.)
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join([word.lstrip('0') for word in x.split()]))

        # Remove 'x' so that these strings are treated the same way: "pneu 275 80" and "pneu 275 x 80"
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join([word for word in x.split() if word is not 'x']))

        for _ in range(3):
          DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:2]) + ' ' + ' '.join(x.split()[0:1]) + ' ' + ' '.join(x.split()[2:]) if (len(x) > 1 and (x.split()[0] in FIRST_WORDS_TO_SECOND)) else x)

        #Remove first word if it is in self.measure_units or self.generic_first_words
        #DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:]) if (len(x) > 1 and (x.split()[0] in self.measure_units or x.split()[0] in self.generic_first_words)) else x)

        '''    ***** VERSAO ORIGINAL *****
        # Retrieve just the first N words
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[:self.number_words]))

        '''
        # Pegar apenas os radicais das palavras
        #stemmer = nltk.stem.RSLPStemmer()
        #DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join([stemmer.stem(word).upper() for word in x.split()]))


        # NOVA VERSAO
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: [word for word in x.split() if word.isdigit()][:6]) + DS_ITEM_CLEAN.apply(lambda x: [word for word in x.split() if not word.isdigit()])
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x[:self.number_words]))
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)

        stemmer = nltk.stem.RSLPStemmer()
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join([stemmer.stem(word) for word in x.split()]))


        X[self.output_col] = DS_ITEM_CLEAN

        return X

class DSItemCleanerTotal(BaseEstimator, TransformerMixin):
    """Cleans field DS_ITEM for vectorization

        Attributes:
            number_words (str):           Longer text will be cut and only the first N words (= number_words) will be kept
            generic_first_words (list):   List of words that will be removed if appearing as the first word in the text
            measure_units (list):         List of measure units to be removed if appearing as the first word in the text

        Usage Example:

            from banco_precos.preprocessing.text import DSItemCleaner

            ds_item_cleaner = DSItemCleaner(number_words=16)
            df = ds_item_cleaner.transform(df)
            df['DS_ITEM_CLEAN'] # View column created
    """

    def __init__(self,
                 number_words=16,
                 generic_first_words=GENERIC_FIRST_WORDS,
                 measure_units=MEASURE_UNITS,
                 input_col='DS_ITEM',
                 output_col='DS_ITEM_TOTAL'):
        self.number_words = number_words
        self.measure_units = measure_units
        self.generic_first_words = generic_first_words
        self.input_col = input_col
        self.output_col = output_col

    def fit(self, X, y=None):
        return self

    def transform(self, X, y=None):

        items = X[self.input_col].astype(str)
        punctuation_list = set(list(string.punctuation))

        DS_ITEM_CLEAN_TOTAL = pd.Series(items, name='DS_ITEM_CLEAN_TOTAL', index=X.index)

        # uppercase
        DS_ITEM_CLEAN_TOTAL = DS_ITEM_CLEAN_TOTAL.apply(lambda x: x.upper())

        # Remove accents:
        DS_ITEM_CLEAN_TOTAL = DS_ITEM_CLEAN_TOTAL.apply(lambda x: unidecode.unidecode(x))

        X[self.output_col] = ' ' + DS_ITEM_CLEAN_TOTAL + ' '

        return X


class DSObjetoCleaner(BaseEstimator, TransformerMixin):

    def __init__(self, number_words=16, input_col='DS_OBJETO', output_col='DS_OBJETO_CLEAN'):
        self.number_words = number_words
        self.stopwords = ['contratacao de empresa para prestacao',
                          'de empresa especializada',
                          'empresa especializada',
                          'contratacao de empresa',
                          'prestacao de servicos',
                          'prestacao de servico',
                          'de servicos',
                          'servicos de',
                          'prestacao de',
                          'empresa para',
                          'de empresa para',
                          'de servicos de',
                          'servico de',
                          'para prestacao',
                          'para prestacao de',
                          'do municipio',
                          'municipal de',
                          'municipio de',
                          'aquisicao de',
                          'contratacao de',
                          'de empresa',
                          'de servico',
                          'registro de precos']
        self.input_col = input_col
        self.output_col = output_col

    def fit(self, X, y=None):
        return self

    def _remove_stopwords(self, description, stopwords_list):
        p = re.compile('|'.join(stopwords_list))
        return re.sub(' {2,}', ' ', re.sub(r'\d+', '', p.sub('', description))).strip()

    def transform(self, X, y=None):

        DS_OBJETO_CLEAN = X[self.input_col].apply(lambda x: self._remove_stopwords(x, self.stopwords))

        # insere espaco apos / e -,  pra no final nao ficar palavras assim: csolucao,  ptexto (originais eram c/solucao,  p-texto)
        DS_OBJETO_CLEAN = DS_OBJETO_CLEAN.apply(lambda x: re.sub(r'/|-', r' ', x))
        # retira pontuacao,  /,  etc:
        DS_OBJETO_CLEAN = DS_OBJETO_CLEAN.apply(lambda x: x.translate(str.maketrans('', '', string.punctuation)))
        # passa pra minusculo:
        DS_OBJETO_CLEAN = DS_OBJETO_CLEAN.apply(lambda x: x.lower())
        # insere espaco apos numero e letra (separa unidades de medida:) ex.: 500ml vs 100ml vs 500mg
        DS_OBJETO_CLEAN = DS_OBJETO_CLEAN.apply(lambda x: re.sub(r'(\d{1})(\D)', r'\1 \2', x))
        # insere espaco apos letra e numero ex.:c100 pc50
        DS_OBJETO_CLEAN = DS_OBJETO_CLEAN.apply(lambda x: re.sub(r'(\D{1})(\d)', r'\1 \2', x))
        # retira espacos duplicados
        DS_OBJETO_CLEAN = DS_OBJETO_CLEAN.apply(lambda x: re.sub(r' +', r' ', x))
        # retira acentos:
        DS_OBJETO_CLEAN = DS_OBJETO_CLEAN.apply(lambda x: unidecode.unidecode(x))
        # se primeira palavra for numero,  joga pro final (caso de numeros de referencia que colocam no inicio)
        DS_OBJETO_CLEAN = DS_OBJETO_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)
        #  remove zeros a esquerda de numeros (02 litros,  05,  etc.)
        DS_OBJETO_CLEAN = DS_OBJETO_CLEAN.apply(lambda x: ' '.join([word.lstrip('0') for word in x.split()]))
        #  remove 'x',  pra não diferenciar pneu 275 80 de 275 x 80:
        DS_OBJETO_CLEAN = DS_OBJETO_CLEAN.apply(lambda x: ' '.join([word for word in x.split() if word is not 'x']))
        DS_OBJETO_CLEAN = DS_OBJETO_CLEAN.apply(lambda x: ' '.join(x.split()[:self.number_words]))

        X[self.output_col] = DS_OBJETO_CLEAN

        return X
