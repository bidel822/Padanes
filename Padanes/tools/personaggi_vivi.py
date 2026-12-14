"""Personaggi vivi in 3D: giocatori (tuta + casco), giocatori a viso scoperto per la zona sicura,
sopravvissuti di Villa Angeli (npc1..npc8). Texture da art/texture_personaggi (tools/tavole_personaggi.py).

Lo chiama tools/umanoidi.py in --glb per le chiavi di VIVI, oppure da solo:
  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/personaggi_vivi.py -- [chiavi...]

Ritocchi ai modelli perche' seguano le tavole:
  casco -> niente sciarpa ne' falde del cappotto (e' una tuta), ginocchiere, lampada sul casco;
  viso  -> corpo con la testa scoperta, capelli e cappelli come volumi veri (proiettati con la stessa
           zona della testa), gonne per Ines/Gina/Wanda, pancia per Bruno.
"""
import bpy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import umanoidi as U  # noqa: E402
import atlas  # noqa: E402

SRC = os.path.normpath(os.path.join(HERE, '..', 'art', 'texture_personaggi'))
MASK = U.MASK
IDLE = {'idle': 8}
d = U.d

# chiave del modello -> tavola, corpo e ritocchi
VIVI = {
    'giocatore1': dict(tav='giocatore1_casco', body='casco', anims=MASK, lamp='#fff1b0'),
    'giocatore2': dict(tav='giocatore2_casco', body='casco', anims=MASK, lamp='#fff1b0'),
    'giocatore1_sicuro': dict(tav='giocatore1_sicuro', body='viso', anims=MASK, skin='#d6a682', hair='corti'),
    'giocatore2_sicuro': dict(tav='giocatore2_sicuro', body='viso', anims=MASK, skin='#eec4aa', hair='coda'),
    'npc1': dict(tav='npc1_ines', body='viso', anims=IDLE, skin='#e8bea8', hair='crocchia', skirt=0.62, small=0.94, legs='#6e4a52'),
    'npc2': dict(tav='npc2_tullio', body='viso', anims=IDLE, skin='#c4926c', hair='corti', big=True),
    'npc3': dict(tav='npc3_gina', body='viso', anims=IDLE, skin='#eec4aa', hat='velo', skirt=0.95, legs='#1e1e26'),
    'npc4': dict(tav='npc4_dora', body='viso', anims=IDLE, skin='#d6a682', hair='caschetto'),
    'npc5': dict(tav='npc5_bruno', body='viso', anims=IDLE, skin='#ecb096', hat='coppola', big=True, belly=True),
    'npc6': dict(tav='npc6_aldo', body='viso', anims=IDLE, skin='#d6a682', hat='bustina'),
    'npc7': dict(tav='npc7_wanda', body='viso', anims=IDLE, skin='#eec4aa', hair='ricci', skirt=0.45, legs='#eec4aa'),
    'npc8': dict(tav='npc8_ivano', body='viso', anims=IDLE, skin='#c4926c', hair='corti', hat='berretto'),
}
KEEP_CASCO = ('Ghiera0.048', 'Ghiera-0.048', 'Filtro maschera', 'Bocchettone')

