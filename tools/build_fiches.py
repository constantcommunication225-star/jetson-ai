import pdfplumber, re, json, sys
SRC=sys.argv[1]; OUT=sys.argv[2]; NIV=sys.argv[3]; MAT=sys.argv[4]; TAG=sys.argv[5]
pdf=pdfplumber.open(SRC)
def cl(c): return re.sub(r'\s*\n\s*',' ',(c or '')).strip()
def page_txt(p):
    out=[]
    for t in p.extract_tables():
        for r in t:
            cells=[cl(c) for c in r]
            if not any(cells): continue
            if cells[0].startswith('Moments'): continue
            nz=[c for c in cells if c]
            if len(nz)==1 and len(cells)>1: out.append('\n## '+nz[0]); continue
            if len(cells)==5:
                a=['Moment','Stratégie','Professeur','Élèves','Trace écrite']
                out.append(' ‖ '.join('%s : %s'%(k,c) for k,c in zip(a,cells) if c))
            else: out.append(' ‖ '.join(c for c in cells if c))
    # texte hors tableaux
    txt=p.filter(lambda o: o.get('object_type')!='char' or True).extract_text() or ''
    return '\n'.join(out), txt
docs=[]; cur=None; lecon=''; pre=[]
def flush():
    global cur
    if cur: docs.append(cur); cur=None
for i,p in enumerate(pdf.pages):
    tb,tx=page_txt(p)
    m=re.search(r'Le[cç]on\s*(\d+)\s*:\s*([^\n]+)',tx)
    first=(p.extract_tables() or [[['']]])[0][0][0] or ''
    if first.startswith('Discipline :') :
        flush()
        sm=re.search(r'S[ée]ance\s*(\d+)\s*/\s*(\d+)\s*:\s*([^\n]+)',tx)
        lm=re.search(r'Le[cç]on\s*(\d+)\s*:\s*([^\n]+)',tx)
        if lm and 'Durée' not in lm.group(2): lecon='Leçon %s : %s'%(lm.group(1),lm.group(2).strip().rstrip('.'))
        titre='Séance %s/%s : %s'%(sm.group(1),sm.group(2),sm.group(3).strip()) if sm else (tx.split('\n')[0].strip()[:90] or 'Fiche')
        cur={'lecon':lecon,'titre':titre,'txt':[]}
        # en-tête (supports, habiletés, situation) = texte brut avant "Déroulement"
        head=tx.split('Déroulement de la séance')[0]
        cur['txt'].append(head.strip())
        cur['txt'].append('Déroulement :')
        cur['txt'].append(tb)
    elif cur is not None and 'Moments' in (p.extract_tables() or [[['']]])[0][0][0]:
        cur['txt'].append(tb)
    else:
        # couverture / infos générales / répartition
        flush()
        pre.append((i,tx,tb))
flush()
# regrouper pages d'informations par leçon
info={}
for i,tx,tb in pre:
    m=re.search(r'LEÇON\s*(\d+)\s*:\s*([^\n]+)',tx)
    if m: info['cur']='Leçon %s : %s'%(m.group(1),m.group(2).strip().rstrip('.'))
    info.setdefault(info.get('cur','?')+'#',[]).append(tx)
res=[]
for d in docs:
    res.append({'lecon':'%s – %s'%(d['lecon'],d['titre']),'texte':'\n'.join(d['txt'])})
for k,v in info.items():
    if k.endswith('#'): res.append({'lecon':k[:-1]+' – Informations générales, habiletés et répartition des séances','texte':'\n'.join(v)})
json.dump(res,open(OUT,'w'),ensure_ascii=False)
print(len(docs),'séances',len(res)-len(docs),'infos', sum(len(r['texte']) for r in res)//1000,'k')
