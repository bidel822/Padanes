// ============================================================
//  VILLA ANGELI: sopravvissuti con cui parlare, botteghe e scelta delle armi
//  (caricato dopo game.js: aggiunge metodi a G)
// ============================================================

// come si è stati contagiati l'ultima volta: nome del colpevole leggibile
const COLPI = { fish: 'un pesce in faccia', carp: 'una carpa volante', fishrain: 'la pioggia di pesci', lenza: 'una lenza da pesca', puddle: 'una pozzanghera infetta',
  cotechino: 'un cotechino', nail: 'un chiodo', bullet: 'un proiettile', acid: 'uno sputo acido', stone: 'un sasso', note: 'una nota stonata' };

const SUPER_DESC = {
  badile: 'Il badile spacca la terra: una fila di eruzioni travolge tutto ciò che sta davanti.',
  forcone: 'Una carica in avanti che infilza e trascina chi incontra.',
  falce: 'Un vortice di fendenti che miete tutto intorno.',
  mestolo: 'Una pioggia di polenta bollente dal cielo, a ondate.',
  motosega: 'Pochi secondi di furia: tagli continui e velocità aumentata.',
  remo: 'Un’onda del Po che spazza la stanza e respinge tutti.',
  mannaia: 'Mannaie che piovono dall’alto su ogni nemico vicino.',
  spino: 'Un’esplosione di cagliata che rallenta e ferisce tutti intorno.',
  fisarmonica: 'Un liscio travolgente: onde sonore a cerchio che spingono via la folla.',
};

// consigli per ogni zona (li danno i sopravvissuti, ognuno a modo suo)
const CONSIGLI = {
  resid: ['Nei Quartieri i cani zombi caricano in linea retta: fai un passo di lato e colpiscili mentre frenano.',
    'Il Super-Poliziotto chiama i rinforzi: tieni pulita la stanza dai pesci piccoli prima di concentrarti su di lui.'],
  piazza: ['In Piazza i piccioni arrivano dall’alto: un’arma a distanza li tira giù prima che ti becchino.',
    'L’Umarell lancia sassi e cemento: muoviti sempre, la sua mira è lenta quanto il suo cantiere.'],
  florida: ['Al Parco Florida i palloncini scoppiano quando muoiono: colpiscili da lontano.',
    'I Bimbi della Giostra girano in cerchio: aspetta che passino e colpisci il perno centrale.'],
  sanlorenzo: ['Al Lago di San Lorenzo i pescatori ti agganciano con la lenza: quando vedi il filo, schiva di lato.',
    'Il Pescatorone fa piovere pesci: guarda le ombre a terra e non restarci sotto.'],
  caseificio: ['Al Caseificio le forme rotolano dritte: un passo di lato e passano oltre.',
    'Il Casaro ti scaglia le forme addosso: rompi le caldaie di rame vicine, a volte nascondono cure.'],
  super: ['Ai Supermercati i carrelli posseduti corrono veloci ma girano male: fatti inseguire e scarta all’ultimo.',
    'La Cassiera spara scontrini a ventaglio: avvicinati nelle pause tra una raffica e l’altra.'],
  piscina: ['In Piscina non stare vicino al bordo: i tuffatori saltano fuori dall’acqua.',
    'Il Bagnino Polpo usa i tentacoli: tagliali uno per volta, poi colpisci la testa.'],
  sagra: ['Alla Sagra i ballerini girano in coppia: separali e finiscili uno alla volta.',
    'Il Re del Liscio va a tempo di musica: schiva sul battere e colpisci sul levare.'],
  comune: ['In Municipio i faldoni ti seppelliscono di carte: tieni libero un corridoio per scappare.',
    'Il Sindaco ha l’antidoto: non farti chiudere negli angoli, la sua ultima fase è la più cattiva.'],
  porcilaia: ['Nella Porcilaia segreta i porcellini arrivano a frotte: un’arma ad area è oro.',
    'Il Verro Zero carica come un trattore: schiva all’ultimo e colpiscilo mentre si rialza.'],
};

// notizie dal mondo di gioco: [boss, prima della vittoria, dopo la vittoria]
const NOTIZIE_BOSS = [
  ['poliziotto', 'In Via dei Giardini il Super-Poliziotto fa ancora le multe ai morti viventi. E anche ai vivi.', 'Da quando hai steso il Super-Poliziotto, in Via dei Giardini qualcuno porta di nuovo fuori il cane.'],
  ['umarell', 'L’Umarell controlla il cantiere della Piazza da tre settimane. Non ha mai battuto ciglio.', 'Il cantiere della Piazza è fermo: senza l’Umarell nessuno sa più come si fa il cemento.'],
  ['giostra', 'La giostra del Parco Florida gira da sola anche di notte. Si sentono le risate fino a qui.', 'La giostra del Florida si è fermata. Che silenzio, dopo tanto tempo.'],
  ['pescatorone', 'Dicono che al Lago di San Lorenzo il Pescatorone abbia pescato una carpa da quaranta chili. Infetta.', 'Al Lago di San Lorenzo hanno ritrovato la canna del Pescatorone: la tiene Ivano come trofeo.'],
  ['casaro', 'Dal Caseificio Sociale esce un odore di siero che si sente fino a Gonzaga.', 'Il Caseificio è di nuovo nostro: Aldo dice che fra ventiquattro mesi avremo un Parmigiano della vittoria.'],
  ['cassiera', 'Alla Coop la cassa 4 continua a fare bip. Nessuno ha il coraggio di andare a vedere.', 'La cassa 4 della Coop finalmente tace. Si possono riprendere i biscotti.'],
  ['polpo', 'In Piscina Comunale qualcosa con otto braccia fa il bagnino. Vietato correre.', 'La Piscina è libera: Suor Gina vuole benedire l’acqua prima che qualcuno ci rientri.'],
  ['liscio', 'Alla Sagra l’orchestra suona da giorni senza fermarsi. I ballerini non si stancano mai.', 'Alla Sagra hanno spento gli amplificatori. Wanda dice che le manca un po’ il liscio.'],
  ['sindaco', 'Il Sindaco si è chiuso in Municipio con l’ultimo antidoto. Non risponde al telefono.', 'Con l’antidoto la Dottoressa Dora ha già guarito tre persone. Pegognaga respira.'],
];

