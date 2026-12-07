# Pegognaga: L'Ultima Maschera — Scheda asset

Elenco di tutti gli elementi grafici del gioco, con **nome del file**, **misura** e **prompt** pronto per un generatore di immagini.
Il gioco caricherà i PNG dalla cartella `assets/`: se un file manca, usa ancora la grafica disegnata via codice. Puoi quindi sostituire gli asset **uno alla volta**.

Legenda priorità: ★★★ si nota subito · ★★ importante · ★ rifinitura.

---

## 1. Regole di stile (valgono per tutto)

| Regola | Valore |
|---|---|
| Inquadratura | dall'alto in 3/4 (vista "isometrica morbida"), camera inclinata di ~35° |
| Direzione | personaggi **rivolti verso destra**: il gioco li specchia per la sinistra |
| Formato | PNG a 32 bit con **sfondo trasparente** |
| Punto d'appoggio | piedi del personaggio **in basso al centro** del file (circa al 92% dell'altezza) |
| Luce | sempre **dall'alto a sinistra**, calda; luce di contorno fredda a destra |
| Contorno | scuro e spesso (≈ 3–4 px a dimensione del file), quasi nero viola `#140b16` |
| Stile | illustrato a pennello, forme semplici e leggibili, colori saturi su ambienti scuri |
| Zombi | pelle verde-grigia `#8fa77a`, macchie verdi, **occhi gialli luminosi** `#ffe14a` |
| Sopravvissuti | maschera antigas scura con **lenti luminose** (azzurro-verde o ambra) |

**Diritti:** non scrivere nei prompt "stile Hades", "Supergiant" o nomi di altri giochi o artisti: descrivi le caratteristiche dello stile. Per i loghi reali (Coop, Famila) usa solo la scritta: niente marchi copiati.

### Prefisso comune per i prompt
I prompt sono in inglese perché i generatori di immagini rendono meglio. Metti **sempre** questo prefisso davanti alla descrizione del soggetto:

```
Game asset, top-down 3/4 view, single subject, full body, facing right, isolated on transparent background, painterly hand-painted illustration, thick dark purple-black outlines, bold shapes, warm key light from top-left, cool rim light on the right, saturated colors, clean readable silhouette, no text, no shadow on the ground —
```

Per gli **ambienti** (pavimenti e facciate) usa invece:

```
Game environment texture, top-down view, painterly hand-painted, moody night lighting, dark saturated palette, Italian Po Valley small town, post-apocalyptic, slightly ruined, green toxic stains —
```

