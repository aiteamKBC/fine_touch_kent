// Egypt + GCC + Other (spec §9.4); matches backend apps.leads.models.Country.
export const COUNTRIES = ['EG', 'SA', 'AE', 'KW', 'QA', 'BH', 'OM', 'OTHER'] as const
export type Country = (typeof COUNTRIES)[number]
