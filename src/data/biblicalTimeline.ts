/**
 * Personnages et événements de la Bible dans le calendrier hébreu.
 *
 * 1. Personnages : années du monde (an 1 = création), calculées d'après les généalogies bibliques
 *    (Genèse 5 et 11 : âge du père à la naissance du fils, durée de vie) ; Abraham à 70 ans de Térach (Gn 11:26),
 *    Joseph à 91 ans de Jacob (Gn 41:46 ; 45:6 ; 47:9). Après l'Exode, les années suivent la chronologie juive
 *    traditionnelle (Seder Olam) : source « tradition ». Ces années diffèrent de la chronologie des historiens.
 * 2. Événements datés au jour près par la Bible (mois comptés depuis Nisan, Exode 12:2) ; « tradition » sinon.
 * Références : codes de livres de la base (lien /bible?ref=LIVRE.chapitre.verset).
 */
import { hebrewYear, isLeapYear, addDays, dateKey } from '@/utils/hebrewCalendar';

export type Source = 'Bible' | 'tradition';

export interface BiblicalPerson {
  id: string;
  name: string;
  /** Année du monde de la naissance et de la mort (ou de l'enlèvement) */
  born: number;
  died: number;
  /** « enlevé » (Hénoc), sinon mort */
  end?: 'enlevé';
  era: string;
  note: string;
  ref: string;
  refLabel: string;
  source: Source;
}

