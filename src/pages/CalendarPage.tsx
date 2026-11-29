import React, { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarDays, ChevronLeft, ChevronRight, Moon, Sparkles, ArrowRightLeft, BookOpen, Users, ScrollText } from 'lucide-react';
import { Navbar } from '@/components/bible/Navbar';
import {
  addDays, cycleYear, dateKey, feastDaysOf, feastsOf, gematria, hebrewYear, isLeapYear, monthInfo,
  toHebrew, toHebrewLetters, HebrewDay
} from '@/utils/hebrewCalendar';
import { PERSONS, MILESTONES, civilYear, datedEventsOf, DATED_EVENTS, DatedEvent } from '@/data/biblicalTimeline';

// ─── Calendrier hébreu : date du jour, mois en grille (dimanche → chabbat), fêtes, mois de l'année, conversion ───

const WEEKDAYS = ['Dim.', 'Lun.', 'Mar.', 'Mer.', 'Jeu.', 'Ven.', 'Chabbat'];
const longDate = new Intl.DateTimeFormat('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
const shortDate = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short' });
const dayMonthYear = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' });

const SectionTitle: React.FC<{ icon: React.ReactNode; children: React.ReactNode }> = ({ icon, children }) => (
  <div className="flex items-center gap-2 mb-3">
    <span className="text-amber-700 dark:text-amber-400">{icon}</span>
    <h2 className="font-copperplate font-bold text-[15px] tracking-wide text-[#860000] dark:text-red-300">{children}</h2>
    <span className="flex-1 h-px bg-gradient-to-r from-amber-300/70 dark:from-amber-700/60 to-transparent" />
  </div>
);

const today = () => { const d = new Date(); return new Date(d.getFullYear(), d.getMonth(), d.getDate()); };

/** Frise des personnages : une barre par vie, sur l'échelle des années du monde (an 1 = création) */
const TIMELINE_END = 4000;
const PersonsTimeline: React.FC<{ currentYear: number; selected: string | null; onSelect: (name: string | null) => void }> = ({ currentYear, selected, onSelect }) => {
  const eras = Array.from(new Set(PERSONS.map(p => p.era)));
  const pct = (year: number) => `${(year / TIMELINE_END) * 100}%`;
  const person = PERSONS.find(p => p.name === selected);
  const ticks = [0, 500, 1000, 1500, 2000, 2500, 3000, 3500, 4000];
  return (
    <section className="rounded-xl border border-border bg-card px-5 py-4">
      <SectionTitle icon={<Users className="w-4 h-4" />}>Personnages de la Bible, en années du monde</SectionTitle>

      {/* Personnage choisi */}
      {person && (
        <div className="mb-3 rounded-lg border border-blue-300/60 bg-blue-50 dark:bg-blue-950/30 px-3 py-2 text-[13px]">
          <div className="flex flex-wrap items-baseline gap-x-2">
            <span className="font-bold text-[15px] text-blue-800 dark:text-blue-300">{person.name}</span>
            <span>an {person.born} – {person.died} · {person.died - person.born} ans {person.end === 'enlevé' ? '(enlevé)' : ''}</span>
            <span className="text-muted-foreground">({civilYear(person.born)} – {civilYear(person.died).replace('≈ ', '')})</span>
            {person.source === 'tradition' && <span className="text-[10px] uppercase tracking-wider text-muted-foreground">chronologie traditionnelle</span>}
          </div>
          <div className="mt-0.5">{person.note} Il y a {(currentYear - person.born).toLocaleString('fr-FR')} ans.</div>
          <Link to={`/bible?ref=${person.ref}`} className="inline-flex items-center gap-1 mt-1 font-semibold text-amber-700 dark:text-amber-400 hover:underline">
            <BookOpen className="w-3.5 h-3.5" /> {person.refLabel}
          </Link>
        </div>
      )}

      <div className="overflow-x-auto thin-scrollbar">
        <div className="min-w-[640px]">
          {/* Échelle et grands repères */}
          <div className="relative h-14 ml-36 border-b border-border">
            {ticks.map(t => (
              <span key={t} className="absolute bottom-0 -translate-x-1/2 text-[10px] text-muted-foreground" style={{ left: pct(t) }}>
                <span className="block h-1.5 w-px bg-border mx-auto" />
                {t === 0 ? 'an 1' : t}
              </span>
            ))}
            {MILESTONES.map(m => (
              <Link
                key={m.year}
                to={`/bible?ref=${m.ref}`}
                title={`${m.label} : an ${m.year} (${civilYear(m.year)}) — ${m.refLabel}${m.source === 'tradition' ? ' — chronologie traditionnelle' : ''}`}
                className="absolute top-0 -translate-x-1/2 flex flex-col items-center group"
                style={{ left: pct(m.year) }}
              >
                <span className="text-[9px] leading-tight font-semibold text-[#860000] dark:text-red-300 whitespace-nowrap max-w-[5rem] truncate group-hover:underline">{m.label}</span>
                <span className="w-px h-6 bg-[#860000]/50 dark:bg-red-300/50" />
              </Link>
            ))}
          </div>

          {eras.map(era => (
            <div key={era} className="mt-2">
              <div className="font-copperplate font-bold text-[12px] tracking-wide text-[#860000] dark:text-red-300 mb-0.5">{era}</div>
              {PERSONS.filter(p => p.era === era).map(p => {
                const active = selected === p.name;
                return (
                  <button
                    key={p.id}
                    onClick={() => onSelect(active ? null : p.name)}
                    className={`w-full flex items-center h-6 rounded transition-colors ${active ? 'bg-blue-50 dark:bg-blue-950/40' : 'hover:bg-amber-50 dark:hover:bg-amber-950/20'}`}
                    title={`${p.name} : an ${p.born} – ${p.died} (${p.died - p.born} ans) — ${p.refLabel}`}
                  >
                    <span className={`w-36 shrink-0 pr-2 text-right text-[12px] truncate ${active ? 'font-bold text-blue-800 dark:text-blue-300' : ''}`}>{p.name}</span>
                    <span className="relative flex-1 h-full">
                      <span
                        className={`absolute top-1.5 h-3 rounded-full ${p.source === 'tradition' ? 'bg-amber-500/60' : 'bg-blue-600/70 dark:bg-blue-400/70'} ${active ? 'ring-2 ring-blue-500' : ''}`}
                        style={{ left: pct(p.born), width: `max(4px, ${((p.died - p.born) / TIMELINE_END) * 100}%)` }}
                      />
                    </span>
                  </button>
                );
              })}
            </div>
          ))}
        </div>
      </div>
      <p className="mt-3 text-[12px] text-muted-foreground">
        <span className="inline-block w-3 h-2 rounded-full bg-blue-600/70 align-middle mr-1" />années tirées des généalogies bibliques (Genèse 5, 11, 21-50) ;
        <span className="inline-block w-3 h-2 rounded-full bg-amber-500/60 align-middle mx-1" />chronologie juive traditionnelle (Seder Olam), qui diffère de celle des historiens.
        Nous sommes en l’an {currentYear}. Un clic sur un nom affiche le personnage et ses événements datés dans le calendrier.
      </p>
    </section>
  );
};

const CalendarPage: React.FC = () => {
  const todayDate = useMemo(today, []);
  const todayHebrew = useMemo(() => toHebrew(todayDate), [todayDate]);
  // Mois affiché : année hébraïque et rang du mois dans l'année civile (Tichri = 0)
  const [view, setView] = useState(() => {
    const y = hebrewYear(todayHebrew.year);
    return { year: todayHebrew.year, month: Math.max(0, y.months.findIndex(m => m.info.key === todayHebrew.month)) };
  });
  const [selected, setSelected] = useState<Date>(todayDate);
  const [converterValue, setConverterValue] = useState(() => dateKey(todayDate));

  const year = useMemo(() => hebrewYear(view.year), [view.year]);
  const feastDays = useMemo(() => feastDaysOf(view.year), [view.year]);
  const eventDays = useMemo(() => datedEventsOf(view.year), [view.year]);
  // Personnage choisi dans la frise : ses événements datés sont mis en avant
  const [personFilter, setPersonFilter] = useState<string | null>(null);
  const month = year.months[Math.min(view.month, year.months.length - 1)];

  const moveMonth = (delta: number) => {
    setView(v => {
      const current = hebrewYear(v.year);
      const next = v.month + delta;
      if (next < 0) return { year: v.year - 1, month: hebrewYear(v.year - 1).months.length - 1 };
      if (next >= current.months.length) return { year: v.year + 1, month: 0 };
      return { year: v.year, month: next };
    });
  };
  const goToDate = (date: Date) => {
    const h = toHebrew(date);
    const y = hebrewYear(h.year);
    setView({ year: h.year, month: Math.max(0, y.months.findIndex(m => m.info.key === h.month)) });
    setSelected(date);
  };

  // Grille : cases vides avant le 1er du mois (le dimanche ouvre la semaine)
  const cells: (HebrewDay | null)[] = [...Array(month.days[0].date.getDay()).fill(null), ...month.days];
  while (cells.length % 7) cells.push(null);

  const selectedHebrew = toHebrew(selected);
  const selectedFeasts = feastDays.get(dateKey(selected)) ?? feastDaysOf(selectedHebrew.year).get(dateKey(selected)) ?? [];
  const selectedMonth = monthInfo(selectedHebrew.month);
  const selectedEvents = (selectedHebrew.year === view.year ? eventDays : datedEventsOf(selectedHebrew.year)).get(dateKey(selected)) ?? [];

  // Événements datés de l'année affichée, dans l'ordre de l'année (Tichri en premier)
  const yearEvents = useMemo(() => {
    const list: { date: Date; event: DatedEvent }[] = [];
    eventDays.forEach((events, key) => events.forEach(event => list.push({ date: new Date(`${key}T00:00:00`), event })));
    return list.sort((a, b) => a.date.getTime() - b.date.getTime());
  }, [eventDays]);
  const eventPersons = useMemo(() => Array.from(new Set(DATED_EVENTS.map(e => e.person))), []);

  const converterDate = /^\d{4}-\d{2}-\d{2}$/.test(converterValue)
    ? new Date(Number(converterValue.slice(0, 4)), Number(converterValue.slice(5, 7)) - 1, Number(converterValue.slice(8, 10)))
    : null;
  const converterHebrew = converterDate && !Number.isNaN(converterDate.getTime()) ? toHebrew(converterDate) : null;

  const feasts = feastsOf(view.year);
  const firstDayOf = (feastId: string) => [...feastDays.entries()].find(([, list]) => list.some(f => f.feast.id === feastId && f.dayIndex === 1));
  const leap = isLeapYear(view.year);

  return (
    <div className="min-h-screen bg-background text-foreground">
      <Navbar />

      {/* Barre de contrôle */}
      <div className="sticky top-[40px] z-30 bg-[#B45309] dark:bg-[#292524] text-white">
        <div className="px-[10px] min-h-[30px] py-1 xl:py-0 flex flex-wrap items-center gap-2">
          <CalendarDays className="w-4 h-4 text-amber-200" />
          <h1 className="text-[15px] font-bold mr-2">Calendrier hébreu</h1>
          <button onClick={() => moveMonth(-1)} className="h-[24px] w-[24px] rounded-md flex items-center justify-center bg-white/15 hover:bg-white/25" title="Mois précédent">
            <ChevronLeft className="w-4 h-4" />
          </button>
          <span className="min-w-[9rem] text-center text-[14px] font-bold">{month.info.name} {view.year}</span>
          <button onClick={() => moveMonth(1)} className="h-[24px] w-[24px] rounded-md flex items-center justify-center bg-white/15 hover:bg-white/25" title="Mois suivant">
            <ChevronRight className="w-4 h-4" />
          </button>
          <button onClick={() => goToDate(todayDate)} className="h-[24px] px-2 rounded-md bg-white/15 hover:bg-white/25 text-[12px] font-semibold">
            Aujourd’hui
          </button>
          <div className="flex items-center gap-1 ml-auto text-[12px]">
            <button onClick={() => setView(v => ({ year: v.year - 1, month: 0 }))} className="h-[24px] px-2 rounded-md bg-white/10 hover:bg-white/20" title="Année précédente">
              ‹ {view.year - 1}
            </button>
            <button onClick={() => setView(v => ({ year: v.year + 1, month: 0 }))} className="h-[24px] px-2 rounded-md bg-white/10 hover:bg-white/20" title="Année suivante">
              {view.year + 1} ›
            </button>
          </div>
        </div>
      </div>

      <main className="px-[10px] py-4 grid gap-4 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="space-y-4 min-w-0">
          {/* Aujourd'hui */}
          <section className="rounded-xl overflow-hidden shadow-md bg-gradient-to-br from-[#451A03] via-[#78350F] to-[#B45309] dark:from-[#1C1917] dark:via-[#292524] dark:to-[#44403C] text-amber-50 px-5 sm:px-8 py-5 flex flex-wrap items-center gap-x-8 gap-y-3">
            <div>
              <div className="text-[11px] uppercase tracking-[0.2em] text-amber-200/90">Aujourd’hui</div>
              <div className="font-cambria text-[30px] font-bold leading-tight">
                {todayHebrew.day} {monthInfo(todayHebrew.month).name} {todayHebrew.year}
              </div>
              <div className="text-[13px] text-amber-100/90 first-letter:uppercase">{longDate.format(todayDate)}</div>
            </div>
            <div dir="rtl" lang="he" className="font-hebrew text-[30px] leading-tight text-amber-100">{toHebrewLetters(todayDate)}</div>
            <div className="ml-auto text-[12px] text-amber-100/90 space-y-0.5">
              <div>Année du monde <strong>{todayHebrew.year}</strong> · {isLeapYear(todayHebrew.year) ? '13 mois' : '12 mois'} · {hebrewYear(todayHebrew.year).length} jours</div>
              <div>{cycleYear(todayHebrew.year)}<sup>e</sup> année du cycle de 19 ans</div>
            </div>
          </section>

          {/* Mois en grille */}
          <section className="rounded-xl border border-border bg-card px-3 sm:px-5 py-4">
            <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 mb-3">
              <h2 className="font-copperplate font-bold text-[18px] tracking-wide text-[#860000] dark:text-red-300">
                {month.info.name} {view.year}
              </h2>
              <span dir="rtl" lang="he" className="font-hebrew text-[20px] text-amber-800 dark:text-amber-300">{month.info.hebrew}</span>
              {month.info.biblical && <span className="text-[12px] text-muted-foreground italic">nom biblique : {month.info.biblical}</span>}
              <span className="ml-auto text-[12px] text-muted-foreground">
                {month.days.length} jours · du {dayMonthYear.format(month.days[0].date)} au {dayMonthYear.format(month.days[month.days.length - 1].date)}
              </span>
            </div>
            <div className="grid grid-cols-7 gap-1">
              {WEEKDAYS.map((w, i) => (
                <div key={w} className={`text-center text-[11px] font-bold uppercase tracking-wider py-1 ${i === 6 ? 'text-[#860000] dark:text-red-300' : 'text-muted-foreground'}`}>{w}</div>
              ))}
              {cells.map((cell, i) => {
                if (!cell) return <div key={`vide-${i}`} />;
                const key = dateKey(cell.date);
                const dayFeasts = feastDays.get(key) ?? [];
                const dayEvents = eventDays.get(key) ?? [];
                const highlighted = personFilter !== null && dayEvents.some(e => e.person === personFilter);
                const isToday = key === dateKey(todayDate);
                const isSelected = key === dateKey(selected);
                const isShabbat = cell.date.getDay() === 6;
                const newMoon = cell.hebrew.day === 1 || cell.hebrew.day === 30;
                return (
                  <button
                    key={key}
                    onClick={() => setSelected(cell.date)}
                    className={`min-h-[4.5rem] sm:min-h-[5.5rem] rounded-lg border p-1.5 text-left flex flex-col transition-colors ${
                      isSelected ? 'border-amber-500 ring-2 ring-amber-400/60' : highlighted ? 'border-blue-500 ring-2 ring-blue-400/60' : 'border-border hover:border-amber-400'
                    } ${dayFeasts.length ? 'bg-amber-50 dark:bg-amber-950/40' : isShabbat ? 'bg-red-50/60 dark:bg-red-950/20' : 'bg-background'}`}
                    title={`${cell.hebrew.day} ${month.info.name} ${cell.hebrew.year} — ${longDate.format(cell.date)}`}
                  >
                    <span className="flex items-baseline justify-between gap-1">
                      <span className={`text-[18px] font-bold leading-none tabular-nums ${isToday ? 'rounded-full bg-[#B45309] text-white px-1.5 py-0.5' : ''}`}>
                        {cell.hebrew.day}
                      </span>
                      <span dir="rtl" lang="he" className="font-hebrew text-[13px] text-muted-foreground">{gematria(cell.hebrew.day)}</span>
                    </span>
                    <span className="text-[11px] text-muted-foreground mt-0.5">{shortDate.format(cell.date)}</span>
                    <span className="mt-auto space-y-0.5">
                      {newMoon && <span className="flex items-center gap-0.5 text-[10px] text-blue-700 dark:text-blue-300"><Moon className="w-2.5 h-2.5" />Nouvelle lune</span>}
                      {dayFeasts.map(f => (
                        <span key={f.feast.id} className="block text-[10px] sm:text-[11px] leading-tight font-semibold text-[#860000] dark:text-red-300 truncate">
                          {f.feast.hebrewName.split(' · ')[0]}{f.total > 1 ? ` (${f.dayIndex}/${f.total})` : ''}
                        </span>
                      ))}
                      {/* Personnages : événements datés ce jour-là (au plus deux noms, puis « +n ») */}
                      {dayEvents.length > 0 && (
                        <span className="flex items-center gap-0.5 text-[10px] sm:text-[11px] leading-tight font-semibold text-blue-700 dark:text-blue-300 truncate">
                          <Users className="w-2.5 h-2.5 shrink-0" />
                          <span className="truncate">
                            {Array.from(new Set(dayEvents.map(e => e.person))).slice(0, 2).join(', ')}
                            {new Set(dayEvents.map(e => e.person)).size > 2 ? ` +${new Set(dayEvents.map(e => e.person)).size - 2}` : ''}
                          </span>
                        </span>
                      )}
                    </span>
                  </button>
                );
              })}
            </div>
            <p className="mt-3 text-[12px] text-muted-foreground">
              Le jour hébreu commence la veille au coucher du soleil (Genèse 1:5 : « il y eut un soir, et il y eut un matin ») :
              une fête datée du 14 Nisan commence le soir du 13.
            </p>
          </section>

          {/* Mois de l'année */}
          <section className="rounded-xl border border-border bg-card px-5 py-4">
            <SectionTitle icon={<CalendarDays className="w-4 h-4" />}>
              Mois de l’année {view.year} ({leap ? '13 mois, année embolismique' : '12 mois'} · {year.length} jours)
            </SectionTitle>
            <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
              {year.months.map((m, i) => {
                // Rang dans l'année religieuse, qui commence en Nisan (Exode 12:2)
                const nisan = year.months.findIndex(x => x.info.key === 'Nisan');
                const religious = ((i - nisan + year.months.length) % year.months.length) + 1;
                return (
                  <button
                    key={m.info.key}
                    onClick={() => setView({ year: view.year, month: i })}
                    className={`flex items-center gap-3 rounded-lg border px-3 py-2 text-left transition-colors ${
                      i === view.month ? 'border-amber-500 bg-amber-50 dark:bg-amber-950/40' : 'border-border hover:border-amber-400'
                    }`}
                  >
                    <span className="w-6 text-center text-[12px] font-bold text-amber-700 dark:text-amber-400" title="Rang dans l’année religieuse (Nisan = 1)">{religious}</span>
                    <span className="min-w-0 flex-1">
                      <span className="block font-bold text-[14px]">
                        {m.info.name}{m.info.biblical ? <span className="font-normal italic text-muted-foreground"> ({m.info.biblical})</span> : null}
                      </span>
                      <span className="block text-[11px] text-muted-foreground">{m.days.length} jours · dès le {dayMonthYear.format(m.days[0].date)}</span>
                    </span>
                    <span dir="rtl" lang="he" className="font-hebrew text-[16px] text-amber-800 dark:text-amber-300">{m.info.hebrew}</span>
                  </button>
                );
              })}
            </div>
          </section>
          {/* Événements datés de l'année affichée */}
          <section className="rounded-xl border border-border bg-card px-5 py-4">
            <SectionTitle icon={<ScrollText className="w-4 h-4" />}>
              Événements datés par la Bible, aux dates de l’année {view.year}
            </SectionTitle>
            <div className="flex flex-wrap gap-1.5 mb-3">
              <button
                onClick={() => setPersonFilter(null)}
                className={`h-7 px-2.5 rounded-full border text-[12px] font-semibold ${personFilter === null ? 'border-blue-500 bg-blue-50 dark:bg-blue-950/40 text-blue-800 dark:text-blue-300' : 'border-border hover:border-blue-400'}`}
              >
                Tous
              </button>
              {eventPersons.map(p => (
                <button
                  key={p}
                  onClick={() => setPersonFilter(prev => (prev === p ? null : p))}
                  className={`h-7 px-2.5 rounded-full border text-[12px] font-semibold ${personFilter === p ? 'border-blue-500 bg-blue-50 dark:bg-blue-950/40 text-blue-800 dark:text-blue-300' : 'border-border hover:border-blue-400'}`}
                >
                  {p}
                </button>
              ))}
            </div>
            <ul className="divide-y divide-border">
              {yearEvents.filter(({ event }) => personFilter === null || event.person === personFilter).map(({ date, event }) => {
                const h = toHebrew(date);
                return (
                  <li key={event.id} className="py-1.5 flex items-start gap-3">
                    <button
                      onClick={() => goToDate(date)}
                      className="w-28 shrink-0 text-left text-[12px] leading-tight hover:underline"
                      title="Afficher ce jour dans le calendrier"
                    >
                      <span className="block font-bold text-[#860000] dark:text-red-300">{h.day} {monthInfo(h.month).name}</span>
                      <span className="block text-muted-foreground">{dayMonthYear.format(date)}</span>
                    </button>
                    <span className="min-w-0 flex-1 text-[13px]">
                      <span className="font-bold text-blue-800 dark:text-blue-300">{event.person}</span> — {event.title}
                      {event.source === 'tradition' && <span className="ml-1 text-[10px] uppercase tracking-wider text-muted-foreground">(tradition)</span>}
                    </span>
                    <Link to={`/bible?ref=${event.ref}`} className="shrink-0 text-[12px] font-semibold text-amber-700 dark:text-amber-400 hover:underline">
                      {event.refLabel}
                    </Link>
                  </li>
                );
              })}
            </ul>
            <p className="mt-2 text-[12px] text-muted-foreground">
              Mois comptés depuis Nisan, le premier mois (Exode 12:2) ; une année de 13 mois, un événement d’Adar est placé en Adar II.
            </p>
          </section>

          {/* Frise des personnages, en années du monde */}
          <PersonsTimeline currentYear={todayHebrew.year} selected={personFilter} onSelect={setPersonFilter} />
        </div>

        {/* Colonne de droite */}
        <aside className="space-y-4">
          {/* Jour sélectionné */}
          <section className="rounded-xl border border-border bg-card px-5 py-4">
            <SectionTitle icon={<Sparkles className="w-4 h-4" />}>Jour sélectionné</SectionTitle>
            <div className="font-cambria text-[22px] font-bold">{selectedHebrew.day} {selectedMonth.name} {selectedHebrew.year}</div>
            <div dir="rtl" lang="he" className="font-hebrew text-[22px] text-amber-800 dark:text-amber-300">{toHebrewLetters(selected)}</div>
            <div className="text-[13px] text-muted-foreground first-letter:uppercase">{longDate.format(selected)}</div>
            {selected.getDay() === 6 && <div className="mt-2 text-[13px] font-semibold text-[#860000] dark:text-red-300">Chabbat (Exode 20:8-11)</div>}
            {selectedFeasts.map(f => (
              <div key={f.feast.id} className="mt-3 rounded-lg border border-amber-300/60 bg-amber-50 dark:bg-amber-950/30 px-3 py-2">
                <div className="font-bold text-[14px] text-[#860000] dark:text-red-300">
                  {f.feast.name}{f.total > 1 ? ` — jour ${f.dayIndex} sur ${f.total}` : ''}
                </div>
                <div className="text-[12px] italic text-muted-foreground">{f.feast.hebrewName}</div>
                <div className="text-[13px] mt-1">{f.feast.description}</div>
                <Link to={`/bible?ref=${f.feast.ref}`} className="inline-flex items-center gap-1 mt-1 text-[13px] font-semibold text-amber-700 dark:text-amber-400 hover:underline">
                  <BookOpen className="w-3.5 h-3.5" /> {f.feast.refLabel}
                </Link>
              </div>
            ))}
            {selectedEvents.map(e => (
              <div key={e.id} className="mt-3 rounded-lg border border-blue-300/60 bg-blue-50 dark:bg-blue-950/30 px-3 py-2">
                <div className="flex items-center gap-1.5 font-bold text-[14px] text-blue-800 dark:text-blue-300">
                  <Users className="w-3.5 h-3.5" /> {e.person}
                  {e.source === 'tradition' && <span className="ml-auto text-[10px] uppercase tracking-wider font-normal text-muted-foreground">tradition</span>}
                </div>
                <div className="text-[13px] mt-0.5">{e.title}</div>
                <Link to={`/bible?ref=${e.ref}`} className="inline-flex items-center gap-1 mt-1 text-[13px] font-semibold text-amber-700 dark:text-amber-400 hover:underline">
                  <BookOpen className="w-3.5 h-3.5" /> {e.refLabel}
                </Link>
              </div>
            ))}
          </section>

          {/* Fêtes de l'année */}
          <section className="rounded-xl border border-border bg-card px-5 py-4">
            <SectionTitle icon={<Sparkles className="w-4 h-4" />}>Fêtes de l’année {view.year}</SectionTitle>
            <ul className="space-y-2">
              {feasts.map(f => {
                const first = firstDayOf(f.id);
                const start = first ? new Date(`${first[0]}T00:00:00`) : null;
                const end = start ? addDays(start, f.lastDay - f.firstDay) : null;
                return (
                  <li key={f.id}>
                    <button
                      onClick={() => start && goToDate(start)}
                      className="w-full text-left rounded-lg px-2 py-1.5 -mx-2 hover:bg-amber-50 dark:hover:bg-amber-950/30 transition-colors"
                    >
                      <span className="flex items-baseline justify-between gap-2">
                        <span className="font-bold text-[14px] text-[#860000] dark:text-red-300">{f.name}</span>
                        {!f.biblical && <span className="text-[10px] uppercase tracking-wider text-muted-foreground">tradition</span>}
                      </span>
                      <span className="block text-[12px] text-muted-foreground">
                        {f.firstDay}{f.lastDay > f.firstDay && f.lastDay <= 30 ? `–${f.lastDay}` : ''} {monthInfo(f.month).name}
                        {f.lastDay > 30 ? ` (8 jours)` : ''} · {f.refLabel}
                      </span>
                      {start && (
                        <span className="block text-[12px] first-letter:uppercase">
                          {longDate.format(start)}{end && end > start ? ` → ${dayMonthYear.format(end)}` : ''}
                        </span>
                      )}
                    </button>
                  </li>
                );
              })}
            </ul>
          </section>

          {/* Conversion */}
          <section className="rounded-xl border border-border bg-card px-5 py-4">
            <SectionTitle icon={<ArrowRightLeft className="w-4 h-4" />}>Convertir une date</SectionTitle>
            <input
              type="date"
              value={converterValue}
              onChange={e => setConverterValue(e.target.value)}
              className="w-full h-9 rounded-md border border-border bg-background px-2 text-[14px]"
            />
            {converterHebrew && converterDate && (
              <div className="mt-3">
                <div className="font-cambria text-[18px] font-bold">{converterHebrew.day} {monthInfo(converterHebrew.month).name} {converterHebrew.year}</div>
                <div dir="rtl" lang="he" className="font-hebrew text-[18px] text-amber-800 dark:text-amber-300">{toHebrewLetters(converterDate)}</div>
                <button onClick={() => goToDate(converterDate)} className="mt-2 text-[13px] font-semibold text-amber-700 dark:text-amber-400 hover:underline">
                  Afficher ce jour dans le calendrier
                </button>
              </div>
            )}
          </section>
        </aside>
      </main>
    </div>
  );
};

export default CalendarPage;
