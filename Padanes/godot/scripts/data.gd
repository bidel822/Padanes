extends Node
# Dati di gioco (porting di js/data.js)





var WEAPONS = {
  melee = [
    { id = 'badile', name = 'Badile del Nonno', desc = 'Ampi fendenti, finale devastante.', dmg = 22, range = 82, arc = 2.1, dur = 0.22, cd = 0.36, knock = 240, color = '#ff8a2a', glow = '#ffcf6a', type = 'arc', finArc = 3.6, finMul = 1.8, finRange = 1.2 },
    { id = 'forcone', name = 'Forcone', desc = 'Affondi lunghi e veloci, finale con slancio.', dmg = 17, range = 118, arc = 0.55, dur = 0.15, cd = 0.24, knock = 160, color = '#4ee3ff', glow = '#b8f7ff', type = 'thrust', finArc = 0.7, finMul = 2.0, finRange = 1.35 },
    { id = 'falce', name = 'Falce della Bassa', desc = 'Lenta ma il terzo colpo è una rotazione completa.', dmg = 28, range = 96, arc = 2.5, dur = 0.28, cd = 0.46, knock = 280, color = '#c86bff', glow = '#f0c8ff', type = 'arc', finArc = TAU, finMul = 1.6, finRange = 1.15 },
    { id = 'mestolo', name = 'Mestolo da Polenta', desc = 'Colpi pesantissimi: il terzo schianta a terra un’onda d’urto.', dmg = 32, range = 80, arc = 1.9, dur = 0.27, cd = 0.52, knock = 420, color = '#ffd24a', glow = '#fff2b0', type = 'arc', finArc = 2.2, finMul = 1.3, finRange = 1.0, finSlam = 130 },
    { id = 'motosega', name = 'Motosega di Tullio', desc = 'Raffica di tagli rapidissimi a corto raggio.', dmg = 8.5, range = 78, arc = 1.1, dur = 0.09, cd = 0.1, knock = 60, color = '#ff4a3a', glow = '#ffb0a0', type = 'arc', finArc = 1.6, finMul = 1.6, finRange = 1.1, snd = 'saw' },
    { id = 'remo', name = 'Remo del Po', desc = 'Portata enorme; il finale è un giro completo che respinge tutti.', dmg = 21, range = 128, arc = 2.0, dur = 0.25, cd = 0.44, knock = 300, color = '#4ad0ff', glow = '#c8f4ff', type = 'arc', finArc = TAU, finMul = 1.5, finRange = 1.05 },
    { id = 'mannaia', name = 'Mannaia del Norcino', desc = 'ARMA SEGRETA: colpi devastanti che fanno sanguinare i nemici.', dmg = 30, range = 92, arc = 1.7, dur = 0.24, cd = 0.46, knock = 340, color = '#ff3a4a', glow = '#ffb0b8', type = 'arc', finArc = 2.4, finMul = 1.6, finRange = 1.1, bleed = 9, unlock = 'verro' },
    { id = 'spino', name = 'Spino del Casaro', desc = 'Sblocco del Casaro. Frullate rapidissime che cagliano (rallentano) i nemici; il finale schizza cagliata tutto intorno.', dmg = 12, range = 74, arc = 1.6, dur = 0.14, cd = 0.2, knock = 90, color = '#fff3c0', glow = '#ffffff', type = 'arc', finArc = 2.2, finMul = 1.4, finRange = 1.1, slowHit = 0.35, finCurds = 8, unlock = 'casaro' },
    { id = 'fisarmonica', name = 'Fisarmonica di Wanda', desc = 'Sblocco del Re del Liscio. Colpi larghissimi che respingono; il finale è un’onda sonora che travolge tutta la pista.', dmg = 19, range = 104, arc = 2.8, dur = 0.28, cd = 0.5, knock = 480, color = '#ff6ad0', glow = '#ffc0f0', type = 'arc', finArc = TAU, finMul = 1.2, finRange = 1.0, finRing = 280, unlock = 'liscio' },
  ],
  ranged = [
    { id = 'fionda', name = 'Fionda', desc = 'Sassi precisi e potenti.', dmg = 17, spd = 820, cd = 0.28, ammo = 6, n = 1, spread = 0.0, life = 0.9, r = 7, color = '#ffe27a', kind = 'stone', snd = 'shoot' },
    { id = 'sparachiodi', name = 'Sparachiodi', desc = 'Raffica rapida di chiodi.', dmg = 6.5, spd = 980, cd = 0.085, ammo = 20, n = 1, spread = 0.12, life = 0.6, r = 5, color = '#cfe8ff', kind = 'nail', snd = 'nail' },
    { id = 'doppietta', name = 'Doppietta da Caccia', desc = 'Rosata ravvicinata, ricarica lenta.', dmg = 9, spd = 760, cd = 0.62, ammo = 4, n = 6, spread = 0.55, life = 0.38, r = 5, color = '#ffb36b', kind = 'pellet', snd = 'shotgun' },
    { id = 'cotechini', name = 'Lanciacotechini', desc = 'Cotechini che esplodono ad area. Pochi colpi, tanto danno.', dmg = 8, spd = 620, cd = 0.8, ammo = 3, n = 1, spread = 0, life = 0.6, r = 9, color = '#ff8aa0', kind = 'cotechino', snd = 'shotgun', explode = { r = 95, dmg = 34 } },
    { id = 'balestra', name = 'Balestra del Contadino', desc = 'Dardi lenti a ricaricare che trapassano tutto.', dmg = 36, spd = 1150, cd = 0.7, ammo = 4, n = 1, spread = 0, life = 0.9, r = 7, color = '#c8ffb0', kind = 'bolt', snd = 'shoot', pierce = 3 },
    { id = 'verderame', name = 'Pompa del Verderame', desc = 'Spruzzo corto che avvelena: danno nel tempo.', dmg = 3, spd = 560, cd = 0.07, ammo = 30, n = 2, spread = 0.32, life = 0.32, r = 7, color = '#5affc8', kind = 'acidp', snd = 'spray', poison = 7 },
    { id = 'lanciaforme', name = 'Lanciaforme', desc = 'Sblocco del Casaro. Una forma di Parmigiano che rotola e travolge tutto ciò che incontra.', dmg = 24, spd = 520, cd = 0.95, ammo = 2, n = 1, spread = 0, life = 1.4, r = 26, color = '#ffd86a', kind = 'wheelp', snd = 'shotgun', pierce = 99, noWall = true, unlock = 'casaro' },
    { id = 'tromba', name = 'Tromba del Liscio', desc = 'Sblocco del Re del Liscio. Note musicali che inseguono i nemici da sole.', dmg = 11, spd = 520, cd = 0.22, ammo = 10, n = 1, spread = 0, life = 1.6, r = 8, color = '#ff8ae0', kind = 'note', snd = 'shoot', homing = 5, unlock = 'liscio' },
  ],
}


