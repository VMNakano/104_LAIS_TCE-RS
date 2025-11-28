import pandas as pd

from impala.dbapi import connect

from collections import OrderedDict
import re
import os
import string
import unidecode

import itertools

from math import radians, cos, sin, asin, sqrt

from abydos.phonetic import SoundexBR

FIRST_WORDS_TO_SECOND = ['rolo','mini','aparelho','cloridrato','carbonato','sulfato','maleato','brometo','cloreto','de']
#FIRST_WORDS_TO_SECOND = []

GENERIC_FIRST_WORDS = ['medicamento','aquisicao','contratacao','fornecimento','jogo', 'kit', 'conjunto',
                       'item', 'it', 'cjt', 'conj', 'conjt',
                       'jg', 'kt', 'de', 'para','da','do']

MEASURE_UNITS = ['mm', 'm', 'cm', 'ml', 'g', 'mg', 'kg',
                 'unidade', 'unidades', 'polegada', 'polegadas',
                 'grama', 'gramas', 'gb', 'mb', 'l', 'litro', 'litros',
                 'mts', 'un', 'mgml', 'w', 'hz', 'v', 'gr', 'lt', 'lts',
                 'lonas', 'cores', 'mcg']


def haversine(lon1, lat1, lon2, lat2):
    """
    Calculate the great circle distance between two points
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])

    # haversine formula
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    r = 6371 # Radius of earth in kilometers. Use 3956 for miles
    return c * r

def city_in_radius(city_origin, distance):
    df_city = pd.read_csv('/mnt/data/city_coord.csv', encoding='utf-8')
    latitude = float(df_city.loc[df_city.nome == city_origin]['latitude'])
    longitude = float(df_city.loc[df_city.nome == city_origin]['longitude'])

    for idx,row in df_city.iterrows():
        center_point = [{'lat':latitude, 'lng':longitude}]
        test_point = [{'lat': row['latitude'], 'lng': row['longitude']}]

        lat1 = center_point[0]['lat']
        lon1 = center_point[0]['lng']
        lat2 = test_point[0]['lat']
        lon2 = test_point[0]['lng']

        radius = int(distance) # in kilometer
        a = haversine(lon1, lat1, lon2, lat2)
        if a <= radius:
            inside = True
        else:
            inside = False

        df_city.at[idx,'regiao'] = inside

    return df_city.loc[df_city.regiao]


def read_from_hive(descricao, spark, logger=None):
    REQUIRED_COLS = ['ID_ITEM', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO',
                      'QT_ITENS', 'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                      'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO', 'NOME_MUNICIPIO',
                      'NOME', 'DS_OBJETO', 'TP_OBJETO', 'NATUREZA_DESPESA']

    TCE_HIVE_HOSTNAME = os.environ.get('TCE_HIVE_HOSTNAME')
    TCE_HIVE_PORT = int(os.environ.get('TCE_HIVE_PORT'))
    TCE_HIVE_USERNAME = os.environ.get('TCE_HIVE_USERNAME')
    TCE_HIVE_PASSWORD = os.environ.get('TCE_HIVE_PASSWORD')
    TCE_HIVE_DATABASE = os.environ.get('TCE_HIVE_DATABASE')

    if TCE_HIVE_HOSTNAME is None:
        raise ValueError("Unable to find TCE_HIVE_HOSTNAME env variable. Please check your .env file.")

    logger.info("Connecting to Hive: hive2://%s:%s" % (TCE_HIVE_HOSTNAME, TCE_HIVE_PORT))
    # check if is simulated environment
    if TCE_HIVE_HOSTNAME == 'hive-server':
        conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT, auth_mechanism='PLAIN')
    else:
        conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT)

    logger.info("Reading data from Hive to Pandas")
    itens = descricao.upper()
    lst_str = ''
    for item in itens.split('|'):
        word_item = item.strip().split(' ')
        if len(word_item)>0:
            lista_per = list(itertools.permutations(word_item, len(word_item)))
            #for n in reversed(range(len(numeros))):
            n = len(word_item)-1
            lista_per = list(itertools.permutations(word_item, n+1))
            if n == len(word_item)-1:
                lista_f = list([p for p in lista_per if p[0]==word_item[0]])
                da=pd.DataFrame(lista_f)
            else:
                lista_f= list([p for p in lista_per if p[0]==word_item[0]])
                da=da.append(lista_f)

            da = da.fillna('')
            da = da.reset_index(drop=True)

        lst_str = lst_str + ' | '.join([st.strip() for st in da[da.columns[:]].apply(lambda x: ' '.join(x.dropna().astype(str)),axis=1)]) + ' | '

    where_clause = "where upper(DS_ITEM) like '%" + "%' or upper(DS_ITEM) like '%".join([st.strip().replace(' ','%') for st in lst_str[:-3].split('|')]) + "%'"

    sql_query = "SELECT %s FROM %s.datatable %s" % (",".join(REQUIRED_COLS), TCE_HIVE_DATABASE,where_clause)
    logger.info("HQL Query: %s" % sql_query)
    df = pd.read_sql(sql_query, conn)

    # Convert all column names to upper case to match old format
    df.columns = [col.upper() for col in df.columns]
    df['DT_ABERTURA'] = pd.to_datetime(df['DT_ABERTURA'])

    df['is_produto'] = True
    df['distCol'] = 0.015
    df['string_searched_clean'] = descricao
    df['token_set_ratio'] = 100.0

    logger.info("Number of records: %d" % df.shape[0])
    return df

def compute_stats(df):
    stats = pd.Series()
    if df.empty:
        stats['count'] = 0
        stats['mean'] = None
        stats['median'] = None
        stats['quartil_1'] = None
        stats['quartil_3'] = None
        stats['stddev'] = None
        stats['variation_coefficient'] = None
        stats['search_cohesion_index'] = None

    else:
        stats['count'] = len(df)
        stats['mean'] = df['ITEM_VL_UNITARIO_HOMOLOGADO'].mean()
        stats['median'] = df['ITEM_VL_UNITARIO_HOMOLOGADO'].median()
        stats['quartil_1'] = df['ITEM_VL_UNITARIO_HOMOLOGADO'].quantile(0.25)
        stats['quartil_3'] = df['ITEM_VL_UNITARIO_HOMOLOGADO'].quantile(0.75)
        stats['stddev'] = df['ITEM_VL_UNITARIO_HOMOLOGADO'].std()
        if stats['mean'] != 0:
            stats['variation_coefficient'] = stats['stddev'] / stats['mean']
        else:
            stats['variation_coefficient'] = None

        mean_string_similarity = df['token_set_ratio'].mean()
        std_string_similarity = df['token_set_ratio'].std()
        if mean_string_similarity != 0:
            stats['search_cohesion_index'] = std_string_similarity / mean_string_similarity
        else:
            stats['search_cohesion_index'] = None


    return stats

def retorna_tsr_cohesion(df, cohesion):
    target_tsr = 60
    anterior_cohesion = 1
    lista_tsr = [60,65,70,75,80,85,90,95,100]
    for tsr in lista_tsr:
        target_tsr = tsr
        mean_string_similarity = df.query('token_set_ratio >= %d' % tsr)['token_set_ratio'].mean()
        std_string_similarity = df.query('token_set_ratio >= %d' % tsr)['token_set_ratio'].std()
        if mean_string_similarity != 0:
            #print('TSR: %d -----> qtde: %d ------> cohesion: %f' % (tsr,len(df.query('token_set_ratio >= %d' % tsr)),std_string_similarity / mean_string_similarity))

            if (std_string_similarity / mean_string_similarity <= cohesion and len(df.query('token_set_ratio >= %d' % tsr))<=200) or len(df.query('token_set_ratio >= %d' % tsr))<=20:
            #if (std_string_similarity / mean_string_similarity <= cohesion) or len(df.query('token_set_ratio >= %d' % tsr))<=20:
                if len(df.query('token_set_ratio >= %d' % tsr))<=20 and target_tsr != 60 and anterior_cohesion <= cohesion:
                    target_tsr = target_tsr - 5
                break
            elif std_string_similarity / mean_string_similarity == 0:
                break

            anterior_cohesion = std_string_similarity / mean_string_similarity

    return target_tsr


def retorna_tsr_cohesion2(df, cohesion):
    target_tsr = 0
    anterior_cohesion = 1
    lista_tsr = [100,98,95,90,85,80,75,70,65,60]
    for idx,tsr in enumerate(lista_tsr):
        target_tsr = idx
        mean_string_similarity = df.query('token_set_ratio >= %d' % tsr)['token_set_ratio'].mean()
        std_string_similarity = df.query('token_set_ratio >= %d' % tsr)['token_set_ratio'].std()
        if mean_string_similarity != 0:
            #print('TSR: %d -----> qtde: %d ------> cohesion: %f' % (tsr,len(df.query('token_set_ratio >= %d' % tsr)),std_string_similarity / mean_string_similarity))
            if len(df.query('token_set_ratio >= %d' % tsr))>=30:
                if (std_string_similarity / mean_string_similarity > cohesion) and target_tsr > 0:
                    target_tsr = target_tsr - 1
                    break
            #elif (std_string_similarity / mean_string_similarity > cohesion):
                #if len(df.query('token_set_ratio >= %d' % tsr))>=15:
                    target_tsr = target_tsr - 1
                #break

    return lista_tsr[target_tsr]

def limpa_nome(item):

    try:

        if isinstance(item, str):
            item = item.encode('utf-8')

        if isinstance(item, float):
            item = str(item)

        item = item.lower()
        item = unidecode.unidecode(item.decode('utf-8'))


        # Splits measure units by inserting a space after number+letter (ex.: 500ml vs 100ml vs 500mg)
        item = re.sub(r'(\d{1})([a-zA-Z])', r'\1 \2', item)

        # Inserts space after letter+number ex.:c100 pc50
        item = re.sub(r'([a-zA-Z])(\d)', r'\1 \2', item)

        item = re.sub(r'(\d)[.,](\d{3})(\D)', r'\1\2', item)
        item = re.sub(r'(\d)[.,](00) ', r'\1 ', item + ' ').rstrip()

        item = re.sub("[,.]", " ", item)


        stopwords = ['contratacao de empresa para prestacao',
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

        p = re.compile('|'.join(stopwords))
        item = re.sub(' {2,}', ' ', re.sub(r'\d+', '', p.sub('', str(item).lower()))).strip()
    except:
        item = ''

    return item


def transform_item(s):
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
                              'aquisicao emergencial de'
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
                        'padrao agrotoxico']

    # Remove '-' (travessão)
    # chr(8211)
    s = re.sub(chr(8211), ' ', s)

    s = re.sub(chr(39), ' ', s)
    s = re.sub(chr(96), ' ', s)

    sub_inicio=r'(^)' + '|(^)'.join(remove_if_start)
    s = re.sub(sub_inicio, ' ', s.lower())

    X = pd.DataFrame(columns=['DS_ITEM'])
    X.at[len(X),'DS_ITEM'] = s

    items = X['DS_ITEM'].astype(str)
    punctuation_list = set(list(string.punctuation))
    punctuation_list.add('-')
    punctuation_list.add('+')
    punctuation_list.add('\'')
    punctuation_list.add('\"')
    punctuation_list.add('de')
    punctuation_list.add('do')
    punctuation_list.add('da')
    punctuation_list.add('dos')
    punctuation_list.add('das')

    # Remove isolated punctuation
    DS_ITEM_CLEAN = [' '.join([word for word in item.split() if word.lower() not in punctuation_list])
                     for item in items]

    DS_ITEM_CLEAN = pd.Series(DS_ITEM_CLEAN, name='DS_ITEM_CLEAN', index=X.index)

    # Remove number of ISO, NBR, portaria, decreto, etc...
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'(![A-Za-z]| )((art(.)?|nr|nbr|abnt|iso|isso|din|rdc|portaria(s)?|resolucao|decreto(s)?|proposta de emenda parlamentar|lei|instrução)( )(.\w*.)?(n°|no|nº|n.º|n.o|no\.)?( )?((([0-9]+)(\/|\.|-)?([0-9]*)?(\/|-|\.|\:)?([0-9]*)?)))', r' ', x))

    # Inserts a space after / and - to avoid words such as: csolucao (c/solucao), ptexto (p-texto)
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'/|-', r' ', x))


    # Remove thousand punctuation between two digits Ex: 20.000 to 20000
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'(\d)[.,](\d{3})', r'\1\2', x))
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'(\d)[.,](\d{3})', r'\1\2', x))
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'(\d)[.,](\d{3})', r'\1\2', x))
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'(\d)[.,](\d{3})', r'\1\2', x))
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'(\d)[.,](\d{3})', r'\1\2', x))


    # Lowercase
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: x.lower())

    # Remove Stopwords
    DS_iTEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub('|'.join(remove_words), '', x))

    # Splits measure units by inserting a space after number+letter (ex.: 500ml vs 100ml vs 500mg)
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'(\d{1})([a-zA-Z])', r'\1 \2', x))

    # Inserts space after letter+number ex.:c100 pc50
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'([a-zA-Z])(\d)', r'\1 \2', x))

    # Remove decimal ,00 or .00 Ex: 11.00 to 11
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: re.sub(r'(\d)[.,](00) ', r'\1 ', x + ' ').rstrip())

    #replace punctuation with space
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: x.translate(str.maketrans(string.punctuation, ' '*len(string.punctuation))))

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

    change = True
    change_first_second = False

    while change and not change_first_second:
        ant = DS_ITEM_CLEAN
        DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:2]) + ' ' + ' '.join(x.split()[0:1]) + ' ' + ' '.join(x.split()[2:]) if (len(x) > 1 and (x.split()[0] in FIRST_WORDS_TO_SECOND)) else x)
        change = not ant.equals(DS_ITEM_CLEAN)
        if change:
            change_first_second = True
        # Remove first word if it is in self.measure_units or self.generic_first_words

        if not change:
            ant = DS_ITEM_CLEAN
            DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:]) if (len(x) > 1 and (x.split()[0] in MEASURE_UNITS or x.split()[0] in GENERIC_FIRST_WORDS)) else x)
            change = not ant.equals(DS_ITEM_CLEAN)

    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: [word for word in x.split() if word.isdigit()][:5]) + DS_ITEM_CLEAN.apply(lambda x: [word for word in x.split() if not word.isdigit()])


    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x[:16]))
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)
    DS_ITEM_CLEAN = DS_ITEM_CLEAN.apply(lambda x: ' '.join(x.split()[1:] + [x.split()[0]]) if ((len(x) > 1) and (x.split()[0].isdigit())) else x)


    return DS_ITEM_CLEAN[0]


def compare_string_tce(s1,s2):

    #pesos = list([40,30,25,21,21,18,15,11,9,7,6,5,4,3,2,1,0])
    pesos = list([1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1])

    str1 = limpa_nome(s1)
    str2 = limpa_nome(s2)

    lst_s1 = list(OrderedDict.fromkeys([n for n in (''.join([c if not c.isdigit() else ' ' for c in str1]).split(' ')) if (n != '' and n !='0')]))
    lst_s2 = list(OrderedDict.fromkeys([n for n in (''.join([c if not c.isdigit() else ' ' for c in str2]).split(' ')) if (n != '' and n !='0')]))

    lst_s1 = lst_s1[0:min(16,len(lst_s1))]
    lst_s2 = lst_s2[0:min(16,len(lst_s2))]

    lst_p1 = lst_s1[0:min(16,len(lst_s1))]
    lst_p2 = lst_s2[0:min(16,len(lst_s2))]

    if len(lst_s1)>0 and len(lst_s2)>0:
        dict1 = dict(zip(lst_s1, pesos[0:len(lst_s1)]))
        dict2 = dict(zip(lst_s2, pesos[0:len(lst_s2)]))


        perc1 = 0
        perc2 = 0

        m=0
        for s in lst_p2:
            m = m + dict1.get(s,0)

        perc2 = 100*m/sum(pesos[0:len(lst_p2)])


        m=0
        for s in lst_p1:
            m = m + dict2.get(s,0)

        perc1 = 100*m/sum(pesos[0:len(lst_p1)])
        '''
        if len(lst_s1) <= len(lst_s2):

            m=0
            for s in lst_p2:
                m = m + dict1.get(s,0)

            perc2 = 100*m/sum(pesos[0:len(lst_p2)])

        if len(lst_s2) <= len(lst_s1):
            m=0
            for s in lst_p1:
                m = m + dict2.get(s,0)

            perc1 = 100*m/sum(pesos[0:len(lst_p1)])
        '''


        if perc1 > perc2:
            return perc1
        else:
            return perc2

    else:
        return 0


def compare_string_tce2(s1,s2):

    str1 = limpa_nome(s1)
    str2 = limpa_nome(s2)

    if len(str1.split())>4:
        tam_min = 3
    else:
        tam_min = 1

    if len(str2.split())>= tam_min:
        return fuzz.token_set_ratio(' '.join(str1.split()[:16]), ' '.join(str2.split()[:16]))
    else:
        return 0


# Retorna uma lista com os numeros de uma descrição de item, ignorando 0 e brancos
def retorna_numeros(s):

    if isinstance(s, str):
        s = s.encode('utf-8')

    s = re.sub(u'[^a-zA-Z0-9áéíóúÁÉÍÓÚâêîôÂÊÎÔãõÃÕçÇ:., ]', ' ', s.decode('utf-8'))

    # Splits measure units by inserting a space after number+letter (ex.: 500ml vs 100ml vs 500mg)
    s = re.sub(r'(\d{1})([a-zA-Z])', r'\1 \2', s)

    # Inserts space after letter+number ex.:c100 pc50
    s = re.sub(r'([a-zA-Z])(\d)', r'\1 \2', s)

    s = re.sub(r'(\d)[.,](\d{3})(\D)', r'\1\2', s)
    s = re.sub(r'(\d)[.,](00) ', r'\1 ', s + ' ').rstrip()

    s = re.sub("[,.]", " ", s)
    s = re.sub('[^0-9a-zA-Z]+', '*', s)

    lst_s1 = s.split(' ')

#    if len(lst_s1)>15:
#        lst_s1 = lst_s1[:15]

#    s = ' '.join([st for st in lst_s1])
#    print(s)

    return [int(n) for n in (''.join([c if c.isdigit() else ' ' for c in s]).split(' ')) if (n != '' and n !='0')]
def rank_numeros(it):

    '''Dado item, retorna um dataframe contendo a sequencia de string e o valor do rank. Verifica todas as combinações possiveis
     dos numeros, mantendo o primeiro como fixo, e calcula o rank de acordo com os numeros que estão nas posicoes corretas
     Por exemplo: Pneu 175x55 R16 Borrachudo
     Vai retornar a lista de numeros [175,55,16]
     o rank de nuemros será:

      STR,         PESO
    0 "175 55 16 "  1110
    2 "175 55 "     1100
    1 "175 16 55 "  1000
    3 "175 16 "     1000
    4 "175 "        1000

    '''
    numeros = retorna_numeros(it)


    if len(numeros)>6:
        numeros = numeros[0:6]

    if len(numeros)>0:
        for n in reversed(range(len(numeros))):
            lista_per = list(itertools.permutations(numeros, n+1))
            if n == len(numeros)-1:
                lista_f = list([p for p in lista_per if p[0]==numeros[0]])
                da=pd.DataFrame(lista_f)
            else:
                lista_f= list([p for p in lista_per if p[0]==numeros[0]])
                da=da.append(lista_f)

        da = da.fillna('')
        da = da.reset_index(drop=True)
        da['STR']=''
        da['PESO']=0
        for index_n, row_n in da.iterrows():
            peso = 0
            for p in (range(len(numeros))):
                if (row_n[p] == numeros[p]):
                    peso = peso + 10 ** (len(numeros)-p)

            da.at[index_n,'STR']=' '.join([str(int(r)) for r in row_n if (r != '' and r!=0)]) + ' '
            da.at[index_n,'PESO']=peso

        da = da.sort_values(by='PESO', ascending=False)
        da = da.loc[:,'STR':'PESO']
        dic = pd.Series(da.PESO.values,index=da.STR).to_dict()
    else:
        dic = {}

    return dic


def compare_string_tce_ant(s1,s2):
    pesos = list([40,30,25,21,21,18,15,11,9,7,6,5,4,3,2,1,0])

    str1 = transform_item(s1)
    str2 = transform_item(s2)

    lst_s1 = list(OrderedDict.fromkeys([n for n in (''.join([c if not c.isdigit() else ' ' for c in str1]).split(' ')) if (n != '' and n !='0')]))
    lst_s2 = list(OrderedDict.fromkeys([n for n in (''.join([c if not c.isdigit() else ' ' for c in str2]).split(' ')) if (n != '' and n !='0')]))

    lst_s1 = lst_s1[0:min(16,len(lst_s1))]
    lst_s2 = lst_s2[0:min(16,len(lst_s2))]

    lst_p1 = lst_s1[0:min(8,len(lst_s1))]
    lst_p2 = lst_s2[0:min(8,len(lst_s2))]

    if len(lst_s1)>0 and len(lst_s2)>0:
        dict1 = dict(zip(lst_s1, pesos[0:len(lst_s1)]))
        dict2 = dict(zip(lst_s2, pesos[0:len(lst_s2)]))

        m=0
        for s in lst_p2:
            m = m + dict1.get(s,0)

        perc1 = 100*m/sum(pesos[0:len(lst_p2)])

        m=0
        for s in lst_p1:
            m = m + dict2.get(s,0)

        perc2 = 100*m/sum(pesos[0:len(lst_p1)])

        if perc1 > perc2:
            return perc1
        else:
            return perc2
    else:
        return 0