# tavole disegnate (art/texture_personaggi/originali): modello su misura dalle sagome, come gli zombi del primo livello
_SHOE = lambda b: [dict(objs=(f'Scarpa{s}',), mode='side', L=b, R=b, lh=False, rh=False) for s in 'SD']  # noqa: E731
_BOOT = lambda b: [dict(objs=(f'Stivale{s}', f'StivaleGambale{s}'), mode='side', L=b, R=b, lh=False, rh=False) for s in 'SD']  # noqa: E731
SOPR = {
    '1': dict(sheet='sopravvissuto1_tuta_blu', sleeve='short', glove=True, feet='combat', left=True, waist=0.34, leg_hem=0.2,
              skin_box=[[532, 668, 584, 712], [617, 668, 672, 712]], rules=_BOOT([511, 871, 628, 976])),
    '2': dict(sheet='sopravvissuto2_tuta_oliva', sleeve='long', glove=True, feet='combat', left=True, waist=0.34, leg_hem=0.2,
              skin_box=[[826, 872, 902, 963], [826, 872, 902, 963]], rules=_BOOT([516, 867, 642, 976])),   # manica lunga: la stoffa del campione
}
CASCO = dict(views=('casco_f', 'casco_p', 'casco_b'), k_head=0.0019, zbot=-0.1, neck_r=0.056, neck_ext=0.1)
VISO = dict(k_head=0.0018, neck_ext=0.07, neck_t=(0.6, 0.8))
# NPC di Villa Angeli: k_head e zbot dal disegno (dove sta il mento), neck_t = dove cercare il collo
_P = lambda i, x0, y0, x1, y1: [[i, x0, y0, x1, y1], [i, x0, y0, x1, y1]]  # noqa: E731  stoffa delle maniche lunghe (dal busto)
NPC = {
    'npc1': dict(sheet='disegno_npc1_ines', sleeve='long', fore_cloth=True, feet='combat', left=True, waist=0.31, leg_hem=0.2,
                 k_head=0.0016, zbot=-0.233, neck_t=(0.57, 0.75), skin_box=_P(3, 0.1, 0.55, 0.2, 0.75), rules=_BOOT([529, 891, 610, 1004])),
    'npc2': dict(sheet='disegno_npc2_tullio', sleeve='long', fore_cloth=True, feet='combat', left=True, waist=0.36, leg_hem=0.2,
                 k_head=0.00156, zbot=-0.142, neck_t=(0.75, 0.95), skin_box=_P(3, 0.08, 0.5, 0.18, 0.7), rules=_BOOT([562, 857, 707, 976])),
    'npc3': dict(sheet='disegno_npc3_gina', sleeve='long', fore_cloth=True, feet='combat', left=False, waist=0.31, leg_hem=0.2,
                 k_head=0.0016, zbot=-0.252, neck_t=(0.5, 0.7), skin_box=_P(3, 0.1, 0.5, 0.2, 0.75), rules=_BOOT([585, 873, 711, 976])),
    'npc4': dict(sheet='disegno_npc4_dora', sleeve='long', fore_cloth=True, feet='sneaker', left=False, waist=0.31, leg_hem=0.05,
                 k_head=0.00134, zbot=-0.173, neck_t=(0.68, 0.85), skin_box=_P(3, 0.08, 0.45, 0.18, 0.7), rules=_SHOE([533, 916, 654, 977])),
    'npc5': dict(sheet='disegno_npc5_bruno', sleeve='elbow', feet='sneaker', left=True, waist=0.38, leg_hem=0.05,
                 k_head=0.0014, zbot=-0.166, neck_t=(0.7, 0.88), rules=_SHOE([548, 872, 626, 975])),
    'npc6': dict(sheet='disegno_npc6_aldo', sleeve='short', feet='welly', left=True, waist=0.35, leg_hem=0.38,
                 k_head=0.00148, zbot=-0.17, neck_t=(0.7, 0.88), rules=_BOOT([568, 873, 656, 974])),
    'npc7': dict(sheet='disegno_npc7_wanda', sleeve='short', feet='sneaker', left=True, waist=0.3, leg_hem=0.05, hem=0.98,
                 k_head=0.00144, zbot=-0.221, neck_t=(0.62, 0.8), rules=_SHOE([564, 910, 664, 978])),
    'npc8': dict(sheet='disegno_npc8_ivano', sleeve='long', fore_cloth=True, feet='combat', left=True, waist=0.35, leg_hem=0.2,
                 k_head=0.0015, zbot=-0.148, neck_t=(0.75, 0.92), skin_box=_P(3, 0.06, 0.5, 0.16, 0.72), rules=_BOOT([543, 852, 657, 984])),
}
for _k, _c in NPC.items():
    VIVI[_k]['misura'] = dict(_c, neck_ext=0.07)
for _n in ('1', '2'):
    VIVI[f'giocatore{_n}']['misura'] = dict(SOPR[_n], **CASCO)
    VIVI[f'giocatore{_n}_sicuro']['misura'] = dict(SOPR[_n], **VISO)


