#!/opt/conda/bin/ipython3
""" Flask API to search within LicitaCon using LSH pipeline

**How to run it**

Open a terminal and run:

> docker-compose up -d processing

Follow the logs with:

> docker-compose logs -f processing

From another terminal, submit a request:

> curl -i -H "Content-Type: application/json" -X POST -d "{"item_description":"açúcar cristal 5kg"}" http://localhost:5000/search

"""


import os
import sys
import json
import logging

import unidecode
import numpy as np
import pandas as pd
import nltk
import re

import scripts.predict as predict
import filter as filter

from datetime import datetime
from dateutil.relativedelta import relativedelta

# from flask import Flask, request
from quart import Quart, request
from quart_cors import cors

from banco_precos.utils.io import DEFAULT_INPUT_ZIPFILE, DEFAULT_INPUT_CSV_FILE
from banco_precos.utils.io import read_input_zipfile, read_vectorized_dataset, DataAggregator
from banco_precos.utils.spark import initialize_job_spark
from banco_precos.utils.utils import is_product

from impala.dbapi import connect
from impala.util import as_pandas

from api.utils import limpa_nome, read_from_hive, transform_item
from api.filter import filter_outliers

# app = Flask(__name__)
app = Quart(__name__)
cors = cors(app)


@app.route("/")
def hello_world():
    # TODO: Serve homepage
    return "Hello World!"

@app.route("/healthcheck", methods=["POST"])
async def healthcheck():
    # Função para testar se serviço está no ar
    json_output = {}
    json_output["result"] = "UP"

    json_output = json.dumps(json_output)

    return json_output, 200, {"Content-Type": "application/json"}


@app.route("/save_feedback", methods=["POST"])
async def save_feedback_auditor():

    params = await get_request_params(request)

    TCE_HIVE_HOSTNAME = os.environ.get('TCE_HIVE_HOSTNAME')
    TCE_HIVE_PORT = int(os.environ.get('TCE_HIVE_PORT'))
    TCE_HIVE_USERNAME = os.environ.get('TCE_HIVE_USERNAME')
    TCE_HIVE_PASSWORD = os.environ.get('TCE_HIVE_PASSWORD')
    TCE_HIVE_DATABASE = os.environ.get('TCE_HIVE_DATABASE')
    TCE_HIVE_TABLE = os.environ.get('TCE_HIVE_TABLE')


    if TCE_HIVE_HOSTNAME is None:
        raise ValueError("Unable to find TCE_HIVE_HOSTNAME env variable. Please check your .env file.")

    logger.info("Connecting to Hive: hive2://%s:%s" % (TCE_HIVE_HOSTNAME, TCE_HIVE_PORT))
    # check if is simulated environment
    conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT)

    logger.info("Reading data from Hive to Pandas")
    #sql_query = "SELECT %s FROM %s.datatable where DT_ABERTURA >= '2020-03-01'" % (",".join(REQUIRED_COLS), TCE_HIVE_DATABASE)

    time_obs = datetime.now() - relativedelta(hours=3)

    try:
        sql_query = "insert into sandbox_dsb.feedback_banco_preco values (%s,cast('%s' as varchar(255)),cast('%s' as varchar(90)),cast('%s' as varchar(2000)),cast('%s' as varchar(20)),cast('%s' as timestamp))" % (params['id_licitacao'],params['observacao'],params['selected_auditor'],params['selected_itens'],params['selected_opiniao'],time_obs.strftime('%Y-%m-%d %H:%M:%S'))
        cursor = conn.cursor()
        cursor.execute(sql_query)
        cursor.close()
    except:
        sql_query = ''

    conn.close()

    json_output = {}
    json_output["res_feedback"] = "True"

    json_output = json.dumps(json_output)

    return json_output, 200, {"Content-Type": "application/json"}