// i sopravvissuti di Villa Angeli
const SOPRAVVISSUTI = {
  ines: {
    name: 'Nonna Ines', color: '#8a4a6a', scarf: '#ff6b8b', seed: 1, face: 0.3,
    saluto: ['Vieni qui, fatti guardare. Sei sciupato!', 'Ho appena tirato fuori i tortelli. Siediti un attimo.'],
    lore: [
      'Pegognaga era un paese tranquillo: campi, nebbia, la Sagra d’estate e la fiera di San Lorenzo. Il peggio che succedeva era la grandine sul granoturco.',
      'Questa è Villa Angeli. Era la casa dei conti Angeli, poi una colonia estiva per i bambini. Adesso è l’ultimo posto sicuro della Bassa.',
      'Il contagio è cominciato in primavera. Prima i maiali, poi i cani, poi la gente. Ci si ammalava e il giorno dopo si camminava ancora... ma non eri più tu.',
      'Mio marito Gino diceva sempre che la nebbia della Bassa nasconde tutto. Aveva ragione: per settimane nessuno si è accorto di niente.',
      'Con i Bèsi che porti a casa mi prendo la farina e le uova. E per te preparo qualcosa che dura: tortelli che ti tengono su per sempre!',
    ],
    morte: ['{by}, dici? Ma santo cielo! Domani ti metto due fette di salame in più nella tasca.', 'Ti ha preso {by} in {zona}... Ascolta la nonna: mangia, riposa e ritorna più forte.', 'Ho saputo di {by}. Non piangere, che i tortelli si raffreddano.'],
  },
  tullio: {
    name: 'Tullio il Meccanico', color: '#4a5a6a', scarf: '#ff9a2a', seed: 2, face: 0,
    saluto: ['Ehi! Vuoi dare un’occhiata all’armeria? Ho affilato tutto.', 'Con due fascette e un po’ di nastro americano si aggiusta tutto.'],
    lore: [
      'La mia officina era in via Roma. Quando è scoppiato il casino ho caricato gli attrezzi sul furgone e sono venuto qui. Il badile del nonno è stato la prima arma.',
      'Le maschere le ho fatte io con i filtri della verniciatura e le guarnizioni del trattore. Finché tieni la maschera, il contagio non entra.',
      'Ogni arma che sconfigge un boss la rimetto a posto e la appendo qui. La Mannaia del Norcino, per esempio... la tiene nascosta qualcuno giù in Porcilaia.',
      'La super si carica colpendo: più picchi, più l’arma si scalda. Poi premi il tasto e lasci che faccia il resto.',
    ],
    morte: ['{by}? Si vede che l’arma non era quella giusta. Passa dall’armeria, ti trovo qualcosa di meglio.', 'Ti hanno rimandato indietro da {zona}. Prova a tenere premuto l’attacco: il colpo caricato sfonda anche i più duri.', 'Brutta storia, {by}. La maschera regge? Fammela vedere, che stringo le fascette.'],
  },
  gina: {
    name: 'Suor Gina', color: '#222230', scarf: '#f4f4f4', seed: 3, face: Math.PI,
    saluto: ['Pace e bene, figliolo. Hai pregato stamattina?', 'Il Signore ti protegge. Ma tu schiva lo stesso, eh.'],
    lore: [
      'Il campanile della pieve suona ancora alle sei, anche se il sacrestano non c’è più. Qualcuno dice che è un miracolo. Io dico che è il timer.',
      'Una vecchia storia della Bassa racconta di un verro grande come un vitello che viveva nelle paludi prima della bonifica. Forse non era solo una storia.',
      'Ho visto passare molte persone da questo cancello. Quelle che tornano sono quelle che non si arrendono. Tu torni sempre.',
      'Durante lo scatto sei intoccabile: è come la grazia, arriva nel momento giusto se non la sprechi.',
    ],
    morte: ['Ti ho visto rientrare dopo {by}... Una candela l’ho accesa anche per te.', 'Anche questa volta il Signore ti ha rimandato qui. Vuol dire che {zona} ti aspetta ancora.', 'Non rattristarti per {by}. La pazienza è la virtù dei forti, e dei contadini.'],
  },
  dora: {
    name: 'Dottoressa Dora', color: '#e8e8e8', scarf: '#8cff8a', seed: 4, face: Math.PI,
    saluto: ['Fammi controllare i filtri. Respira... bene.', 'Ho quasi isolato il ceppo. Mi serve solo l’antidoto del Sindaco.'],
    lore: [
      'Il virus si trasmette con l’aria e con i morsi. La maschera filtra il primo, lo scatto ti salva dal secondo.',
      'Il paziente zero, secondo me, non era una persona. Le prime analisi vengono tutte dall’allevamento sotto il paese. Qualcuno ha nascosto qualcosa laggiù.',
      'Il Sindaco ha fatto sparire l’unico lotto di antidoto dall’ospedale e si è chiuso in Municipio. Non so se per proteggerlo o per tenerselo.',
      'Il contagio rende la gente più forte ma più stupida. Ripete quello che faceva da viva: il postino consegna, il bagnino fischia, l’Umarell controlla.',
    ],
    morte: ['Esito della visita: contagio da {by}. Prognosi: torni in pista domani.', 'Hai preso un bel colpo in {zona}. I valori sono stabili, la tua testardaggine anche.', 'Mi segno che {by} è pericoloso. Ogni dato serve per l’antidoto.'],
  },
  bruno: {
    name: 'Bruno del Lambrusco', color: '#6a2a3a', scarf: '#c03a6a', seed: 5, face: -0.5,
    saluto: ['Uè! Un goccio di Lambrusco? Fa bene al sangue.', 'Siediti, che ti racconto una cosa. Ma resta tra noi.'],
    lore: [
      'Al Bar Sport, prima del contagio, si discuteva solo di calcio e di nebbia. Adesso si discute di zombi. Il tono è uguale.',
      'Io l’avevo detto che quelli della porcilaia facevano cose strane: camion di notte, luci accese fino all’alba. Ma chi ascolta Bruno?',
      'Ai miei tempi gli zombi erano solo quelli che uscivano dal bar alle due di notte. Mi sa che erano più pericolosi questi.',
      'Il Lambrusco non cura il contagio. Ma lo rende più sopportabile, te lo garantisco io.',
    ],
    morte: ['Ah, {by}! Quello lì me lo ricordo da vivo, era già antipatico allora.', '{zona}, eh? Brindiamo a quando ci torni e li fai neri tutti!', 'Al bar si racconta già di te e {by}. La versione di Bruno è più eroica, non ti preoccupare.'],
  },
  ivano: {
    name: 'Ivano il Cacciatore', color: '#5a6a3a', scarf: '#d8a040', seed: 8, face: Math.PI,
    saluto: ['Benvenuto al Tiro a Segno. Occhio fermo e mano leggera.', 'Prendi qualcosa che spari: da lontano gli zombi mordono meno.'],
    lore: [
      'Andavo a caccia di fagiani lungo il Po da quando avevo dieci anni. Adesso la selvaggina è cambiata un bel po’.',
      'Il Lago di San Lorenzo era il posto più bello del paese: pescatori, nutrie e zanzare grosse come passeri. Le zanzare sono rimaste.',
      'Le munizioni si ricaricano da sole se aspetti un attimo. Non sparare a vuoto: conta i colpi come conti le cartucce.',
      'Un colpo caricato a distanza buca qualsiasi cosa. Tieni premuto e aspetta che la mira diventi rossa.',
    ],
    morte: ['{by}? Lo hai visto arrivare? Mai dare le spalle alla preda.', 'In {zona} serve occhio. Passa dal banco, ti trovo un’arma più adatta.', 'Ho fatto un segno sul calcio del fucile per {by}. Il prossimo lo fai tu.'],
  },
  aldo: {
    name: 'Aldo il Casaro', color: '#f4f4ec', scarf: '#ffd86a', seed: 6, face: Math.PI,
    saluto: ['Una scaglia di Parmigiano? Ventiquattro mesi, roba seria.', 'Il latte va rispettato. Anche quando ti tira addosso le forme.'],
    lore: [
      'Al Caseificio Sociale si facevano duecento forme al giorno. Il mio capo, il Casaro, era un genio. Poi ha bevuto il siero sbagliato.',
      'Il Parmigiano non va mai di fretta: ci vogliono pazienza, fuoco giusto e mani pulite. Come con gli zombi.',
      'Ho portato via una forma sola quando sono scappato. Priorità.',
    ],
    morte: ['{by}... Ti hanno stagionato per bene, eh? Ma il formaggio buono viene dopo tanta attesa.', 'Torna in {zona} con calma. La fretta rovina il formaggio e i guerrieri.'],
  },
  wanda: {
    name: 'Wanda della Balera', color: '#b02a8a', scarf: '#ff6ad0', seed: 7, face: Math.PI,
    saluto: ['Un, due, tre... ciao tesoro!', 'Vuoi imparare il passo del valzer? Serve anche per schivare.'],
    lore: [
      'Ho ballato con il Re del Liscio nel ’78. Già allora mordeva, ma solo i cuori.',
      'La Sagra di Pegognaga era la più bella della Bassa: tortelli, gnocco fritto, orchestra fino all’alba. L’orchestra suona ancora, purtroppo.',
      'Se ascolti la musica, capisci quando colpire. Tutto è ritmo, anche il combattimento.',
    ],
    morte: ['{by}? Hai perso il tempo, caro. Un, due, tre, schiva!', 'Alla prossima in {zona} ci vai a ritmo di mazurka, vedrai che va meglio.'],
  },
};