def _spec(v):
    if v['body'] == 'casco':
        n = v['tav'][len('giocatore')]
        return dict(U.SPECS[f'giocatore{n}'], anims=v['anims'])
    s = dict(kind='zombie', skin=v['skin'], shirt='#888888', pants='#555555', anims=v['anims'])
    if v.get('skirt'):
        s['skirt'] = v['skirt']
    if v.get('big'):
        s['big'] = True
    return s


def _remove(names):
    for o in list(U.COLL.objects):
        if o.type == 'MESH' and o.name.split('.')[0] in names:
            bpy.data.objects.remove(o)


def _pre(v):
    """Ritocchi prima della proiezione (parti che fanno parte del corpo)."""
    if v['body'] == 'casco':
        _remove(('Sciarpa', 'Coda sciarpa', 'Falde'))
    if v.get('belly'):
        o = U.ellipsoid('Pancia', (0.16, 0.17, 0.19), U.plain('Maglia pancia', (0.5, 0.2, 0.25)), U.PIV['Schiena'], (0.07, 0, 0.15))
        # la pancia deve prendere la tavola del busto: materiale 'Maglia'
        mat = next((m for m in bpy.data.materials if m.name.startswith('Maglia')), None)
        if mat:
            o.data.materials.clear(); o.data.materials.append(mat)


