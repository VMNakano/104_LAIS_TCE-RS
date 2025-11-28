from fuzzywuzzy import fuzz

import re
import nltk
import unidecode
import math
from collections import OrderedDict

from datetime import datetime
from api.utils import compute_stats, compare_string_tce, rank_numeros, retorna_numeros, retorna_tsr_cohesion,retorna_tsr_cohesion2, city_in_radius

def filter_outliers(df, max_variation_coeff):
    """Remove outliers to get a homogeneous consolidated median (mediana saneada)"""

    original_stats = compute_stats(df)
    original_stats = original_stats.fillna("")

    stats = original_stats

    if len(df)<3:
        try:
            stats['variation_coefficient'] =  float("{:.2f}".format(stats['variation_coefficient'] * 100))
        except:
            stats['variation_coefficient'] = stats['variation_coefficient']
        return stats, stats, df

    elif stats['variation_coefficient'] <= max_variation_coeff:
        # Results are already valid
        try:
            stats['variation_coefficient'] = float("{:.2f}".format(stats['variation_coefficient'] * 100))
        except:
            stats['variation_coefficient'] = stats['variation_coefficient']
        return stats, stats, df
    else:
        # Remove outliers to consolidate the median
        qt_ant = len(df)
        while stats['variation_coefficient'] > max_variation_coeff:
            media = df['ITEM_VL_UNITARIO_HOMOLOGADO'].mean()
            desvio = df['ITEM_VL_UNITARIO_HOMOLOGADO'].std()

            q_sup = media + desvio
            q_inf = media - desvio

            valid_rows = ((df['ITEM_VL_UNITARIO_HOMOLOGADO'] > q_inf)
                          & (df['ITEM_VL_UNITARIO_HOMOLOGADO'] < q_sup))

            df = df[valid_rows].copy()
            stats = compute_stats(df)
            if stats['count'] <= 2 or len(df)==qt_ant:
                break

            qt_ant = len(df)

        stats = stats.fillna("")
        try:
            stats['variation_coefficient'] = float("{:.2f}".format(stats['variation_coefficient'] * 100))
        except:
            stats['variation_coefficient'] = stats['variation_coefficient']

        try:
            original_stats['variation_coefficient'] = float("{:.2f}".format(original_stats['variation_coefficient'] * 100))
        except:
            original_stats['variation_coefficient'] = original_stats['variation_coefficient']
        return original_stats, stats, df


def filter_dataset(df, quantity_min=None, quantity_max=None,
                   initial_date=None, end_date=None,
                   item_unit=None, region_geo=None, selected_city=None, distance_km=None):
    """Filters dataset based on parameters assigned """
    if df.empty:
        return df
    else:
        # price cannot be NAN
        df = price_filter(df)
        # quantity
        df = quantity_filter(df, quantity_min=quantity_min, quantity_max=quantity_max)
        # by date
        df = date_filter(df, initial_date=initial_date, end_date=end_date)
        # by unit of measurement
        df = item_unit_filter(df, item_unit=item_unit)
        # by region_geo
        df = region_geo_filter(df, region_geo=region_geo, selected_city=selected_city, distance_km=distance_km)
        return df


def price_filter(df):
    """ Removes rows with NAN price value or negative ones"""
    df.dropna(subset=['ITEM_VL_UNITARIO_HOMOLOGADO'], inplace=True)
    df = df.loc[df['ITEM_VL_UNITARIO_HOMOLOGADO'] >= 0.0]

    return df


def quantity_filter(df, quantity_min=None, quantity_max=None):
    """ Removes rows with quantities out of bounds """
    if quantity_min:
        df = df.loc[df['QT_ITENS'] > quantity_min]
    if quantity_max:
        df = df.loc[df['QT_ITENS'] < quantity_max]

    return df


def date_filter(df, initial_date=None, end_date=None):
    """ Removes rows with dates out of bounds """
    if initial_date:
        df = df.loc[df['DT_ABERTURA'] > initial_date]
    if end_date:
        df = df.loc[df['DT_ABERTURA'] < end_date]
    return df