export const PERSONS: BiblicalPerson[] = [
  // Des origines au déluge (Genèse 5)
  { id: 'adam', name: 'Adam', born: 1, died: 930, era: 'Des origines au déluge', note: 'Premier homme ; vécut 930 ans.', ref: 'GEN.5.5', refLabel: 'Genèse 5:5', source: 'Bible' },
  { id: 'seth', name: 'Seth', born: 130, died: 1042, era: 'Des origines au déluge', note: 'Né quand Adam avait 130 ans ; vécut 912 ans.', ref: 'GEN.5.3', refLabel: 'Genèse 5:3-8', source: 'Bible' },
  { id: 'enosch', name: 'Énosch', born: 235, died: 1140, era: 'Des origines au déluge', note: 'Alors on commença à invoquer le nom de l’Éternel ; 905 ans.', ref: 'GEN.4.26', refLabel: 'Genèse 4:26 ; 5:6-11', source: 'Bible' },
  { id: 'kenan', name: 'Kénan', born: 325, died: 1235, era: 'Des origines au déluge', note: 'Vécut 910 ans.', ref: 'GEN.5.12', refLabel: 'Genèse 5:12-14', source: 'Bible' },
  { id: 'mahalaleel', name: 'Mahalaleel', born: 395, died: 1290, era: 'Des origines au déluge', note: 'Vécut 895 ans.', ref: 'GEN.5.15', refLabel: 'Genèse 5:15-17', source: 'Bible' },
  { id: 'jered', name: 'Jéred', born: 460, died: 1422, era: 'Des origines au déluge', note: 'Vécut 962 ans.', ref: 'GEN.5.18', refLabel: 'Genèse 5:18-20', source: 'Bible' },
  { id: 'henoc', name: 'Hénoc', born: 622, died: 987, end: 'enlevé', era: 'Des origines au déluge', note: 'Marcha avec Dieu, puis ne fut plus, car Dieu le prit ; 365 ans.', ref: 'GEN.5.24', refLabel: 'Genèse 5:21-24', source: 'Bible' },
  { id: 'methuschelah', name: 'Methuschélah', born: 687, died: 1656, era: 'Des origines au déluge', note: 'Le plus âgé des hommes : 969 ans ; mourut l’année du déluge.', ref: 'GEN.5.27', refLabel: 'Genèse 5:25-27', source: 'Bible' },
  { id: 'lamech', name: 'Lémec', born: 874, died: 1651, era: 'Des origines au déluge', note: 'Père de Noé ; vécut 777 ans.', ref: 'GEN.5.28', refLabel: 'Genèse 5:28-31', source: 'Bible' },
  { id: 'noe', name: 'Noé', born: 1056, died: 2006, era: 'Des origines au déluge', note: 'Avait 600 ans au déluge (an 1656) ; vécut 950 ans.', ref: 'GEN.7.6', refLabel: 'Genèse 7:6 ; 9:29', source: 'Bible' },
  // Du déluge à Abraham (Genèse 11)
  { id: 'sem', name: 'Sem', born: 1558, died: 2158, era: 'Du déluge à Abraham', note: 'Fils de Noé ; engendra Arpacschad deux ans après le déluge ; 600 ans.', ref: 'GEN.11.10', refLabel: 'Genèse 11:10-11', source: 'Bible' },
  { id: 'arpacschad', name: 'Arpacschad', born: 1658, died: 2096, era: 'Du déluge à Abraham', note: 'Vécut 438 ans.', ref: 'GEN.11.12', refLabel: 'Genèse 11:12-13', source: 'Bible' },
  { id: 'schelach', name: 'Schélach', born: 1693, died: 2126, era: 'Du déluge à Abraham', note: 'Vécut 433 ans.', ref: 'GEN.11.14', refLabel: 'Genèse 11:14-15', source: 'Bible' },
  { id: 'heber', name: 'Héber', born: 1723, died: 2187, era: 'Du déluge à Abraham', note: 'Ancêtre des Hébreux ; 464 ans.', ref: 'GEN.11.16', refLabel: 'Genèse 11:16-17', source: 'Bible' },
  { id: 'peleg', name: 'Péleg', born: 1757, died: 1996, era: 'Du déluge à Abraham', note: 'De son temps la terre fut partagée (Babel) ; 239 ans.', ref: 'GEN.10.25', refLabel: 'Genèse 10:25 ; 11:18-19', source: 'Bible' },
  { id: 'rehu', name: 'Rehu', born: 1787, died: 2026, era: 'Du déluge à Abraham', note: 'Vécut 239 ans.', ref: 'GEN.11.20', refLabel: 'Genèse 11:20-21', source: 'Bible' },
  { id: 'serug', name: 'Serug', born: 1819, died: 2049, era: 'Du déluge à Abraham', note: 'Vécut 230 ans.', ref: 'GEN.11.22', refLabel: 'Genèse 11:22-23', source: 'Bible' },
  { id: 'nachor', name: 'Nachor', born: 1849, died: 1997, era: 'Du déluge à Abraham', note: 'Vécut 148 ans.', ref: 'GEN.11.24', refLabel: 'Genèse 11:24-25', source: 'Bible' },
  { id: 'terach', name: 'Térach', born: 1878, died: 2083, era: 'Du déluge à Abraham', note: 'Père d’Abram ; mourut à Charan à 205 ans.', ref: 'GEN.11.32', refLabel: 'Genèse 11:26-32', source: 'Bible' },
  // Les patriarches
  { id: 'abraham', name: 'Abraham', born: 1948, died: 2123, era: 'Les patriarches', note: 'Quitte Charan à 75 ans (an 2023) ; vécut 175 ans.', ref: 'GEN.25.7', refLabel: 'Genèse 12:4 ; 25:7', source: 'Bible' },
  { id: 'sara', name: 'Sara', born: 1958, died: 2085, era: 'Les patriarches', note: 'Dix ans de moins qu’Abraham ; mourut à 127 ans.', ref: 'GEN.23.1', refLabel: 'Genèse 17:17 ; 23:1', source: 'Bible' },
  { id: 'isaac', name: 'Isaac', born: 2048, died: 2228, era: 'Les patriarches', note: 'Né quand Abraham avait 100 ans ; vécut 180 ans.', ref: 'GEN.35.28', refLabel: 'Genèse 21:5 ; 35:28', source: 'Bible' },
  { id: 'jacob', name: 'Jacob (Israël)', born: 2108, died: 2255, era: 'Les patriarches', note: 'Né quand Isaac avait 60 ans ; descend en Égypte à 130 ans ; 147 ans.', ref: 'GEN.47.28', refLabel: 'Genèse 25:26 ; 47:9, 28', source: 'Bible' },
  { id: 'joseph', name: 'Joseph', born: 2199, died: 2309, era: 'Les patriarches', note: 'Gouverneur d’Égypte à 30 ans ; mourut à 110 ans.', ref: 'GEN.50.26', refLabel: 'Genèse 41:46 ; 50:26', source: 'Bible' },
  // Moïse et l'Exode (chronologie traditionnelle)
  { id: 'aaron', name: 'Aaron', born: 2365, died: 2487, era: 'Moïse et l’Exode', note: 'Premier souverain sacrificateur ; mourut au mont Hor à 123 ans.', ref: 'NOM.33.39', refLabel: 'Nombres 33:39', source: 'tradition' },
  { id: 'moise', name: 'Moïse', born: 2368, died: 2488, era: 'Moïse et l’Exode', note: 'Sortie d’Égypte à 80 ans (an 2448) ; mourut à 120 ans.', ref: 'DEU.34.7', refLabel: 'Exode 7:7 ; Deutéronome 34:7', source: 'tradition' },
  { id: 'josue', name: 'Josué', born: 2406, died: 2516, era: 'Moïse et l’Exode', note: 'Conduit Israël en Canaan (an 2488) ; mourut à 110 ans.', ref: 'JOS.24.29', refLabel: 'Josué 24:29', source: 'tradition' },
  // Les rois (chronologie traditionnelle)
  { id: 'david', name: 'David', born: 2854, died: 2924, era: 'Les rois', note: 'Roi à 30 ans, régna 40 ans ; mourut à 70 ans.', ref: '2SA.5.4', refLabel: '2 Samuel 5:4', source: 'tradition' },
  { id: 'salomon', name: 'Salomon', born: 2912, died: 2964, era: 'Les rois', note: 'Régna 40 ans ; bâtit le temple 480 ans après l’Exode (an 2928).', ref: '1RO.6.1', refLabel: '1 Rois 6:1 ; 11:42', source: 'tradition' },
  // Exil et retour (chronologie traditionnelle)
  { id: 'daniel', name: 'Daniel', born: 3319, died: 3420, era: 'Exil et retour', note: 'Emmené à Babylone (an 3319) ; prophète jusqu’au règne de Cyrus.', ref: 'DAN.1.1', refLabel: 'Daniel 1:1-6 ; 10:1', source: 'tradition' },
  { id: 'esther', name: 'Esther', born: 3370, died: 3450, era: 'Exil et retour', note: 'Reine de Perse ; délivrance de Pourim (an 3405).', ref: 'EST.2.17', refLabel: 'Esther 2:17 ; 9:21', source: 'tradition' },
  { id: 'esdras', name: 'Esdras', born: 3360, died: 3448, era: 'Exil et retour', note: 'Arrive à Jérusalem la 7e année d’Artaxerxès (an 3413).', ref: 'ESD.7.8', refLabel: 'Esdras 7:7-9', source: 'tradition' },
  { id: 'nehemie', name: 'Néhémie', born: 3375, died: 3460, era: 'Exil et retour', note: 'Rebâtit la muraille de Jérusalem en 52 jours (an 3426).', ref: 'NEH.6.15', refLabel: 'Néhémie 2:1 ; 6:15', source: 'tradition' },
];