@app.route("/search_lic", methods=["POST"])
async def search_licitacao():

    params = await get_request_params(request)

    TCE_HIVE_HOSTNAME = os.environ.get('TCE_HIVE_HOSTNAME')
    TCE_HIVE_PORT = int(os.environ.get('TCE_HIVE_PORT'))
    TCE_HIVE_USERNAME = os.environ.get('TCE_HIVE_USERNAME')
    TCE_HIVE_PASSWORD = os.environ.get('TCE_HIVE_PASSWORD')
    TCE_HIVE_DATABASE = os.environ.get('TCE_HIVE_DATABASE')
    TCE_HIVE_TABLE = os.environ.get('TCE_HIVE_TABLE')


    REQUIRED_COLS = ['ID_ITEM', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO', 'QT_ITENS',
                     'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                     'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO',
                     'NOME_MUNICIPIO', 'NOME', 'DS_OBJETO', 'TP_OBJETO', 'NATUREZA_DESPESA']

    conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT)
    sql_query = "SELECT o.NOME, i.ID_ITEM, i.DS_ITEM, coalesce(case when lic.tp_resultado_licitacao='C' then i.VL_UNITARIO_HOMOLOGADO else i.vl_unitario_estimado end,0) ITEM_VL_UNITARIO_HOMOLOGADO, i.vl_unitario_estimado, i.QT_ITENS, lic.DT_ABERTURA,i.SG_UNIDADE_MEDIDA,lic.ID_LICITACAO,lic.NR_LICITACAO, m.DS_TIPO_MODALIDADE, lic.ANO_LICITACAO FROM staging_silicon.licitacao lic join staging_silicon.lote l on l.id_licitacao = lic.id_licitacao join staging_silicon.item i on i.id_lote = l.id_lote join staging_silicon.tipo_modalidade m on m.cd_tipo_modalidade = lic.cd_tipo_modalidade left outer join sandbox_tcers.orgaos_unidades o on o.cd_orgao = lic.cd_orgao WHERE lic.ID_LICITACAO=%s ORDER BY i.id_lote, i.nr_item" % params["id_licitacao"]

    logger.info("HQL Query: %s" % sql_query)
    df_item_search = pd.read_sql(sql_query, conn)
    if len(df_item_search)>0:


        cursor = conn.cursor()

        if len(df_item_search)>0:
            # Convert all column names to upper case to match old format
            df_item_search.columns = [col.upper() for col in df_item_search.columns]
            print(df_item_search['DT_ABERTURA'])
            df_item_search['DT_ABERTURA'] = pd.to_datetime(df_item_search['DT_ABERTURA'])

            logger.info("Number of itens: %d" % df_item_search.shape[0])

            df_stats = pd.DataFrame(columns=['idItem','dsItem','unItem','qtItem','vlItem','vlTotal','orQuantidade','orMedia','orMediana','orDesvio','orVariancia','orCoesao','csQuantidade','csMedia','csMediana','csDesvio','csVariancia','csCoesao','idxAlarme','vlSobrePreco','idItemRef'])

            df_itens = pd.DataFrame(columns=["indexItem","itemDesc","distCol","itemUnit","itemPrice","itemsQuantity","idLicitation","numberLicitation","nameAgencyLicitation","modalityLicitation","openingDateLicitation","yearLicitation","regionGeo"])

            item = 1



            if params["nr_item1"] is not None:
                item_inicial = int(params["nr_item1"])
            else:
                item_inicial = 1

            if params["nr_item2"] is not None:
                item_final = int(params["nr_item2"])
            else:
                item_final = 99999

            params['string_similarity_threshold'] = 50
            first = True
            for index, row in df_item_search.iterrows():
                if first:
                    ds_licitacao = "%s - %s nº %s/%d  !  Abertura:%s  !  Qtde Itens: %d" % (row['NOME'],row['DS_TIPO_MODALIDADE'],row['NR_LICITACAO'],int(row['ANO_LICITACAO']),row['DT_ABERTURA'].strftime('%d/%m/%Y'),len(df_item_search))


                    if params["end_date"] == None:
                        end_date = row['DT_ABERTURA'] - relativedelta(days=1)
                        params["end_date"] = end_date.strftime('%Y-%m-%d')
                        initial_date = end_date - relativedelta(years=1)
                        params["initial_date"] = initial_date.strftime('%Y-%m-%d')

                    di = indexed_data.iloc[:]

                    di = filter.filter_dataset(di,
                                           quantity_min=params["quantity_min"], quantity_max=params["quantity_max"],
                                           initial_date=params["initial_date"], end_date=params["end_date"],
                                           region_geo=params['region_geo'],selected_city=params["selected_city"], distance_km=params['distance_km'])
                    logger.info("Number of items: %d after initial filters" % len(di))
                    first = False

                if item >= item_inicial and item <= item_final:
                    params["item_description"] = row['DS_ITEM']
                    params["item_unit"] = row['SG_UNIDADE_MEDIDA']

                    item_desc = row['DS_ITEM']
                    t1 = datetime.now()
                    df, original_stats, consolidated_stats = await execute_search(params,di)
                    t2 = datetime.now()
                    delta = t2 - t1

                    time_obs = datetime.now() - relativedelta(hours=3)

                    time_obs.strftime('%Y-%m-%d %H:%M:%S')

                    if params["region_geo"]:
                        str_region = ' '.join(params["region_geo"]).replace('\'','')
                    else:
                        str_region = ''


                    '''
                    logger.info("Iniciando gravação do log")
                    try:
                        sql_query = "insert into sandbox_dsb.tempo_banco_preco values (cast ('%s' as varchar(2000)),cast('%s' as varchar(15)),cast('%s' as varchar(10)),cast('%s' as varchar(10)),cast('%s' as varchar(10)),cast('%s' as varchar(10)),cast('%s' as varchar(50)),%d,cast('%s' as timestamp),cast('LIC' as varchar(4)),cast('%s' as varchar(20)))" % (transform_item(item_desc),params["item_unit"],params["initial_date"],params["end_date"],params["quantity_min"],params["quantity_max"],str_region,1000*delta.total_seconds(),time_obs.strftime('%Y-%m-%d %H:%M:%S'),params["id_auditor"])
                        cursor.execute(sql_query)
                    except:
                        sql_query = ''
                    logger.info("Finalizando gravação do log")
                    '''

                    vazio = ""

                    new_line = len(df_stats)
                    df_stats.at[new_line,'tpLinha'] = "S"
                    df_stats.at[new_line,'idItem'] = row['ID_ITEM']
                    df_stats.at[new_line,'dsItem'] = row['DS_ITEM']
                    df_stats.at[new_line,'unItem'] = row['SG_UNIDADE_MEDIDA']
                    df_stats.at[new_line,'qtItem'] = row['QT_ITENS']
                    df_stats.at[new_line,'vlItemEstimado'] = row['VL_UNITARIO_ESTIMADO']
                    df_stats.at[new_line,'vlItem'] = row['ITEM_VL_UNITARIO_HOMOLOGADO']
                    df_stats.at[new_line,'vlTotal'] =float(row['QT_ITENS']) * float(row['ITEM_VL_UNITARIO_HOMOLOGADO'])
                    df_stats.at[new_line,'idItemRef'] = row['ID_ITEM']

                    if float(row['ITEM_VL_UNITARIO_HOMOLOGADO'])>0:
                        valor_ref = float(row['ITEM_VL_UNITARIO_HOMOLOGADO'])
                    else:
                        valor_ref = float(row['VL_UNITARIO_ESTIMADO'])

                    if original_stats is not None:
                        if original_stats['count'] > 0:
                            df_stats.at[new_line,'orQuantidade'] = original_stats['count']
                            df_stats.at[new_line,'orMedia'] = original_stats['mean']
                            df_stats.at[new_line,'orMediana'] = original_stats['median']
                            df_stats.at[new_line,'orDesvio'] = original_stats['stddev']
                            try:
                                df_stats.at[new_line,'orVariancia'] = original_stats['variation_coefficient']
                            except:
                                df_stats.at[new_line,'orVariancia'] = vazio

                            df_stats.at[new_line,'orCoesao'] = ""
                        else:
                            df_stats.at[new_line,'orQuantidade'] = 0
                            df_stats.at[new_line,'orMedia'] = vazio
                            df_stats.at[new_line,'orMediana'] = vazio
                            df_stats.at[new_line,'orDesvio'] = vazio
                            df_stats.at[new_line,'orVariancia'] = vazio
                            df_stats.at[new_line,'orCoesao'] = vazio
                    else:
                        df_stats.at[new_line,'orQuantidade'] = 0
                        df_stats.at[new_line,'orMedia'] = vazio
                        df_stats.at[new_line,'orMediana'] = vazio
                        df_stats.at[new_line,'orDesvio'] = vazio
                        df_stats.at[new_line,'orVariancia'] = vazio
                        df_stats.at[new_line,'orCoesao'] = vazio

                    if consolidated_stats is not None:
                        if consolidated_stats['count'] > 0:
                            df_stats.at[new_line,'csQuantidade'] = consolidated_stats['count']
                            df_stats.at[new_line,'csMedia'] = consolidated_stats['mean']
                            df_stats.at[new_line,'csMediana'] = consolidated_stats['median']
                            df_stats.at[new_line,'csDesvio'] = consolidated_stats['stddev']
                            try:
                                df_stats.at[new_line,'csVariancia'] = float("{:.2f}".format(consolidated_stats['variation_coefficient']))
                            except:
                                df_stats.at[new_line,'csVariancia'] = vazio



                            df_stats.at[new_line,'csCoesao'] = vazio

                            try:
                                df_stats.at[new_line,'idxAlarme'] = (valor_ref - float(df_stats.at[new_line,'csMedia'])) / float(df_stats.at[new_line,'csDesvio'])
                                df_stats.at[new_line,'vlSobrePreco'] = float(df_stats.at[new_line,'qtItem']) * (valor_ref - float(df_stats.at[new_line,'csMedia']))
                            except:
                                df_stats.at[new_line,'idxAlarme'] = vazio
                                df_stats.at[new_line,'vlSobrePreco'] = vazio
                        else:
                            df_stats.at[new_line,'csQuantidade'] = 0
                            df_stats.at[new_line,'csMedia'] = vazio
                            df_stats.at[new_line,'csMediana'] = vazio
                            df_stats.at[new_line,'csDesvio'] = vazio
                            df_stats.at[new_line,'csVariancia'] = vazio
                            df_stats.at[new_line,'csCoesao'] = vazio
                            df_stats.at[new_line,'idxAlarme'] = vazio
                            df_stats.at[new_line,'vlSobrePreco'] = vazio

                    else:
                        df_stats.at[new_line,'csQuantidade'] = 0
                        df_stats.at[new_line,'csMedia'] = vazio
                        df_stats.at[new_line,'csMediana'] = vazio
                        df_stats.at[new_line,'csDesvio'] = vazio
                        df_stats.at[new_line,'csVariancia'] = vazio
                        df_stats.at[new_line,'csCoesao'] = vazio
                        df_stats.at[new_line,'idxAlarme'] = vazio
                        df_stats.at[new_line,'vlSobrePreco'] = vazio

                    for id_item, row_item in df.iterrows():
                        new_line = len(df_stats)

                        df_stats.at[new_line,'tpLinha'] = "D"
                        df_stats.at[new_line,'idItem'] = row_item["indexItem"]
                        df_stats.at[new_line,'dsItem'] = row_item["itemDesc"]
                        df_stats.at[new_line,'unItem'] = row_item["itemUnit"]
                        df_stats.at[new_line,'qtItem'] = row_item["itemsQuantity"]
                        df_stats.at[new_line,'vlItemEstimado'] = 0
                        df_stats.at[new_line,'vlItem'] = row_item["itemPrice"]
                        df_stats.at[new_line,'vlTotal'] = vazio
                        df_stats.at[new_line,'orQuantidade'] = vazio
                        df_stats.at[new_line,'orMedia'] = vazio
                        df_stats.at[new_line,'orMediana'] = vazio
                        df_stats.at[new_line,'orDesvio'] = vazio
                        df_stats.at[new_line,'orVariancia'] = vazio
                        df_stats.at[new_line,'orCoesao'] = vazio
                        df_stats.at[new_line,'csQuantidade'] = row_item["regionGeo"]
                        df_stats.at[new_line,'csMedia'] = vazio
                        df_stats.at[new_line,'csMediana'] = vazio
                        df_stats.at[new_line,'csDesvio'] = vazio
                        df_stats.at[new_line,'csVariancia'] = row_item["token_set_ratio"]/100
                        df_stats.at[new_line,'csCoesao'] = row_item["openingDateLicitation"]
                        df_stats.at[new_line,'idxAlarme'] = vazio
                        df_stats.at[new_line,'vlSobrePreco'] = vazio

                        df_stats.at[new_line,'idItemRef'] = row['ID_ITEM']


                    if len(df)>0:
                        df_itens = df_itens.append(df)


                item += 1
        else:
            df_itens = pd.DataFrame()
            df_stats = pd.DataFrame()
            ds_licitacao = ''

    else:
        df_itens = pd.DataFrame()
        df_stats = pd.DataFrame()
        ds_licitacao = ''

    #drop_cols = ['NR_LICITACAO','DS_TIPO_MODALIDADE','ANO_LICITACAO','NOME','DS_OBJETO','TP_OBJETO','NATUREZA_DESPESA']
    #df_stats.drop(columns=drop_cols,axis=1,inplace=True)

    df_stats = df_stats.fillna("")

    df_itens = df_itens.fillna("")

    json_output = {}
    json_output["ds_licitacao"] = ds_licitacao
    json_output["item_description"] = ""
    json_output["original_stats"] = {}
    json_output["consolidated_stats"] = {}
    json_output["items"] = json.loads(df_stats.to_json(orient="records", default_handler=str))

    #json_output["items"] = json.loads(df_itens.to_json(orient="records"))

    json_output = json.dumps(json_output)


    #cursor.close()
    conn.close()


    return json_output, 200, {"Content-Type": "application/json"}


