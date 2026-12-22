/** The proof's report, in plain Italian: it is read by the coordinator and by the developer. */
const MB = 1024 * 1024;
/** Above this, on disk, the plan goes back to the developer. */
const DISK_LIMIT = 150 * MB;
const mb = (bytes) => (bytes / MB).toFixed(bytes < MB ? 2 : 1).replace('.', ',');
const list = (lines, none) => (lines.length === 0 ? [`- ${none}`] : lines.map((line) => `- ${line}`));

/** The two answers whose bars stay still while the days move (plan §3.4, rule 7). */
const KNOWN_WRONG = [
    {path: 'coupon_calendar.months[]', where: 'Panoramica, barre mensili del calendario delle cedole'},
    {path: 'calendar_years[]', where: 'Rischio, barre per anno del confronto con gli indici'},
];
const isKnown = ({path}) => KNOWN_WRONG.some((known) => path.includes(known.path));
const MARK = {true: 'sì', false: '**no**', known: '**no, già noto**'};

/** Each check with `true`, `false`, or `known`: wrong as the plan already says, so it does not fail the run. */
export function verdict({recording, weights, visits, apiCalls}) {
    const sum = (name) => visits.reduce((total, visit) => total + visit[name].length, 0);
    const {checks: notes} = recording;
    const checks = [
        ['La Dashboard si apre senza backend, senza domande rimaste senza risposta', sum('unknown') === 0 && visits.every((visit) => visit.answered > 0)],
        ['Nessuna chiamata a /api/ sul server statico', apiCalls.length === 0],
        ['Nessuna richiesta verso altri siti', sum('external') === 0],
        ['Nessun errore nella console durante la riproduzione', sum('consoleErrors') === 0],
        ['Ogni scheda si apre in ogni visita', sum('problems') === 0],
        ['Le due cifre principali sono uguali al vivo, in ogni visita e in ogni scheda', sum('figureDifferences') === 0],
        ['Nel giorno della registrazione il testo è uguale al vivo', visits.every((visit) => Object.keys(visit.textDifferences).length === 0)],
        ['Ogni risposta ritagliata è uguale a quella avuta dalla pagina', notes.mismatches.length === 0 && Object.keys(notes.compared).length > 0],
        ['Il confronto dei dati comprende il riepilogo per broker', Object.values(notes.compared).some((row) => row.byBroker > 0)],
        ['Nel giorno della registrazione nessuna data ha uno scarto e nessuna risposta serve due domande diverse', notes.drifts.length === 0 && notes.joined.length === 0 && visits.every((visit) => visit.days !== 0 || visit.drifts.length === 0)],
        ['Nessun mese o anno scritto come numero, oltre ai due casi noti', notes.numericCalendar.every(isKnown)],
        ['Negli altri giorni ogni barra segue le date: non le barre mensili delle cedole né quelle per anno', 'known'],
    ];
    if (weights) checks.push([`Il peso su disco resta sotto ${DISK_LIMIT / MB} MB`, weights.total.raw <= DISK_LIMIT]);
    return checks;
}

