import type { CategoriaPremiacao } from '@/types'

export function formatShortDate(isoDate: string): string {
  const [year, month, day] = isoDate.split('-').map(Number)
  if (!year || !month || !day) return isoDate
  const date = new Date(year, month - 1, day)
  return new Intl.DateTimeFormat('pt-BR', {
    day: '2-digit',
    month: 'short',
  }).format(date)
}

export function formatFullDate(isoDate: string): string {
  const [year, month, day] = isoDate.split('-').map(Number)
  if (!year || !month || !day) return isoDate
  const date = new Date(year, month - 1, day)
  const today = new Date()
  const yesterday = new Date()
  yesterday.setDate(today.getDate() - 1)

  const sameDay = (a: Date, b: Date) =>
    a.getFullYear() === b.getFullYear() &&
    a.getMonth() === b.getMonth() &&
    a.getDate() === b.getDate()

  if (sameDay(date, today)) return 'Hoje'
  if (sameDay(date, yesterday)) return 'Ontem'

  return new Intl.DateTimeFormat('pt-BR', {
    weekday: 'short',
    day: '2-digit',
    month: 'long',
    year: 'numeric',
  }).format(date)
}

export function efficiencyClass(eff: number): string {
  if (eff >= 70) return 'apple-pill-green'
  if (eff >= 50) return 'apple-pill-orange'
  return 'apple-pill-red'
}

export const AWARD_META: Record<
  CategoriaPremiacao,
  {
    label: string
    tagline: string
    pillClass: string
    accentVar: string
    softVar: string
  }
> = {
  juninho: {
    label: 'Juninho',
    tagline: 'Revelação & evolução na quadra',
    pillClass: 'apple-pill-teal',
    accentVar: 'var(--apple-teal)',
    softVar: 'var(--apple-teal-soft)',
  },
  mane: {
    label: 'Mané',
    tagline: 'Aquele vacilo inesquecível do ano',
    pillClass: 'apple-pill-orange',
    accentVar: 'var(--apple-orange)',
    softVar: 'var(--apple-orange-soft)',
  },
  pior_do_ano: {
    label: 'Pior do Ano',
    tagline: 'Lanterna oficial com muita resenha',
    pillClass: 'apple-pill-red',
    accentVar: 'var(--apple-red)',
    softVar: 'var(--apple-red-soft)',
  },
}