@app.route("/search_licitacon", methods=["POST"])
async def search_licitacon():

    params = await get_request_params(request)

    TCE_HIVE_HOSTNAME = os.environ.get('TCE_HIVE_HOSTNAME')
    TCE_HIVE_PORT = int(os.environ.get('TCE_HIVE_PORT'))
    TCE_HIVE_USERNAME = os.environ.get('TCE_HIVE_USERNAME')
    TCE_HIVE_PASSWORD = os.environ.get('TCE_HIVE_PASSWORD')
    TCE_HIVE_DATABASE = os.environ.get('TCE_HIVE_DATABASE')
    TCE_HIVE_TABLE = os.environ.get('TCE_HIVE_TABLE')

    REQUIRED_COLS = ['ID_ITEM', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO', 'QT_ITENS',
                     'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                     'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO',
                     'NOME_MUNICIPIO', 'NOME', 'DS_OBJETO', 'TP_OBJETO', 'NATUREZA_DESPESA']

    conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT)
    #sql_query = "SELECT o.NOME, i.ID_ITEM, i.DS_ITEM, coalesce(case when lic.tp_resultado_licitacao='C' then i.VL_UNITARIO_HOMOLOGADO else i.vl_unitario_estimado end,i.vl_unitario_estimado) ITEM_VL_UNITARIO_HOMOLOGADO, i.QT_ITENS, lic.DT_ABERTURA,i.SG_UNIDADE_MEDIDA,lic.ID_LICITACAO,lic.NR_LICITACAO, m.DS_TIPO_MODALIDADE, lic.ANO_LICITACAO FROM staging_silicon.licitacao lic join staging_silicon.lote l on l.id_licitacao = lic.id_licitacao join staging_silicon.item i on i.id_lote = l.id_lote #join staging_silicon.tipo_modalidade m on m.cd_tipo_modalidade = lic.cd_tipo_modalidade left outer join staging_tcers.orgaos_unidades o on o.cd_orgao = lic.cd_orgao WHERE lic.ID_LICITACAO=%s ORDER BY i.id_lote, i.nr_item" % params["id_licitacao"]

    sql_query = "SELECT NOME, ID_ITEM, DS_ITEM, ITEM_VL_UNITARIO_HOMOLOGADO, QT_ITENS, DT_ABERTURA,SG_UNIDADE_MEDIDA,ID_LICITACAO,NR_LICITACAO, DS_TIPO_MODALIDADE, ANO_LICITACAO FROM analytics_silicon.item_licitacao WHERE ID_LICITACAO=%s ORDER BY id_lote, nr_item" % params["id_licitacao"]

    logger.info("HQL Query: %s" % sql_query)
    df_item_search = pd.read_sql(sql_query, conn)
    if len(df_item_search)>0:
        cursor = conn.cursor()


        # Convert all column names to upper case to match old format
        df_item_search.columns = [col.upper() for col in df_item_search.columns]
        df_item_search['DT_ABERTURA'] = pd.to_datetime(df_item_search['DT_ABERTURA'])

        logger.info("Number of itens: %d" % df_item_search.shape[0])

        df_stats = pd.DataFrame(columns=['idItem','dsItem','unItem','qtItem','vlItem','vlTotal','csQuantidade','csMedia','csMediana','csDesvio','csVariancia','csQuartil1','csQuartil3'])

        df_itens = pd.DataFrame(columns=["idItemRef","idItem","dsItem","unItem","qtItem","vlItem","vlSimilarity","dtLicitation","regionGeo"])

        item = 1

        if params["nr_item1"] is not None:
            item_inicial = int(params["nr_item1"])
        else:
            item_inicial = 1

        if params["nr_item2"] is not None:
            item_final = int(params["nr_item2"])
        else:
            item_final = 99999

        first = True

        for index, row in df_item_search.iterrows():
            if first:
                ds_licitacao = "%s - %s nº %s/%d  !  Abertura:%s  !  Qtde Itens: %d" % (row['NOME'],row['DS_TIPO_MODALIDADE'],row['NR_LICITACAO'],int(row['ANO_LICITACAO']),row['DT_ABERTURA'].strftime('%d/%m/%Y'),len(df_item_search))


                if params["end_date"] == None:
                    end_date = row['DT_ABERTURA'] - relativedelta(days=1)
                    params["end_date"] = end_date.strftime('%Y-%m-%d')
                    initial_date = end_date - relativedelta(years=1)
                    params["initial_date"] = initial_date.strftime('%Y-%m-%d')

                di = indexed_data.iloc[:]

                di = filter.filter_dataset(di,
                                       quantity_min=params["quantity_min"], quantity_max=params["quantity_max"],
                                       initial_date=params["initial_date"], end_date=params["end_date"],
                                       region_geo=params['region_geo'],selected_city=params["selected_city"], distance_km=params['distance_km'])
                logger.info("Number of items: %d after initial filters" % len(di))
                first = False

            if item >= item_inicial and item <= item_final:
                if float(row['ITEM_VL_UNITARIO_HOMOLOGADO']) == 0:
                    vazio = ""

                    new_line = len(df_stats)
                    df_stats.at[new_line,'idItem'] = row['ID_ITEM']
                    df_stats.at[new_line,'dsItem'] = row['DS_ITEM']
                    df_stats.at[new_line,'unItem'] = row['SG_UNIDADE_MEDIDA']
                    df_stats.at[new_line,'qtItem'] = row['QT_ITENS']
                    df_stats.at[new_line,'vlItem'] = row['ITEM_VL_UNITARIO_HOMOLOGADO']
                    df_stats.at[new_line,'vlTotal'] = float(row['QT_ITENS']) * float(row['ITEM_VL_UNITARIO_HOMOLOGADO'])

                    df_stats.at[new_line,'csQuantidade'] = 0
                    df_stats.at[new_line,'csMedia'] = vazio
                    df_stats.at[new_line,'csMediana'] = vazio
                    df_stats.at[new_line,'csDesvio'] = vazio
                    df_stats.at[new_line,'csVariancia'] = vazio
                    df_stats.at[new_line,'csQuartil1'] = vazio
                    df_stats.at[new_line,'csQuartil3'] = vazio
                    df_stats.at[new_line,'csVariancia'] = vazio


                else:

                    params["item_description"] = row['DS_ITEM']
                    params["item_unit"] = row['SG_UNIDADE_MEDIDA']
                    item_desc = row['DS_ITEM']

                    t1 = datetime.now()
                    df, original_stats, consolidated_stats = await execute_search(params,di)
                    t2 = datetime.now()
                    delta = t2 - t1

                    time_obs = datetime.now() - relativedelta(hours=3)

                    time_obs.strftime('%Y-%m-%d %H:%M:%S')

                    if params["region_geo"]:
                        str_region = ' '.join(params["region_geo"]).replace('\'','')
                    else:
                        str_region = ''


                    '''
                    try:
                        sql_query = "insert into sandbox_dsb.tempo_banco_preco values (cast ('%s' as varchar(2000)),cast('%s' as varchar(15)),cast('%s' as varchar(10)),cast('%s' as varchar(10)),cast('%s' as varchar(10)),cast('%s' as varchar(10)),cast('%s' as varchar(50)),%d,cast('%s' as timestamp),cast('LIC' as varchar(4)),cast('%s' as varchar(20)))" % (transform_item(item_desc),params["item_unit"],params["initial_date"],params["end_date"],params["quantity_min"],params["quantity_max"],str_region,1000*delta.total_seconds(),time_obs.strftime('%Y-%m-%d %H:%M:%S'),params["id_auditor"])
                        cursor.execute(sql_query)
                    except:
                        sql_query = ''
                    '''

                    vazio = ""

                    new_line = len(df_stats)
                    df_stats.at[new_line,'idItem'] = row['ID_ITEM']
                    df_stats.at[new_line,'dsItem'] = row['DS_ITEM']
                    df_stats.at[new_line,'unItem'] = row['SG_UNIDADE_MEDIDA']
                    df_stats.at[new_line,'qtItem'] = row['QT_ITENS']
                    df_stats.at[new_line,'vlItem'] = row['ITEM_VL_UNITARIO_HOMOLOGADO']
                    df_stats.at[new_line,'vlTotal'] =float(row['QT_ITENS']) * float(row['ITEM_VL_UNITARIO_HOMOLOGADO'])

                    if float(row['ITEM_VL_UNITARIO_HOMOLOGADO'])>0:
                        if consolidated_stats is not None:
                            if consolidated_stats['count'] > 0:
                                df_stats.at[new_line,'csQuantidade'] = consolidated_stats['count']
                                df_stats.at[new_line,'csMedia'] = consolidated_stats['mean']
                                df_stats.at[new_line,'csMediana'] = consolidated_stats['median']
                                df_stats.at[new_line,'csQuartil1'] = consolidated_stats['quartil_1']
                                df_stats.at[new_line,'csQuartil3'] = consolidated_stats['quartil_3']

                                df_stats.at[new_line,'csDesvio'] = consolidated_stats['stddev']
                                try:
                                    df_stats.at[new_line,'csVariancia'] = float("{:.2f}".format(consolidated_stats['variation_coefficient']))
                                except:
                                    df_stats.at[new_line,'csVariancia'] = vazio




                            else:
                                df_stats.at[new_line,'csQuantidade'] = 0
                                df_stats.at[new_line,'csMedia'] = vazio
                                df_stats.at[new_line,'csMediana'] = vazio
                                df_stats.at[new_line,'csQuartil1'] = vazio
                                df_stats.at[new_line,'csQuartil3'] = vazio
                                df_stats.at[new_line,'csDesvio'] = vazio
                                df_stats.at[new_line,'csVariancia'] = vazio

                        else:
                            df_stats.at[new_line,'csQuantidade'] = 0
                            df_stats.at[new_line,'csMedia'] = vazio
                            df_stats.at[new_line,'csMediana'] = vazio
                            df_stats.at[new_line,'csQuartil1'] = vazio
                            df_stats.at[new_line,'csQuartil3'] = vazio
                            df_stats.at[new_line,'csDesvio'] = vazio
                            df_stats.at[new_line,'csVariancia'] = vazio
                    else:
                        df_stats.at[new_line,'csQuantidade'] = vazio
                        df_stats.at[new_line,'csMedia'] = vazio
                        df_stats.at[new_line,'csMediana'] = vazio
                        df_stats.at[new_line,'csQuartil1'] = vazio
                        df_stats.at[new_line,'csQuartil3'] = vazio
                        df_stats.at[new_line,'csDesvio'] = vazio
                        df_stats.at[new_line,'csVariancia'] = vazio

                    for id_item, row_item in df.iterrows():
                        new_line2 = len(df_itens)

                        df_itens.at[new_line2,'idItemRef'] = row['ID_ITEM']
                        df_itens.at[new_line2,'idItem'] = row_item["indexItem"]
                        df_itens.at[new_line2,'dsItem'] = row_item["itemDesc"]
                        df_itens.at[new_line2,'unItem'] = row_item["itemUnit"]
                        df_itens.at[new_line2,'qtItem'] = row_item["itemsQuantity"]
                        df_itens.at[new_line2,'vlItem'] = row_item["itemPrice"]
                        df_itens.at[new_line2,'regionGeo'] = row_item["regionGeo"]
                        df_itens.at[new_line2,'vlSimilarity'] = row_item["token_set_ratio"]/100
                        df_itens.at[new_line2,'dtLicitation'] = row_item["openingDateLicitation"]


            item += 1
    else:
        df_itens = pd.DataFrame()
        df_stats = pd.DataFrame()
        ds_licitacao = ''

    #drop_cols = ['NR_LICITACAO','DS_TIPO_MODALIDADE','ANO_LICITACAO','NOME','DS_OBJETO','TP_OBJETO','NATUREZA_DESPESA']
    #df_stats.drop(columns=drop_cols,axis=1,inplace=True)

    df_stats = df_stats.fillna("")

    df_itens = df_itens.fillna("")

    json_output = {}
    json_output["id_licitacao"] = params["id_licitacao"]
    json_output["ds_licitacao"] = ds_licitacao
    json_output["item_stats"] = json.loads(df_stats.to_json(orient="records", default_handler=str))
    json_output["item_details"] = json.loads(df_itens.to_json(orient="records", default_handler=str))
    json_output = json.dumps(json_output)


    #cursor.close()
    conn.close()


    return json_output, 200, {"Content-Type": "application/json"}

