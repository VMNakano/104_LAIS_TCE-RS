<template>
    <div class="Random">
        <div class="btnRandom">
            <div class="container">
                <button class="btn btn-lg btn-success" @click="getRandom">Estou com sorte</button>
            </div>
        </div>
        <div v-if="item_infos" class="itemsInfos">
            <h3>{{item_infos.item_description}} <span v-if="item_infos.is_overpriced">(acima do preço)</span></h3>
            <h5 v-if="item_infos.item_price">Preço: {{item_infos.item_price.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL'})}} </h5>
            <h5 v-else>Preço não informado.</h5>
            <h5>Unidade: {{item_infos.item_unit}}</h5>
        </div>
        <table-result v-bind:items="items" v-bind:original_stats="original_stats" v-bind:consolidated_stats="consolidated_stats" :submitExcludeItems="submitExcludeItems"></table-result>
    </div>
</template>

<script>
    import { http } from '../services/http'

    export default {
        name: "random-component",
        data: () => ({
            items_remove: "",
            items: null,
            original_stats: {},
            consolidated_stats: {},
            item_infos: null,
        }),
        methods: {
            getRandom(e) {
                if(e != undefined) {
                    e.preventDefault();
                }
                let currentObj = this;

                http.get('random_search', { params: { items_remove: this.items_remove }, headers: { 'Content-Type': 'application/json' }})
                .then(function (response) {
                    currentObj.items = response.data.items;
                    currentObj.original_stats = response.data.original_stats;
                    currentObj.consolidated_stats = response.data.consolidated_stats;
                    currentObj.item_infos = {
                        item_description: response.data.item_description,
                        item_unit: response.data.item_unit,
                        item_price: response.data.item_price,
                        is_overpriced: (response.data.is_overpriced == "true")
                    }
                })
                .catch(function (error) {
                    console.log(error);
                    currentObj.items = null;
                });
            },
            submitExcludeItems(items_remove) {
                this.items_remove = items_remove;
                this.getRandom();
            }
        },
    }
</script>

<style scoped>
    .btnRandom {
        text-align: center;
        width: 100%;
        padding: 50px;
    }

    .itemsInfos {
        border-top: 1px solid #DFDFDF;
        padding: 50px;
        background: #ffffff;
    }
</style>