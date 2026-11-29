/**
 * Calendrier hébreu (luni-solaire), calculé par le navigateur (Intl, calendrier « hebrew ») : rien n'est stocké.
 * Années comptées depuis la création (Anno Mundi, an 1 = automne 3761 av. J.-C.) ; année civile du 1er Tichri,
 * année religieuse du 1er Nisan (Exode 12:2). 7 années de 13 mois (Adar I et Adar II) dans chaque cycle de 19 ans.
 */

export interface HebrewMonthInfo {
  /** Nom anglais renvoyé par Intl (clé) */
  key: string;
  /** Nom français usuel */
  name: string;
  /** Nom biblique d'avant l'Exil, quand il existe */
  biblical?: string;
  /** Nom en hébreu */
  hebrew: string;
}

const MONTHS: Record<string, Omit<HebrewMonthInfo, 'key'>> = {
  Tishri: { name: 'Tichri', biblical: 'Ethanim', hebrew: 'תִּשְׁרֵי' },
  Heshvan: { name: 'Hechvan', biblical: 'Boul', hebrew: 'חֶשְׁוָן' },
  Kislev: { name: 'Kislev', hebrew: 'כִּסְלֵו' },
  Tevet: { name: 'Tévet', hebrew: 'טֵבֵת' },
  Shevat: { name: 'Chevat', hebrew: 'שְׁבָט' },
  'Adar I': { name: 'Adar I', hebrew: 'אֲדָר א׳' },
  'Adar II': { name: 'Adar II', hebrew: 'אֲדָר ב׳' },
  Adar: { name: 'Adar', hebrew: 'אֲדָר' },
  Nisan: { name: 'Nisan', biblical: 'Abib', hebrew: 'נִיסָן' },
  Iyar: { name: 'Iyar', biblical: 'Ziv', hebrew: 'אִיָּר' },
  Sivan: { name: 'Sivan', hebrew: 'סִיוָן' },
  Tamuz: { name: 'Tammouz', hebrew: 'תַּמּוּז' },
  Av: { name: 'Av', hebrew: 'אָב' },
  Elul: { name: 'Eloul', hebrew: 'אֱלוּל' },
};

export function monthInfo(key: string): HebrewMonthInfo {
  return { key, ...(MONTHS[key] ?? { name: key, hebrew: key }) };
}

export interface HebrewDate {
  day: number;
  /** Clé du mois (nom anglais d'Intl : « Tishri », « Adar II »…) */
  month: string;
  year: number;
}

const formatter = new Intl.DateTimeFormat('en-u-ca-hebrew', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
const hebrewNumerals = new Intl.DateTimeFormat('he-u-ca-hebrew', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });

/** Date (jour civil, à midi UTC) -> date hébraïque. Le jour hébreu commence la veille au coucher du soleil. */
export function toHebrew(date: Date): HebrewDate {
  const parts = formatter.formatToParts(noonUtc(date));
  const get = (type: string) => parts.find(p => p.type === type)?.value ?? '';
  return { day: Number(get('day')), month: get('month'), year: Number(get('year')) };
}

/** Nombre en lettres hébraïques (guématrie) : 19 -> « י״ט », 15 -> « ט״ו », 787 -> « תשפ״ז » */
export function gematria(n: number): string {
  const units = ['', 'א', 'ב', 'ג', 'ד', 'ה', 'ו', 'ז', 'ח', 'ט'];
  const tens = ['', 'י', 'כ', 'ל', 'מ', 'נ', 'ס', 'ע', 'פ', 'צ'];
  const hundreds = ['', 'ק', 'ר', 'ש', 'ת', 'תק', 'תר', 'תש', 'תת', 'תתק'];
  let letters = hundreds[Math.floor(n / 100) % 10];
  const rest = n % 100;
  // 15 et 16 s'écrivent 9+6 et 9+7, pour ne pas former le nom divin
  if (rest === 15) letters += 'טו';
  else if (rest === 16) letters += 'טז';
  else letters += tens[Math.floor(rest / 10)] + units[rest % 10];
  return letters.length > 1 ? `${letters.slice(0, -1)}״${letters.slice(-1)}` : `${letters}׳`;
}

