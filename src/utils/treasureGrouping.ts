/**
 * Trésors d'un verset : un titre n'est affiché que s'il se trouve dans le texte KJV du verset source.
 *
 * Les trésors sont parcourus dans leur ordre (id croissant) :
 *  - titre présent dans le verset : ses versets cités vont sous ce titre (un même titre n'est affiché qu'une fois) ;
 *  - titre absent du verset (« See on ch », « Référence croisée », « Gashmu »…) : ses versets cités vont sous le
 *    titre précédent ; au début de la liste, faute de titre précédent, ils sont affichés sans titre.
 * Aucun verset cité n'est perdu.
 */

const normaliser = (s: string) => s.replace(/[’‘]/g, "'").replace(/\s+/g, ' ').trim();
const echapper = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

/** Le titre se trouve-t-il dans le verset, en mots entiers, sans tenir compte des majuscules ? */
export function titleInVerse(title: string, verseText: string): boolean {
  const t = normaliser(title);
  if (!t || !/[A-Za-z]/.test(t)) return false;
  const motif = t.split(' ').map(echapper).join('[\\s,;:.!?]+');
  // Mots entiers : « thy servant » n'est pas dans « thy servant's sake »
  return new RegExp(`(?<![A-Za-z0-9'])${motif}(?!'?[A-Za-z0-9])`, 'i').test(normaliser(verseText));
}

export interface TreasureInput<T> {
  id: number;
  title: string;
  /** Libellé des versets cités (« 33:6,9 »), sans le nom du livre */
  label?: string;
  targets: T[];
}

export interface TreasureGroup<T> {
  /** Titre affiché ; vide pour les versets cités en tête de liste, sans titre précédent */
  title: string;
  /** Premier trésor du groupe */
  firstId: number;
  /** Versets cités de tout le groupe, sans doublon */
  targets: T[];
  /** Un trésor = une entrée (une ligne du Trésor de l'Écriture), dans l'ordre */
  entries: { id: number; label: string; targets: T[] }[];
}

/**
 * Versets cités consécutifs (même livre, même chapitre, numéros qui se suivent, l'un après l'autre dans la liste)
 * réunis en un bloc : Psaumes 6:1, 6:2 … 6:9 -> un bloc « Psaumes 6:1-9 ».
 */
export function consecutiveBlocks<T extends { book_code: string; chapter: number; verse_number: number }>(items: T[]): T[][] {
  const blocks: T[][] = [];
  items.forEach(item => {
    const block = blocks[blocks.length - 1];
    const last = block?.[block.length - 1];
    if (last && last.book_code === item.book_code && last.chapter === item.chapter && item.verse_number === last.verse_number + 1) {
      block.push(item);
    } else {
      blocks.push([item]);
    }
  });
  return blocks;
}

export function groupTreasures<T>(
  treasures: TreasureInput<T>[],
  verseText: string,
  keyOf: (target: T) => string
): TreasureGroup<T>[] {
  const groups: TreasureGroup<T>[] = [];
  const byTitle = new Map<string, TreasureGroup<T>>();
  const seen = new Map<TreasureGroup<T>, Set<string>>();
  let current: TreasureGroup<T> | null = null;

  const add = (group: TreasureGroup<T>, targets: T[]) => {
    const keys = seen.get(group)!;
    targets.forEach(target => {
      const key = keyOf(target);
      if (!keys.has(key)) {
        keys.add(key);
        group.targets.push(target);
      }
    });
  };
  const open = (title: string, firstId: number) => {
    const group: TreasureGroup<T> = { title, firstId, targets: [], entries: [] };
    groups.push(group);
    seen.set(group, new Set());
    return group;
  };

  [...treasures].sort((a, b) => a.id - b.id).forEach(treasure => {
    const title = normaliser(treasure.title || '');
    if (titleInVerse(title, verseText)) {
      const key = title.toLowerCase();
      current = byTitle.get(key) ?? open(title, treasure.id);
      byTitle.set(key, current);
    } else if (!current) {
      current = open('', treasure.id);
    }
    add(current, treasure.targets);
    current.entries.push({ id: treasure.id, label: treasure.label ?? '', targets: treasure.targets });
  });
  return groups;
}