var PATRONS = {
  ines = { name = 'Nonna Ines', color = '#ff6b8b', icon = 'heart', motto = '"Mangia, che sei sciupato!"' },
  tullio = { name = 'Tullio il Meccanico', color = '#ff9a2a', icon = 'gear', motto = '"Con due fascette si aggiusta tutto."' },
  gina = { name = 'Suor Gina', color = '#7ee0ff', icon = 'cross', motto = '"Corri, figliolo, corri!"' },
  bruno = { name = 'Bruno del Lambrusco', color = '#c03a6a', icon = 'bottle', motto = '"Frizzante come il Lambrusco!"' },
  dora = { name = 'Dottoressa Dora', color = '#8cff8a', icon = 'flask', motto = '"La scienza ci salverà."' },
  aldo = { name = 'Aldo il Casaro', color = '#ffd86a', icon = 'cheese', motto = '"Ci vuole pazienza, come per il Parmigiano."' },
  wanda = { name = 'Wanda della Balera', color = '#ff6ad0', icon = 'note', motto = '"Un giro di valzer e passa la paura!"' },
}


var BOONS = [
  { id = 'meleeDmg', patron = 'tullio', name = 'Lama Affilata', desc = func(l): return "Danno in mischia +" + str([25, 40, 60][l]) + "%", vals = [0.25, 0.4, 0.6], max = 5 },
  { id = 'rangedDmg', patron = 'tullio', name = 'Munizioni Rinforzate', desc = func(l): return "Danno a distanza +" + str([30, 45, 70][l]) + "%", vals = [0.3, 0.45, 0.7], max = 5 },
  { id = 'maxHp', patron = 'ines', name = 'Tortelli di Zucca', desc = func(l): return "Salute massima +" + str([25, 35, 50][l]) + " (e ti cura)", vals = [25, 35, 50], max = 6 },
  { id = 'regen', patron = 'ines', name = 'Brodo di Cappone', desc = func(l): return "Rigeneri " + str([1, 1.5, 2.5][l]) + " salute al secondo", vals = [1, 1.5, 2.5], max = 3 },
  { id = 'lifesteal', patron = 'ines', name = 'Gnocco Fritto', desc = func(l): return "Ogni uccisione cura " + str([2, 3, 5][l]) + " salute", vals = [2, 3, 5], max = 4 },
  { id = 'speed', patron = 'gina', name = 'Passo Svelto', desc = func(l): return "Velocità di movimento +" + str([10, 15, 22][l]) + "%", vals = [0.1, 0.15, 0.22], max = 3 },
  { id = 'dashCharge', patron = 'gina', name = 'Schivata Doppia', desc = func(_l): return "+1 carica di schivata", vals = [1, 1, 1], max = 2 },
  { id = 'dashBomb', patron = 'gina', name = 'Scia di Nebbia', desc = func(l): return "La schivata lascia un'esplosione da " + str([18, 28, 42][l]) + " danni", vals = [18, 28, 42], max = 3 },
  { id = 'defense', patron = 'dora', name = 'Filtro Potenziato', desc = func(l): return "Danno subito -" + str([8, 12, 16][l]) + "%", vals = [0.08, 0.12, 0.16], max = 4 },
  { id = 'thorns', patron = 'dora', name = 'Tuta Spinata', desc = func(l): return "Chi ti colpisce subisce " + str([15, 25, 40][l]) + " danni", vals = [15, 25, 40], max = 3 },
  { id = 'multishot', patron = 'tullio', name = 'Canna Doppia', desc = func(_l): return "+1 proiettile per colpo", vals = [1, 1, 1], max = 3 },
  { id = 'pierce', patron = 'tullio', name = 'Perforazione', desc = func(_l): return "I proiettili trapassano +1 nemico", vals = [1, 1, 1], max = 3 },
  { id = 'ammo', patron = 'tullio', name = 'Caricatore Grande', desc = func(l): return "Munizioni +" + str([3, 4, 6][l]) + " e ricarica +30%", vals = [3, 4, 6], max = 3 },
  { id = 'atkSpeed', patron = 'bruno', name = 'Frizzantino', desc = func(l): return "Velocità d'attacco +" + str([12, 18, 25][l]) + "%", vals = [0.12, 0.18, 0.25], max = 4 },
  { id = 'burn', patron = 'bruno', name = 'Lambrusco Ardente', desc = func(l): return "I colpi in mischia incendiano: " + str([6, 9, 14][l]) + " danni/s", vals = [6, 9, 14], max = 3 },
  { id = 'crit', patron = 'bruno', name = 'Colpo di Fortuna', desc = func(l): return "Probabilità di critico +" + str([8, 12, 18][l]) + "% (danno x2.5)", vals = [0.08, 0.12, 0.18], max = 4 },
  { id = 'execute', patron = 'bruno', name = 'Colpo di Grazia', desc = func(l): return "+" + str([50, 75, 110][l]) + "% danni ai nemici sotto il 30% di salute", vals = [0.5, 0.75, 1.1], max = 3 },
  { id = 'firstStrike', patron = 'gina', name = 'Agguato', desc = func(l): return "+" + str([40, 60, 90][l]) + "% danni ai nemici ancora illesi", vals = [0.4, 0.6, 0.9], max = 3 },
  { id = 'dashStrike', patron = 'gina', name = 'Carica del Bersagliere', desc = func(l): return "Il primo attacco dopo una schivata fa +" + str([60, 90, 130][l]) + "% danni", vals = [0.6, 0.9, 1.3], max = 3 },
  { id = 'lastStand', patron = 'ines', name = 'Ultimo Respiro', desc = func(l): return "Sotto il 35% di salute fai +" + str([35, 55, 80][l]) + "% danni", vals = [0.35, 0.55, 0.8], max = 3 },
  { id = 'shield', patron = 'tullio', name = 'Scudo di Lamiera', desc = func(l): return "Para completamente un colpo ogni " + str([12, 9, 6][l]) + " secondi", vals = [12, 9, 6], max = 2 },
  { id = 'poisonCloud', patron = 'dora', name = 'Nube di Verderame', desc = func(l): return "I nemici uccisi rilasciano una nube tossica (" + str([6, 9, 14][l]) + " danni ogni mezzo secondo)", vals = [6, 9, 14], max = 3 },
  { id = 'freeze', patron = 'gina', name = 'Nebbia Gelata', desc = func(l): return "I colpi a distanza rallentano i nemici del " + str([30, 40, 55][l]) + "%", vals = [0.3, 0.4, 0.55], max = 2 },
  { id = 'orbit', patron = 'dora', name = 'Lucciole Guardiane', desc = func(l): return "Una lucciola ti gira intorno e brucia i nemici (" + str([8, 12, 18][l]) + " danni)", vals = [8, 12, 18], max = 3 },
  
  { id = 'curdBurst', patron = 'aldo', zone = 'caseificio', name = 'Spino Magico', desc = func(l): return "Il colpo finale della combo schizza 6 grumi di cagliata da " + str([10, 15, 22][l]) + " danni", vals = [10, 15, 22], max = 3 },
  { id = 'whey', patron = 'aldo', zone = 'caseificio', name = 'Siero di Latte', desc = func(l): return "La schivata lascia una pozza di siero: " + str([6, 9, 13][l]) + " danni e nemici rallentati", vals = [6, 9, 13], max = 3 },
  { id = 'aged', patron = 'aldo', zone = 'caseificio', name = 'Stagionatura', desc = func(l): return "+" + str([3, 4.5, 6.5][l]) + "% danni per ogni zona già superata in questa spedizione", vals = [0.03, 0.045, 0.065], max = 3 },
  { id = 'tempo', patron = 'wanda', zone = 'sagra', name = 'A Tempo di Liscio', desc = func(l): return "Ogni quarto attacco va a tempo: +" + str([80, 120, 180][l]) + "% danni", vals = [0.8, 1.2, 1.8], max = 3 },
  { id = 'confetti', patron = 'wanda', zone = 'sagra', name = 'Pioggia di Coriandoli', desc = func(l): return "Ogni nemico abbattuto lancia " + str([2, 3, 4][l]) + " note che inseguono i vicini", vals = [2, 3, 4], max = 2 },
  { id = 'brindisi', patron = 'wanda', zone = 'sagra', name = 'Brindisi della Sagra', desc = func(l): return "Ti curi di " + str([10, 15, 22][l]) + " salute ogni volta che liberi una stanza", vals = [10, 15, 22], max = 3 },
  { id = 'chain', patron = 'dora', name = 'Scarica Elettrica', desc = func(l): return "I colpi rimbalzano con un fulmine da " + str([8, 12, 18][l]) + " danni", vals = [8, 12, 18], max = 3 },
]
var RARITY = [
  { name = 'Comune', color = '#d8d8d8', w = 60 },
  { name = 'Raro', color = '#4aa3ff', w = 30 },
  { name = 'Epico', color = '#d36bff', w = 10 },
]


