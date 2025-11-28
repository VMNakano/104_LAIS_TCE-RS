#!/opt/conda/bin/ipython3
# -*- coding: utf-8 -*-

# local steps to happiness:
# $ pip3 install flask
# $ pip3 install -U flask-cors
# $ export FLASK_APP=api/mock.py
# $ flask run

import os
import sys
import json
import logging
import random
import time

from flask import Flask, request
from flask_cors import CORS

app = Flask(__name__)
cors = CORS(app)


@app.route("/search", methods=['POST'])
def search_item():
    items =  [
        { 
            "indexItem": "524621",
            "itemDesc": "PNEU 275/80/22.5",
            "itemUnit": "UN",
            "itemPrice": "R$12,98",
            "distCol": "0.000000",
            "regionGeo": "Porto Alegre",
            "itemsQuantity": 12,
            "idLicitation": "993",
            "numberLicitation": "21",
            "modalityLicitation": "PRE",
            "nameAgencyLicitation": "PM",
            "openingDateLicitation": "02/11/2019",
            "yearLicitation": "2019",
        },
        { "indexItem": "524608", "itemDesc": "PNEU 275/80/22.5", "distCol": "0.000000", "itemUnit": "UN",  "itemPrice": "R$13,18", "regionGeo": "Porto Alegre", "itemsQuantity": 12, "idLicitation": "1223", "numberLicitation": "98", "modalityLicitation": "PRP", "nameAgencyLicitation": "PM", "openingDateLicitation": "11/07/2018", "yearLicitation": "2020" },
        { "indexItem": "506435", "itemDesc": "PNEU 275/80/22.5", "distCol": "0.000000", "itemUnit": "UN",  "itemPrice": "R$14,38", "regionGeo": "Porto Alegre", "itemsQuantity": 8, "idLicitation": "8873", "numberLicitation": "45", "modalityLicitation": "PRE", "nameAgencyLicitation": "CM", "openingDateLicitation": "08/03/2019", "yearLicitation": "2020" },
        { "indexItem": "1829732", "itemDesc": "PNEU 275/80X 22.5 MISTO", "distCol": "0.004131", "itemUnit": "UN",  "itemPrice": "R$12,98", "regionGeo": "Pelotas", "itemsQuantity": 2, "idLicitation": "9982", "numberLicitation": "12", "modalityLicitation": "PRP", "nameAgencyLicitation": "CM", "openingDateLicitation": "02/11/2019", "yearLicitation": "2020" },
        { "indexItem": "33807", "itemDesc": "PNEU 275/80-22.5 RADIAL BORRACHUDO", "distCol": "0.004709", "itemUnit": "UN",  "itemPrice": "R$9,70", "regionGeo": "Ijuí", "itemsQuantity": 1, "idLicitation": "3344", "numberLicitation": "44", "modalityLicitation": "PRP", "nameAgencyLicitation": "PM", "openingDateLicitation": "23/06/2019", "yearLicitation": "2019" },
        { "indexItem": "336827", "itemDesc": "PNEU 275/80/22.5 RADIAL BORRACHUDO", "distCol": "0.004709", "itemUnit": "UN",  "itemPrice": "R$11,80", "regionGeo": "Pelotas", "itemsQuantity": 3, "idLicitation": "3331", "numberLicitation": "43", "modalityLicitation": "PRE", "nameAgencyLicitation": "CM", "openingDateLicitation": "03/07/2019", "yearLicitation": "2020" },
        { "indexItem": "347057", "itemDesc": "PNEU 275/80-22.5 - RADIAL BORRACHUDO", "distCol": "0.004709", "itemUnit": "UN",  "itemPrice": "R$12,50", "regionGeo": "Porto Alegre", "itemsQuantity": 4, "idLicitation": "1198", "numberLicitation": "92", "modalityLicitation": "PRE", "nameAgencyLicitation": "PM", "openingDateLicitation": "12/07/2017", "yearLicitation": "2019" },
        { "indexItem": "336842", "itemDesc": "PNEU 275/80/22.5 RADIAL BORRACHUDO", "distCol": "0.004709", "itemUnit": "CX",  "itemPrice": "R$89,99", "regionGeo": "Porto Alegre", "itemsQuantity": 1, "idLicitation": "2233", "numberLicitation": "0987", "modalityLicitation": "PRP", "nameAgencyLicitation": "PM", "openingDateLicitation": "12/11/2019", "yearLicitation": "2020" },
        { "indexItem": "298834", "itemDesc": "Pneu 275/80/22.5 Radial Borrachudo", "distCol": "0.004709", "itemUnit": "CX",  "itemPrice": "R$13,98", "regionGeo": "Uruguaiana", "itemsQuantity": 2, "idLicitation": "99876", "numberLicitation": "1872", "modalityLicitation": "PRP", "nameAgencyLicitation": "CM", "openingDateLicitation": "11/12/2019", "yearLicitation": "2019" },
        { "indexItem": "1499882", "itemDesc": "PNEU 275/80/22.5 RADIAL MISTO BORRACHUDO", "distCol": "0.005104", "itemUnit": "UN",  "itemPrice": "R$11,98", "regionGeo": "Ijuí", "itemsQuantity": 32, "idLicitation": "98700", "numberLicitation": "33", "modalityLicitation": "PRP", "nameAgencyLicitation": "PM", "openingDateLicitation": "18/12/2018", "yearLicitation": "2019" },
        { "indexItem": "933105", "itemDesc": "PNEU 275/80/22.5 RADIAL MISTO BORRACHUDO", "distCol": "0.005104", "itemUnit": "UN",  "itemPrice": "R$12,98", "regionGeo": "Pelotas", "itemsQuantity": 4, "idLicitation": "87651", "numberLicitation": "240", "modalityLicitation": "PRP", "nameAgencyLicitation": "CM", "openingDateLicitation": "10/11/2019", "yearLicitation": "2020"},
        { "indexItem": "1067977", "itemDesc": "PNEU 275 X 80 22.5 LISO", "distCol": "0.005377", "itemUnit": "UN",  "itemPrice": "R$10,05", "regionGeo": "Porto Alegre", "itemsQuantity": 5, "idLicitation": "98798", "numberLicitation": "20", "modalityLicitation": "PRE", "nameAgencyLicitation": "PM", "openingDateLicitation": "10/09/2019", "yearLicitation": "2020"}
    ]
    
    # params preview
    print(request.json)
    
    item_description = request.json['item_description']

    # filter: items unit 
    item_unit = request.json['item_unit']
    if item_unit:
        items = [d for d in items if d['itemUnit'] in [item_unit]]

    # filter: region geo 
    region_geo = request.json['region_geo']
    if region_geo:
        items = [d for d in items if d['regionGeo'] in [region_geo]]

    # filter: items removal 
    items_remove = request.json['items_remove']
    if items_remove:
       list_removal = items_remove.split(",")
       items = [d for d in items if d['indexItem'] not in list_removal]

    json_output = {}
    json_output["item_description"] = item_description
    json_output["items"] = items
    
    if len(items) > 0:
        json_output["original_stats"] = { "count": 10, "mean": 2.42, "median": 5.1, "stddev": 3.2, "variation_coefficient": 0.47 }
        json_output["consolidated_stats"] = { "count": 10, "mean": 2.42, "median": 2.6, "stddev": 1.5, "variation_coefficient": 0.24 }
        #json_output["original_stats"] = {"count": 0, "mean": None, "median": None, "stddev": None, "variation_coefficient": 0 }
        #json_output["consolidated_stats"] = {"count": 0, "mean": None, "median": None, "stddev": None, "variation_coefficient": 0 }

    json_output = json.dumps(json_output)    
    return json_output, 200, {"Content-Type": "application/json", 'Access-Control-Allow-Origin': '*'}



