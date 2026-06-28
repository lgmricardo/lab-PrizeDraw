import { createRouter, createWebHistory } from 'vue-router';

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      redirect: '/lotteries',
    },
    {
      path: '/lotteries',
      component: () => import('@/views/LotteriesView.vue'),
      meta: { title: 'Loterias' },
    },
    {
      path: '/lotteries/:id',
      component: () => import('@/views/LotteryDetailView.vue'),
      meta: { title: 'Análise' },
      children: [
        { path: '', redirect: to => `/lotteries/${to.params.id}/overview` },
        { path: 'overview', component: () => import('@/views/tabs/OverviewTab.vue'), meta: { tab: 'overview' } },
        { path: 'frequency', component: () => import('@/views/tabs/FrequencyTab.vue'), meta: { tab: 'frequency' } },
        { path: 'distribution', component: () => import('@/views/tabs/DistributionTab.vue'), meta: { tab: 'distribution' } },
        { path: 'cooccurrence', component: () => import('@/views/tabs/CooccurrenceTab.vue'), meta: { tab: 'cooccurrence' } },
        { path: 'tests', component: () => import('@/views/tabs/StatisticalTestsTab.vue'), meta: { tab: 'tests' } },
        { path: 'bayesian', component: () => import('@/views/tabs/BayesianTab.vue'), meta: { tab: 'bayesian' } },
        { path: 'models', component: () => import('@/views/tabs/ModelsTab.vue'), meta: { tab: 'models' } },
        { path: 'validation', component: () => import('@/views/tabs/ValidationTab.vue'), meta: { tab: 'validation' } },
        { path: 'timeseries', component: () => import('@/views/tabs/TimeSeriesTab.vue'), meta: { tab: 'timeseries' } },
        { path: 'advanced-models', component: () => import('@/views/tabs/AdvancedModelsTab.vue'), meta: { tab: 'advanced-models' } },
        { path: 'rules', component: () => import('@/views/tabs/RulesTab.vue'), meta: { tab: 'rules' } },
        { path: 'data', component: () => import('@/views/tabs/DataTab.vue'), meta: { tab: 'data' } },
      ],
    },
  ],
});
