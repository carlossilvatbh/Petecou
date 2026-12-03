<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  Award,
  Flame,
  Pencil,
  Plus,
  Skull,
  Sparkles,
  Trash2,
} from 'lucide-vue-next'
import AppleAlertDialog from '@/components/apple/AppleAlertDialog.vue'
import AppleAvatar from '@/components/apple/AppleAvatar.vue'
import AppleButton from '@/components/apple/AppleButton.vue'
import AppleCard from '@/components/apple/AppleCard.vue'
import AppleNavigationBar from '@/components/apple/AppleNavigationBar.vue'
import AppleSegmentedControl from '@/components/apple/AppleSegmentedControl.vue'
import PremiacaoFormSheet from '@/components/domain/PremiacaoFormSheet.vue'
import { ApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useAwardsStore } from '@/stores/awards'
import { useUiStore } from '@/stores/ui'
import type { CategoriaPremiacao, Premiacao } from '@/types'
import { AWARD_META } from '@/utils/formatters'

const router = useRouter()
const auth = useAuthStore()
const awards = useAwardsStore()
const ui = useUiStore()

const formOpen = ref(false)
const editingAward = ref<Premiacao | null>(null)
const defaultAno = ref<number>(new Date().getFullYear() - 1)
const defaultCategoria = ref<CategoriaPremiacao>('juninho')
const deletingAward = ref<Premiacao | null>(null)
const deletingLoading = ref(false)

const categoryOptions = [
  { value: '', label: 'Todas' },
  { value: 'juninho', label: 'Juninho' },
  { value: 'mane', label: 'Mané' },
  { value: 'pior_do_ano', label: 'Pior do Ano' },
]

const visibleCategories = computed<CategoriaPremiacao[]>(() => {
  if (
    awards.filterCategoria === 'juninho' ||
    awards.filterCategoria === 'mane' ||
    awards.filterCategoria === 'pior_do_ano'
  ) {
    return [awards.filterCategoria]
  }
  return ['juninho', 'mane', 'pior_do_ano']
})

onMounted(() => {
  void awards.fetchAwards()
})

watch(
  [() => awards.filterAno, () => awards.filterCategoria],
  () => {
    void awards.fetchAwards()
  },
)

function requireAuthAndRun(action: () => void) {
  if (auth.authenticated) {
    action()
    return
  }
  ui.setPendingAction(action)
  ui.showToast('Entre com seu email para registrar premiações', 'info')
  router.push('/login')
}

function openCreate(ano?: number, categoria?: CategoriaPremiacao) {
  requireAuthAndRun(() => {
    editingAward.value = null
    defaultAno.value = ano || new Date().getFullYear() - 1
    defaultCategoria.value = categoria || 'juninho'
    formOpen.value = true
  })
}

function openEdit(pr: Premiacao) {
  requireAuthAndRun(() => {
    editingAward.value = pr
    formOpen.value = true
  })
}

async function confirmDelete() {
  if (!deletingAward.value) return
  deletingLoading.value = true
  try {
    await awards.deleteAward(deletingAward.value.id)
    ui.showToast('Premiação removida', 'info')
    deletingAward.value = null
  } catch (err) {
    const msg = err instanceof ApiError ? err.message : 'Erro ao excluir premiação.'
    ui.showToast(msg, 'error')
  } finally {
    deletingLoading.value = false
  }
}

function selectYearFilter(ano: number | 'todos') {
  awards.filterAno = ano
}
</script>