var PERMS = [
  { id = 'hp', name = 'Maschera Rinforzata', desc = '+15 salute massima', costs = [25, 50, 90, 140, 200] },
  { id = 'dmg', name = 'Mola di Tullio', desc = '+8% danno a tutte le armi', costs = [30, 60, 100, 150, 220] },
  { id = 'def', name = 'Giaccone Imbottito', desc = '-5% danno subito', costs = [40, 80, 130] },
  { id = 'speed', name = 'Stivali di Gomma', desc = '+5% velocità di movimento', costs = [35, 70, 120] },
  { id = 'dash', name = 'Allenamento di Suor Gina', desc = '+1 carica di schivata', costs = [180] },
  { id = 'revive', name = 'Maschera di Scorta', desc = 'Resuscita una volta per partita', costs = [120, 300] },
  { id = 'besi', name = 'Salvadanaio', desc = '+15% Bèsi raccolti', costs = [40, 80, 140] },
  { id = 'heal', name = 'Borraccia di Brodo', desc = 'Cura il 15% tra una zona e l\'altra', costs = [50, 100, 160] },
  { id = 'boon', name = 'Radio di Villa Angeli', desc = 'Inizi la partita con un potenziamento in più', costs = [150] },
]


var ZONES = [
  {
    id = 'resid', name = 'Quartieri Residenziali', sub = 'Villette a schiera, siepi e cassonetti rovesciati', sign = 'VIA DEI GIARDINI',
    floor = 'asphalt', accent = '#ffb347', light = '#ffd28a', fog = '#7fae6a', ambient = 'rgba(14,10,30,0.62)',
    enemies = ['ciabattone', 'cane', 'postino', 'giardiniere'], props = ['car', 'hedge', 'bin', 'tree', 'lamp'], boss = 'poliziotto', music = 45,
  },
  {
    id = 'piazza', name = 'La Piazza', sub = 'Portici, bar chiusi e un cantiere che non finisce mai', sign = 'PIAZZA VITTORIO VENETO',
    floor = 'cobble', accent = '#ff7a4a', light = '#ffc27a', fog = '#9fb06a', ambient = 'rgba(20,10,24,0.6)',
    enemies = ['ciclista', 'piccione', 'muratore', 'signora'], props = ['cone', 'barrier', 'bench', 'scaffold', 'lamp', 'table'], boss = 'umarell', music = 47,
  },
  {
    id = 'florida', name = 'Parco Florida', sub = 'Giostre arrugginite che girano ancora da sole', sign = 'PARCO FLORIDA',
    floor = 'park', accent = '#ff5fa8', light = '#ffd0f0', fog = '#a8d07a', ambient = 'rgba(16,8,30,0.6)',
    enemies = ['bimbo', 'palloncino', 'cavallino', 'clown'], props = ['slide', 'swing', 'tree', 'bench', 'sandbox', 'lamp'], boss = 'giostra', music = 50,
  },
  {
    id = 'sanlorenzo', name = 'Parco San Lorenzo', sub = 'Il lago, le nutrie, le zanzare grosse come passeri', sign = 'PARCO SAN LORENZO',
    floor = 'grass', accent = '#7cff7a', light = '#d0ffb0', fog = '#6fae7a', ambient = 'rgba(6,16,22,0.64)',
    enemies = ['nutria', 'pescatore', 'zanzara', 'pescatore', 'cacciatore', 'pescatore'], props = ['tree', 'tree', 'pond', 'reeds', 'bench', 'log'], boss = 'pescatorone', music = 43,
  },
  {
    id = 'caseificio', name = 'Il Caseificio', sub = 'Forme di Parmigiano, caldaie di rame e un odore che si sente da Gonzaga', sign = 'CASEIFICIO SOCIALE',
    floor = 'dairy', accent = '#ffd86a', light = '#fff0c0', fog = '#c8c890', ambient = 'rgba(16,14,10,0.6)',
    enemies = ['garzone', 'forma', 'moscone', 'mucca'], props = ['wheelrack', 'vat', 'milkcan', 'wheel'], boss = 'casaro', music = 44,
  },
  {
    id = 'super', name = 'Supermercati', sub = 'Dalla Coop al Famila: scaffali saccheggiati e offerte mortali', sign = 'COOP',
    floor = 'tiles', accent = '#ff3b3b', light = '#e8f4ff', fog = '#90b890', ambient = 'rgba(10,14,26,0.55)',
    enemies = ['carrello', 'commesso', 'scaffalista', 'macellaio'], props = ['shelf', 'shelf', 'freezer', 'pallet', 'checkout'], boss = 'cassiera', music = 48,
  },
  {
    id = 'piscina', name = 'Piscina Comunale', sub = 'Cloro, braccioli e qualcosa che si muove sul fondo', sign = 'PISCINA COMUNALE',
    floor = 'pool', accent = '#3ad0ff', light = '#b8f0ff', fog = '#7ab8b0', ambient = 'rgba(4,12,30,0.6)',
    enemies = ['nuotatore', 'papera', 'tuffatore', 'medusa'], props = ['pool', 'chair', 'deckchair', 'umbrella'], boss = 'polpo', music = 46,
  },
  {
    id = 'sagra', name = 'La Sagra del Paese', sub = 'Balera, tortelli e un’orchestra che non smette mai di suonare', sign = 'SAGRA',
    floor = 'dance', accent = '#ff6ad0', light = '#ffc0f0', fog = '#b890b0', ambient = 'rgba(20,8,24,0.6)',
    enemies = ['ballerini', 'rezdora', 'fisarmonica', 'ubriaco'], props = ['stand', 'longtable', 'speaker', 'longtable'], boss = 'liscio', music = 52,
  },
  {
    id = 'comune', name = 'Il Municipio', sub = 'Timbri, protocolli e l\'ultimo antidoto', sign = 'MUNICIPIO',
    floor = 'marble', accent = '#ffd54a', light = '#ffe8a8', fog = '#a0a070', ambient = 'rgba(16,8,8,0.62)',
    enemies = ['impiegato', 'vigile', 'scartoffia', 'faldone'], props = ['desk', 'cabinet', 'column', 'plant', 'lamp'], boss = 'sindaco', music = 41,
  },
]