/** « י״ט בכסלו ה׳תשפ״ז » : la date en lettres hébraïques */
export function toHebrewLetters(date: Date): string {
  const parts = hebrewNumerals.formatToParts(noonUtc(date));
  const month = parts.find(p => p.type === 'month')?.value ?? '';
  const h = toHebrew(date);
  return `${gematria(h.day)} ${month} ${gematria(Math.floor(h.year / 1000))}${gematria(h.year % 1000)}`;
}

/** Même jour civil, à midi UTC (évite les décalages de fuseau) */
export function noonUtc(date: Date): Date {
  return new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate(), 12));
}

export function addDays(date: Date, days: number): Date {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate() + days);
}

/** Année de 13 mois (années 3, 6, 8, 11, 14, 17 et 19 du cycle de 19 ans) */
export function isLeapYear(year: number): boolean {
  return ((7 * year + 1) % 19) < 7;
}

/** Rang de l'année dans le cycle de 19 ans (1 à 19) */
export function cycleYear(year: number): number {
  return ((year - 1) % 19) + 1;
}

export interface HebrewDay {
  date: Date;
  hebrew: HebrewDate;
}

export interface HebrewMonth {
  info: HebrewMonthInfo;
  year: number;
  days: HebrewDay[];
}

export interface HebrewYear {
  year: number;
  /** Mois dans l'ordre de l'année civile (Tichri en premier) */
  months: HebrewMonth[];
  length: number;
}

const yearCache = new Map<number, HebrewYear>();

/** Tous les jours d'une année hébraïque, du 1er Tichri à la veille du 1er Tichri suivant */
export function hebrewYear(year: number): HebrewYear {
  const cached = yearCache.get(year);
  if (cached) return cached;
  // Le 1er Tichri tombe entre le 5 septembre et le 5 octobre de l'année civile (année hébraïque - 3761)
  let date = new Date(year - 3761, 7, 25);
  let h = toHebrew(date);
  while (!(h.year === year && h.month === 'Tishri' && h.day === 1)) {
    date = addDays(date, 1);
    h = toHebrew(date);
  }
  const months: HebrewMonth[] = [];
  while (h.year === year) {
    let month = months[months.length - 1];
    if (!month || month.info.key !== h.month) {
      month = { info: monthInfo(h.month), year, days: [] };
      months.push(month);
    }
    month.days.push({ date, hebrew: h });
    date = addDays(date, 1);
    h = toHebrew(date);
  }
  const result = { year, months, length: months.reduce((n, m) => n + m.days.length, 0) };
  yearCache.set(year, result);
  return result;
}

export interface Feast {
  id: string;
  name: string;
  hebrewName: string;
  /** Mois et jours (premier et dernier jour) */
  month: string;
  firstDay: number;
  lastDay: number;
  /** Référence biblique (code de la base, pour /bible?ref=) et libellé */
  ref: string;
  refLabel: string;
  description: string;
  /** Fête instituée par la Loi (Lévitique 23) */
  biblical: boolean;
}