def item_unit_filter(df, item_unit=None):
    """Removes rows without the defined unit of measurement """
    if item_unit:
        df = df.loc[df['SG_UNIDADE_MEDIDA'] == item_unit]

    return df


def region_geo_filter(df, region_geo=None, selected_city=None, distance_km=None):
    """Removes rows without the defined region_geo name """
    if region_geo:
        df = df.loc[df['SERVICO_AUDITORIA'].isin(region_geo)]
    elif distance_km and selected_city:
        df_city = city_in_radius(selected_city,distance_km)
        df = df.loc[df['NOME_MUNICIPIO'].isin(df_city['nome'])]

    return df


def items_remove_filter(df, items_remove_string=None):
    """Removes items by index based on a string with comma separated values
    """
    if items_remove_string:
        if len(items_remove_string.split(",")) > 0:
            items_remove_list = list(map(int, items_remove_string.split(",")))
            df = df.loc[~df['ID_ITEM'].isin(items_remove_list)]
    return df


def filter_by_string_similarity(df, max_similarity_variation_coefficiente=0.09):
    """Filter rows by coefficiente of variation in similarity measures."""
    #print("Iniciando token_set_ratio " + str(datetime.now()))
    df['token_set_ratio'] = df[['string_searched_clean', 'DS_ITEM_CLEAN']].apply(lambda x: fuzz.token_set_ratio(x[0], x[1]) , axis=1)
    #print("Terminando token_set_ratio " + str(datetime.now()))
    mean = df['token_set_ratio'].mean()
    #print("Terminando Media " + str(datetime.now()))
    stdev = df['token_set_ratio'].std()
    #print("Terminando desvio " + str(datetime.now()))

    similarity_variation_coefficiente = stdev / mean

    if similarity_variation_coefficiente >= max_similarity_variation_coefficiente:
        cut_threshold = max(50, mean - stdev)
        df = df.loc[df['token_set_ratio'] > cut_threshold]


    drop_cols = ['string_searched_clean', 'DS_ITEM_CLEAN']
    df.drop(drop_cols, axis=1, inplace=True)
    return df

def filter_by_string_similarity_tce(df, max_similarity_variation_coefficiente=80):
    #print("Iniciando token_set_ratio " + str(datetime.now()))

    if len(df)>0:


        df['tamanho_str'] = df[['DS_ITEM_CLEAN']].apply(
             lambda x: len(str(x[0]).split()[:16]), axis=1)


        if len(df.at[0,'string_searched_clean'])>1:
            df = df.query('tamanho_str>1')


        df['token_set_ratio'] = df[['string_searched_clean', 'DS_ITEM_CLEAN']].apply(
             lambda x: fuzz.token_set_ratio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16])), axis=1)

        df['tsr_5'] = df[['string_searched_clean', 'DS_ITEM']].apply(
             lambda x: fuzz.token_set_ratio(' '.join(str(x[0]).split()[:5]), ' '.join(str(x[1]).split()[:5])), axis=1)

        '''
        df['token_set_ratio'] = df[['string_searched_clean', 'DS_ITEM_CLEAN']].apply(
             lambda x: compare_string_tce(' '.join(x[0].split()[:16]), ' '.join(x[1].split()[:16])), axis=1)

        df['tsr_5'] = df[['string_searched_clean', 'DS_ITEM_CLEAN']].apply(
             lambda x: compare_string_tce(' '.join(x[0].split()[:5]), ' '.join(x[1].split()[:5])), axis=1)
        '''

        #df[['DS_ITEM_CLEAN','string_searc  hed_clean','token_set_ratio','tsr_5']].to_csv('/mnt/data/testes/df_after_similarity.csv')
        df = df.loc[df['token_set_ratio'] > 50]
        df = df.loc[df['tsr_5'] > 50]

        drop_cols = ['tsr_5']
        df.drop(drop_cols, axis=1, inplace=True)


    #print("Terminando token_set_ratio " + str(datetime.now()))
    return df