@app.route("/search_item_licitacon", methods=["POST"])
async def search_item_licitacon():

    params = await get_request_params(request)

    TCE_HIVE_HOSTNAME = os.environ.get('TCE_HIVE_HOSTNAME')
    TCE_HIVE_PORT = int(os.environ.get('TCE_HIVE_PORT'))
    TCE_HIVE_USERNAME = os.environ.get('TCE_HIVE_USERNAME')
    TCE_HIVE_PASSWORD = os.environ.get('TCE_HIVE_PASSWORD')
    TCE_HIVE_DATABASE = os.environ.get('TCE_HIVE_DATABASE')
    TCE_HIVE_TABLE = os.environ.get('TCE_HIVE_TABLE')

    REQUIRED_COLS = ['ID_ITEM', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO', 'QT_ITENS',
                     'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                     'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO',
                     'NOME_MUNICIPIO', 'NOME', 'DS_OBJETO', 'TP_OBJETO', 'NATUREZA_DESPESA']

    conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT)
    sql_query = "SELECT distinct o.NOME, i.ID_ITEM, i.DS_ITEM, coalesce(case when lic.tp_resultado_licitacao='C' then i.VL_UNITARIO_HOMOLOGADO else i.vl_unitario_estimado end,i.vl_unitario_estimado) ITEM_VL_UNITARIO_HOMOLOGADO, i.QT_ITENS, lic.DT_ABERTURA,i.SG_UNIDADE_MEDIDA,lic.ID_LICITACAO,lic.NR_LICITACAO, m.DS_TIPO_MODALIDADE, lic.ANO_LICITACAO FROM staging_silicon.licitacao lic join staging_silicon.lote l on l.id_licitacao = lic.id_licitacao join staging_silicon.item i on i.id_lote = l.id_lote join staging_silicon.tipo_modalidade m on m.cd_tipo_modalidade = lic.cd_tipo_modalidade left outer join sandbox_tcers.orgaos_unidades o on o.cd_orgao = lic.cd_orgao WHERE i.ID_ITEM=%s " % params["item_id"]

    logger.info("HQL Query: %s" % sql_query)
    df_item_search = pd.read_sql(sql_query, conn)

    cursor = conn.cursor()

    # Convert all column names to upper case to match old format
    df_item_search.columns = [col.upper() for col in df_item_search.columns]
    df_item_search['DT_ABERTURA'] = pd.to_datetime(df_item_search['DT_ABERTURA'])

    logger.info("Number of itens: %d" % df_item_search.shape[0])

    df_stats = pd.DataFrame(columns=['idItem','dsItem','unItem','qtItem','vlItem','vlTotal','csQuantidade','csMedia','csMediana','csDesvio','csVariancia'])

    df_itens = pd.DataFrame(columns=["idItemRef","idItem","dsItem","unItem","qtItem","vlItem","vlSimilarity","dtLicitation","regionGeo"])


    first = True
    for index, row in df_item_search.iterrows():
        if first:
            ds_licitacao = "%s - %s nº %s/%d  !  Abertura:%s  !  Qtde Itens: %d" % (row['NOME'],row['DS_TIPO_MODALIDADE'],row['NR_LICITACAO'],int(row['ANO_LICITACAO']),row['DT_ABERTURA'].strftime('%d/%m/%Y'),len(df_item_search))

            if params["end_date"] == None:
                end_date = row['DT_ABERTURA'] - relativedelta(days=1)
                params["end_date"] = end_date.strftime('%Y-%m-%d')
                initial_date = end_date - relativedelta(years=1)
                params["initial_date"] = initial_date.strftime('%Y-%m-%d')

            di = indexed_data.iloc[:]

            di = filter.filter_dataset(di,
                                   quantity_min=params["quantity_min"], quantity_max=params["quantity_max"],
                                   initial_date=params["initial_date"], end_date=params["end_date"],
                                   region_geo=params['region_geo'],selected_city=params["selected_city"], distance_km=params['distance_km'])
            logger.info("Number of items: %d after initial filters" % len(di))
            first = False

        if True:
            if float(row['ITEM_VL_UNITARIO_HOMOLOGADO']) == 0:
                vazio = ""

                new_line = len(df_stats)
                df_stats.at[new_line,'idItem'] = row['ID_ITEM']
                df_stats.at[new_line,'dsItem'] = row['DS_ITEM']
                df_stats.at[new_line,'unItem'] = row['SG_UNIDADE_MEDIDA']
                df_stats.at[new_line,'qtItem'] = row['QT_ITENS']
                df_stats.at[new_line,'vlItem'] = row['ITEM_VL_UNITARIO_HOMOLOGADO']
                df_stats.at[new_line,'vlTotal'] = float(row['QT_ITENS']) * float(row['ITEM_VL_UNITARIO_HOMOLOGADO'])
                df_stats.at[new_line,'csQuantidade'] = 0
                df_stats.at[new_line,'csMedia'] = vazio
                df_stats.at[new_line,'csMediana'] = vazio
                df_stats.at[new_line,'csQuartil1'] = vazio
                df_stats.at[new_line,'csQuartil3'] = vazio
                df_stats.at[new_line,'csDesvio'] = vazio
                df_stats.at[new_line,'csVariancia'] = vazio


            else:
                params["item_description"] = row['DS_ITEM']
                params["item_unit"] = row['SG_UNIDADE_MEDIDA']

                item_desc = row['DS_ITEM']
                t1 = datetime.now()
                df, original_stats, consolidated_stats = await execute_search(params,di)
                t2 = datetime.now()
                delta = t2 - t1

                time_obs = datetime.now() - relativedelta(hours=3)

                time_obs.strftime('%Y-%m-%d %H:%M:%S')

                if params["region_geo"]:
                    str_region = ' '.join(params["region_geo"]).replace('\'','')
                else:
                    str_region = ''


                '''
                try:
                    sql_query = "insert into sandbox_dsb.tempo_banco_preco values (cast ('%s' as varchar(2000)),cast('%s' as varchar(15)),cast('%s' as varchar(10)),cast('%s' as varchar(10)),cast('%s' as varchar(10)),cast('%s' as varchar(10)),cast('%s' as varchar(50)),%d,cast('%s' as timestamp),cast('LIC' as varchar(4)),cast('%s' as varchar(20)))" % (transform_item(item_desc),params["item_unit"],params["initial_date"],params["end_date"],params["quantity_min"],params["quantity_max"],str_region,1000*delta.total_seconds(),time_obs.strftime('%Y-%m-%d %H:%M:%S'),params["id_auditor"])
                    cursor.execute(sql_query)
                except:
                    sql_query = ''
                '''

                vazio = ""

                new_line = len(df_stats)
                df_stats.at[new_line,'idItem'] = row['ID_ITEM']
                df_stats.at[new_line,'dsItem'] = row['DS_ITEM']
                df_stats.at[new_line,'unItem'] = row['SG_UNIDADE_MEDIDA']
                df_stats.at[new_line,'qtItem'] = row['QT_ITENS']
                df_stats.at[new_line,'vlItem'] = row['ITEM_VL_UNITARIO_HOMOLOGADO']
                df_stats.at[new_line,'vlTotal'] =float(row['QT_ITENS']) * float(row['ITEM_VL_UNITARIO_HOMOLOGADO'])

                if float(row['ITEM_VL_UNITARIO_HOMOLOGADO'])>0:
                    if consolidated_stats is not None:
                        if consolidated_stats['count'] > 0:
                            df_stats.at[new_line,'csQuantidade'] = consolidated_stats['count']
                            df_stats.at[new_line,'csMedia'] = consolidated_stats['mean']
                            df_stats.at[new_line,'csMediana'] = consolidated_stats['median']
                            df_stats.at[new_line,'csQuartil1'] = consolidated_stats['quartil_1']
                            df_stats.at[new_line,'csQuartil3'] = consolidated_stats['quartil_3']
                            df_stats.at[new_line,'csDesvio'] = consolidated_stats['stddev']
                            try:
                                df_stats.at[new_line,'csVariancia'] = float("{:.2f}".format(consolidated_stats['variation_coefficient']))
                            except:
                                df_stats.at[new_line,'csVariancia'] = vazio




                        else:
                            df_stats.at[new_line,'csQuantidade'] = 0
                            df_stats.at[new_line,'csMedia'] = vazio
                            df_stats.at[new_line,'csMediana'] = vazio
                            df_stats.at[new_line,'csQuartil1'] = vazio
                            df_stats.at[new_line,'csQuartil3'] = vazio
                            df_stats.at[new_line,'csDesvio'] = vazio
                            df_stats.at[new_line,'csVariancia'] = vazio

                    else:
                        df_stats.at[new_line,'csQuantidade'] = 0
                        df_stats.at[new_line,'csMedia'] = vazio
                        df_stats.at[new_line,'csMediana'] = vazio
                        df_stats.at[new_line,'csQuartil1'] = vazio
                        df_stats.at[new_line,'csQuartil3'] = vazio
                        df_stats.at[new_line,'csDesvio'] = vazio
                        df_stats.at[new_line,'csVariancia'] = vazio
                else:
                    df_stats.at[new_line,'csQuantidade'] = vazio
                    df_stats.at[new_line,'csMedia'] = vazio
                    df_stats.at[new_line,'csMediana'] = vazio
                    df_stats.at[new_line,'csQuartil1'] = vazio
                    df_stats.at[new_line,'csQuartil3'] = vazio
                    df_stats.at[new_line,'csDesvio'] = vazio
                    df_stats.at[new_line,'csVariancia'] = vazio

                for id_item, row_item in df.iterrows():
                    new_line2 = len(df_itens)

                    df_itens.at[new_line2,'idItemRef'] = row['ID_ITEM']
                    df_itens.at[new_line2,'idItem'] = row_item["indexItem"]
                    df_itens.at[new_line2,'dsItem'] = row_item["itemDesc"]
                    df_itens.at[new_line2,'unItem'] = row_item["itemUnit"]
                    df_itens.at[new_line2,'qtItem'] = row_item["itemsQuantity"]
                    df_itens.at[new_line2,'vlItem'] = row_item["itemPrice"]
                    df_itens.at[new_line2,'regionGeo'] = row_item["regionGeo"]
                    df_itens.at[new_line2,'vlSimilarity'] = row_item["token_set_ratio"]/100
                    df_itens.at[new_line2,'dtLicitation'] = row_item["openingDateLicitation"]





    #drop_cols = ['NR_LICITACAO','DS_TIPO_MODALIDADE','ANO_LICITACAO','NOME','DS_OBJETO','TP_OBJETO','NATUREZA_DESPESA']
    #df_stats.drop(columns=drop_cols,axis=1,inplace=True)

    df_stats = df_stats.fillna("")

    df_itens = df_itens.fillna("")

    json_output = {}
    json_output["id_licitacao"] = params["id_licitacao"]
    json_output["ds_licitacao"] = ds_licitacao
    json_output["item_stats"] = json.loads(df_stats.to_json(orient="records", default_handler=str))
    json_output["item_details"] = json.loads(df_itens.to_json(orient="records", default_handler=str))
    json_output = json.dumps(json_output)

    cursor.close()
    conn.close()

    return json_output, 200, {"Content-Type": "application/json"}


