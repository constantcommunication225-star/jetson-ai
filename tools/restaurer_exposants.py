"""Remet les exposants (^) dans les fiches 4e en s'alignant sur une extraction qui les conserve."""
import json,re,sys
mine=json.load(open(sys.argv[1]));corp=sys.argv[2]
def strip(m):
    out=[];idx=[];i=0;n=len(m)
    while i<n:
        c=m[i]
        if c in '^_' and i+1<n:
            if m[i+1]=='(':
                depth=1;k=i+2
                while k<n and depth:
                    depth+= (m[k]=='(')-(m[k]==')');k+=1
                for q in range(i+2,k-1): out.append(m[q]);idx.append(q)
                i=k;continue
            out.append(m[i+1]);idx.append(i+1);i+=2;continue
        out.append(c);idx.append(i);i+=1
    return ''.join(out),idx
bylec={}
for r in mine:
    k=re.match(r'Leçon (\d+)',r['lecon']).group(1)
    bylec.setdefault(k,[]).append(r['texte'])
S={}
for k,v in bylec.items():
    orig='\n'.join(v);s,ix=strip(orig);S[k]=(s,ix,orig)
d=[json.loads(l) for l in open(corp,encoding='utf8')]
n=0;marks=0
for x in d:
    if x['niveau']=='4e' and x['matiere']=='Mathématiques' and 'Fiches 4e Maths' in x['source']:
        k=re.match(r'Leçon (\d+)',x['lecon']).group(1)
        s,ix,orig=S[k];T=x['texte'];out=[];p=0;L=len(T);A=30
        while p<L:
            q=s.find(T[p:p+A]) if L-p>=A else -1
            if q<0: out.append(T[p]);p+=1;continue
            e=A
            while p+e<L and q+e<len(s) and T[p+e]==s[q+e]: e+=1
            a=ix[q];b=ix[q+e-1]+1
            while b<len(orig) and orig[a:b].count('(')>orig[a:b].count(')') and orig[b]==')': b+=1
            out.append(orig[a:b]);p+=e
        new=''.join(out)
        if new!=T: n+=1;marks+=new.count('^')-T.count('^')
        x['texte']=new
open(corp,'w',encoding='utf8').write('\n'.join(json.dumps(x,ensure_ascii=False) for x in d)+'\n')
print('docs modifiés',n,'exposants ajoutés',marks)