Object.assign(G, {
  // ---------------- personaggi di Villa Angeli ----------------
  hubNpcs() {
    const at = { ines: [430, 845], tullio: [405, 470], ivano: [1195, 470], gina: [1000, 660], dora: [1235, 630], bruno: [640, 880], aldo: [1110, 800], wanda: [1400, 720] };
    const reached = id => SAVE.best >= ZONES.findIndex(z => z.id === id);
    const ids = ['ines', 'tullio', 'ivano', 'gina', 'dora', 'bruno'];
    if (reached('caseificio')) ids.push('aldo');
    if (reached('sagra')) ids.push('wanda');
    return ids.map(id => { const S = SOPRAVVISSUTI[id]; return { id, name: S.name, x: at[id][0], y: at[id][1], color: S.color, scarf: S.scarf, face: S.face, seed: S.seed, lines: S.saluto }; });
  },
  hubInteract() {
    const l = [
      { x: 270, y: 455, r: 95, label: p => `L'Armeria di Tullio: ${p.melee.name}`, act: p => this.openArms(p, 'melee') },
      { x: 1330, y: 455, r: 95, label: p => `Tiro a Segno: ${p.ranged.name}`, act: p => this.openArms(p, 'ranged') },
      { x: 300, y: 845, r: 100, label: () => 'La Bottega di Nonna Ines (potenziamenti permanenti)', act: p => { this.menu = { type: 'shop', sel: 0, dev: p.dev }; Sfx.play('select'); } },
    ];
    for (const n of this.npcs) l.push({ x: n.x, y: n.y, r: 62, npc: true, label: () => `Parla con ${n.name}`, act: p => this.openTalk(p, n) });
    return l;
  },

  // ---------------- registro dell'ultima sconfitta ----------------
  noteDown(p, src, why) {
    let by = 'il contagio', cat = 'altro';
    if (src && src.isBoss) { by = bossNome(src.id); cat = 'boss'; }
    else if (src && src.type && ENEMIES[src.type]) { by = conArticolo(ENEMIES[src.type].name.toLowerCase()); cat = 'nemico'; }
    else if (why && why.barrel) { by = 'un barile esploso'; cat = 'barile'; }
    else if (why && why.haz) { by = COLPI[why.haz] || 'una trappola'; cat = 'trappola'; }
    else if (why && why.proj) { by = COLPI[why.proj] || 'un colpo a distanza'; cat = 'colpo'; }
    else if (src && src.kind) { by = COLPI[src.kind] || 'qualcosa lanciato da lontano'; cat = 'colpo'; }
    if (cat !== 'boss' && this.boss && !this.boss.dead && cat !== 'barile') { by = bossNome(this.boss.id); cat = 'boss'; }
    this.lastDown = { by, cat };
  },
  recordEnd(win) {
    const r = this.run; if (!r) return;
    const z = this.room && this.room.kind === 'secret' ? SECRET_ZONE : ZONES[r.zone];
    const d = this.lastDown || { by: 'la ritirata', cat: 'ritiro' };
    SAVE.deaths = (SAVE.deaths || 0) + (win ? 0 : 1);
    SAVE.lastDeath = { n: (SAVE.lastDeath ? SAVE.lastDeath.n : 0) + 1, win: !!win, zone: z.id, zoneName: z.name, by: win ? '' : d.by, cat: win ? 'vittoria' : d.cat, room: r.room + 1, kills: r.kills };
    this.lastDown = null;
    saveGame();
  },

  // ---------------- dialoghi ----------------
  openTalk(p, n) {
    const S = SOPRAVVISSUTI[n.id];
    SAVE.talk = SAVE.talk || {};
    const mem = SAVE.talk[n.id] || (SAVE.talk[n.id] = { lore: 0, news: 0, tip: 0, seen: 0 });
    let first;
    const D = SAVE.lastDeath;
    if (D && mem.seen !== D.n) { mem.seen = D.n; first = this.deathLine(n.id, D); saveGame(); }
    else first = pick(S.saluto);
    this.menu = { type: 'talk', npc: n, dev: p.dev, p, sel: 0, text: first, shown: 0 };
    n.face = angTo(n, p);
    Sfx.play('select');
  },
  talkOptions(m) {
    return [
      { label: 'Raccontami di Pegognaga', fn: () => this.say(m, 'lore') },
      { label: 'Com’è andata l’ultima volta?', fn: () => this.say(m, 'morte') },
      { label: 'Novità dal paese?', fn: () => this.say(m, 'news') },
      { label: 'Un consiglio?', fn: () => this.say(m, 'tip') },
      { label: 'Ci vediamo dopo', fn: () => { this.menu = null; } },
    ];
  },
  say(m, topic) {
    const id = m.npc.id, S = SOPRAVVISSUTI[id], mem = SAVE.talk[id];
    let t;
    if (topic === 'lore') { t = S.lore[mem.lore % S.lore.length]; mem.lore++; }
    else if (topic === 'morte') t = SAVE.lastDeath ? this.deathLine(id, SAVE.lastDeath) : 'Non sei ancora uscito dal cancello. Quando torni, mi racconti tutto.';
    else if (topic === 'news') { const l = this.newsList(); t = l[mem.news % l.length]; mem.news++; }
    else { const l = this.tipList(); t = l[mem.tip % l.length]; mem.tip++; }
    saveGame();
    m.text = t; m.shown = 0; Sfx.play('select');
  },
  deathLine(id, D) {
    if (D.win) return { ines: 'Hai riportato l’antidoto! Stasera tortelli per tutti, e tu ne mangi il doppio.', tullio: 'L’antidoto! Lo sapevo che il badile non tradisce.', gina: 'Il Signore ha ascoltato. Ma il Verro... quello è ancora laggiù, sotto il paese.', dora: 'Con questo antidoto posso salvare mezzo paese. Ma ne serve ancora: torna fuori.', bruno: 'Brindiamo! Offre Bruno! ...Cioè, offri tu.', ivano: 'Colpo pulito. Un lavoro da vero cacciatore.', aldo: 'Questo merita una forma intera.', wanda: 'Un giro di valzer per l’eroe!' }[id];
    if (D.cat === 'ritiro') return { ines: 'Sei tornato indietro da solo? Hai fatto bene, prima la salute.', tullio: 'Ritirata strategica, eh? Anche i trattori a volte fanno retromarcia.', gina: 'Saper tornare indietro è saggezza, non vigliaccheria.', dora: 'Ritirata in buone condizioni: ottimo, meno lavoro per me.', bruno: 'Tornato al bar prima della chiusura! Giusto così.', ivano: 'Quando la preda è troppo grossa, si torna domani.', aldo: 'Torna quando sei pronto.', wanda: 'Anche nel liscio si fa un passo indietro.' }[id];
    const S = SOPRAVVISSUTI[id];
    let t = pick(S.morte).replace('{by}', D.by).replace('{zona}', D.zoneName);
    t = t.charAt(0).toUpperCase() + t.slice(1);
    const tips = CONSIGLI[D.zone];
    if (tips) t += ' ' + tips[D.cat === 'boss' ? 1 : 0];
    return t;
  },
  newsList() {
    const b = SAVE.beaten || {}, l = [];
    for (const [id, pre, post] of NOTIZIE_BOSS) {
      const zi = ZONES.findIndex(z => z.boss === id);
      if (b[id]) l.push(post); else if (zi <= SAVE.best + 1) l.push(pre);
    }
    if (SAVE.secret) l.push('Il Verro Zero è stato abbattuto ' + SAVE.secret + (SAVE.secret > 1 ? ' volte' : ' volta') + ', ma dalla Porcilaia arrivano ancora grugniti.');
    else if (SAVE.best >= 1) l.push('Qualcuno giura di aver sentito grugnire dai tombini del paese. Se ne vedi uno strano durante la spedizione, guarda bene.');
    if (SAVE.wins) l.push(`Con gli antidoti che hai portato (${SAVE.wins}) la Dottoressa Dora ha aperto un piccolo ambulatorio in soffitta.`);
    l.push(`Hai fatto ${SAVE.runs} spedizioni fuori dal cancello${SAVE.deaths ? ' e sei tornato a casa contagiato ' + SAVE.deaths + ' volte' : ''}. In paese si parla di te.`);
    return shuffle(l);
  },
  tipList() {
    const l = [];
    const upto = Math.min(ZONES.length - 1, SAVE.best + 1);
    for (let i = upto; i >= 0; i--) l.push(...CONSIGLI[ZONES[i].id]);
    if (SAVE.secret || SAVE.best >= 2) l.push(...CONSIGLI.porcilaia);
    l.unshift('Tieni premuto un attacco per 2 secondi: il colpo caricato fa molto più male e ha un effetto tutto suo.',
      'Quando la barra della super è piena premi Q (o LT): ogni arma da mischia ha un attacco speciale diverso.');
    l.push('I barili colpiti esplodono dopo tre secondi: usali contro i gruppi, ma allontanati in fretta.',
      'Rompi casse e cestini: a volte nascondono Bèsi o un po’ di cura.');
    return l;
  },
  updateTalk(m, dt) {
    const nav = Input.menu(m.dev), opts = this.talkOptions(m), full = m.shown >= m.text.length;
    m.shown = Math.min(m.text.length, m.shown + dt * 70);
    if (nav.back || Input.read(m.dev).startP) { this.menu = null; return; }
    if (nav.up) { m.sel = (m.sel + opts.length - 1) % opts.length; Sfx.play('select'); }
    if (nav.down) { m.sel = (m.sel + 1) % opts.length; Sfx.play('select'); }
    if (m.hover !== undefined && m.hover >= 0 && Input.pointer(m.dev)) m.sel = m.hover;
    const click = Input.pointer(m.dev) && Input.clickP();
    if (m.t > 0.25 && (nav.ok || click)) {
      if (!full) m.shown = m.text.length;
      else if (!click || m.hover >= 0) opts[m.sel].fn();
    }
  },
  renderTalk(ctx, m) {
    const u = this.ui, W = this.W, H = this.H, n = m.npc, S = SOPRAVVISSUTI[n.id];
    const bw = Math.min(W - 40 * u, 1240 * u), bh = 300 * u, bx = W / 2 - bw / 2, by = H - bh - 30 * u;
    // ritratto
    ctx.fillStyle = 'rgba(18,12,20,0.94)'; ctx.beginPath(); ctx.roundRect(bx, by, 215 * u, bh, 18 * u); ctx.fill(); ctx.strokeStyle = S.scarf; ctx.lineWidth = 3 * u; ctx.stroke();
    ctx.save(); ctx.beginPath(); ctx.roundRect(bx, by, 215 * u, bh, 18 * u); ctx.clip();
    const gr = ctx.createRadialGradient(bx + 107 * u, by + bh * 0.45, 0, bx + 107 * u, by + bh * 0.45, 140 * u); gr.addColorStop(0, hexA(S.scarf, 0.35)); gr.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = gr; ctx.fillRect(bx, by, 215 * u, bh);
    ctx.translate(bx + 107 * u, by + bh - 34 * u); ctx.scale(3.3 * u, 3.3 * u);
    drawSurvivor(ctx, { ...n, x: 0, y: 0, face: 0 }, this.time); ctx.restore();
    ctx.fillStyle = 'rgba(18,12,20,0.94)'; ctx.beginPath(); ctx.roundRect(bx + 230 * u, by, bw - 230 * u, bh, 18 * u); ctx.fill();
    ctx.strokeStyle = S.scarf; ctx.lineWidth = 3 * u; ctx.stroke();
    // nome
    ctx.font = `900 ${26 * u}px Georgia, serif`; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    const nw = ctx.measureText(n.name).width + 36 * u;
    ctx.fillStyle = S.scarf; ctx.beginPath(); ctx.roundRect(bx + 250 * u, by - 22 * u, nw, 44 * u, 10 * u); ctx.fill();
    ctx.fillStyle = '#1a1018'; ctx.fillText(n.name, bx + 268 * u, by);
    // testo con effetto macchina da scrivere
    const tx = bx + 260 * u, tw = bw - 640 * u;
    ctx.font = `${21 * u}px Georgia, serif`; ctx.fillStyle = '#f4ead8';
    const lines = wrapText(ctx, m.text, tw);
    let left = Math.floor(m.shown);
    lines.forEach((l, i) => { if (left <= 0) return; ctx.fillText(l.slice(0, left), tx, by + 52 * u + i * 30 * u); left -= l.length + 1; });
    // scelte
    const opts = this.talkOptions(m), ox = bx + bw - 360 * u, oy = by + 40 * u, mx = Input.mouse.x, my = Input.mouse.y;
    opts.forEach((o, i) => {
      const y = oy + i * 48 * u, sel = i === m.sel, w = 340 * u;
      if (mx > ox && mx < ox + w && my > y - 20 * u && my < y + 20 * u && Input.mouseActive()) m.hover = i;
      ctx.fillStyle = sel ? hexA(S.scarf, 0.28) : 'rgba(255,255,255,0.05)'; ctx.beginPath(); ctx.roundRect(ox, y - 20 * u, w, 40 * u, 8 * u); ctx.fill();
      if (sel) { ctx.strokeStyle = S.scarf; ctx.lineWidth = 2; ctx.stroke(); }
      ctx.font = `bold ${17 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = sel ? '#fff4e0' : '#b8a890'; ctx.fillText((sel ? '▶ ' : '   ') + o.label, ox + 12 * u, y);
    });
    ctx.textAlign = 'center'; ctx.font = `${14 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#8a8070';
    ctx.fillText('▲ ▼ scegli  ·  A / INVIO / clic conferma  ·  B / ESC chiudi', bx + 230 * u + (bw - 230 * u) / 2, by + bh - 18 * u);
  },

  // ---------------- armeria e tiro a segno: scelta dell'arma ----------------
  openArms(p, kind) {
    this.menu = { type: 'arms', kind, p, dev: p.dev, sel: kind === 'melee' ? p.meleeIdx : p.rangedIdx, ok: 0 };
    Sfx.play('select');
  },
  equip(m) {
    const w = WEAPONS[m.kind][m.sel], p = m.p;
    if (!weaponOk(w)) { Sfx.play('deny'); m.err = 0.5; return; }
    if (m.kind === 'melee') p.meleeIdx = m.sel;
    else { p.rangedIdx = m.sel; p.recalc(); p.ammo = p.ammoMax !== undefined ? p.ammoMax : p.ammo; }
    p.recalc && p.recalc();
    this.saveLoadout(p); Sfx.play('buy'); m.ok = 0.6;
  },
  updateArms(m, dt) {
    const nav = Input.menu(m.dev), n = WEAPONS[m.kind].length;
    if (nav.back || Input.read(m.dev).startP) { this.menu = null; return; }
    if (nav.up || nav.left) { m.sel = (m.sel + n - 1) % n; Sfx.play('select'); }
    if (nav.down || nav.right) { m.sel = (m.sel + 1) % n; Sfx.play('select'); }
    if (m.hover !== undefined && m.hover >= 0 && Input.pointer(m.dev)) m.sel = m.hover;
    if (m.t > 0.25 && (nav.ok || (Input.pointer(m.dev) && Input.clickP() && m.hover >= 0))) this.equip(m);
    if (m.ok) m.ok = Math.max(0, m.ok - dt); if (m.err) m.err = Math.max(0, m.err - dt);
  },
  weaponStats(w, kind) {
    if (kind === 'melee') return [
      ['Danno', w.dmg / 32], ['Velocità', 0.1 / w.cd], ['Portata', w.range / 128], ['Ampiezza', Math.min(1, w.arc / 2.8)], ['Spinta', w.knock / 480]];
    const dps = w.dmg * w.n / w.cd + (w.explode ? w.explode.dmg / w.cd : 0);
    return [['Danno', Math.min(1, (w.dmg * w.n + (w.explode ? w.explode.dmg : 0)) / 54)], ['Cadenza', Math.min(1, 0.085 / w.cd * 1.0)], ['Colpi', Math.min(1, w.ammo / 30)], ['Gittata', Math.min(1, w.spd * w.life / 1035)], ['DPS', Math.min(1, dps / 90)]];
  },
  weaponEffects(w, kind) {
    const e = [];
    if (kind === 'melee') {
      e.push(w.finArc >= TAU - 0.01 ? 'Terzo colpo: rotazione completa' : `Terzo colpo: danno x${w.finMul}`);
      if (w.finSlam) e.push('Il finale crea un’onda d’urto a terra');
      if (w.bleed) e.push('Fa sanguinare: danno nel tempo');
      if (w.slow) e.push('Caglia i nemici: li rallenta');
      if (w.knock >= 400) e.push('Respinge lontano i nemici');
      if (w.cd <= 0.12) e.push('Raffica di colpi rapidissimi');
      e.push('Colpo caricato (2 s): fendente potenziato');
    } else {
      if (w.n > 1) e.push(`${w.n} proiettili a ventaglio`);
      if (w.explode) e.push(`Esplode ad area (raggio ${Math.round(w.explode.r / 35 * 10) / 10} m)`);
      if (w.pierce) e.push(w.pierce > 10 ? 'Travolge tutto ciò che incontra' : `Trapassa ${w.pierce} nemici`);
      if (w.noWall) e.push('Rimbalza oltre gli ostacoli');
      if (w.homing) e.push('I colpi inseguono i nemici');
      if (w.poison) e.push('Avvelena: danno nel tempo');
      e.push(`Caricatore: ${w.ammo} colpi`);
      e.push('Colpo caricato (2 s): proiettile potenziato');
    }
    return e;
  },
  unlockHint(w) {
    if (w.unlock === 'verro') return 'Trova il tombino che grugnisce e abbatti il Verro Zero nella Porcilaia segreta.';
    return `Sconfiggi ${bossNome(w.unlock)} per sbloccarla.`;
  },
  renderArms(ctx, m) {
    const u = this.ui, W = this.W, H = this.H, list = WEAPONS[m.kind], p = m.p, mel = m.kind === 'melee';
    const pw = Math.min(W - 30 * u, 1260 * u), ph = Math.min(H - 30 * u, 760 * u), px = W / 2 - pw / 2, py = H / 2 - ph / 2;
    const acc = mel ? '#e85a3a' : '#4aa8ff', mx = Input.mouse.x, my = Input.mouse.y;
    ctx.fillStyle = '#1a1210'; ctx.beginPath(); ctx.roundRect(px, py, pw, ph, 20 * u); ctx.fill(); ctx.strokeStyle = acc; ctx.lineWidth = 3 * u; ctx.stroke();
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'center'; ctx.font = `900 ${34 * u}px Georgia, serif`; ctx.fillStyle = '#ffe9a0';
    ctx.fillText(mel ? "L'Armeria di Tullio" : 'Tiro a Segno di Ivano', W / 2, py + 40 * u);
    ctx.font = `italic ${16 * u}px Georgia, serif`; ctx.fillStyle = '#c8b890';
    ctx.fillText(mel ? '"Scegli l’attrezzo giusto: il badile non tradisce mai, ma non è l’unico."' : '"Da lontano gli zombi mordono meno. Scegli il tuo ferro."', W / 2, py + 74 * u);
    // elenco
    const lx = px + 24 * u, lw = 380 * u, rh = Math.min(64 * u, (ph - 150 * u) / list.length), ly = py + 104 * u;
    const cur = mel ? p.meleeIdx : p.rangedIdx;
    list.forEach((w, i) => {
      const y = ly + i * rh, ok = weaponOk(w), sel = i === m.sel;
      if (mx > lx && mx < lx + lw && my > y && my < y + rh - 4 * u && Input.mouseActive()) m.hover = i;
      ctx.fillStyle = sel ? hexA(acc, 0.25) : 'rgba(255,255,255,0.04)'; ctx.beginPath(); ctx.roundRect(lx, y, lw, rh - 6 * u, 10 * u); ctx.fill();
      if (sel) { ctx.strokeStyle = acc; ctx.lineWidth = 2; ctx.stroke(); }
      ctx.save(); if (!ok) ctx.globalAlpha = 0.3;
      if (SPR.has('w_' + w.id)) SPR.icon(ctx, 'w_' + w.id, lx + 36 * u, y + (rh - 6 * u) / 2, rh - 12 * u);
      ctx.restore();
      ctx.textAlign = 'left'; ctx.font = `bold ${18 * u}px Georgia, serif`; ctx.fillStyle = ok ? (sel ? '#fff4e0' : '#d8c8a8') : '#6a6058';
      ctx.fillText(ok ? w.name : '??? (bloccata)', lx + 74 * u, y + (rh - 6 * u) / 2);
      if (i === cur) { ctx.textAlign = 'right'; ctx.font = `bold ${13 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#7fffd8'; ctx.fillText('IN USO', lx + lw - 12 * u, y + (rh - 6 * u) / 2); }
    });
    // scheda dell'arma
    const w = list[m.sel], ok = weaponOk(w), cx = px + lw + 50 * u, cw = pw - lw - 74 * u;
    const ix = cx + 150 * u, iy = py + 250 * u;
    glowDot(ctx, ix, iy, 150 * u, hexA(ok ? w.color : '#555555', 0.35));
    ctx.save(); ctx.translate(ix, iy); ctx.rotate(Math.sin(m.t * 1.5) * 0.08); if (!ok) ctx.filter = 'brightness(0) opacity(0.6)';
    if (SPR.has('w_' + w.id)) SPR.icon(ctx, 'w_' + w.id, 0, 0, 250 * u);
    ctx.restore();
    const sx = cx + 310 * u, sw = cw - 320 * u;
    ctx.textAlign = 'left'; ctx.font = `900 ${28 * u}px Georgia, serif`; ctx.fillStyle = ok ? w.glow || '#ffe9a0' : '#8a8070';
    ctx.fillText(ok ? w.name : 'Arma bloccata', sx, py + 130 * u);
    ctx.font = `${16 * u}px Georgia, serif`; ctx.fillStyle = '#d8ccb4';
    wrapText(ctx, ok ? w.desc : this.unlockHint(w), sw).forEach((l, i) => ctx.fillText(l, sx, py + 168 * u + i * 22 * u));
    if (ok) {
      this.weaponStats(w, m.kind).forEach(([k, v], i) => {
        const y = py + 250 * u + i * 30 * u;
        ctx.font = `bold ${15 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#c8b890'; ctx.fillText(k, sx, y);
        const bx = sx + 96 * u, bw = sw - 100 * u;
        ctx.fillStyle = 'rgba(255,255,255,0.08)'; ctx.fillRect(bx, y - 7 * u, bw, 14 * u);
        ctx.fillStyle = w.color; ctx.fillRect(bx, y - 7 * u, bw * clamp(v, 0.06, 1), 14 * u);
      });
      ctx.font = `bold ${16 * u}px Georgia, serif`; ctx.fillStyle = '#ffe9a0'; ctx.fillText('Effetti', cx, py + 420 * u);
      ctx.font = `${15 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#e8dcc0';
      this.weaponEffects(w, m.kind).forEach((e, i) => ctx.fillText('• ' + e, cx + 10 * u, py + 450 * u + i * 24 * u));
      if (mel && SUPERS[w.id]) {
        const y = py + 450 * u + 7 * 24 * u + 10 * u;
        ctx.fillStyle = hexA(w.color, 0.15); ctx.beginPath(); ctx.roundRect(cx, y - 18 * u, cw, 76 * u, 10 * u); ctx.fill();
        ctx.font = `900 ${17 * u}px Georgia, serif`; ctx.fillStyle = w.glow; ctx.fillText('SUPER: ' + SUPERS[w.id].name, cx + 14 * u, y);
        ctx.font = `${14 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#e8dcc0';
        wrapText(ctx, SUPER_DESC[w.id] || '', cw - 28 * u).forEach((l, i) => ctx.fillText(l, cx + 14 * u, y + 24 * u + i * 19 * u));
      }
    }
    ctx.textAlign = 'center'; ctx.font = `${15 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#aaa';
    ctx.fillText('▲ ▼ scegli  ·  A / INVIO / clic equipaggia  ·  B / ESC esci', W / 2, py + ph - 22 * u);
    if (m.ok) { ctx.globalAlpha = m.ok / 0.6; ctx.font = `900 ${40 * u}px Georgia, serif`; ctx.fillStyle = '#7fffd8'; ctx.fillText('Equipaggiata!', ix, iy + 150 * u); ctx.globalAlpha = 1; }
    if (m.err) { ctx.globalAlpha = m.err / 0.5; ctx.font = `900 ${30 * u}px Georgia, serif`; ctx.fillStyle = '#ff5a5a'; ctx.fillText('Ancora bloccata!', ix, iy + 150 * u); ctx.globalAlpha = 1; }
  },
});

// "IL SUPER BAGNINO POLPO" -> "il Super Bagnino Polpo"
function bossNome(id) {
  return BOSS_INFO[id].name.toLowerCase().split(' ').map((w, i) => (i === 0 && /^(il|la|i|lo|l')/.test(w)) ? w.replace(/l'(.)/, (m, c) => "l'" + c.toUpperCase()) : w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
}

// "cane zombi" -> "un cane zombi", "zanzara..." -> "una zanzara...", "scaffalista" -> "uno scaffalista"
function conArticolo(n) {
  const w = n.split(' ')[0];
  if (/i$/.test(w) && w !== 'zombi') return 'dei ' + n;
  if (/^[aeiou]/.test(w)) return (/a$/.test(w) ? "un'" : 'un ') + n;
  if (/a$/.test(w) && !/ista$/.test(w)) return 'una ' + n;
  return (/^(z|s[^aeiou]|gn|ps)/.test(w) ? 'uno ' : 'un ') + n;
}

// va a capo entro una larghezza in pixel
function wrapText(ctx, txt, maxW) {
  const out = []; let line = '';
  for (const w of String(txt).split(' ')) {
    const t = line ? line + ' ' + w : w;
    if (ctx.measureText(t).width > maxW && line) { out.push(line); line = w; } else line = t;
  }
  if (line) out.push(line);
  return out;
}