def filter_by_string_similarity_cosseno(df, max_similarity_variation_coefficiente=60):
    #print("Iniciando token_set_ratio " + str(datetime.now()))

    if len(df.at[0,'string_searched_clean'].split())>1:
        df = df.query('tamanho_str>1')

    #df = df.query("distCol <= 0.40")

    if len(df)>0:

        #df['token_set_ratio'] = df[['string_searched_clean', 'DS_ITEM_CLEAN','simCol']].apply(
            #lambda x: (100*float(x[2])), axis=1)

             #lambda x: (100*float(x[2]) + fuzz.token_set_ratio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16])))/2, axis=1)
             #lambda x: (100*float(x[2]) + fuzz.token_set_ratio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16])) + 2*fuzz.token_sort_ratio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16])))/4, axis=1)

        #df['token_set_ratio'] = df[['string_searched_clean', 'DS_ITEM_CLEAN','simCol']].apply(
        #     lambda x: 100*float(x[2]) , axis=1)

        df['token_set_ratio'] = df[['string_searched_clean', 'DS_ITEM_CLEAN','simCol']].apply(
             lambda x: (fuzz.token_set_ratio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16]))), axis=1)
             #lambda x: (3*fuzz.token_set_ratio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16])) + fuzz.token_sort_ratio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16])))/4, axis=1)


        #df['SIMS'] = df[['string_searched_clean', 'DS_ITEM_CLEAN','simCol']].apply(
             #lambda x: str(fuzz.token_set_ratio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16]))) + '/' + str(fuzz.WRatio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16]))) + '/' + str(fuzz.partial_ratio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16]))) + '/' + str(fuzz.token_sort_ratio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16]))) + '/' + str(x[2]), axis=1)

        #df['SIMS'] = df[['string_searched_clean', 'DS_ITEM_CLEAN','simCol']].apply(
        #     lambda x: (100*float(x[2]) + fuzz.token_set_ratio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16])) + 2*fuzz.token_sort_ratio(' '.join(str(x[0]).split()[:16]), ' '.join(str(x[1]).split()[:16])))/4, axis=1)


        df = df.query("token_set_ratio >= %d" % max_similarity_variation_coefficiente)

    #print("Terminando token_set_ratio " + str(datetime.now()))
    return df

def filter_by_number_spec(df, item, logger, string_similarity_threshold=80):

    df['S_NUMEROS'] = ''
    df['RANK'] = -1

    #Calculando o dicionário de rank
    dic_peso = rank_numeros(item)

    #procura qual o TSR que de 0,090 de coesão ou menos

    if len(dic_peso) > 0:

        #Para cada item retornado, acha o primeiro rank que se aplica às suas especificações numericas
        for index_a, row_a in df.iterrows():
            nr_item = (retorna_numeros(row_a['DS_ITEM']))
            if len(nr_item) > 0:
                for i in reversed(range(len(nr_item))):
                    if i >= 0:
                        str_number = ' '.join([str(n) for n in nr_item[0:i+1]])+ ' '
                        df.at[index_a,'S_NUMEROS'] = str_number

                        #peso = df_rank.query('STR.str.startswith("' + str_number + '")', engine='python').PESO.min()
                        peso = dic_peso.get(str_number)
                        #if math.isnan(peso) != True:

                        if peso is not None:
                            df.at[index_a,'RANK'] = peso
                            break
                        else:
                            df.at[index_a,'RANK'] = 0





        #print(dic_peso)
        num_spec = -1
        # Se existe especificação numerica, pega os itens sem especificação e com TSR_P = tabela   OU
        # TSR_P maior ou igual que 70% e rank dos numeros maior que zero
        for st, rank in dic_peso.items():
            if num_spec == -1:
                num_spec = len(st.split())
            #q = '(token_set_ratio>=%d & RANK == -1) | (token_set_ratio>=%d & RANK>=%d)' % (string_similarity_threshold,string_similarity_threshold,rank)
            q  = '(RANK>=%d)' % (rank)

            #print('rank %s ---> qtde:%d' % (st,len(df.query(q))))
            if (len(df.query(q))>=10 and len(st.split())<=2) or (len(df.query(q))>=30 and len(st.split())>2):
                break

        #print('Filtrando: %s' % q)
        df = df.query(q)

        target_tsr = retorna_tsr_cohesion2(df,0.080)
        #target_tsr = 50
        logger.info("target_tsr: %d" % target_tsr)

        #target_tsr = 70
    else:
        target_tsr = 70

    q = '(token_set_ratio > %d)' % target_tsr
    df = df.query(q)
    #print('Filtrando: %s' % q)
    drop_cols = ['S_NUMEROS', 'RANK']
    df.drop(drop_cols, axis=1, inplace=True)
    return df, q