**Consiglio:** genera prima i 2 giocatori e 2–3 zombi, scegli i migliori e usali come **immagine di riferimento per lo stile** in tutte le generazioni successive (in Midjourney: `--sref`; in ChatGPT/Leonardo: carica l'immagine e scrivi "same style as the reference").

---

## 2. Formati per i personaggi

Puoi fornire ogni personaggio in uno di questi tre modi. Il **modo A** basta per partire.

| Modo | File | Animazione nel gioco |
|---|---|---|
| **A — immagine singola** | `nome.png` | il gioco lo fa ondeggiare, schiacciare, piegare e lampeggiare quando viene colpito |
| **B — parti separate** (consigliato per i boss) | cartella `nome/` con `testa.png`, `busto.png`, `braccio_avanti.png`, `braccio_dietro.png`, `gamba_avanti.png`, `gamba_dietro.png` | camminata e attacchi animati via codice, molto fluidi |
| **C — fogli di animazione** | `nome_idle.png`, `nome_corsa.png`, `nome_attacco.png`, `nome_morte.png`: fotogrammi **affiancati in orizzontale**, stessa misura | animazione disegnata fotogramma per fotogramma (8 per corsa, 6 per attacco, 6 per morte) |

Per il modo B: disegna le parti nella **posa neutra**, ognuna su un file della stessa misura del personaggio intero e **nella sua posizione**, così combaciano sovrapponendole. Le articolazioni (spalla, anca, collo) devono avere un po' di "carne" in più per non aprire buchi quando ruotano.

---

## 3. Giocatori e armi

Cartella `assets/giocatori/` — misura **256×256** (personaggio alto ~210 px).

| ★ | File | Descrizione | Prompt (dopo il prefisso) |
|---|---|---|---|
| ★★★ | `giocatore1.png` | Sopravvissuto, cappotto arancio-ruggine, sciarpa gialla, cappuccio, maschera antigas con lenti **verde acqua** luminose, zainetto con filtro, stivali | `young survivor in rust-orange hooded coat, yellow scarf fluttering, dark gas mask with two round glowing teal lenses and a side filter canister, small backpack with air filter, rubber boots, determined stance` |
| ★★★ | `giocatore2.png` | Come sopra, cappotto **blu petrolio**, sciarpa rosa, lenti **ambra** | `young survivor in petrol-blue hooded coat, pink scarf, dark gas mask with two round glowing amber lenses and a filter canister, small backpack with air filter, rubber boots` |
| ★★ | `giocatore_ritratto1.png` / `2` | Busto per l'HUD, **256×256**, sguardo verso lo spettatore | `bust portrait of the survivor, gas mask with glowing lenses, facing viewer, dark vignette` |

Cartella `assets/armi/` — armi **orizzontali, punta a destra, impugnatura a sinistra**, sfondo trasparente.

| ★ | File | Misura | Prompt |
|---|---|---|---|
| ★★★ | `badile.png` | 256×64 | `old farm shovel, worn wooden handle, chipped steel blade, side view, horizontal` |
| ★★★ | `forcone.png` | 256×64 | `three-pronged pitchfork, long wooden handle, rusty prongs, side view, horizontal` |
| ★★★ | `falce.png` | 256×128 | `farm scythe, curved steel blade, wooden handle, side view` |
| ★★ | `fionda.png` | 96×64 | `wooden slingshot with rubber band, side view` |
| ★★ | `sparachiodi.png` | 128×64 | `yellow industrial nail gun, side view` |
| ★★ | `doppietta.png` | 192×48 | `old double-barrel hunting shotgun, wooden stock, side view` |

---

## 4. Villa Angeli (sopravvissuti)

Cartella `assets/villa/` — **256×256**, tutti con maschera antigas e lenti azzurrine.

| ★ | File | Prompt |
|---|---|---|
| ★★ | `nonna_ines.png` | `elderly Italian grandmother survivor, floral apron, knitted shawl, gas mask, holding a wooden spoon, kind posture` |
| ★★ | `tullio.png` | `stocky mechanic survivor, grey overalls with oil stains, orange rag in pocket, gas mask, wrench in hand` |
| ★★ | `suor_gina.png` | `nun survivor in black habit with white veil, gas mask, running shoes, energetic pose` |
| ★★ | `dottoressa_dora.png` | `doctor survivor in white lab coat, green scarf, gas mask, holding a glowing green test tube` |
| ★★ | `bruno.png` | `chubby old man survivor, burgundy sweater, flat cap, gas mask, holding a bottle of red sparkling wine` |

---

## 5. Nemici (21)

Cartella `assets/nemici/` — **192×192** (tranne dove indicato), rivolti a destra. Gli zombi hanno **braccia tese in avanti**.

### Quartieri Residenziali
| ★ | File | Prompt |
|---|---|---|
| ★★★ | `ciabattone.png` | `zombie housewife in pink bathrobe, hair curlers, fluffy pink slippers, arms stretched forward, green-grey skin, glowing yellow eyes` |
| ★★★ | `cane.png` | `zombie stray dog, mangy brown fur, exposed ribs, glowing red eyes, snarling, side view` |
| ★★ | `postino.png` | `zombie postman, blue uniform and cap, leather mail bag, holding letters, green-grey skin, glowing yellow eyes` |

### La Piazza
| ★ | File | Prompt |
|---|---|---|
| ★★★ | `ciclista.png` | `zombie cyclist riding a red city bicycle, green jersey, yellow helmet, side view` |
| ★★ | `piccione.png` (128×128) | `mutant pigeon, grey feathers, oily green neck, glowing red eye, wings spread, flying` |
| ★★★ | `muratore.png` (224×224) | `big zombie bricklayer, orange hi-vis vest, yellow hard hat, dusty work trousers, holding a brick` |

### Parco Florida
| ★ | File | Prompt |
|---|---|---|
| ★★★ | `bimbo.png` (160×160) | `small zombie child, yellow t-shirt, blue shorts, propeller beanie hat, glowing yellow eyes, running` |
| ★★ | `palloncino.png` (160×192) | `creepy pink party balloon with a scary face, string hanging, floating` |
| ★★ | `cavallino.png` | `playground spring rider horse, blue paint chipped, big metal spring, zombie child riding it` |

### Parco San Lorenzo
| ★ | File | Prompt |
|---|---|---|
| ★★★ | `nutria.png` | `rabid nutria (coypu), wet brown fur, big orange teeth, long rat tail, glowing red eyes, side view` |
| ★★★ | `zanzara.png` (160×160) | `giant tiger mosquito, black and white striped body, translucent wings, long legs, red eyes, flying` |
| ★★ | `pescatore.png` | `zombie fisherman, olive vest, bucket hat, fishing rod, rubber boots` |

### Supermercati
| ★ | File | Prompt |
|---|---|---|
| ★★★ | `carrello.png` | `possessed shopping cart, metal grid, green slime inside, two glowing eyes in the slime, side view` |
| ★★ | `commesso.png` (224×224) | `big zombie shop clerk, red polo shirt, white apron, name tag, arms forward` |
| ★★ | `scaffalista.png` | `zombie shelf stocker, white shirt, red cap, holding tin cans` |

### Piscina Comunale
| ★ | File | Prompt |
|---|---|---|
| ★★★ | `nuotatore.png` | `zombie swimmer, blue swim trunks, white swim cap, orange inflatable armbands, dripping water` |
| ★★ | `papera.png` (160×160) | `angry yellow inflatable rubber duck, swollen, about to burst` |
| ★★ | `tuffatore.png` | `zombie diver, red swim trunks, black swim cap, swimming goggles, crouched ready to jump` |

### Il Municipio
| ★ | File | Prompt |
|---|---|---|
| ★★★ | `impiegato.png` | `zombie municipal clerk, beige shirt, red tie, glasses, holding a rubber stamp and papers` |
| ★★★ | `vigile.png` (224×224) | `big zombie Italian municipal police officer, dark blue uniform, white belt and cross strap, white helmet-cap` |
| ★★ | `scartoffia.png` (128×128) | `flying sheet of bureaucratic paper with red stamp, two angry glowing eyes, curled edges` |

---

## 6. Boss (7)

Cartella `assets/boss/` — **512×512**. Consigliato il **modo B** (parti separate) per animazioni migliori.

| ★ | File | Descrizione | Prompt |
|---|---|---|---|
| ★★★ | `poliziotto.png` | Super-Poliziotto zombi, muscoloso, mantello rosso da supereroe, occhiali da sole, manganello | `huge muscular zombie police officer, blue uniform, red superhero cape, mirrored sunglasses, police cap with gold badge, baton raised, green-grey skin` |
| ★★★ | `umarell.png` | Vecchietto che osserva i cantieri, mani dietro la schiena | `elderly retired Italian man, flat cap, beige jacket, round glasses, white moustache, big belly, hands clasped behind his back, walking cane, zombie green skin, glowing eyes, judging expression` |
| ★★★ | `giostra/piattaforma.png` (768×512) | Giostra girevole vista dall'alto | `old carousel platform seen from above at 3/4 angle, pink and yellow striped wedges, central pole with red roof, rusty` |
| ★★★ | `giostra/bimbo1.png`…`bimbo3.png` (192×192) | Bimbi zombi sui cavallini della giostra | `zombie child riding a carousel horse on a pole, giggling, colorful clothes` (cambia i colori per i tre) |
| ★★★ | `guardiaforesta.png` | Guardia forestale, cappello a tesa larga, fucile | `zombie forest ranger, olive green uniform, wide-brim hat, thick moustache, hunting rifle, badge` |
| ★★★ | `cassiera.png` | Cassiera impazzita, capelli sparati, scanner rosso | `crazed zombie supermarket cashier, red-orange uniform, name tag "CASSA 4", wild messy blonde hair, pink glasses, barcode scanner gun glowing red` |
| ★★★ | `polpo/corpo.png` | Bagnino polpo: corpo | `giant red octopus lifeguard, red tank top with white text, black sunglasses, whistle, seen from above, emerging from water` |
| ★★ | `polpo/tentacolo.png` (512×128) | Un tentacolo dritto, orizzontale (il gioco lo piega e ruota) | `single red octopus tentacle with pale suckers, straight, horizontal` |
| ★★★ | `sindaco.png` | Sindaco, abito scuro, fascia tricolore, antidoto in mano | `zombie Italian mayor, dark suit, green-white-red tricolor sash across chest, grey hair, glasses, holding a glowing green antidote vial in one hand and a large rubber stamp in the other, arrogant pose` |

Per i boss serve anche una **versione "furiosa"** opzionale (`nome_fase2.png`), con occhi rossi, vestiti strappati e più bagliore.

---

## 7. Oggetti di scena

Cartella `assets/oggetti/`. La misura indicata è quella **del file**; l'ingombro nel gioco è tra parentesi (unità di gioco). Disegna l'oggetto con **la sua altezza** (vista 3/4): la base deve corrispondere all'ingombro.

| ★ | File | Misura file | Zona | Prompt |
|---|---|---|---|---|
| ★★★ | `auto_1.png` … `auto_4.png` | 384×256 (130×62) | Residenziale | `abandoned small Italian city car, dusty, broken window, seen from above 3/4` (varia colore e modello; una bruciata) |
| ★★ | `siepe.png` | 448×192 (150×42) | Residenziale | `trimmed garden hedge, long, dark green` |
| ★★ | `cassonetto.png` | 192×160 (56×42) | Residenziale | `green municipal garbage bin, lid half open, trash spilling` |
| ★★★ | `albero.png` + `albero_chioma.png` | 128×160 + 384×320 | Parchi, residenziale | tronco: `tree trunk with roots`; chioma: `dense round tree canopy seen from above` (la chioma va disegnata **sopra** i personaggi) |
| ★★ | `lampione.png` | 128×448 | Tutte | `old cast-iron street lamp, warm glowing light` |
| ★ | `cono.png` | 96×128 | Piazza | `orange traffic cone with white stripe` |
| ★★ | `transenna.png` | 384×128 (120×22) | Piazza | `red and white striped construction barrier` |
| ★ | `panchina.png` | 320×160 (96×30) | Varie | `wooden park bench, cast-iron legs` |
| ★★ | `impalcatura.png` | 384×448 (130×70) | Piazza | `construction scaffolding with blue safety net and wooden planks` |
| ★ | `tavolino_bar.png` | 192×160 | Piazza | `round café table with three red plastic chairs` |
| ★★ | `scivolo.png` | 192×448 (60×140) | Florida | `rusty yellow playground slide with blue ladder` |
| ★★ | `altalena.png` | 448×320 (150×26) | Florida | `red metal swing set, two black seats` |
| ★ | `sabbiera.png` | 480×336 (160×110) | Florida | `playground sandbox with wooden border, toy bucket` |
| ★★★ | `laghetto.png` | 768×640 (Ø 260) | San Lorenzo | `small murky pond with lily pads and reeds, dark green water, seen from above` |
| ★ | `canne.png` | 128×160 | San Lorenzo | `clump of cattail reeds` |
| ★ | `tronco.png` | 384×128 (120×30) | San Lorenzo | `fallen mossy log` |
| ★★★ | `scaffale.png` | 704×384 (230×46) | Supermercati | `supermarket shelf, partially looted, colorful products, some boxes fallen` |
| ★★ | `frigo.png` | 448×256 (150×64) | Supermercati | `supermarket freezer chest with glass top, cold blue glow` |
| ★ | `bancale.png` | 224×256 (72×72) | Supermercati | `wooden pallet stacked with water bottle packs` |
| ★★ | `cassa.png` | 448×224 (140×52) | Supermercati | `supermarket checkout counter with conveyor belt and register, green display` |
| ★★★ | `piscina.png` | 1600×800 (520×250) | Piscina | `rectangular swimming pool seen from above, lane ropes red and white, murky green-blue water, white tiled edge` |
| ★★ | `seggiola_bagnino.png` | 192×384 | Piscina | `tall white lifeguard chair with red seat` |
| ★ | `sdraio.png` | 160×288 (44×86) | Piscina | `blue and white striped deck chair, seen from above` |
| ★ | `ombrellone.png` | 448×448 | Piscina | `red and white beach umbrella seen from above` |
| ★★ | `scrivania.png` | 384×256 (120×60) | Municipio | `old office desk with stacks of paper, old computer, rubber stamps` |
| ★ | `archivio.png` | 192×288 (64×44) | Municipio | `grey metal filing cabinet, drawers open, papers` |
| ★★ | `colonna.png` | 224×576 (Ø 56) | Municipio | `neoclassical marble column, cream colored, cracked` |
| ★ | `pianta.png` | 128×192 | Municipio | `potted office plant, terracotta pot` |
| ★★★ | `fontana.png` | 512×384 (Ø 144) | Villa Angeli | `old stone garden fountain with basin, water flowing, mossy` |
| ★★ | `torcia.png` | 96×256 | Villa Angeli | `standing wooden torch with burning flame` |
| ★★ | `rastrelliera.png` | 320×384 | Villa Angeli | `wooden weapon rack with farm tools (shovel, pitchfork, scythe)` |
| ★★ | `bancone_bottega.png` | 512×256 | Villa Angeli | `wooden shop counter with gold coins, jars of preserves, old radio` |
| ★ | `cassa_legno.png` | 192×192 | Villa Angeli | `wooden supply crate` |

---

## 8. Pavimenti (texture ripetibili)

Cartella `assets/pavimenti/` — **512×512, ripetibili su tutti i lati** (*seamless, tileable*). Il gioco li ripete per riempire la stanza (1600×1000).

| ★ | File | Zona | Prompt (dopo il prefisso ambienti) |
|---|---|---|---|
| ★★★ | `villa.png` | Villa Angeli | `seamless tileable gravel and grass garden ground, old stone path` |
| ★★★ | `asfalto.png` | Residenziale | `seamless tileable cracked dark asphalt road with faded white paint` |
| ★★ | `marciapiede.png` | Residenziale | `seamless tileable grey sidewalk tiles` |
| ★★★ | `porfido.png` | Piazza | `seamless tileable porphyry cobblestones in arc pattern, reddish brown` |
| ★★★ | `prato.png` | Florida | `seamless tileable short grass with clover` |
| ★★ | `antitrauma.png` | Florida | `seamless tileable red and green rubber playground tiles` |
| ★★★ | `erba_scura.png` | San Lorenzo | `seamless tileable dark wild grass with dirt patches and small flowers` |
| ★★★ | `piastrelle_super.png` | Supermercati | `seamless tileable large grey-white supermarket floor tiles, dirty, scattered products` |
| ★★★ | `piastrelle_piscina.png` | Piscina | `seamless tileable small light blue pool deck tiles, wet` |
| ★★★ | `marmo.png` | Municipio | `seamless tileable checkered marble floor, cream and dark red, veined` |
| ★★ | `tappeto_rosso.png` (256×512) | Municipio | `seamless vertical red carpet with gold borders` |
| ★★ | `macchie.png` (512×512, trasparente) | Tutte | `green toxic goo splatters, transparent background` (sparse sopra il pavimento) |

---

## 9. Facciate (muro in alto nelle stanze)

Cartella `assets/facciate/` — **2048×256**, sfondo trasparente sopra la linea del tetto. Lascia **aperture ad arco** alla stessa altezza dove andranno le porte (il gioco le disegna sopra), oppure fai la facciata continua e il gioco ci sovrappone l'arco.

| ★ | File | Prompt |
|---|---|---|
| ★★★ | `villa_angeli.png` | `facade of an ochre Italian country villa at night, green wooden shutters, warm lit windows, boarded up with planks, sign "VILLA ANGELI", red tiled roof` |
| ★★★ | `residenziale.png` | `row of small Italian terraced houses at night, tiled roofs, some lit windows, garages, broken fences` |
| ★★★ | `piazza.png` | `Italian town square arcade (portici) at night, shop signs BAR TABACCHI FARMACIA, flickering lights` |
| ★★ | `florida.png` | `park fence with colorful bunting flags, dark trees behind, sign "PARCO FLORIDA"` |
| ★★ | `san_lorenzo.png` | `dense dark trees and wooden park fence, wooden sign "PARCO SAN LORENZO", lake mist` |
| ★★★ | `coop.png` / `famila.png` | `supermarket storefront at night, sliding glass doors, big sign "COOP"` (e "FAMILA"), offer posters |
| ★★ | `piscina.png` | `municipal swimming pool building, tiled wall, big windows, sign "PISCINA COMUNALE"` |
| ★★★ | `municipio.png` | `neoclassical Italian town hall at night, columns, pediment with clock, Italian flag, sign "MUNICIPIO"` |
| ★★ | `porta_aperta.png` (256×256) | `stone archway opening glowing with warm light` |
| ★★ | `porta_chiusa.png` (256×256) | `stone archway barricaded with wooden planks` |

---

## 10. Proiettili ed effetti

Cartella `assets/proiettili/` — **64×64** (rivolti a destra se hanno una direzione). Il gioco aggiunge scia e bagliore.

| File | Prompt |
|---|---|
| `sasso.png` | `small grey stone` |
| `chiodo.png` | `steel nail, horizontal` |
| `pallino.png` | `small lead shotgun pellet` |
| `lettera.png` | `white envelope with red wax seal` |
| `mattone.png` | `red clay brick` |
| `pungiglione.png` | `red glowing stinger` |
| `amo.png` | `metal fishing hook` |
| `lattina.png` / `bottiglia.png` / `pomodoro.png` | `red tin can` / `green glass bottle` / `ripe tomato` |
| `timbro.png` | `red rubber stamp mark "VISTO"` |
| `caramella.png` | `wrapped candy, colorful` |
| `buono.png` | `yellow discount coupon "-50%"` |
| `goccia.png` | `blue water droplet` |
| `foglio.png` | `sheet of paper with text lines` |
| `accetta.png` (96×96) | `forester's hand axe` |
| `betoniera.png` (256×192) | `orange cement mixer drum on wheels` |
| `proiettile.png` | `glowing blue energy bullet` |

---

## 11. Interfaccia e icone

Cartella `assets/ui/`.

| ★ | File | Misura | Prompt |
|---|---|---|---|
| ★★★ | `titolo_sfondo.png` | 1920×1080 | `night panorama of a small Italian Po Valley town, church bell tower, grain silos, foggy fields, toxic green moon, survivor with gas mask in foreground, cinematic` |
| ★★★ | `logo.png` | 1024×384 | `game logo "PEGOGNAGA" in ornate golden serif letters, subtitle "L'Ultima Maschera" in green, gas mask emblem` (poi correggi le lettere se l'AI le sbaglia) |
| ★★ | `besi.png` | 64×64 | `golden coin with letter B embossed` |
| ★★ | `ricompensa_potenziamento.png` | 128×128 | `glowing golden gear orb with teal core` |
| ★★ | `ricompensa_besi.png` | 128×128 | `stack of golden coins` |
| ★★ | `ricompensa_cura.png` | 128×128 | `cotechino sausage slices on mashed potatoes, steaming` |
| ★★ | `ricompensa_boss.png` | 128×128 | `zombie skull with red glowing eyes` |
| ★★★ | `antidoto.png` | 128×192 | `glass vial with glowing green liquid, metal cap` |
| ★★ | `patrono_ines.png`, `_tullio`, `_gina`, `_bruno`, `_dora` | 128×128 | icone: cuore, ingranaggio, croce, bottiglia, provetta, `glowing emblem icon` |

---

## 12. Ordine di lavoro consigliato

1. **Stile di riferimento:** `giocatore1`, `ciabattone`, `asfalto`, `residenziale`. Sistema prompt e riferimenti finché ti piacciono.
2. **Prima zona completa:** nemici, boss, oggetti e pavimento dei Quartieri Residenziali, più Villa Angeli. Così puoi provare il gioco con grafica nuova dall'inizio.
3. **Le altre zone**, una alla volta, nell'ordine del percorso.
4. **Rifiniture:** ritratti, icone, proiettili, versioni "fase 2" dei boss.

### Controllo prima di consegnare un file
- [ ] Sfondo davvero trasparente (non a scacchi "disegnati": capita con l'AI. Se succede, usa remove.bg o Photopea)
- [ ] Rivolto a destra, piedi in basso al centro
- [ ] Nome del file e cartella come nella scheda
- [ ] Luce dall'alto a sinistra, contorno scuro
- [ ] Misura del file come indicata (più grande va bene, il gioco riduce)