export function writeReport(proof) {
    const {recording, weights, visits, apiCalls, photos, took, head} = proof;
    const lines = [`# SD-0, prova della Dashboard registrata`, '', `Registrazione del ${recording.recordedOn}, codice ${head}, durata ${Math.round(took / 60)} minuti.`, ''];
    if (weights && weights.total.raw > DISK_LIMIT) lines.push(`**Attenzione: il totale è ${mb(weights.total.raw)} MB su disco, sopra il limite di 150 MB. La scelta torna allo sviluppatore.**`, '');
    lines.push('## Esito', '', '| Controllo | Esito |', '|---|---|', ...verdict(proof).map(([name, ok]) => `| ${name} | ${MARK[ok]} |`), '');

    if (weights) {
        const row = (name, size) => `| ${name} | ${size.files} | ${mb(size.raw)} | ${mb(size.gzip)} |`;
        lines.push(`## Pesi misurati`, '', `Sei periodi, ${weights.brokers} broker presi insieme e uno per uno, ${weights.assets} asset, ${weights.pairs} coppie di valute.`, '', '| Che cosa | File | MB su disco | MB compressi |', '|---|---|---|---|');
        lines.push(...Object.entries(weights.rows).map(([name, size]) => row(size.twins > 0 ? `${name} (${size.twins} risposte uguali ad altre, non contate)` : name, size)));
        lines.push(row('**Risposte registrate**', weights.answersTotal), row('Applicazione (build di prova, senza mappe: più pesante di quella pubblicata)', weights.app), row('**Totale**', weights.total), '');
        lines.push(
            `Finestra del rendimento mobile, in giorni: ${Object.entries(weights.windows)
                .map(([period, days]) => `${period} ${days}`)
                .join(', ')}.`,
            '',
        );
        lines.push(
            'Broker filtrato sulla Dashboard e pagina del broker, stessa risposta?',
            '',
            ...list(
                Object.entries(weights.wholeEqualsShare).map(([name, equal]) => `${name}: ${equal.text ? 'sì' : equal.numbers ? 'stessi numeri, scritti in un altro modo' : 'no'}`),
                'nessun broker misurato',
            ),
            '',
        );
        lines.push('Domande rifiutate dal backend durante la pesata:', '', ...list([...new Set(weights.failures)], 'nessuna'), '');
    }

    lines.push('## Richieste della pagina', '', 'Quante ne parte a ogni passo, ripetizioni comprese.', '');
    const columns = [...new Set(recording.requests.map((one) => `${one.viewport} ${one.period}`))];
    const steps = [...new Set(recording.requests.map((one) => one.step))];
    const count = (step, column) => recording.requests.filter((one) => (step === null || one.step === step) && `${one.viewport} ${one.period}` === column).length;
    lines.push(`| Passo | ${columns.join(' | ')} |`, `|---|${columns.map(() => '---').join('|')}|`, ...steps.map((step) => `| ${step} | ${columns.map((column) => count(step, column)).join(' | ')} |`), `| **Totale** | ${columns.map((column) => count(null, column)).join(' | ')} |`, '');
    lines.push(`Domande diverse registrate: ${Object.keys(recording.answers).length}.`, '');

    lines.push('## Barre che si sanno sbagliate', '', 'Portano mese e anno come numeri: quando i giorni si spostano, loro restano ferme e le somme non tornano più.', '');
    const {numericCalendar} = recording.checks;
    for (const known of KNOWN_WRONG) {
        const met = numericCalendar.filter(({path}) => path.includes(known.path));
        lines.push(`- **${known.where}** (\`${known.path}\`): ${met.length === 0 ? 'nota dal piano, mai arrivata in questa registrazione' : `presente, ${met.reduce((sum, one) => sum + one.count, 0)} numeri che restano fermi`}.`);
    }
    lines.push('', 'Altri mesi o anni scritti come numeri:', '', ...list([...new Set(numericCalendar.filter((one) => !isKnown(one)).map((one) => `${one.question}: \`${one.path}\``))], 'nessuno'), '');

    lines.push(
        '## Confronto dei dati, campo per campo',
        '',
        'Che cosa darebbe la demo contro che cosa ha ricevuto la pagina dal vivo. Sono esclusi l’ora del calcolo (`computed_at`, e `as_of` della sola domanda `POST /api/v1/assets/profile/query`), le ultime cifre e quattro contatori degli indicatori, e quanti giorni mancano a una coppia di valute senza tassi: l’elenco è in `scripts/demo/compare.mjs`.',
        '',
        '| Domanda | Risposte | Valori letti | Con riepilogo per broker | Diverse | Stessa domanda con altri punti |',
        '|---|---|---|---|---|---|',
    );
    lines.push(...Object.entries(recording.checks.compared).map(([route, row]) => `| ${route} | ${row.answers} | ${row.values} | ${row.byBroker} | ${row.different} | ${row.otherPoints} |`), '', 'L’app non chiede mai il riepilogo per broker: lo chiede il controllo, una volta per periodo.', '');
    lines.push('Scarti di data nel giorno della registrazione:', '', ...list(recording.checks.drifts, 'nessuno'), '', 'Domande diverse finite sotto la stessa risposta:', '', ...list(recording.checks.joined, 'nessuna'), '');

    lines.push('## Visite alla demo', '');
    for (const visit of visits) {
        lines.push(`### ${visit.days} giorni dopo, ${visit.viewport}, ${visit.period}`, '', `Date spostate di ${visit.shift.shiftDays} giorni, orologio indietro di ${visit.shift.clockLagDays}, «oggi» è il ${visit.shift.today}. Risposte date: ${visit.answered}.`, '');
        const notes = [
            ...visit.unknown.map((key) => `domanda non registrata: \`${key.slice(0, 400)}\``),
            ...visit.drifts.map((one) => `inizio del periodo con uno scarto: ${one}`),
            ...visit.refused.map((one) => `comando rifiutato: ${one}`),
            ...visit.external.map((one) => `verso l'esterno: ${one}`),
            ...visit.consoleErrors.map((one) => `console: ${one}`),
            ...visit.problems.map((one) => `problema: ${one}`),
            ...visit.figureDifferences.map((one) => `cifra diversa: ${one}`),
            ...Object.entries(visit.textDifferences).map(([step, found]) => `testo diverso in ${step}: ${found.join('; ')}`),
        ];
        lines.push(...list(notes, 'nulla da segnalare'), '');
    }
    lines.push('Chiamate arrivate al server statico sotto /api/:', '', ...list([...new Set(apiCalls)], 'nessuna'), '');

    const {checks} = recording;
    lines.push('## Note della registrazione', '');
    for (const [title, found] of [
        ['Ritagli diversi dalla risposta avuta dalla pagina', checks.mismatches.map((one) => `${one.step}, ${one.method} ${one.url}: ${one.found.slice(0, 5).join('; ')}`)],
        ['Risposte di errore del backend dal vivo', checks.refusedLive],
        ['Comandi che la pagina manda da sola', checks.writes],
        ['Date dentro una frase, che non si spostano', checks.datesInsideText],
        ['Richieste verso altri siti, fermate', checks.external],
        ['Richieste ai fornitori di prezzi, fermate', checks.providerCalls],
        ['Errori della console dal vivo', checks.consoleErrors],
        ['Problemi del percorso dal vivo', checks.problems],
    ])
        lines.push(`${title}:`, '', ...list([...new Set(found)].slice(0, 30), 'nessuno'), '');

    if (photos) {
        lines.push('## Foto per S6', '', 'La pagina `photos/index.html` le mostra affiancate.', '', ...photos.map((one) => `- ${one.title}, ${one.viewport}, ${one.tab}: \`photos/${one.file}\``), '');
        for (const one of photos.filter((photo) => photo.notes)) lines.push(...[...one.notes.unanswered.map((note) => `senza risposta: ${note}`), ...one.notes.problems, ...one.notes.errors.map((note) => `console: ${note}`)].map((note) => `- ${one.title}, ${one.viewport}: ${note}`));
    }
    return `${lines.join('\n')}\n`;
}