def _post(v, key):
    """Parti aggiunte dopo la proiezione: capelli e cappelli prendono la zona della testa, il resto ha i suoi materiali."""
    H = U.PIV['Testa']
    if v['body'] == 'casco':
        pads = U.plain('Ginocchiere', U.lin('#3a3a3c'), rough=0.6)
        for side in ('S', 'D'):
            U.rbox(f'Ginocchiera{side}', (0.05, 0.11, 0.11), pads, U.PIV[f'Ginocchio{side}'], (0.06, 0, -0.01), bevel=0.02)
        U.rbox('Lampada', (0.03, 0.06, 0.03), U.plain('Lampada casco', U.lin('#404044'), rough=0.4), H, (0.105, 0, 0.13), bevel=0.008)
        U.tube('Luce lampada', 0.017, 0.017, 0.012, U.plain('Luce casco', (0.05, 0.05, 0.04), emit=U.lin(v['lamp']), strength=6.0),
               H, (0.12, 0, 0.13), rot=(0, d(90), 0), down=False)
        return
    hair = []
    m = U.plain('Capelli provvisori', (0.2, 0.2, 0.2))
    st = v.get('hair')
    if st == 'corti':
        hair.append(U.ellipsoid('Capelli', (0.104, 0.1, 0.1), m, H, (-0.005, 0, 0.04)))
    elif st == 'caschetto':
        hair.append(U.ellipsoid('Capelli', (0.108, 0.106, 0.115), m, H, (-0.012, 0, 0.02)))
    elif st == 'coda':
        hair.append(U.ellipsoid('Capelli', (0.104, 0.1, 0.1), m, H, (-0.005, 0, 0.04)))
        hair.append(U.tube('Coda capelli', 0.03, 0.018, 0.14, m, H, (-0.1, 0, 0.06), rot=(0, d(-25), 0)))
    elif st == 'crocchia':
        hair.append(U.ellipsoid('Capelli', (0.104, 0.1, 0.1), m, H, (-0.005, 0, 0.04)))
        hair.append(U.ellipsoid('Crocchia', (0.045, 0.045, 0.038), m, H, (-0.045, 0, 0.13)))
    elif st == 'ricci':
        hair.append(U.ellipsoid('Capelli', (0.125, 0.112, 0.12), m, H, (-0.05, 0, 0.055)))
    hat = v.get('hat')
    if hat == 'coppola':
        hair.append(U.ellipsoid('Coppola', (0.112, 0.106, 0.05), m, H, (0.0, 0, 0.1)))
        hair.append(U.ellipsoid('Visiera coppola', (0.05, 0.08, 0.012), m, H, (0.1, 0, 0.078)))
    elif hat == 'berretto':
        hair.append(U.ellipsoid('Berretto', (0.108, 0.102, 0.07), m, H, (0.0, 0, 0.075)))
        hair.append(U.ellipsoid('Visiera berretto', (0.06, 0.075, 0.01), m, H, (0.115, 0, 0.06)))
    elif hat == 'bustina':
        hair.append(U.tube('Bustina', 0.103, 0.1, 0.075, m, H, (0.0, 0, 0.065), down=False, sy=0.96))
    elif hat == 'velo':
        # il velo e' un tessuto nero unito: il viso e la fascia bianca restano quelli della tavola
        vm = U.plain('Velo', U.lin('#1e1e28'), rough=0.8)
        U.ellipsoid('Velo', (0.112, 0.108, 0.13), vm, H, (-0.02, 0, 0.01))
        U.rbox('Velo dietro', (0.035, 0.19, 0.24), vm, H, (-0.1, 0, -0.07), bevel=0.02)
    if hair:
        _project_head(key, hair)
    if v.get('legs'):
        # gambe sotto la gonna: calze o pelle (atlas le colora col centro delle braccia della tavola)
        for mt in bpy.data.materials:
            if mt.name.startswith('Pelle tavola') and mt.node_tree:
                b = next(n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                b.inputs['Base Color'].default_value = (*U.lin(v['legs']), 1)


def _project_head(tav, objs):
    """Stessa proiezione della testa (ingombro della testa senza i nuovi volumi)."""
    bpy.context.view_layer.update()
    base = [o for o in U.COLL.objects if o.type == 'MESH' and o not in objs and atlas.group_of(o) == 'head'
            and not o.name.startswith(atlas.HEAD_OWN)]
    lo, hi = atlas._bbox(base)
    c = (lo + hi) * 0.5
    R = atlas.regions(tav)
    mat = atlas.material(tav)
    for o in objs:
        atlas._project(o, 'head', R, lo, hi, c, False)
        o.data.materials.clear(); o.data.materials.append(mat)


def build_misura(key, v):
    """Corpo da zombi di base rifatto su misura dalle sagome della tavola disegnata, poi proiezione esatta."""
    cfg = v['misura']
    U.clear(); U.ROD[0] = False
    co = U.stage()
    M = U.build(dict(kind='zombie', skin=v.get('skin', '#d6a682'), shirt='#888888', pants='#555555', anims=v['anims']))
    U.su_misura(M, cfg['sheet'], cfg)
    U.reset(); bpy.context.view_layer.update()
    old = atlas.SRC
    atlas.SRC = SRC; atlas._REG = None
    try:
        U.su_misura_texture(cfg['sheet'], cfg)
    finally:
        atlas.SRC = old; atlas._REG = None
    return v, co


def build(key):
    v = VIVI[key]
    if v.get('misura'):
        return build_misura(key, v)
    U.clear(); U.ROD[0] = False
    co = U.stage()
    spec = _spec(v)
    root_scale = v.get('small')
    U.build(spec)
    if root_scale:
        U.PIV['Radice'].scale = tuple(s * root_scale for s in U.PIV['Radice'].scale)
    _pre(v)
    U.reset(); bpy.context.view_layer.update()
    old = atlas.SRC, atlas.BODY
    atlas.SRC = SRC
    atlas.BODY = old[1] + ('Cappotto', 'Pantaloni', 'Cappuccio')
    try:
        atlas.apply(v['tav'], U.COLL, keep=KEEP_CASCO if v['body'] == 'casco' else ())
        _post(v, v['tav'])
    finally:
        atlas.SRC, atlas.BODY = old
    return v, co


def export(key):
    import glb_export as GX
    v, _ = build(key)
    GX.bake_anims(list(U.PIV.values()), v['anims'], lambda a, i, n: U.pose(a, i, n))
    U.reset()
    return GX.export(key, U.COLL, v['anims'], {'kind': 'mask'})


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    keys = [a for a in argv if not a.startswith('--')] or list(VIVI)
    import glb_export as GX
    out = {k: export(k) for k in keys}
    GX.write_index()
    print('@@JSON@@' + json.dumps({'ok': True, 'glb': out}))