@app.route("/search", methods=["POST"])
async def search_item():
    """
    @api {post} /search Search for an item
    @apiGroup /search
    @apiVersion 1.0.0

    @apiParam (Request body) {String}      item_description    Descrição do produto sendo buscado no Licitacon
    @apiParam (Request body) {Number}      [quantity_min]      Quantidade mínima de itens
    @apiParam (Request body) {Number}      [quantity_max]      Quantidade máxima de itens
    @apiParam (Request body) {String}      [initial_date]      Data inicial do filtro
    @apiParam (Request body) {String}      [end_date]          Data final a ser filtrada
    @apiParam (Request body) {String}      [item_unit]         Unidade de medida dos produtos
    @apiParam (Request body) {String}      [region_geo]          Nome da região geográfica das licitações
    @apiParam (Request body) {Number}      [max_variation_coefficient]        (positive float) (default: 0.25) Indica o coeficiênte máximo de variação dos valores na busca a ser filtrada
    @apiParam (Request body) {Number}      [similarity_threshold]        (positive float) Indica o valor máximo de distância - euclideana ou de cosseno - onde será aplicado um corte na busca
    @apiParam (Request body) {String}      [string_similarity_threshold]    Controla a limpeza da busca, após a realização do corte do threshold
    @apiParam (Request body) {String}      [distance_metric]          (default: 'Cosseno') Indica o tipo de medida para calcular as distâncias
    @apiParam (Request body) {String}      [items_remove]         lista contendo diversos `indexItem` que serão removidos das métricas
    @apiParam (Request body) {String}      [dinamic_threshold]    habilita a função de ajuste automático da threshold

    @apiExample cURL example
    $ curl 'http://localhost:5000/search' -H 'Accept: application/json, text/plain, */*' -H 'Content-Type: application/json' --data-binary '{"item_description":"frango","item_unit":"","range_date":"2019-04-15,2020-04-15","region_geo":"","quantity_min":null,"quantity_max":null,"max_variation_coefficient":0.25,"similarity_threshold":0.01,"string_similarity_threshold":0.09,"distance_metric":"Cosseno","items_remove":""}' --compressed

    @apiExample python example
    $ python -c "import requests, json; url = 'http://localhost:5000/search'; payload = "'{"item_description":"frango","item_unit":"","range_date":"2019-04-15,2020-04-15","region_geo":"","quantity_min":None,"quantity_max":None,"max_variation_coefficient":0.25,"similarity_threshold":0.01,"string_similarity_threshold":0.09,"distance_metric":"Cosseno","items_remove":""}'"; headers = {'content-type': 'application/json', 'Accept-Charset': 'UTF-8'}; r = requests.post(url, data=json.dumps(payload), headers=headers); print(r.json());"

    @apiSuccessExample {js} Success-Response:
        HTTP/1.0 200 OK
        {
            "item_description": "(string) original query",
            "original_stats": {
                "count": "(int) quantidade de items que a busca retornou originalmente"
                "median": "(float) mediana dos valores da busca original"
                "mean": "(float) média dos valores da busca original"
                "stddev": "(float) desvio padrão dos valores da busca original"
                "variation_coefficient": "(float) coeficiente de variação dos valores da busca original"
            },
            "consolidated_stats": {
                "count": "(int) quantidade de items que a busca retornou depois de aplicar o filtro de outliers (mediana saneada)"
                "median": "(float) mediana dos valores do resultado saneado"
                "mean": "(float) média dos valores do resultado saneado"
                "stddev": "(float) desvio padrão dos valores do resultado saneado"
                "variation_coefficient": "(float) coeficiente de variação dos valores do resultado saneado"
            },
            "items": [
                {
                    "indexItem": "(integer) indice item licitacon",
                    "itemDesc": "(string) descrição item",
                    "distCol": "(double) distancia calculada modelo",
                    "itemUnit": "(string) unidade de medida",
                    "itemPrice": "(double) preço unitário item",
                    "itemsQuantity": "(double) quantidade de itens da licitação",
                    "idLicitation": "(integer) ID da licitação",
                    "numberLicitation": "(integer) Número da licitação",
                    "nameAgencyLicitation": "(string) Nome do órgão licitante. (PM significa prefeitura municipal, CM significa câmara municipal, mas pode ter outros órgãos, fundações, empresas públicas, etc.)  Na bae original isso é a coluna `NOME`",
                    "modalityLicitation": "(string) Modalidade da licitação",
                    "openingDateLicitation": "(string) Data de abertura da licitação",
                    "yearLicitation": "(string) Ano da licitação, somente o ano YYYY",
                    "regionGeo": "(string) Nome do município"
                },
            ]
        }
    """
    params = await get_request_params(request)

    item_desc = params["item_description"]

    t1 = datetime.now()

    di = indexed_data.iloc[:]
    # applying filters

    #logger.info("Pesquisando item .... %s" % indexed_data.query("ID_ITEM in (10514127, 10609327, 10201790, 10412076, 10539749, 10540416, 10403046, 10421580, 10657972, 10662318, 8971009, 9823778, 10239695, 9728477, 10148491, 10591342, 9649024, 9511542, 7958350, 8589435, 8418883, 8532011, 8290057, 8045874, 8048591, 8175607, 8028254, 58932, 198873, 264980, 98822, 4684499, 10150458, 9594524, 9572268, 9039935, 8732214, 9045960, 9224614, 9086915, 536858, 1457033, 1685656, 8214567, 7372070, 7441424, 7397110, 7428616, 7864664, 9700176, 9700173, 9700175, 9700178, 9700180, 9700174, 9700177, 5861024, 7578530, 7394903, 10073056, 10089685, 9007206, 8906417, 8256033, 8257261, 8935069, 9646025, 9679961, 10258748, 7516037, 7516040, 7531723, 7533326, 2715097, 3550557, 3572663, 10127819, 10119782, 9986824, 9929146, 8752529, 9420840, 10577437, 10399196, 10561010, 10435862, 10536480, 9042814, 9289843, 9289016, 9116746, 9357015, 8901036, 8901203, 8901228, 8801788, 8986395, 8930820, 10301818, 10511817, 10613369, 10641695, 10652543, 10624616, 10635555, 10440787, 10670588, 10598624, 10253503, 10302973, 10577240, 8916879, 7647628, 7724788, 7724887, 7789066, 8486551, 8491243, 8546342, 9571711, 9260264, 9362117, 5626294, 7393960, 6028674, 7879174, 10448135, 10593703, 10208263, 10606267, 10606349, 10481655, 10547304, 9367038)")['DS_ITEM'])

    #filtra o banco todo pelos parametros de quantidade, data e região
    di = filter.filter_dataset(di,
                           quantity_min=params["quantity_min"], quantity_max=params["quantity_max"],
                           initial_date=params["initial_date"], end_date=params["end_date"],
                           region_geo=params['region_geo'],selected_city=params["selected_city"], distance_km=params['distance_km'])
    logger.info("Number of items: %d after initial filters" % len(di))


    df, original_stats, consolidated_stats = await execute_search(params,di,True)

    t2 = datetime.now()
    delta = t2 - t1
    time_obs = datetime.now() - relativedelta(hours=3)
    time_obs.strftime('%Y-%m-%d %H:%M:%S')

    TCE_HIVE_HOSTNAME = os.environ.get('TCE_HIVE_HOSTNAME')
    TCE_HIVE_PORT = int(os.environ.get('TCE_HIVE_PORT'))
    TCE_HIVE_USERNAME = os.environ.get('TCE_HIVE_USERNAME')
    TCE_HIVE_PASSWORD = os.environ.get('TCE_HIVE_PASSWORD')
    TCE_HIVE_DATABASE = os.environ.get('TCE_HIVE_DATABASE')
    TCE_HIVE_TABLE = os.environ.get('TCE_HIVE_TABLE')


    REQUIRED_COLS = ['ID_ITEM', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO', 'QT_ITENS',
                     'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                     'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO',
                     'NOME_MUNICIPIO', 'NOME', 'DS_OBJETO', 'TP_OBJETO', 'NATUREZA_DESPESA']

    #conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT)

    if params["region_geo"]:
        str_region = ' '.join(params["region_geo"]).replace('\'','')
    else:
        str_region = ''

    '''
    try:
        sql_query = "insert into sandbox_dsb.tempo_banco_preco values (cast ('%s' as varchar(2000)),cast('%s' as varchar(15)),cast('%s' as varchar(10)),cast('%s' as varchar(10)),cast('%s' as varchar(10)),cast('%s' as varchar(10)),cast('%s' as varchar(50)),%d,cast('%s' as timestamp),cast('ITEM' as varchar(4)),cast('%s' as varchar(20)))" % (transform_item(item_desc),params["item_unit"],params["initial_date"],params["end_date"],params["quantity_min"],params["quantity_max"],str_region,1000*delta.total_seconds(),time_obs.strftime('%Y-%m-%d %H:%M:%S'),params["id_auditor"])
        cursor = conn.cursor()
        cursor.execute(sql_query)
        cursor.close()
    except:
        sql_query = ''

    conn.close()
    '''



    json_output = {}
    json_output["item_description"] = params["item_description"]
    json_output["original_stats"] = json.loads(original_stats.to_json())

    '''
    if consolidated_stats['count'] == 0 and original_stats['count'] > 0:
        json_output["consolidated_stats"] = json.loads(original_stats.to_json())
        json_output["items"] = json.loads(da.to_json(orient="records"))
    else:
        json_output["consolidated_stats"] = json.loads(consolidated_stats.to_json())
        json_output["items"] = json.loads(df.to_json(orient="records"))
    '''
    json_output["consolidated_stats"] = json.loads(consolidated_stats.to_json())
    json_output["items"] = json.loads(df.to_json(orient="records", default_handler=str))

    json_output = json.dumps(json_output)



    return json_output, 200, {"Content-Type": "application/json"}


