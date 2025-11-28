<template>
    <div class="Index">
        <div class="container">
            <form class="form-inline search-item vld-parent" @submit="formSubmit" ref="formContainer">
                <div class="form-row col-md-12">
                    <div class="col-md-12">
                        <input type="text" ref="itemDesc" v-model="item_description" class="form-control" style="width: 100%;" placeholder="Nome do produto">
                    </div>

                    <div class="form-row col-md-12">
                        <div class="row">
                            <div class="col-md-3" style="margin-top:15px;">
                                <div class='input-group date'>
                                    <input type="text"
                                        class="form-control date_select"
                                        v-model="start_date"
                                        v-mask="'##/##/####'"
                                        title="Data Inicial"
                                        data-toggle="tooltip"
                                        data-placement="top"
                                    />
                                </div>
                            </div>
                            <div class="col-md-3" style="margin-top:15px;">
                                <div class='input-group date'>
                                    <input type="text"
                                        class="form-control date_select"
                                        v-model="end_date"
                                        title="Data Final"
                                        v-mask="'##/##/####'"
                                        data-toggle="tooltip"
                                        data-placement="top"
                                    />
                                </div>
                            </div>
                            <div class="col-md-3" style="margin-top:15px;">
                                <input type="number"
                                    class="form-control"
                                    style="width: 100%"
                                    placeholder="Qtd. Min."
                                    v-model="quantity_min"
                                    title="Quantidade Mínima Unidades"
                                    data-toggle="tooltip"
                                    data-placement="top"
                                />
                            </div>
                            <div class="col-md-3" style="margin-top:15px;">
                                <input type="number"
                                    class="form-control"
                                    style="width: 100%"
                                    v-model="quantity_max"
                                    placeholder="Qtd. Max."
                                    title="Quantidade Máxima Unidades"
                                    data-toggle="tooltip"
                                    data-placement="top"
                                />
                            </div>
                        </div>
                    </div>
                    <div class="form-row col-md-12">
                        <div class="row">
                            <div class="col-md-4" style="margin-top:15px;">
                                <select v-model="selected_unit" class="form-control">
                                    <option value="">Unidade de Medida</option>
                                    <option v-for="unit in item_units" :key="unit" :value="unit">{{unit}}</option>
                                </select>
                            </div>

                            <div class="col-md-3" style="margin-top:15px;">
                                <input type="number"
                                    class="form-control"
                                    style="width: 100%"
                                    v-model="string_similarity_threshold"
                                    value="50"
                                    step="1"
                                    min="50"
                                    max="100"
                                    title="similaridade de texto mínima"
                                    data-toggle="tooltip"
                                    data-placement="top"
                                />
                            </div>
                            <div class="col-md-3" style="margin-top:15px;">
                                <input type="number"
                                    class="form-control"
                                    style="width: 100%"
                                    v-model="max_variation_coefficient"
                                    value="25"
                                    step="1"
                                    min="0"
                                    title="nível máximo do coeficiente de dispersão"
                                    data-toggle="tooltip"
                                    data-placement="top"
                                />
                            </div>
                            <div class="col-md-2" style="margin-top:15px;">
                                <button type="submit" class="btn btn-secondary" ref="btnSearch">Buscar</button>
                            </div>
                        </div>
                    </div>
                    <div class="form-row col-md-12">
                        <div class="row">
                            <div class="col-md-8" style="margin-top:15px;">
                                <select v-model="selected_city" class="form-control">
                                    <option value="">Cidade</option>
                                    <option v-for="city in cities" :key="city" :value="city">{{city}}</option>
                                </select>
                            </div>
                            <div class="col-md-3" style="margin-top:15px;">
                                <input type="number"
                                    class="form-control"
                                    style="width: 100%"
                                    v-model="distance_km"
                                    value=""
                                    step="50"
                                    min="0"
                                    title="Raio de abrangência em Km"
                                    data-toggle="tooltip"
                                    data-placement="top"
                                />
                            </div>
                        </div>
                    </div>
                    <div class="form-row col-md-12 checkboxes">
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SRCS" value="SRCS" v-model="selected_region"> <span class="checkboxtext">SRCS</span>
                        </div>
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SREC" value="SREC" v-model="selected_region"> <span class="checkboxtext">SREC</span>
                        </div>
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SRFW" value="SRFW" v-model="selected_region"> <span class="checkboxtext">SRFW</span>
                        </div>
                        <div class="col-md-1"style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SRPF" value="SRPF" v-model="selected_region"> <span class="checkboxtext">SRPF</span>
                        </div>
                        <div class="col-md-1"style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SRPL" value="SRPL" v-model="selected_region"> <span class="checkboxtext">SRPL</span>
                        </div>
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SRSA" value="SRSA" v-model="selected_region"> <span class="checkboxtext">SRSA</span>
                        </div>
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SRSC" value="SRSC" v-model="selected_region"> <span class="checkboxtext">SRSC</span>
                        </div>
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SRSL" value="SRSL" v-model="selected_region"> <span class="checkboxtext">SRSL</span>
                        </div>
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SRSM" value="SRSM" v-model="selected_region" > <span class="checkboxtext"> SRSM </span>
                        </div>
                    </div>
                    <div class="form-row col-md-12 checkboxes">
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SRPA-I" value="SRPA-I" v-model="selected_region"> <span class="checkboxtext">SRPA-I</span>
                        </div>
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SRPA-II" value="SRPA-II" v-model="selected_region"> <span class="checkboxtext">SRPA-II</span>
                        </div>
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SPA" value="SPA" v-model="selected_region"> <span class="checkboxtext">SPA</span>
                        </div>
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox" style="width:100%" id="SAE-I" value="SAE-I" v-model="selected_region"> <span class="checkboxtext">SAE-I</span>
                        </div>
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox"style="width:100%" id="SAE-II" value="SAE-II" v-model="selected_region"> <span class="checkboxtext">SAE-II</span>
                        </div>
                        <div class="col-md-1" style="margin-top:15px;">
                            <input type="checkbox"style="width:100%" id="SAE-III" value="SAE-III" v-model="selected_region"> <span class="checkboxtext">SAE-III</span>
                        </div>
                    </div>
                </div>

                <div v-if="items">
                    <a href="#" class="float-right text-dark" @click="cleanForm"><font-awesome-icon icon="times-circle"/>  limpar busca</a>
                    <items-xlsx class="float-right" v-bind:items="items" v-bind:original_stats="original_stats" v-bind:consolidated_stats="consolidated_stats"></items-xlsx>
                </div>
            </form>
        </div>
        <table-result v-bind:items="items" v-bind:original_stats="original_stats" v-bind:consolidated_stats="consolidated_stats" :submitExcludeItems="submitExcludeItems"></table-result>
    </div>