<template>
  <div class="page-wrap">
    <AppleNavigationBar
      title="Premiações"
      subtitle="Hall da resenha: Juninho, Mané &amp; Pior do Ano"
      @open-match-sheet="ui.matchSheetOpen = true"
      @open-account="ui.accountSheetOpen = true"
    >
      <template #header-extra>
        <AppleButton size="sm" @click="openCreate()">
          <Plus :size="15" :stroke-width="2.5" />
          Registrar Prêmio
        </AppleButton>
      </template>
    </AppleNavigationBar>

    <main class="page-content">
      <!-- Colecionadores históricos -->
      <section v-if="awards.multiPremiados.length" class="collectors-section">
        <div class="section-label text-footnote">Maiores Colecionadores</div>
        <div class="collectors-strip">
          <AppleCard
            v-for="item in awards.multiPremiados.slice(0, 6)"
            :key="item.jogador.id"
            interactive
            padding="sm"
            class="collector-card"
            @click="ui.openPlayerDetail(item.jogador.id)"
          >
            <div class="collector-card__top">
              <AppleAvatar :name="item.jogador.nome" size="sm" />
              <span class="apple-pill apple-pill-gray num-rounded">
                {{ item.total }}×
              </span>
            </div>
            <div class="text-subheadline collector-card__name">
              {{ item.jogador.nome }}
            </div>
            <div class="collector-card__dots text-caption-2">
              <span v-if="item.juninho" class="dot-tag dot-tag--teal">
                J: {{ item.juninho }}
              </span>
              <span v-if="item.mane" class="dot-tag dot-tag--orange">
                M: {{ item.mane }}
              </span>
              <span v-if="item.pior_do_ano" class="dot-tag dot-tag--red">
                P: {{ item.pior_do_ano }}
              </span>
            </div>
          </AppleCard>
        </div>
      </section>

      <!-- Filtros -->
      <AppleCard padding="sm" class="awards-filters">
        <AppleSegmentedControl
          v-model="awards.filterCategoria"
          :options="categoryOptions"
          aria-label="Filtrar categoria"
        />

        <div class="year-chips">
          <button
            type="button"
            class="apple-pill tactile"
            :class="awards.filterAno === 'todos' ? 'apple-pill-blue' : 'apple-pill-gray'"
            @click="selectYearFilter('todos')"
          >
            Todos
          </button>
          <button
            v-for="y in awards.anosDisponiveis"
            :key="y"
            type="button"
            class="apple-pill num-rounded tactile"
            :class="awards.filterAno === y ? 'apple-pill-blue' : 'apple-pill-gray'"
            @click="selectYearFilter(y)"
          >
            {{ y }}
          </button>
        </div>
      </AppleCard>

      <!-- Estados de carregamento / vazio -->
      <AppleCard v-if="awards.loading && !awards.porAno.length" padding="lg">
        <p class="empty-msg text-subheadline">Carregando premiações...</p>
      </AppleCard>

      <AppleCard v-else-if="!awards.porAno.length" padding="lg">
        <div class="empty-box">
          <Award :size="30" class="empty-box__icon" />
          <div class="text-headline">Nenhuma premiação registrada ainda</div>
          <p class="text-footnote empty-box__sub">
            Inaugure a galeria registrando o Juninho, o Mané e o Pior do Ano das temporadas passadas.
          </p>
          <AppleButton class="empty-box__cta" @click="openCreate()">
            <Plus :size="16" /> Registrar primeira premiação
          </AppleButton>
        </div>
      </AppleCard>

      <!-- Vitrine por ano -->
      <div v-else class="years-showcase">
        <section v-for="bucket in awards.porAno" :key="bucket.ano" class="year-block">
          <div class="year-block__header">
            <div class="year-block__title-wrap">
              <h2 class="text-title-1 num-rounded">{{ bucket.ano }}</h2>
              <span class="text-footnote year-block__sub">Temporada {{ bucket.ano }}</span>
            </div>
            <button
              type="button"
              class="year-block__add text-footnote tactile"
              @click="openCreate(bucket.ano)"
            >
              <Plus :size="14" /> Adicionar em {{ bucket.ano }}
            </button>
          </div>

          <div class="awards-cards-grid">
            <AppleCard
              v-for="cat in visibleCategories"
              :key="`${bucket.ano}-${cat}`"
              padding="md"
              class="award-medal-card"
              :class="`award-medal-card--${cat}`"
            >
              <div class="award-medal-card__top">
                <span class="award-medal-badge" :style="{ background: AWARD_META[cat].softVar, color: AWARD_META[cat].accentVar }">
                  <Sparkles v-if="cat === 'juninho'" :size="18" />
                  <Flame v-else-if="cat === 'mane'" :size="18" />
                  <Skull v-else :size="18" />
                </span>
                <div class="award-medal-card__headings">
                  <div class="text-headline">{{ AWARD_META[cat].label }}</div>
                  <div class="text-caption-1 award-medal-card__tagline">
                    {{ AWARD_META[cat].tagline }}
                  </div>
                </div>
              </div>

              <div v-if="bucket.categorias[cat].length" class="award-winners">
                <div
                  v-for="pr in bucket.categorias[cat]"
                  :key="pr.id"
                  class="award-winner-item"
                >
                  <div class="award-winner-item__row">
                    <button
                      type="button"
                      class="award-winner-btn tactile"
                      @click="ui.openPlayerDetail(pr.jogador.id)"
                    >
                      <AppleAvatar :name="pr.jogador.nome" size="md" />
                      <span class="text-title-3 award-winner-btn__name">
                        {{ pr.jogador.nome }}
                      </span>
                    </button>

                    <div v-if="auth.authenticated" class="award-winner-actions">
                      <button
                        type="button"
                        class="icon-action tactile"
                        title="Editar premiação"
                        aria-label="Editar premiação"
                        @click="openEdit(pr)"
                      >
                        <Pencil :size="14" />
                      </button>
                      <button
                        type="button"
                        class="icon-action icon-action--danger tactile"
                        title="Remover premiação"
                        aria-label="Remover premiação"
                        @click="deletingAward = pr"
                      >
                        <Trash2 :size="14" />
                      </button>
                    </div>
                  </div>

                  <p v-if="pr.descricao" class="text-footnote award-winner-item__desc">
                    “{{ pr.descricao }}”
                  </p>
                </div>
              </div>

              <div v-else class="award-empty-slot">
                <span class="text-footnote award-empty-slot__text">
                  Nenhum nome registrado em {{ bucket.ano }}.
                </span>
                <button
                  type="button"
                  class="award-empty-slot__btn text-footnote tactile"
                  @click="openCreate(bucket.ano, cat)"
                >
                  + Indicar {{ AWARD_META[cat].label }}
                </button>
              </div>
            </AppleCard>
          </div>
        </section>
      </div>
    </main>

    <PremiacaoFormSheet
      :open="formOpen"
      :editing="editingAward"
      :default-ano="defaultAno"
      :default-categoria="defaultCategoria"
      @close="formOpen = false"
    />

    <AppleAlertDialog
      :open="Boolean(deletingAward)"
      title="Remover Premiação?"
      :message="
        deletingAward
          ? `Remover ${deletingAward.categoria_label} (${deletingAward.ano}) de ${deletingAward.jogador.nome}?`
          : ''
      "
      confirm-label="Remover"
      cancel-label="Cancelar"
      destructive
      :loading="deletingLoading"
      @confirm="confirmDelete"
      @cancel="deletingAward = null"
    />
  </div>