async def get_request_params(request):
    item_id = None
    item_description = None
    quantity_min = None
    quantity_max = None
    initial_date = None
    end_date = None
    item_unit = None
    max_variation_coefficient = 25  # Default value
    items_remove = None
    region_geo = None
    distance_metric = "Euclideana"
    similarity_threshold = 0.015
    string_similarity_threshold = 50
    dinamic_threshold = False
    free_search = False
    selected_jurisdic = None
    selected_modalidade = None
    nr_licitacao = None
    ano_licitacao = None
    nr_item1 = None
    nr_item2 = None
    id_licitacao = None
    observacao = None
    selected_auditor = None
    selected_itens = None
    selected_opiniao = None
    id_auditor = None
    selected_city = None
    distance_km = None
    item_description_remove = None

    request_data = await request.get_json()

    if "item_id" in request_data:
        if request_data["item_id"]:
            item_id = request_data["item_id"]

    if "item_description" in request_data:
        if request_data["item_description"]:
            item_description = request_data["item_description"]

    '''
    if request_data is not None:
        if request_data["item_description"]:
            item_description = request_data["item_description"]
        else:
            raise ValueError("Missing required parameter: item_description")
    '''

    if "quantity_min" in request_data:
        if request_data["quantity_min"]:
            try:
                quantity_min = int(request_data["quantity_min"])
            except e:
                raise ValueError("Unable to parse %s as an integer." % request_data["quantity_min"])

    if "quantity_max" in request_data:
        if request_data["quantity_max"]:
            try:
                quantity_max = int(request_data["quantity_max"])
            except e:
                raise ValueError("Unable to parse %s as an integer." % request_data["quantity_max"])

    if "range_date" in request_data:
        if request_data["range_date"]:
            try:
                initial_date, end_date = request_data["range_date"].split(",")
            except e:
                raise ValueError("Unable to parse initial and end date from string: %s" %
                                 request_data["range_date"])

    if "item_unit" in request_data:
        if request_data["item_unit"]:
            item_unit = request_data["item_unit"]

    if "region_geo" in request_data:
        if request_data["region_geo"]:
            region_geo = request_data["region_geo"]

    if "items_remove" in request_data:
        if request_data["items_remove"]:
            items_remove = request_data["items_remove"]

    if "max_variation_coefficient" in request_data:
        if request_data["max_variation_coefficient"]:
            max_variation_coefficient = float(request_data["max_variation_coefficient"])

    if "distance_metric" in request_data:
        if request_data["distance_metric"]:
            distance_metric = request_data["distance_metric"]

    if "similarity_threshold" in request_data:
        if request_data["similarity_threshold"]:
            try:
                similarity_threshold = float(request_data["similarity_threshold"])
            except e:
                raise ValueError("Unable to parse %s as a float." % request_data["similarity_threshold"])

    if "string_similarity_threshold" in request_data:
        if request_data["string_similarity_threshold"]:
            try:
                string_similarity_threshold = float(request_data["string_similarity_threshold"])
            except e:
                raise ValueError("Unable to parse %s as a float." %
                                 request_data["string_similarity_threshold"])

    if "dinamic_threshold" in request_data:
        if request_data["dinamic_threshold"]:
           dinamic_threshold = request_data["dinamic_threshold"]

    if "free_search" in request_data:
        if request_data["free_search"]:
           free_search = request_data["free_search"]

    if "selected_jurisdic" in request_data:
        if request_data["selected_jurisdic"]:
           selected_jurisdic = request_data["selected_jurisdic"]

    if "selected_modalidade" in request_data:
        if request_data["selected_modalidade"]:
           selected_modalidade = request_data["selected_modalidade"]

    if "nr_licitacao" in request_data:
        if request_data["nr_licitacao"]:
           nr_licitacao = request_data["nr_licitacao"]

    if "id_licitacao" in request_data:
        if request_data["id_licitacao"]:
           id_licitacao = request_data["id_licitacao"]

    if "ano_licitacao" in request_data:
        if request_data["ano_licitacao"]:
           ano_licitacao = request_data["ano_licitacao"]

    if "nr_item1" in request_data:
        if request_data["nr_item1"]:
           nr_item1 = request_data["nr_item1"]

    if "nr_item2" in request_data:
        if request_data["nr_item2"]:
           nr_item2 = request_data["nr_item2"]

    if "observacao" in request_data:
        if request_data["observacao"]:
           observacao = request_data["observacao"]

    if "selected_auditor" in request_data:
        if request_data["selected_auditor"]:
           selected_auditor = request_data["selected_auditor"]

    if "selected_itens" in request_data:
        if request_data["selected_itens"]:
           selected_itens = request_data["selected_itens"]

    if "selected_opiniao" in request_data:
        if request_data["selected_opiniao"]:
           selected_opiniao = request_data["selected_opiniao"]

    if "id_auditor" in request_data:
        if request_data["id_auditor"]:
           id_auditor = request_data["id_auditor"]

    if "selected_city" in request_data:
        if request_data["selected_city"]:
           selected_city = request_data["selected_city"]

    if "distance_km" in request_data:
        if request_data["distance_km"]:
           distance_km = request_data["distance_km"]


    if "item_description_remove" in request_data:
        if request_data["item_description_remove"]:
           item_description_remove = request_data["item_description_remove"]

    params = {"item_id": item_id,
              "item_description": item_description,
              "quantity_min": quantity_min,
              "quantity_max": quantity_max,
              "initial_date": initial_date,
              "end_date": end_date,
              "item_unit": item_unit,
              "max_variation_coefficient": max_variation_coefficient,
              "distance_metric": distance_metric,
              "items_remove": items_remove,
              "region_geo": region_geo,
              "similarity_threshold": similarity_threshold,
              "string_similarity_threshold": string_similarity_threshold,
              "dinamic_threshold": dinamic_threshold,
              "free_search":free_search,
              "selected_jurisdic":selected_jurisdic,
              "selected_modalidade":selected_modalidade,
              "nr_licitacao":nr_licitacao,
              "ano_licitacao":ano_licitacao,
              "nr_item1":nr_item1,
              "nr_item2":nr_item2,
              "id_licitacao":id_licitacao,
              "observacao":observacao,
              "selected_auditor":selected_auditor,
              "selected_itens":selected_itens,
              "selected_opiniao":selected_opiniao,
              "id_auditor":id_auditor,
              "selected_city": selected_city,
              "distance_km": distance_km,
              "item_description_remove": item_description_remove
              }
    return params