var SECRET_ZONE = {
  id = 'porcilaia', name = 'La Porcilaia Segreta', sub = 'Qui sotto è nato il contagio', sign = 'ALLEVAMENTO',
  floor = 'mud', accent = '#c8ff5a', light = '#d8ff9a', fog = '#8aa04a', ambient = 'rgba(14,16,6,0.66)',
  enemies = ['porcellino'], props = ['crate', 'log'], boss = 'verro', music = 38,
}


var FISH_COLS = ['#9ab8c8', '#e8a040', '#8ac06a', '#c8c8d8', '#d86a4a']
var DIFF = { hp = 1.1, dmg = 0.95, bossHp = 1.1 }
# colpi caricati: uno per arma (nome sullo schermo, spiegazione nella scheda dell'arma)
var CHARGED := {
	badile = ["PALATA SISMICA!", "badilata a terra che apre una crepa in avanti"],
	forcone = ["INFILZATA!", "scatto in avanti che trapassa tutta la fila"],
	falce = ["TURBINE DELLA BASSA!", "rotazione completa con onda tagliente"],
	mestolo = ["POLENTATA!", "schianto che lascia una pozza di polenta: rallenta"],
	motosega = ["TRITACARNE!", "un secondo di tagli continui davanti a te"],
	remo = ["DOPPIA VOGATA!", "due ampie remate avanti e indietro che spazzano via"],
	mannaia = ["SQUARTATA!", "balzo in avanti e colpo che fa sanguinare l'area"],
	spino = ["CAGLIATA ESPLOSIVA!", "frullata con schizzi di cagliata tutto intorno: rallenta"],
	fisarmonica = ["ONDA DEL LISCIO!", "tre onde sonore che respingono lontano"],
	fionda = ["MASSO!", "un sasso enorme che trapassa e scaraventa via"],
	sparachiodi = ["RAFFICA!", "quattordici chiodi in mezzo secondo"],
	doppietta = ["DOPPIA CANNA!", "due rosate larghissime, rinculo violento"],
	cotechini = ["BOMBARDAMENTO!", "tre cotechini a parabola che esplodono sul bersaglio"],
	balestra = ["DARDO PASSANTE!", "un dardo che attraversa tutta la stanza"],
	verderame = ["NUBE DI VERDERAME!", "una nube velenosa che resta sul bersaglio"],
	lanciaforme = ["FORMA STAGIONATA!", "una forma gigante che travolge tutto"],
	tromba = ["FANFARA!", "dieci note a ventaglio che inseguono i nemici"],
}
var CHARGE_DELAY = 0.3
var CHARGE_T = 2.0