</template>

<style scoped>
.page-content {
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: 0 16px 36px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

@media (min-width: 1024px) {
  .page-content {
    padding: 0 28px 44px;
  }
}

.section-label {
  color: var(--label-secondary);
  text-transform: uppercase;
  letter-spacing: 0.4px;
  font-weight: 600;
  margin-bottom: 10px;
  padding-left: 2px;
}

.collectors-strip {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 10px;
}

.collector-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.collector-card__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.collector-card__name {
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.collector-card__dots {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.dot-tag {
  padding: 2px 6px;
  border-radius: 6px;
  font-weight: 600;
}

.dot-tag--teal {
  background: var(--apple-teal-soft);
  color: var(--apple-teal-text);
}

.dot-tag--orange {
  background: var(--apple-orange-soft);
  color: var(--apple-orange-text);
}

.dot-tag--red {
  background: var(--apple-red-soft);
  color: var(--apple-red-text);
}

.awards-filters {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

@media (min-width: 820px) {
  .awards-filters {
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
  }
}

.year-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.years-showcase {
  display: flex;
  flex-direction: column;
  gap: 26px;
}

.year-block {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.year-block__header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  padding: 0 2px;
}

.year-block__title-wrap {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.year-block__sub {
  color: var(--label-secondary);
}

.year-block__add {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--apple-blue);
  font-weight: 600;
}

.awards-cards-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

@media (min-width: 780px) {
  .awards-cards-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

.award-medal-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.award-medal-card--juninho {
  background: linear-gradient(
    155deg,
    var(--bg-grouped-secondary),
    var(--bg-grouped-secondary) 60%,
    var(--apple-teal-soft)
  );
}

.award-medal-card--mane {
  background: linear-gradient(
    155deg,
    var(--bg-grouped-secondary),
    var(--bg-grouped-secondary) 60%,
    var(--apple-orange-soft)
  );
}

.award-medal-card--pior_do_ano {
  background: linear-gradient(
    155deg,
    var(--bg-grouped-secondary),
    var(--bg-grouped-secondary) 60%,
    var(--apple-red-soft)
  );
}

.award-medal-card__top {
  display: flex;
  align-items: center;
  gap: 10px;
}

.award-medal-badge {
  width: 38px;
  height: 38px;
  border-radius: 11px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.award-medal-card__headings {
  min-width: 0;
}

.award-medal-card__tagline {
  color: var(--label-secondary);
}

.award-winners {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.award-winner-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.award-winner-item__row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.award-winner-btn {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  text-align: left;
}

.award-winner-btn__name {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.award-winner-item__desc {
  color: var(--label-secondary);
  line-height: 1.45;
  padding-left: 48px;
}

.award-winner-actions {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.icon-action {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: var(--fill-tertiary);
  color: var(--label-secondary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.icon-action:hover {
  color: var(--label-primary);
}

.icon-action--danger:hover {
  background: var(--apple-red-soft);
  color: var(--apple-red-text);
}

.award-empty-slot {
  border: 1px dashed var(--separator);
  border-radius: 12px;
  padding: 14px 12px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
}

.award-empty-slot__text {
  color: var(--label-secondary);
}

.award-empty-slot__btn {
  color: var(--apple-blue);
  font-weight: 600;
}

.empty-msg,
.empty-box {
  text-align: center;
  color: var(--label-secondary);
}

.empty-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 20px 10px;
}

.empty-box__icon {
  color: var(--label-tertiary);
}

.empty-box__sub {
  color: var(--label-secondary);
  max-width: 380px;
}

.empty-box__cta {
  margin-top: 6px;
}
</style>
