import { createRouter, createWebHistory } from 'vue-router'

import HomeView from '@/views/HomeView.vue'
import LoginView from '@/views/LoginView.vue'
import MagicLinkView from '@/views/MagicLinkView.vue'
import PartidasView from '@/views/PartidasView.vue'
import PremiacoesView from '@/views/PremiacoesView.vue'
import RankingDuplasView from '@/views/RankingDuplasView.vue'
import RankingIndividualView from '@/views/RankingIndividualView.vue'

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior() {
    return { top: 0 }
  },
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView,
      meta: { title: 'Peteca Scout' },
    },
    {
      path: '/ranking/individual',
      name: 'ranking-individual',
      component: RankingIndividualView,
      meta: { title: 'Ranking Individual · Peteca Scout' },
    },
    {
      path: '/ranking/duplas',
      name: 'ranking-duplas',
      component: RankingDuplasView,
      meta: { title: 'Ranking de Duplas · Peteca Scout' },
    },
    {
      path: '/partidas',
      name: 'partidas',
      component: PartidasView,
      meta: { title: 'Partidas · Peteca Scout' },
    },
    {
      path: '/premiacoes',
      name: 'premiacoes',
      component: PremiacoesView,
      meta: { title: 'Premiações · Peteca Scout' },
    },
    {
      path: '/login',
      name: 'login',
      component: LoginView,
      meta: { title: 'Entrar · Peteca Scout', fullscreen: true },
    },
    {
      path: '/login/ott/:token',
      name: 'magic-link',
      component: MagicLinkView,
      meta: { title: 'Confirmar Acesso · Peteca Scout', fullscreen: true },
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
})

router.afterEach((to) => {
  if (typeof to.meta.title === 'string') {
    document.title = to.meta.title
  }
})

export default router