var ENEMIES = {
  
  ciabattone = { name = 'Zombi in Vestaglia', ai = 'chaser', hp = 42, spd = 78, dmg = 10, r = 18, besi = 1, look = { kind = 'zombie', skin = '#8fa77a', shirt = '#c98fbf', pants = '#6a5c7a', hat = 'curlers', extra = 'slippers' } },
  cane = { name = 'Cane Zombi', ai = 'charger', hp = 30, spd = 120, dmg = 9, r = 15, besi = 1, chargeSpd = 560, look = { kind = 'dog', fur = '#8a6a4a' } },
  postino = { name = 'Postino Zombi', ai = 'shooter', hp = 34, spd = 70, dmg = 8, r = 17, besi = 2, shot = { kind = 'letter', spd = 300, n = 1, spread = 0, cd = 2.0, color = '#fff4d0' }, look = { kind = 'zombie', skin = '#97a983', shirt = '#4a6aa8', pants = '#2e3a5a', hat = 'cap', capColor = '#2e3a5a', extra = 'bag' } },
  
  ciclista = { name = 'Ciclista Zombi', ai = 'charger', hp = 44, spd = 90, dmg = 10, r = 19, besi = 2, chargeSpd = 600, look = { kind = 'bike', skin = '#93a17c', shirt = '#2bb673' } },
  piccione = { name = 'Piccione Mutante', ai = 'swarm', hp = 12, spd = 200, dmg = 5, r = 11, besi = 0, look = { kind = 'pigeon' } },
  muratore = { name = 'Muratore Zombi', ai = 'shooter', hp = 72, spd = 60, dmg = 12, r = 21, besi = 3, shot = { kind = 'brick', spd = 330, n = 1, spread = 0, cd = 2.4, color = '#d0603a', lob = true }, look = { kind = 'zombie', skin = '#8ea07a', shirt = '#ff8a1e', pants = '#4a4a3a', hat = 'helmet', extra = 'vest', big = true } },
  
  bimbo = { name = 'Bimbo Zombi', ai = 'chaser', hp = 24, spd = 150, dmg = 7, r = 13, besi = 1, look = { kind = 'zombie', skin = '#9ab884', shirt = '#ffd23a', pants = '#3a7ad0', hat = 'propeller', small = true } },
  palloncino = { name = 'Palloncino Infetto', ai = 'bomber', hp = 14, spd = 90, dmg = 11, r = 16, besi = 1, flying = true, look = { kind = 'balloon', color = '#ff4f8a' } },
  cavallino = { name = 'Cavallino a Molla', ai = 'jumper', hp = 48, spd = 70, dmg = 11, r = 20, besi = 2, look = { kind = 'springhorse', color = '#3ac0ff' } },
  
  nutria = { name = 'Nutria Rabbiosa', ai = 'charger', hp = 38, spd = 110, dmg = 11, r = 16, besi = 1, chargeSpd = 600, look = { kind = 'nutria' } },
  zanzara = { name = 'Zanzara Tigre Gigante', ai = 'flyer', hp = 22, spd = 160, dmg = 8, r = 14, besi = 1, flying = true, shot = { kind = 'sting', spd = 380, n = 1, spread = 0, cd = 1.8, color = '#ff5a5a' }, look = { kind = 'mosquito' } },
  pescatore = { name = 'Pescatore Zombi', ai = 'fisher', hp = 60, spd = 65, dmg = 11, r = 19, besi = 2, shot = { kind = 'hook', spd = 420, n = 3, spread = 0.35, cd = 2.6, color = '#c8d8e8' }, look = { kind = 'zombie', skin = '#869c78', shirt = '#5a7a4a', pants = '#3a4a3a', hat = 'bucket', extra = 'rod' } },
  
  carrello = { name = 'Carrello Posseduto', ai = 'charger', hp = 50, spd = 100, dmg = 13, r = 20, besi = 2, chargeSpd = 680, look = { kind = 'cart' } },
  commesso = { name = 'Commesso Zombi', ai = 'chaser', hp = 85, spd = 84, dmg = 14, r = 20, besi = 3, look = { kind = 'zombie', skin = '#8aa07c', shirt = '#e03a3a', pants = '#2a2a3a', hat = 'none', extra = 'apron', big = true } },
  scaffalista = { name = 'Scaffalista Zombi', ai = 'shooter', hp = 48, spd = 72, dmg = 9, r = 18, besi = 2, shot = { kind = 'can', spd = 340, n = 3, spread = 0.4, cd = 2.2, color = '#ff4040' }, look = { kind = 'zombie', skin = '#94a57e', shirt = '#ffffff', pants = '#5a5a6a', hat = 'cap', capColor = '#e03a3a' } },
  
  nuotatore = { name = 'Nuotatore con Braccioli', ai = 'chaser', hp = 60, spd = 95, dmg = 13, r = 18, besi = 2, look = { kind = 'zombie', skin = '#86a88a', shirt = null, pants = '#2a60c0', hat = 'swimcap', extra = 'floaties' } },
  papera = { name = 'Papera Gonfiabile', ai = 'bomber', hp = 30, spd = 110, dmg = 15, r = 18, besi = 1, look = { kind = 'duck' } },
  tuffatore = { name = 'Tuffatore Zombi', ai = 'jumper', hp = 66, spd = 75, dmg = 13, r = 19, besi = 3, look = { kind = 'zombie', skin = '#7fa38a', shirt = null, pants = '#d02a2a', hat = 'goggles' } },
  
  impiegato = { name = 'Impiegato Comunale', ai = 'shooter', hp = 62, spd = 66, dmg = 12, r = 18, besi = 3, shot = { kind = 'stamp', spd = 360, n = 2, spread = 0.25, cd = 1.9, color = '#ff3a3a' }, look = { kind = 'zombie', skin = '#8f9f80', shirt = '#d8d8c8', pants = '#3a3a4a', hat = 'none', extra = 'tie' } },
  vigile = { name = 'Vigile Urbano Zombi', ai = 'chaser', hp = 110, spd = 84, dmg = 13, r = 21, besi = 4, look = { kind = 'zombie', skin = '#8b9c7c', shirt = '#1a2a4a', pants = '#1a2a4a', hat = 'vigile', extra = 'belt', big = true } },
  
  giardiniere = { name = 'Giardiniere col Decespugliatore', ai = 'spinner', hp = 55, spd = 80, dmg = 11, r = 19, besi = 2, look = { kind = 'zombie', skin = '#8fa37c', shirt = '#3a7a3a', pants = '#5a4a3a', hat = 'cap', capColor = '#2a5a2a', extra = 'strimmer' } },
  signora = { name = 'Signora col Carrellino', ai = 'chaser', armor = 0.65, hp = 70, spd = 64, dmg = 11, r = 19, besi = 2, look = { kind = 'zombie', skin = '#93a483', shirt = '#8a5a8a', pants = '#4a3a4a', hat = 'headscarf', extra = 'trolley' } },
  clown = { name = 'Clown della Festa', ai = 'chaser', hp = 48, spd = 96, dmg = 10, r = 18, besi = 2, split = { type = 'palloncino', n = 2 }, look = { kind = 'zombie', skin = '#b4c8a0', shirt = '#ff3a6a', pants = '#3a7aff', hat = 'clown', extra = 'ruff' } },
  cacciatore = { name = 'Cacciatore Zombi', ai = 'sniper', hp = 46, spd = 70, dmg = 17, r = 18, besi = 3, shot = { spd = 1100, cd = 3.2, color = '#ffe14a' }, look = { kind = 'zombie', skin = '#869c78', shirt = '#ff7a1a', pants = '#4a4a2a', hat = 'bucket', gun = 'rifle' } },
  macellaio = { name = 'Macellaio Zombi', ai = 'brute', hp = 100, spd = 64, dmg = 14, r = 22, besi = 4, look = { kind = 'zombie', skin = '#8aa07c', shirt = '#e8e8e8', pants = '#3a3a4a', hat = 'chef', extra = 'apron', gun = 'cleaver', big = true } },
  medusa = { name = 'Medusa al Cloro', ai = 'trailer', hp = 36, spd = 85, dmg = 9, r = 17, besi = 2, flying = true, look = { kind = 'jelly' } },
  faldone = { name = 'Faldone Ambulante', ai = 'chaser', hp = 60, spd = 74, dmg = 11, r = 19, besi = 2, split = { type = 'scartoffia', n = 3 }, look = { kind = 'binder' } },
  
  garzone = { name = 'Garzone del Casaro', ai = 'chaser', hp = 68, spd = 84, dmg = 12, r = 19, besi = 2, look = { kind = 'zombie', skin = '#8fa47e', shirt = '#f4f4ec', pants = '#e8e8e0', hat = 'swimcap', extra = 'apron' } },
  forma = { name = 'Forma Rotolante', ai = 'charger', hp = 58, spd = 90, dmg = 13, r = 20, besi = 2, chargeSpd = 720, look = { kind = 'cheesewheel' } },
  moscone = { name = 'Moscone del Siero', ai = 'swarm', hp = 11, spd = 220, dmg = 5, r = 10, besi = 0, flying = true, look = { kind = 'fly' } },
  mucca = { name = 'Mucca Zombi', ai = 'brute', hp = 105, spd = 66, dmg = 14, r = 24, besi = 3, look = { kind = 'cow' } },
  
  ballerini = { name = 'Ballerini di Liscio', ai = 'spinner', hp = 62, spd = 86, dmg = 12, r = 19, besi = 2, look = { kind = 'zombie', skin = '#94a884', shirt = '#d02a6a', pants = '#2a2a3a', hat = 'none', extra = 'ruff' } },
  rezdora = { name = 'Rezdora dei Tortelli', ai = 'shooter', hp = 62, spd = 66, dmg = 12, r = 19, besi = 3, shot = { kind = 'tortello', spd = 330, n = 1, spread = 0, cd = 2.2, color = '#ffe0a0', lob = true }, look = { kind = 'zombie', skin = '#93a483', shirt = '#4a6a9a', pants = '#3a3a4a', hat = 'headscarf', extra = 'apron' } },
  fisarmonica = { name = 'Fisarmonicista Zombi', ai = 'shooter', hp = 56, spd = 68, dmg = 10, r = 19, besi = 3, shot = { kind = 'note', spd = 300, n = 5, spread = 1.3, cd = 2.3, color = '#ff8ae0' }, look = { kind = 'zombie', skin = '#8a9e7c', shirt = '#1a1a2a', pants = '#1a1a2a', hat = 'none', extra = 'accordion' } },
  ubriaco = { name = 'Ubriaco della Sagra', ai = 'jumper', hp = 72, spd = 80, dmg = 14, r = 19, besi = 2, look = { kind = 'zombie', skin = '#a0a07c', shirt = '#7a2a3a', pants = '#3a3a2a', hat = 'cap', capColor = '#c03030', gun = 'bottle' } },
  porcellino = { name = 'Porcellino Infetto', ai = 'charger', hp = 26, spd = 130, dmg = 9, r = 14, besi = 0, chargeSpd = 620, look = { kind = 'piglet' } },
  scartoffia = { name = 'Pratica Inevasa', ai = 'swarm', hp = 14, spd = 210, dmg = 6, r = 11, besi = 0, flying = true, look = { kind = 'paper' } },
}