/** Grands repères en années du monde */
export const MILESTONES: { year: number; label: string; ref: string; refLabel: string; source: Source }[] = [
  { year: 1, label: 'Création', ref: 'GEN.1.1', refLabel: 'Genèse 1:1', source: 'Bible' },
  { year: 1656, label: 'Déluge', ref: 'GEN.7.11', refLabel: 'Genèse 7:11', source: 'Bible' },
  { year: 1996, label: 'Tour de Babel (mort de Péleg)', ref: 'GEN.11.9', refLabel: 'Genèse 10:25 ; 11:9', source: 'tradition' },
  { year: 2023, label: 'Appel d’Abram', ref: 'GEN.12.4', refLabel: 'Genèse 12:4', source: 'Bible' },
  { year: 2448, label: 'Sortie d’Égypte, Loi au Sinaï', ref: 'EXO.12.41', refLabel: 'Exode 12:41', source: 'tradition' },
  { year: 2488, label: 'Entrée en Canaan', ref: 'JOS.4.19', refLabel: 'Josué 4:19', source: 'tradition' },
  { year: 2928, label: 'Fondation du premier temple', ref: '1RO.6.1', refLabel: '1 Rois 6:1', source: 'tradition' },
  { year: 3338, label: 'Destruction du premier temple', ref: '2RO.25.9', refLabel: '2 Rois 25:9', source: 'tradition' },
  { year: 3408, label: 'Dédicace du second temple', ref: 'ESD.6.15', refLabel: 'Esdras 6:15', source: 'tradition' },
  { year: 3830, label: 'Destruction du second temple', ref: 'MAT.24.2', refLabel: 'Matthieu 24:2', source: 'tradition' },
];