/** Fêtes de l'année (Lévitique 23, puis Pourim et Hanoukka) */
export function feastsOf(year: number): Feast[] {
  const adar = isLeapYear(year) ? 'Adar II' : 'Adar';
  return [
    { id: 'trompettes', name: 'Fête des Trompettes', hebrewName: 'Yom Terouah · Roch Hachana', month: 'Tishri', firstDay: 1, lastDay: 1,
      ref: 'LEV.23.24', refLabel: 'Lévitique 23:24', description: 'Jour de repos, publié au son des trompettes ; début de l’année civile.', biblical: true },
    { id: 'expiations', name: 'Jour des Expiations', hebrewName: 'Yom Kippour', month: 'Tishri', firstDay: 10, lastDay: 10,
      ref: 'LEV.23.27', refLabel: 'Lévitique 23:27', description: 'Jour de jeûne et d’expiation pour le peuple.', biblical: true },
    { id: 'tabernacles', name: 'Fête des Tabernacles', hebrewName: 'Souccot', month: 'Tishri', firstDay: 15, lastDay: 21,
      ref: 'LEV.23.34', refLabel: 'Lévitique 23:34', description: 'Sept jours sous des tentes de feuillage.', biblical: true },
    { id: 'huitieme', name: 'Huitième jour, sainte convocation', hebrewName: 'Chemini Atséret', month: 'Tishri', firstDay: 22, lastDay: 22,
      ref: 'LEV.23.36', refLabel: 'Lévitique 23:36', description: 'Assemblée solennelle qui clôt la fête des Tabernacles.', biblical: true },
    { id: 'hanoukka', name: 'Fête de la Dédicace', hebrewName: 'Hanoukka', month: 'Kislev', firstDay: 25, lastDay: 32,
      ref: 'JEA.10.22', refLabel: 'Jean 10:22', description: 'Huit jours : purification du temple par les Maccabées (164 av. J.-C.).', biblical: false },
    { id: 'pourim', name: 'Pourim', hebrewName: 'Pourim', month: adar, firstDay: 14, lastDay: 14,
      ref: 'EST.9.21', refLabel: 'Esther 9:21', description: 'Délivrance des Juifs au temps d’Esther.', biblical: false },
    { id: 'paque', name: 'Pâque', hebrewName: 'Pessa’h', month: 'Nisan', firstDay: 14, lastDay: 14,
      ref: 'LEV.23.5', refLabel: 'Lévitique 23:5', description: 'Le 14 du premier mois, entre les deux soirs.', biblical: true },
    { id: 'azymes', name: 'Fête des Pains sans levain', hebrewName: 'Hag HaMatsot', month: 'Nisan', firstDay: 15, lastDay: 21,
      ref: 'LEV.23.6', refLabel: 'Lévitique 23:6', description: 'Sept jours de pains sans levain.', biblical: true },
    { id: 'premices', name: 'Fête des Prémices', hebrewName: 'Omer', month: 'Nisan', firstDay: 16, lastDay: 16,
      ref: 'LEV.23.10', refLabel: 'Lévitique 23:10-11', description: 'La première gerbe, offerte le lendemain du sabbat (16 Nisan selon l’usage).', biblical: true },
    { id: 'pentecote', name: 'Fête des Semaines (Pentecôte)', hebrewName: 'Chavouot', month: 'Sivan', firstDay: 6, lastDay: 6,
      ref: 'LEV.23.15', refLabel: 'Lévitique 23:15-16', description: 'Cinquante jours après les Prémices.', biblical: true },
  ];
}

export interface FeastDay {
  feast: Feast;
  /** Rang du jour dans la fête (1 = premier jour) et nombre de jours */
  dayIndex: number;
  total: number;
}

/** Fêtes de chaque jour d'une année (clé : date AAAA-MM-JJ) */
export function feastDaysOf(year: number): Map<string, FeastDay[]> {
  const y = hebrewYear(year);
  const byDay = new Map<string, FeastDay[]>();
  for (const feast of feastsOf(year)) {
    const month = y.months.find(m => m.info.key === feast.month);
    if (!month) continue;
    const start = month.days.find(d => d.hebrew.day === feast.firstDay);
    if (!start) continue;
    const total = feast.lastDay - feast.firstDay + 1;
    for (let i = 0; i < total; i++) {
      const date = addDays(start.date, i); // Hanoukka déborde sur Tévet
      const key = dateKey(date);
      byDay.set(key, [...(byDay.get(key) ?? []), { feast, dayIndex: i + 1, total }]);
    }
  }
  return byDay;
}

export function dateKey(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
}