async def execute_search(params, di, filter_required = False):

    try:

        t_ini = datetime.now()

        #Excluindo os itens com valor zerado
        di = di[di['ITEM_VL_UNITARIO_HOMOLOGADO']>0]

        #filtra o banco todo pela primeira palavra
        first_word = transform_item(params["item_description"]).upper().split(' ')[0]

        if filter_required:
            # extraindo as expressões entre aspas, que são obrigatórias
            str_obrig = (re.findall(r'"(.*?)"', params["item_description"]))
        else:
            str_obrig = []

        if params["item_description_remove"]:
            itens_a_remover = (re.findall(r'"(.*?)"', params["item_description_remove"]))
        else:
            itens_a_remover = []

        #verifica se a descrição do item é de produto
        itm = pd.DataFrame(columns=['TP_OBJETO', 'DS_ITEM'])
        itm.at[0,'TP_OBJETO'] = 'COM'
        itm.at[0,'DS_ITEM'] = transform_item(params["item_description"])

        itm['is_produto'] = itm.apply(is_product, axis=1)

        if itm.at[0,'is_produto'] and len(first_word)>0:
            #pegando apenas o radical da primeira palavra
            stemmer = nltk.stem.RSLPStemmer()
            first_word = stemmer.stem(first_word).upper()

            logger.info("Filter by first word: '%s'" % (first_word))
            di = di[di['DS_ITEM'].str.contains(' ' + first_word,na=False)]

            # Corrigindo formatações e preenchimentos do dataframe
            di['ID_ITEM'] = di.apply(lambda row: row[0] if np.isnan(row['ID_ITEM']) else row['ID_ITEM'], axis=1)

            for termo in str_obrig:
                termo = stemmer.stem(termo).upper()
                logger.info("Filter by term: '%s'" % (termo))
                di = di[di['DS_ITEM'].str.contains(' ' + termo,na=False)]

            if len(str_obrig) > 0:
                logger.info("Number of items: %d after required words filter" % (len(di)))
            else:
                logger.info("Number of items: %d after first word ('%s') filter" % (len(di),first_word,))

            for item_remover in itens_a_remover:
                item_remover = stemmer.stem(item_remover).upper()
                logger.info("Remove by term: '%s'" % (item_remover))
                di = di[~di['DS_ITEM'].str.contains(' ' + item_remover,na=False)]
                logger.info("Number of items: %d after remove words filter" % (len(di)))

            if len(di)>0:

                #di.to_csv('/mnt/data/testes/df_after_first_word.csv')

                params["item_description"] = unidecode.unidecode(params["item_description"])

                params['similarity_threshold'] = 0.50
                params['distance_metric'] = "Cosseno"

                string_similarity_threshold = params['string_similarity_threshold']

                if filter_required:
                    params["item_description"] = re.sub(r'"', r'', params["item_description"])

                logger.info("Item: '%s'" % (params["item_description"]))

                #itens = ['',' '.join([stemmer.stem(word) for word in transform_item(params["item_description"]).split()])]

                itens = ['',transform_item(' '.join([stemmer.stem(word) for word in params["item_description"].split()]))]
                itens = itens[1:]

                logger.info("ITENS: '%s'" % (itens))



                first = True
                for item in itens:
                    f_number = -1
                    c_word = 0
                    for word in item.split():
                        if word.isdigit():
                            f_number = c_word
                            break;
                        c_word += 1

                    #print()
                    #print(f_number)
                    if f_number != -1:
                        if f_number > 5:
                            lst_pesquisa = [' '.join(item.split()[:5]) + ' ' + ' '.join(item.split()[f_number:]),' '.join(item.split()[:])]
                        else:
                            lst_pesquisa = [' '.join(item.split()[:len(item.split())-f_number-1]) + ' ' + ' '.join(item.split()[f_number:]),' '.join(item.split()[:])]
                    else:
                        lst_pesquisa = [' '.join(item.split()[:5]),' '.join(item.split()[:])]

                    lst_pesquisa=['',item][1:]
                    ult_pesquisa = ''
                    for pesquisa in lst_pesquisa:

                        if pesquisa != ult_pesquisa and pesquisa != '':
                            params["item_description"] = pesquisa

                            logger.info("Pesquisando: %s" % pesquisa)

                            logger.info("SEARCH PARAMETERS")

                            for k, v in params.items():
                                logger.info("\t%s: %s" % (k, str(v)))



                            if ult_pesquisa == '':

                                df3 = predict.main(spark=spark, logger=logger,
                                      product_string=pesquisa,
                                      sklearn_pipeline=sklearn_pipeline,
                                      indexed_data=di,
                                      distance_metric=params['distance_metric'],
                                      similarity_threshold=params['similarity_threshold'])

                                #logger.info("Dataframe retorno: %d itens" % len(df3))

                            else:
                                df2 = predict.main(spark=spark, logger=logger,
                                      product_string=pesquisa,
                                      sklearn_pipeline=sklearn_pipeline,
                                      indexed_data=di,
                                      distance_metric=params['distance_metric'],
                                      similarity_threshold=params['similarity_threshold'])
                                #logger.info("Dataframe retorno: %d itens" % len(df2))
                                df3 = df3.append(df2)

                            logger.info("Dataframe: %d itens" % len(df3))
                            ult_pesquisa = pesquisa


            # ['ID_ITEM', 'DS_ITEM_CLEAN', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO',
            #'QT_ITENS', 'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
            #'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO', 'NOME_MUNICIPIO',
            #'NOME', 'DS_OBJETO', 'TP_OBJETO', 'NATUREZA_DESPESA', 'is_produto',
            #'distCol', 'string_searched_clean'

                    if ult_pesquisa != '':

                        df3=df3.fillna(0)
                        df2=df3.groupby(['ID_ITEM', 'DS_ITEM_CLEAN', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO',
                                                'QT_ITENS', 'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                                                'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO', 'NOME',
                                                'NOME_MUNICIPIO', 'is_produto','tamanho_str']).agg({'distCol': [np.max],'simCol': [np.max]})

                        df2 = df2.reset_index()

                        if not df2.empty:
                        #df2['string_searched_clean'] = df3['string_searched_clean'].max()
                            df2['string_searched_clean'] = params["item_description"]


                            df2.columns = ['ID_ITEM', 'DS_ITEM_CLEAN', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO',
                                                'QT_ITENS', 'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                                                'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO', 'NOME',
                                                'NOME_MUNICIPIO', 'is_produto','tamanho_str','distCol','simCol','string_searched_clean']


                    if first:
                        df_a = df2
                        first = False
                    else:
                        df_a = pd.concat([df_a, df2])


                    logger.info("Dataframe acumulado: %d itens" % len(df_a))

                '''
                else:
                    #print(params["item_description"])
                    df = predict.main(spark=spark, logger=logger,
                                      product_string=params["item_description"],
                                      sklearn_pipeline=sklearn_pipeline,
                                      indexed_data=indexed_data,
                                      distance_metric=params["distance_metric"],
                                      similarity_threshold=params["similarity_threshold"])
                    #print('Total Pesquisado: %d' % len(df))

                '''

                if not df2.empty:
                    df=df_a.groupby(['ID_ITEM', 'DS_ITEM_CLEAN', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO',
                                                'QT_ITENS', 'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                                                'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO', 'NOME',
                                                'NOME_MUNICIPIO', 'is_produto','tamanho_str']).agg({'distCol': [np.max],'simCol': [np.max]})

                    df = df.reset_index()
                    df['string_searched_clean'] = params["item_description"]
                    df.columns = ['ID_ITEM', 'DS_ITEM_CLEAN', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO',
                                                'QT_ITENS', 'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                                                'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO', 'NOME',
                                                'NOME_MUNICIPIO', 'is_produto','tamanho_str','distCol','simCol','string_searched_clean']

                else:
                    df = df_a

                logger.info("Number of items: %d after search" % len(df))
                #df.to_csv('/mnt/data/testes/df_after_search.csv')
                #df.to_pickle('/mnt/data/testes/df_after_search.pkl')

                if not df.empty:
                    t1 = datetime.now()
                    df = filter.filter_by_string_similarity_cosseno(df, string_similarity_threshold)
                    c = datetime.now() - t1
                    logger.info("Number of items: %d after search cleanup in %f seconds" % (len(df),c.total_seconds()))


                #df.to_csv('/mnt/data/testes/df_after_number.csv')
                #df.to_pickle('/mnt/data/df_numbers.pkl')
                # appluing number filters
                if not df.empty:
                    #print(item)
                    #print('Tamanho antes do dicionario: %i' % len(df))
                    t1 = datetime.now()
                    df = filter.filter_by_specification(item, df, dict_spec,logger)
                    c = datetime.now() - t1
                    logger.info("Number of items: %d after specifications cleanup in %f seconds" % (len(df),c.total_seconds()))
                    #print('Tamanho depois do dicionario: %i' % len(df))

                if not df.empty:
                    t1 = datetime.now()
                    df, q = filter.filter_by_number_spec(df, item=params["item_description"],string_similarity_threshold=string_similarity_threshold,logger=logger)
                    c = datetime.now() - t1
                    logger.info("Number of items: %d after number specifications filter in %f seconds" % (len(df),c.total_seconds()))

                # appluing similar units filter
                if not df.empty:
                    t1 = datetime.now()
                    df = filter.filter_by_similar_units(df, item_unit=params["item_unit"])
                    c = datetime.now() - t1
                    logger.info("Number of items: %d after similar units filter in %f seconds" % (len(df),c.total_seconds()))


                # guardando os dados das primeiras estatisticas


                dinamic_threshold = True
                #params["dinamic_threshold"]
                if not df.empty:

                    '''
                    t1 = datetime.now()
                    cut_threshold = 0.050
                    df2 = df.query("distCol<={}".format(cut_threshold))
                    original_stats, consolidated_stats, df2 = filter_outliers(df, params["max_variation_coefficient"])
                    first_original = original_stats


                    if dinamic_threshold:
                        # Fixando a quantidade minima desejável de itens em 30. Analisar deixar dinamico, de acordo com o % do numero de itens inicial
                        #if consolidated_stats['count']>0.30*first_original['count']:
                        if consolidated_stats['count']>30:
                            cut_threshold = 0.050
                            lista_threshold=[0.040,0.030,0.025,0.020,0.015,0.014,0.013,0.012,0.011,0.010,0.009,0.008,0.007,0.006,0.005]
                            for threshold in lista_threshold:
                                df2 = df.query("distCol<={}".format(threshold))
                                original_stats, consolidated_stats, df2 = filter_outliers(df2, params["max_variation_coefficient"])
                                print('Threshold dinamico de {}',format(threshold))
                                print('Quantidade Original: %d  |  Quantidade Saneada: %d' % (original_stats['count'], consolidated_stats['count']))
                                if original_stats['count']>=50:
                                    #if  abs(consolidated_stats['count']/original_stats['count'])>0.7:
                                    cut_threshold = threshold
                                    print('%d => %d' % (cut_threshold,consolidated_stats['count']))
                                    #if consolidated_stats['count']<=0.30*first_original['count']:
                                    if consolidated_stats['count']<=30:
                                        if cut_threshold != 0.015:
                                            cut_threshold = cut_threshold + 0.001
                                        break
                                    #else:
                                        #break
                                else:
                                    break


                    df = df.loc[df['distCol'] <= cut_threshold]
                    logger.info("Optimized threshold: %f " % cut_threshold)
                    c = datetime.now() - t1
                    logger.info("Number of items: %d after threshold filter in %f seconds" % (len(df),c.total_seconds()))

                    '''
                    #df.to_pickle('/mnt/data/df' + str(rec_pesquisa) + '.pkl')

                    df.sort_values(by=['token_set_ratio'],ascending=False,inplace=True)

                    # Caso o numero de itens encontrados seja maior que 15, faz uma verificação da variação da quantidade saneada de acordo com a diminuição
                    # da similaridade de string. Caso tenha uma queda muito abrupta, interrompe nesta posição e desconsidera o resto, porque é um indicio que
                    # se trata de outro produto


                    passo = max(int((0.30*len(df))/10),5)
                    if 0.30 * len(df) > 15:
                        qtde_controle = -1
                        aplica_corte = False
                        for pos in range(0,int(0.30*len(df)),passo):
                            if pos >= 3:
                                df_p = df[0:pos]
                                original_stats, consolidated_stats, df_p = filter_outliers(df_p, params["max_variation_coefficient"]/100)

                                #print('***** POSICAO: %d de %d' % (pos,len(df)))
                                #print(consolidated_stats)
                                if consolidated_stats['count'] > qtde_controle:
                                    qtde_controle = consolidated_stats['count']
                                else:
                                    if consolidated_stats['count'] < 0.5*qtde_controle:
                                        pos = pos - passo
                                        aplica_corte = True
                                        break


                        if aplica_corte:
                            df = df[0:pos]


                    if "items_remove" in params and not df.empty:
                        df = filter.items_remove_filter(df, params["items_remove"])

                    original_stats, consolidated_stats, df = filter_outliers(df, params["max_variation_coefficient"]/100)
                    logger.info("Number of items: %d after removal of outliers" % len(df))


                    df.rename(columns={"ID_ITEM": "indexItem",
                                       "DS_ITEM": "itemDesc",
                                       "distCol": "distCol",
                                       "SG_UNIDADE_MEDIDA": "itemUnit",
                                       "ITEM_VL_UNITARIO_HOMOLOGADO": "itemPrice",
                                       "QT_ITENS": "itemsQuantity",
                                       "ID_LICITACAO": "idLicitation",
                                       "NR_LICITACAO": "numberLicitation",
                                       "NOME": "nameAgencyLicitation",
                                       "DS_TIPO_MODALIDADE": "modalityLicitation",
                                       "DT_ABERTURA": "openingDateLicitation",
                                       "ANO_LICITACAO": "yearLicitation",
                                       "NOME_MUNICIPIO": "regionGeo"}, inplace=True)

                    df.drop(columns=['is_produto','tamanho_str','string_searched_clean'],axis=1,inplace=True)

                else:

                    df = pd.DataFrame(columns=['ID_ITEM', 'DS_ITEM_CLEAN', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO',
                                                'QT_ITENS', 'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                                                'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO', 'NOME',
                                                'NOME_MUNICIPIO', 'distCol','simCol'])

                    df.rename(columns={"ID_ITEM": "indexItem",
                                           "DS_ITEM": "itemDesc",
                                           "distCol": "distCol",
                                           "SG_UNIDADE_MEDIDA": "itemUnit",
                                           "ITEM_VL_UNITARIO_HOMOLOGADO": "itemPrice",
                                           "QT_ITENS": "itemsQuantity",
                                           "ID_LICITACAO": "idLicitation",
                                           "NR_LICITACAO": "numberLicitation",
                                           "NOME": "nameAgencyLicitation",
                                           "DS_TIPO_MODALIDADE": "modalityLicitation",
                                           "DT_ABERTURA": "openingDateLicitation",
                                           "ANO_LICITACAO": "yearLicitation",
                                           "NOME_MUNICIPIO": "regionGeo"}, inplace=True)

                    original_stats = pd.Series()

                    original_stats['count'] = 0
                    original_stats['mean'] = None
                    original_stats['median'] = None
                    original_stats['quartil_1'] = None
                    original_stats['quartil_3'] = None
                    original_stats['stddev'] = None
                    original_stats['variation_coefficient'] = None
                    original_stats['search_cohesion_index'] = None
                    consolidated_stats = original_stats


                t_fim = datetime.now()
                logger.info("----> Total time elapsed: " + str(t_fim-t_ini))

                df = df.fillna("")
                original_stats = original_stats.fillna("")
                consolidated_stats = consolidated_stats.fillna("")
            else:
                df = pd.DataFrame(columns=['ID_ITEM', 'DS_ITEM_CLEAN', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO',
                                                'QT_ITENS', 'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                                                'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO', 'NOME',
                                                'NOME_MUNICIPIO', 'distCol','simCol'])

                df.rename(columns={"ID_ITEM": "indexItem",
                                       "DS_ITEM": "itemDesc",
                                       "distCol": "distCol",
                                       "SG_UNIDADE_MEDIDA": "itemUnit",
                                       "ITEM_VL_UNITARIO_HOMOLOGADO": "itemPrice",
                                       "QT_ITENS": "itemsQuantity",
                                       "ID_LICITACAO": "idLicitation",
                                       "NR_LICITACAO": "numberLicitation",
                                       "NOME": "nameAgencyLicitation",
                                       "DS_TIPO_MODALIDADE": "modalityLicitation",
                                       "DT_ABERTURA": "openingDateLicitation",
                                       "ANO_LICITACAO": "yearLicitation",
                                       "NOME_MUNICIPIO": "regionGeo"}, inplace=True)

                original_stats = pd.Series()

                df = df.fillna("")

                original_stats['count'] = 0
                original_stats['mean'] = None
                original_stats['median'] = None
                original_stats['quartil_1'] = None
                original_stats['quartil_3'] = None
                original_stats['stddev'] = None
                original_stats['variation_coefficient'] = None
                original_stats['search_cohesion_index'] = None
                consolidated_stats = original_stats


        else:
            df = pd.DataFrame(columns=['ID_ITEM', 'DS_ITEM_CLEAN', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO',
                                        'QT_ITENS', 'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                                        'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO', 'NOME',
                                        'NOME_MUNICIPIO', 'distCol','simCol'])

            df.rename(columns={"ID_ITEM": "indexItem",
                                   "DS_ITEM": "itemDesc",
                                   "distCol": "distCol",
                                   "SG_UNIDADE_MEDIDA": "itemUnit",
                                   "ITEM_VL_UNITARIO_HOMOLOGADO": "itemPrice",
                                   "QT_ITENS": "itemsQuantity",
                                   "ID_LICITACAO": "idLicitation",
                                   "NR_LICITACAO": "numberLicitation",
                                   "NOME": "nameAgencyLicitation",
                                   "DS_TIPO_MODALIDADE": "modalityLicitation",
                                   "DT_ABERTURA": "openingDateLicitation",
                                   "ANO_LICITACAO": "yearLicitation",
                                   "NOME_MUNICIPIO": "regionGeo"}, inplace=True)

            original_stats = pd.Series()

            original_stats['count'] = 0
            original_stats['mean'] = None
            original_stats['median'] = None
            original_stats['quartil_1'] = None
            original_stats['quartil_3'] = None
            original_stats['stddev'] = None
            original_stats['variation_coefficient'] = None
            original_stats['search_cohesion_index'] = None
            consolidated_stats = original_stats
    except:
        df = pd.DataFrame(columns=['ID_ITEM', 'DS_ITEM_CLEAN', 'DS_ITEM', 'ITEM_VL_UNITARIO_HOMOLOGADO',
                                    'QT_ITENS', 'DT_ABERTURA', 'SG_UNIDADE_MEDIDA', 'ID_LICITACAO',
                                    'NR_LICITACAO', 'DS_TIPO_MODALIDADE', 'ANO_LICITACAO', 'NOME',
                                    'NOME_MUNICIPIO', 'distCol','simCol'])

        df.rename(columns={"ID_ITEM": "indexItem",
                               "DS_ITEM": "itemDesc",
                               "distCol": "distCol",
                               "SG_UNIDADE_MEDIDA": "itemUnit",
                               "ITEM_VL_UNITARIO_HOMOLOGADO": "itemPrice",
                               "QT_ITENS": "itemsQuantity",
                               "ID_LICITACAO": "idLicitation",
                               "NR_LICITACAO": "numberLicitation",
                               "NOME": "nameAgencyLicitation",
                               "DS_TIPO_MODALIDADE": "modalityLicitation",
                               "DT_ABERTURA": "openingDateLicitation",
                               "ANO_LICITACAO": "yearLicitation",
                               "NOME_MUNICIPIO": "regionGeo"}, inplace=True)

        original_stats = pd.Series()

        original_stats['count'] = 0
        original_stats['mean'] = None
        original_stats['median'] = None
        original_stats['quartil_1'] = None
        original_stats['quartil_3'] = None
        original_stats['stddev'] = None
        original_stats['variation_coefficient'] = None
        original_stats['search_cohesion_index'] = None
        consolidated_stats = original_stats

    return df, original_stats,consolidated_stats