var BOSS_INFO = {
  poliziotto = { name = 'IL SUPER-POLIZIOTTO', title = 'Tutore dell\'ordine (non più) pubblico', hp = 800, r = 34 },
  umarell = { name = 'L\'UMARELL', title = 'Supervisore Supremo dei Lavori in Corso', hp = 1000, r = 32 },
  giostra = { name = 'I BIMBI DELLA GIOSTRA', title = 'Un altro giro, per sempre', hp = 1350, r = 70 },
  pescatorone = { name = 'IL PESCATORONE', title = 'Leggenda vivente del Lago di San Lorenzo', hp = 1450, r = 36 },
  guardiaforesta = { name = 'IL GUARDIAFORESTA', title = 'Custode del Lago di San Lorenzo', hp = 1450, r = 34 },
  cassiera = { name = 'LA CASSIERA IMPAZZITA', title = 'Cassa 4: chiusa per sempre', hp = 1600, r = 32 },
  polpo = { name = 'IL SUPER BAGNINO POLPO', title = 'Vietato correre a bordo vasca', hp = 1800, r = 52 },
  sindaco = { name = 'IL SINDACO', title = 'Primo Cittadino, Ultimo Antidoto', hp = 2600, r = 38 },
  casaro = { name = 'IL CASARO', title = 'Maestro della Forma Infinita', hp = 1500, r = 36 },
  liscio = { name = 'IL RE DEL LISCIO', title = 'Orchestra Spettacolo: gran finale', hp = 2000, r = 36 },
  verro = { name = 'IL VERRO ZERO', title = 'Boss segreto: dove tutto è cominciato', hp = 2100, r = 46 },
}