def filter_by_specification(item, df_itens, dict_spec, logger):
    # Filtra o dataframe de acordo com a relação de termos cadastrada no dicionário de especificacões analytics_silicon.dict_
    stemmer = nltk.stem.RSLPStemmer()

    first_word = item.split(' ')[0]
    first_word = stemmer.stem(first_word).lower()
    if first_word in dict_spec:
        for filter in dict_spec[first_word]:
            logger.info("Verifying filter '%s' for product '%s'" % (filter[1:],first_word))

            if filter[0] == 'S' and re.search(filter[1:],item.lower()):
                logger.info("Applying filter '%s' for product '%s'" % (filter[1:],first_word))

                df_itens = df_itens[df_itens['DS_ITEM_CLEAN'].str.contains(filter[1:])]
            elif filter[0] == 'N' and not re.search(filter[1:],item.lower()):
                logger.info("Applying filter not '%s' for product '%s'" % (filter[1:],first_word))

                df_itens = df_itens[~df_itens['DS_ITEM_CLEAN'].str.contains(filter[1:])]

    for filter in dict_spec['*']:
        if filter[0] == 'S' and re.search(filter[1:],item.lower()):
            logger.info("Applying filter '%s' for product '%s'" % (filter[1:],first_word))

            df_itens = df_itens[df_itens['DS_ITEM_CLEAN'].str.contains(filter[1:])]
        elif filter[0] == 'N' and not re.search(filter[1:],item.lower()):
            logger.info("Applying filter not '%s' for product '%s'" % (filter[1:],first_word))

            df_itens = df_itens[~df_itens['DS_ITEM_CLEAN'].str.contains(filter[1:])]

    return(df_itens)

def filter_by_similar_units(df, item_unit=None):
# Se foi especificada a unidade de medida, calcula a média agrupada pela unidade de medida e compara com a unidade
# do item pesquisado. Se a variação estiver em 10% a mais ou a menos, considera as unidades similares
    if item_unit:
        #print("Unidade pesquisada: #" + item_unit + "#")
        # Calculando a mediana agrupada por unidade de medida
        med = df.groupby('SG_UNIDADE_MEDIDA').median().ITEM_VL_UNITARIO_HOMOLOGADO
        # Setando coluna para a variação da mediana
        dfm = med.to_frame()


        dfm['desvio'] = 0.0000
        dfm['var'] = 0.0000

        # Pegando o valor da mediana da unidade do item que estou pesquisando, para usar como referencia
        ref = dfm.query("SG_UNIDADE_MEDIDA=='" + item_unit + "'").max().ITEM_VL_UNITARIO_HOMOLOGADO

        # Calculando as variações
        for index_m, row_m in dfm.iterrows():
            dfm.at[index_m,'var'] = abs(1-(dfm.at[index_m,'ITEM_VL_UNITARIO_HOMOLOGADO']/ref))
        #print("Unidade:%s"%item_unit)
        #print(dfm)

        # Considerando apenas as unidades que tem variação entre -30% e + 30%
        dfm = dfm.query('var<=0.3')
        lst_unit = list(dfm.index)
        # filtrando os itens de acordo com as unidades de medidas escolhidas
        df = df[df['SG_UNIDADE_MEDIDA'].isin(lst_unit)]

    return(df)