/** Année du monde -> année civile approchée (l'année hébraïque commence à l'automne) */
export function civilYear(worldYear: number): string {
  const start = worldYear - 3761; // année civile où commence l'année hébraïque
  return start <= 0 ? `≈ ${1 - start} av. J.-C.` : `≈ ${start} apr. J.-C.`;
}

export interface DatedEvent {
  id: string;
  /** Mois compté depuis Nisan (1 = Nisan … 7 = Tichri … 12 = Adar) et jour */
  month: number;
  day: number;
  person: string;
  title: string;
  ref: string;
  refLabel: string;
  source: Source;
}

/** Événements que la Bible date au jour et au mois */
export const DATED_EVENTS: DatedEvent[] = [
  { id: 'deluge-debut', month: 2, day: 17, person: 'Noé', title: 'Les sources de l’abîme jaillissent : début du déluge', ref: 'GEN.7.11', refLabel: 'Genèse 7:11', source: 'Bible' },
  { id: 'ararat', month: 7, day: 17, person: 'Noé', title: 'L’arche s’arrête sur les montagnes d’Ararat', ref: 'GEN.8.4', refLabel: 'Genèse 8:4', source: 'Bible' },
  { id: 'sommets', month: 10, day: 1, person: 'Noé', title: 'Les sommets des montagnes apparaissent', ref: 'GEN.8.5', refLabel: 'Genèse 8:5', source: 'Bible' },
  { id: 'eaux-seches', month: 1, day: 1, person: 'Noé', title: 'Les eaux ont séché sur la terre', ref: 'GEN.8.13', refLabel: 'Genèse 8:13', source: 'Bible' },
  { id: 'sortie-arche', month: 2, day: 27, person: 'Noé', title: 'La terre est sèche : Noé sort de l’arche', ref: 'GEN.8.14', refLabel: 'Genèse 8:14-16', source: 'Bible' },
  { id: 'agneau', month: 1, day: 10, person: 'Moïse', title: 'Chaque famille prend un agneau pour la Pâque', ref: 'EXO.12.3', refLabel: 'Exode 12:3', source: 'Bible' },
  { id: 'sortie-egypte', month: 1, day: 15, person: 'Moïse', title: 'Israël sort de Ramsès, le lendemain de la Pâque', ref: 'NOM.33.3', refLabel: 'Nombres 33:3', source: 'Bible' },
  { id: 'manne', month: 2, day: 15, person: 'Moïse', title: 'Arrivée au désert de Sin ; la manne est donnée', ref: 'EXO.16.1', refLabel: 'Exode 16:1', source: 'Bible' },
  { id: 'sinai', month: 3, day: 1, person: 'Moïse', title: 'Au troisième mois, Israël arrive au désert du Sinaï', ref: 'EXO.19.1', refLabel: 'Exode 19:1', source: 'Bible' },
  { id: 'tabernacle', month: 1, day: 1, person: 'Moïse', title: 'Le tabernacle est dressé', ref: 'EXO.40.17', refLabel: 'Exode 40:17', source: 'Bible' },
  { id: 'recensement', month: 2, day: 1, person: 'Moïse', title: 'Dénombrement d’Israël au désert du Sinaï', ref: 'NOM.1.1', refLabel: 'Nombres 1:1', source: 'Bible' },
  { id: 'depart-sinai', month: 2, day: 20, person: 'Moïse', title: 'La nuée s’élève : départ du Sinaï', ref: 'NOM.10.11', refLabel: 'Nombres 10:11', source: 'Bible' },
  { id: 'mort-aaron', month: 5, day: 1, person: 'Aaron', title: 'Mort d’Aaron sur la montagne de Hor', ref: 'NOM.33.38', refLabel: 'Nombres 33:38', source: 'Bible' },
  { id: 'deuteronome', month: 11, day: 1, person: 'Moïse', title: 'Moïse parle aux enfants d’Israël (Deutéronome)', ref: 'DEU.1.3', refLabel: 'Deutéronome 1:3', source: 'Bible' },
  { id: 'mort-moise', month: 12, day: 7, person: 'Moïse', title: 'Mort de Moïse (date de la tradition)', ref: 'DEU.34.5', refLabel: 'Deutéronome 34:5', source: 'tradition' },
  { id: 'jourdain', month: 1, day: 10, person: 'Josué', title: 'Israël traverse le Jourdain et campe à Guilgal', ref: 'JOS.4.19', refLabel: 'Josué 4:19', source: 'Bible' },
  { id: 'paque-guilgal', month: 1, day: 14, person: 'Josué', title: 'Première Pâque en Canaan, à Guilgal', ref: 'JOS.5.10', refLabel: 'Josué 5:10', source: 'Bible' },
  { id: 'ezechias', month: 1, day: 1, person: 'Ézéchias', title: 'Ézéchias commence à purifier le temple', ref: '2CH.29.17', refLabel: '2 Chroniques 29:17', source: 'Bible' },
  { id: 'siege', month: 10, day: 10, person: 'Nebucadnetsar', title: 'Début du siège de Jérusalem', ref: '2RO.25.1', refLabel: '2 Rois 25:1', source: 'Bible' },
  { id: 'breche', month: 4, day: 9, person: 'Sédécias', title: 'Brèche dans la muraille de Jérusalem', ref: 'JER.39.2', refLabel: 'Jérémie 39:2', source: 'Bible' },
  { id: 'temple-brule', month: 5, day: 7, person: 'Nebuzaradan', title: 'Le temple et Jérusalem sont incendiés', ref: '2RO.25.8', refLabel: '2 Rois 25:8-9 (Jérémie 52:12 : le 10)', source: 'Bible' },
  { id: 'char', month: 4, day: 5, person: 'Ézéchiel', title: 'Les cieux s’ouvrent : vision du char divin', ref: 'EZE.1.1', refLabel: 'Ézéchiel 1:1', source: 'Bible' },
  { id: 'nouveau-temple', month: 1, day: 10, person: 'Ézéchiel', title: 'Vision du nouveau temple', ref: 'EZE.40.1', refLabel: 'Ézéchiel 40:1', source: 'Bible' },
  { id: 'tigre', month: 1, day: 24, person: 'Daniel', title: 'Vision au bord du grand fleuve, le Tigre', ref: 'DAN.10.4', refLabel: 'Daniel 10:4', source: 'Bible' },
  { id: 'aggee-1', month: 6, day: 1, person: 'Aggée', title: 'Appel à rebâtir la maison de l’Éternel', ref: 'AGG.1.1', refLabel: 'Aggée 1:1', source: 'Bible' },
  { id: 'travaux', month: 6, day: 24, person: 'Zorobabel', title: 'Reprise des travaux du temple', ref: 'AGG.1.15', refLabel: 'Aggée 1:14-15', source: 'Bible' },
  { id: 'aggee-2', month: 7, day: 21, person: 'Aggée', title: '« La gloire de cette dernière maison sera plus grande »', ref: 'AGG.2.1', refLabel: 'Aggée 2:1-9', source: 'Bible' },
  { id: 'aggee-3', month: 9, day: 24, person: 'Aggée', title: 'Fondation du temple ; promesse à Zorobabel', ref: 'AGG.2.18', refLabel: 'Aggée 2:10, 18, 20', source: 'Bible' },
  { id: 'zacharie', month: 11, day: 24, person: 'Zacharie', title: 'Vision de l’homme monté sur un cheval roux', ref: 'ZAC.1.7', refLabel: 'Zacharie 1:7', source: 'Bible' },
  { id: 'zacharie-jeune', month: 9, day: 4, person: 'Zacharie', title: 'Question sur les jeûnes', ref: 'ZAC.7.1', refLabel: 'Zacharie 7:1', source: 'Bible' },
  { id: 'temple-acheve', month: 12, day: 3, person: 'Zorobabel', title: 'Le second temple est achevé', ref: 'ESD.6.15', refLabel: 'Esdras 6:15', source: 'Bible' },
  { id: 'esdras-depart', month: 1, day: 1, person: 'Esdras', title: 'Esdras part de Babylone', ref: 'ESD.7.9', refLabel: 'Esdras 7:9', source: 'Bible' },
  { id: 'esdras-arrivee', month: 5, day: 1, person: 'Esdras', title: 'Esdras arrive à Jérusalem', ref: 'ESD.7.9', refLabel: 'Esdras 7:9', source: 'Bible' },
  { id: 'muraille', month: 6, day: 25, person: 'Néhémie', title: 'La muraille est achevée en 52 jours', ref: 'NEH.6.15', refLabel: 'Néhémie 6:15', source: 'Bible' },
  { id: 'lecture-loi', month: 7, day: 1, person: 'Esdras', title: 'Esdras lit la Loi devant tout le peuple', ref: 'NEH.8.2', refLabel: 'Néhémie 8:2', source: 'Bible' },
  { id: 'jeune-nehemie', month: 7, day: 24, person: 'Néhémie', title: 'Jeûne et confession du peuple', ref: 'NEH.9.1', refLabel: 'Néhémie 9:1', source: 'Bible' },
  { id: 'edit-haman', month: 1, day: 13, person: 'Haman', title: 'L’édit contre les Juifs est écrit', ref: 'EST.3.12', refLabel: 'Esther 3:12', source: 'Bible' },
  { id: 'edit-mardochee', month: 3, day: 23, person: 'Mardochée', title: 'Mardochée écrit le contre-édit', ref: 'EST.8.9', refLabel: 'Esther 8:9', source: 'Bible' },
  { id: 'delivrance', month: 12, day: 13, person: 'Esther', title: 'Le jour fixé pour la perte des Juifs tourne à leur délivrance', ref: 'EST.9.1', refLabel: 'Esther 9:1', source: 'Bible' },
  { id: 'croix', month: 1, day: 14, person: 'Jésus', title: 'Jésus est crucifié, le jour de la préparation de la Pâque', ref: 'JEA.19.14', refLabel: 'Jean 19:14, 31', source: 'Bible' },
];

/** Clé de mois Intl d'un mois compté depuis Nisan, pour une année hébraïque donnée (Adar -> Adar II l'année de 13 mois) */
const MONTH_KEYS = ['Nisan', 'Iyar', 'Sivan', 'Tamuz', 'Av', 'Elul', 'Tishri', 'Heshvan', 'Kislev', 'Tevet', 'Shevat', 'Adar'];
export function monthKeyOf(month: number, year: number): string {
  const key = MONTH_KEYS[month - 1];
  return key === 'Adar' && isLeapYear(year) ? 'Adar II' : key;
}

/** Événements datés de chaque jour d'une année hébraïque (clé : date AAAA-MM-JJ) */
export function datedEventsOf(year: number): Map<string, DatedEvent[]> {
  const y = hebrewYear(year);
  const byDay = new Map<string, DatedEvent[]>();
  for (const event of DATED_EVENTS) {
    const month = y.months.find(m => m.info.key === monthKeyOf(event.month, year));
    const first = month?.days[0];
    if (!first || event.day > (month?.days.length ?? 0)) continue;
    const key = dateKey(addDays(first.date, event.day - 1));
    byDay.set(key, [...(byDay.get(key) ?? []), event]);
  }
  return byDay;
}