if __name__ == "__main__":
    spark, logger = initialize_job_spark(package="flask_api")
    spark.sparkContext.setLogLevel("INFO")

    # Read default filepaths, modify this line to include custom filepaths if required
    data_agg = DataAggregator(spark=spark, logger=logger)
    sklearn_pipeline = data_agg.sklearn_pipeline
    indexed_data = data_agg.indexed_data

    indexed_data['tamanho_str'] = indexed_data['DS_ITEM'].apply(lambda x: len(str(x).split()))
    nltk.download('rslp')

    #logger.info("Total de itens não zerados: -----" + str(len(indexed_data[indexed_data['ID_ITEM']>0])))
    #logger.info("Total de itens zerados: -----" + str(len(indexed_data[indexed_data['ID_ITEM']==0])))



    if not os.path.exists('/mnt/data/city_coord.csv'):
        df = pd.read_csv('https://raw.githubusercontent.com/kelvins/Municipios-Brasileiros/master/csv/municipios.csv')
        df['nome']=df['nome'].str.upper()
        df = df.loc[df.codigo_uf == 43]
        df['nome'] = df['nome'].str.replace('RESTINGA SÊCA','RESTINGA SECA')
        df['nome'] = df['nome'].str.replace('SANT\'ANA DO LIVRAMENTO','SANTANA DO LIVRAMENTO')
        df =df.drop(['codigo_ibge','capital','codigo_uf'],axis=1)
        df.to_csv('/mnt/data/city_coord.csv', encoding='utf-8', index=False)

    # Read specification dict from Hadoop
    TCE_HIVE_HOSTNAME = os.environ.get('TCE_HIVE_HOSTNAME')
    TCE_HIVE_PORT = int(os.environ.get('TCE_HIVE_PORT'))
    TCE_HIVE_USERNAME = os.environ.get('TCE_HIVE_USERNAME')
    TCE_HIVE_PASSWORD = os.environ.get('TCE_HIVE_PASSWORD')
    TCE_HIVE_DATABASE = os.environ.get('TCE_HIVE_DATABASE')
    TCE_HIVE_TABLE = os.environ.get('TCE_HIVE_TABLE')
    conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT)
    cursor = conn.cursor()
    sql = "SELECT produto, contem, especificacao FROM analytics_silicon.dict_especificacao"
    cursor.execute(sql)
    df_spec = as_pandas(cursor)
    df_spec['especificacao'] = df_spec['contem'] + df_spec['especificacao']
    conn.close()
    dict_spec = df_spec.groupby(['produto'])['especificacao'].apply(list).to_dict()

    #drop_cols = ['NR_LICITACAO','DS_TIPO_MODALIDADE','ANO_LICITACAO','NOME','DS_OBJETO','TP_OBJETO','NATUREZA_DESPESA']
    #indexed_data.drop(drop_cols, axis=1, inplace=True)

    app.run(host="0.0.0.0")