</template>

<script>
    import { item_units } from '../services/item_units';
    import { cities } from '../services/cities';
    import { distance_metrics } from '../services/distance_metrics';
    import { models } from '../services/models';
    import { http } from '../services/http';
    import moment from 'moment';

    export default {
        name: "search-component",
        mounted() {
            this.$refs.itemDesc.focus();
        },
        data: () => ({
            items_remove: "",
            items: null,
            original_stats: {},
            consolidated_stats: {},
            item_units: item_units,
            cities: cities,
            distance_metrics: distance_metrics,
            models: models,
            fullPage: false,
            item_description: "",
            max_variation_coefficient: 25,
            similarity_threshold: 0.015,
            string_similarity_threshold: 50,
            selected_city: "",
            selected_unit: "",
            selected_region: [],
            selected_distance_metric: "Euclideana",
            quantity_min: null,
            quantity_max: null,
            start_date: moment().subtract(1, 'year').format("DD/MM/YYYY"),
            end_date: moment().format("DD/MM/YYYY"),
            dinamic_threshold: "False",
            free_search: "False",
            selected_model: "Modelo Numeros no Fim",
            auditor: 'ITEM',
            distance_km: ""
        }),
        methods: {
            formSubmit(e) {
                if(e != undefined) {
                    e.preventDefault();
                }
                let currentObj = this;
                let item_description = this.item_description;
                let range_date = this.formatRangeDates();

                if(
                  item_description != ''
                  && this.max_variation_coefficient != ''
                  && this.similarity_threshold != ''
                  && this.string_similarity_threshold != ''
                ) {
                    let loader = this.$loading.show({
                        container: this.fullPage ? null : this.$refs.formContainer,
                    });
                    currentObj.formToogleElements();
                    let items = null
                    http.post('search',
                        {
                            item_description: item_description,
                            item_unit: this.selected_unit,
                            range_date: range_date,
                            region_geo: this.selected_region,
                            quantity_min: this.quantity_min,
                            quantity_max: this.quantity_max,
                            max_variation_coefficient: this.max_variation_coefficient,
                            similarity_threshold: this.similarity_threshold,
                            string_similarity_threshold: this.string_similarity_threshold,
                            distance_metric: this.selected_distance_metric,
                            items_remove: this.items_remove,
                            dinamic_threshold: this.dinamic_threshold,
                            free_search: this.free_search,
                            selected_model: this.selected_model,
                            id_auditor: this.auditor,
                            selected_city: this.selected_city,
                            distance_km: this.distance_km
                        },
                        { headers: { 'Content-Type': 'application/json' }}
                    )
                    .then(function (response) {
                        currentObj.items = response.data.items;
                        currentObj.original_stats = response.data.original_stats;
                        currentObj.consolidated_stats = response.data.consolidated_stats;
                        loader.hide()
                        currentObj.formToogleElements();
                    })
                    .catch(function (error) {
                        console.log(error);
                        currentObj.items = null;
                        loader.hide()
                        currentObj.formToogleElements();
                    });
                }else{
                    currentObj.items = null;
                }
            },
            submitExcludeItems(items_remove) {
                this.items_remove = items_remove;
                this.formSubmit();
            },
            formatRangeDates() {
                if(moment(this.start_date, "DD/MM/YYYY").isValid() && moment(this.end_date, "DD/MM/YYYY").isValid()){
                    return [
                        moment(this.start_date, "DD/MM/YYYY").format("YYYY-MM-DD"),
                        moment(this.end_date, "DD/MM/YYYY").format("YYYY-MM-DD")
                    ].join(',')
                }else {
                    return "";
                }
            },
            cleanForm() {
                Object.assign(this.$data, this.$options.data());
                this.$refs.itemDesc.focus()
            },
            formToogleElements(){
                this.$refs.btnSearch.disabled = !this.$refs.btnSearch.disabled;
            }
        },
        watch: {
            selected_unit: {
                handler: function (value, oldvalue) {
                    if(value != oldvalue) {
                        this.formSubmit();
                    }
                }
            },

            selected_distance_metric: {
                handler: function (value, oldvalue) {
                    if(value != oldvalue) {
                        this.formSubmit();
                    }
                }
            }
        }
    }
</script>

<style scoped>
    .search-item {
        border: 1px solid #DFDFDF;
        border-radius: 5px;
        display: inline-block;
        padding-top: 30px;
        padding-bottom: 30px;
        margin: 25px;
        background-color: #FFF;
    }

    .search-item .form-row {
        padding: 20px 0px;
    }

    .search-item .form-row select {
        width: 100%;
    }

    .date_select {
        width: 135px;
    }

    .checkboxes {
      text-align:center;
     }

    .checkboxes input{
      margin: 0px 0px 0px 0px;
     }

     .checkboxes label{
       margin: 0px 20px 0px 3px;
     }

     .checkboxtext {
        font-size: small;
    }


</style>
