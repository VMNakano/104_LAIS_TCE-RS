<template>
    <div class="Index">
        <div class="container">
            <form class="form-inline search-item vld-parent" @submit="formSubmit" ref="formContainer">
                <div class="form-row col-md-12">
                    <div class="col-md-11">
                        <input type="text" ref="itemDesc" v-model="item_description" class="form-control" style="width: 100%;" placeholder="Nome do produto">
                    </div>
                    <div class="col-md-1">
                        <button type="submit" class="btn btn-secondary" ref="btnSearch">Buscar</button>
                
                    </div>

                    <div class="form-row col-md-12">
                        <div class="row">
                            <select v-model="selected_model" class="form-control">
                                <option value="">Modelo</option>
                                <option v-for="model in models" :key="model" :value="model">{{model}}</option>
                            </select>
                        </div>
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


                            <div class="col-md-6" style="margin-top:15px;">
                                <select v-model="selected_unit" class="form-control">
                                    <option value="">Unidade de Medida</option>
                                    <option v-for="unit in item_units" :key="unit" :value="unit">{{unit}}</option>
                                </select>
                            </div>
                            <div class="col-md-6" style="margin-top:15px;">
                                <select v-model="selected_region" class="form-control">
                                    <option value="">Região Geográfica</option>
                                    <option v-for="region in region_geo" :key="region" :value="region">{{region}}</option>
                                </select>
                            </div>


                            <div class="col-md-3" style="margin-top:15px;">
                                <select v-model="selected_distance_metric" class="form-control" title="métrica de distância a ser utilizada" data-toggle="tooltip" data-placement="top">
                                    <option v-for="distance_metric in distance_metrics" :key="distance_metric" :value="distance_metric">{{distance_metric}}</option>
                                </select>
                            </div>
                            <div class="col-md-3" style="margin-top:15px;">
                                <input type="number"
                                    class="form-control"
                                    style="width: 100%"
                                    v-model="max_variation_coefficient"
                                    value="0.25"
                                    step="0.01"
                                    min="0"
                                    title="nível máximo do coeficiente de dispersão"
                                    data-toggle="tooltip"
                                    data-placement="top"
                                />
                            </div>
                            <div class="col-md-3" style="margin-top:15px;">
                                <input type="number"
                                    class="form-control"
                                    style="width: 100%"
                                    v-model="similarity_threshold"
                                    value="0.010"
                                    step="0.001"
                                    min="0"
                                    title="o threshold a ser aplicado na busca por itens similares"
                                    data-toggle="tooltip"
                                    data-placement="top"
                                />
                            </div>
                            <div class="col-md-3" style="margin-top:15px;">
                                <input type="number"
                                    class="form-control"
                                    style="width: 100%"
                                    v-model="string_similarity_threshold"
                                    value="80"
                                    step="1"
                                    min="10"
                                    max="100"
                                    title="parâmetro que controla a limpeza da busca"
                                    data-toggle="tooltip"
                                    data-placement="top"
                                />
                            </div>
                            <div class="col-md-1" style="margin-top:10px;">
                                <input type="checkbox" id='ck_dinamic'
                                    class="form-control"
                                    style="width: 50%"
                                    v-model="dinamic_threshold"
                                    value="True"
                                    title="parâmetro que determina se o threshold é dinâmico"
                                    data-toggle="tooltip"
                                    data-placement="top"
                                />
                            </div>
                            <div class="col-md-3" style="margin-top:10px;">
                                <label>Threshold Dinâmico</label>
                            </div>
                            <div class="col-md-1" style="margin-top:10px;">
                                <input type="checkbox" id='ck_livre'
                                    class="form-control"
                                    style="width: 50%"
                                    v-model="free_search"
                                    value="True"
                                    title="determina se a origem dos dados é a base"
                                    data-toggle="tooltip"
                                    data-placement="top"
                                />
                            </div>
                            <div class="col-md-3" style="margin-top:10px;">
                                <label>Pesquisa Livre</label>
                            </div>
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
    import { region_geo } from '../services/region_geo';
    import { distance_metrics } from '../services/distance_metrics';
    import { models } from '../services/models';
    import { http } from '../services/http'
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
            distance_metrics: distance_metrics,
            region_geo: region_geo,
            models: models,
            fullPage: false,

            item_description: "",
            max_variation_coefficient: 0.25,
            similarity_threshold: 0.01,
            string_similarity_threshold: 90,
            selected_unit: "",
            selected_region: "",
            selected_distance_metric: "Cosseno",
            quantity_min: null,
            quantity_max: null,
            start_date: moment().subtract(1, 'year').format("DD/MM/YYYY"),
            end_date: moment().format("DD/MM/YYYY"),
            dinamic_threshold: "True",
            free_search: "False",
            selected_model: "Modelo Numeros no Fim"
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
                            selected_model: this.selected_model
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
            selected_region: {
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
</style>
