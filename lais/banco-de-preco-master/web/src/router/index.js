import Vue from 'vue';
import Router from 'vue-router';
import Index from '../app/Index.vue';
import Random from '../app/Random.vue';

Vue.use(Router);

export default new Router({
  routes: [
    {
      path: '/',
      name: 'Index',
      component: Index
    },
    {
      path: '/random',
      name: 'Random',
      component: Random
    }
  ]
})