var BOSS_LINES = {
  poliziotto = ['Favorisca i documenti!', 'Lei è in arresto!', 'Circolare!', 'Coprifuoco violato!'],
  umarell = ['Ai miei tempi...', 'Così non va bene!', 'Io l\'avrei fatto diverso.', 'Guarda che lavoro...', 'Mettici più cemento!'],
  giostra = ['Ancora un giro!', 'Spingi più forte!', 'Hihihi!', 'Tocca a me!'],
  pescatorone = ['Abbocca, abbocca!', 'Questo è il mio lago!', 'Era luuungo così!', 'Silenzio, spaventi i pesci!', 'Oggi si mangia frittura!'],
  guardiaforesta = ['Zona protetta!', 'Vietato dar da mangiare alle nutrie!', 'Questo è il mio lago.', 'Fuori dal sentiero!'],
  cassiera = ['Ha la tessera?', 'Cassa chiusa!', 'Prossimo cliente!', 'Vuole lo scontrino?', 'OFFERTA SPECIALE!'],
  polpo = ['Vietato correre!', 'Cuffia obbligatoria!', 'FIIIIIII!', 'Niente tuffi!'],
  casaro = ['Stagionato 36 mesi!', 'Non toccare le mie forme!', 'Spino, spino, spino!', 'Qui si fa il formaggio vero!'],
  liscio = ['Un bel valzer per voi!', 'Tutti in pista!', 'E una mazurka!', 'Maestro, musica!', 'Che serata, gente!'],
  verro = ['GRUNF!', 'OINK! OINK!', 'Il contagio sono io!', 'SNORT!', 'Tutto è cominciato in porcilaia...'],
  sindaco = ['Ordinanza sindacale!', 'L\'antidoto è mio!', 'Votatemi!', 'Seduta tolta!', 'Il paese è MIO!'],
}