@app.route("/random_search", methods=['GET'])
def random_search():
    items =  [
        { "indexItem": "524608", "itemDesc": "PNEU 275/80/22.5", "distCol": "0.000000", "itemUnit": "UN",  "itemPrice": "R$13,18", "regionGeo": "Porto Alegre", "itemsQuantity": 12, "idLicitation": "1223", "numberLicitation": "98", "modalityLicitation": "PRP", "nameAgencyLicitation": "PM", "openingDateLicitation": "11/07/2018", "yearLicitation": "2020" },
        { "indexItem": "506435", "itemDesc": "PNEU 275/80/22.5", "distCol": "0.000000", "itemUnit": "UN",  "itemPrice": "R$14,38", "regionGeo": "Porto Alegre", "itemsQuantity": 8, "idLicitation": "8873", "numberLicitation": "45", "modalityLicitation": "PRE", "nameAgencyLicitation": "PM", "openingDateLicitation": "08/03/2019", "yearLicitation": "2020" },
        { "indexItem": "1829732", "itemDesc": "PNEU 275/80X 22.5 MISTO", "distCol": "0.004131", "itemUnit": "UN",  "itemPrice": "R$12,98", "regionGeo": "Pelotas", "itemsQuantity": 2, "idLicitation": "9982", "numberLicitation": "12", "modalityLicitation": "PRP", "nameAgencyLicitation": "CM", "openingDateLicitation": "02/11/2019", "yearLicitation": "2020" },
        { "indexItem": "33807", "itemDesc": "PNEU 275/80-22.5 RADIAL BORRACHUDO", "distCol": "0.004709", "itemUnit": "UN",  "itemPrice": "R$9,70", "regionGeo": "Ijuí", "itemsQuantity": 1, "idLicitation": "3344", "numberLicitation": "44", "modalityLicitation": "PRP", "nameAgencyLicitation": "CM", "openingDateLicitation": "23/06/2019", "yearLicitation": "2019" },
        { "indexItem": "336827", "itemDesc": "PNEU 275/80/22.5 RADIAL BORRACHUDO", "distCol": "0.004709", "itemUnit": "UN",  "itemPrice": "R$11,80", "regionGeo": "Pelotas", "itemsQuantity": 3, "idLicitation": "3331", "numberLicitation": "43", "modalityLicitation": "PRE", "nameAgencyLicitation": "PM", "openingDateLicitation": "03/07/2019", "yearLicitation": "2020" },
        { "indexItem": "347057", "itemDesc": "PNEU 275/80-22.5 - RADIAL BORRACHUDO", "distCol": "0.004709", "itemUnit": "UN",  "itemPrice": "R$12,50", "regionGeo": "Porto Alegre", "itemsQuantity": 4, "idLicitation": "1198", "numberLicitation": "92", "modalityLicitation": "PRE", "nameAgencyLicitation": "PM", "openingDateLicitation": "12/07/2017", "yearLicitation": "2019" },
        { "indexItem": "1499882", "itemDesc": "PNEU 275/80/22.5 RADIAL MISTO BORRACHUDO", "distCol": "0.005104", "itemUnit": "UN",  "itemPrice": "R$11,98", "regionGeo": "Ijuí", "itemsQuantity": 32, "idLicitation": "98700", "numberLicitation": "33", "modalityLicitation": "PRP", "nameAgencyLicitation": "CM", "openingDateLicitation": "18/12/2018", "yearLicitation": "2019" },
    ]
    random.shuffle(items)

    json_output = {}
    json_output["item_description"] = "PNEU 275/80"
    json_output["item_unit"] = "UN"
    json_output["item_price"] = 7.5
    json_output["is_overpriced"] = "true"

    # filter: items removal 
    items_remove = request.args.get('items_remove')
    if items_remove:
       list_removal = items_remove.split(",")
       items = [d for d in items if d['indexItem'] not in list_removal]

    json_output["items"] = items

    if len(items) > 0:
        json_output["original_stats"] = { "count": 10, "mean": 2.42, "median": 5.1, "stddev": 3.2, "variation_coefficient": 0.47 }
        json_output["consolidated_stats"] = { "count": 10, "mean": 2.42, "median": 2.6, "stddev": 1.5, "variation_coefficient": 0.24 }

    json_output = json.dumps(json_output)
    
    return json_output, 200, {"Content-Type": "application/json", 'Access-Control-Allow-Origin': '*'}