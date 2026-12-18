import type { MeetingPoint } from '../../entities/trip/trip'

// Справочник для демонстрации. Идентификаторы относятся только к локальным данным.
export const demoLocations = {
  station: {
    id: 'demo-station',
    name: 'Ж/д вокзал',
    district: 'Центр',
    address: 'ул. Алеутская, 2',
  },
  campus: {
    id: 'demo-campus',
    name: 'Кампус ДВФУ',
    district: 'Остров Русский',
    address: 'пос. Аякс, 10',
  },
  semyonovskaya: {
    id: 'demo-semyonovskaya',
    name: 'Семёновская',
    district: 'Центр',
    address: 'остановка «Семёновская», ул. Алеутская',
  },
} satisfies Record<string, MeetingPoint>

export const demoPoints = Object.values(demoLocations)
export const demoDistricts = [...new Set(demoPoints.map((point) => point.district))]

export function districtFilter(district: string) {
  return `district:${district}`
}
