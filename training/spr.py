# Collect real open-source sprites: glowing effects vs solid things
import struct,numpy as np,cv2,glob,pickle
GL='APBX APLS BAL1 BAL2 BAL7 BEXP BFE1 BFE2 BFS1 FATB FBXP FIRE IFOG TFOG MANF PLSE PLSS PLSF PLSG MISF PISF SHTF'.split(); TOR='TBLU TGRN TRED SMBT SMGT SMRT CAND CBRA FCAN'.split(); P,N=[],[]
for w in('freedoom1','freedoom2'):
    f=open(f'/usr/share/games/doom/{w}.wad','rb').read(); n,o=struct.unpack('<ii',f[4:12]); L=[(*struct.unpack('<ii',f[o+i*16:o+i*16+8]),f[o+i*16+8:o+i*16+16].rstrip(b'\0').decode()) for i in range(n)]; nm=[x[2] for x in L]; pal=np.frombuffer(f,np.uint8,768,L[nm.index('PLAYPAL')][0]).reshape(256,3)
    for a,s,m in L[nm.index('S_START')+1:nm.index('S_END')]:
        if s<12: continue
        W,H=struct.unpack('<HH',f[a:a+4]); 
        if not(3<W<200 and 3<H<200): continue
        im=np.zeros((H,W,4),np.uint8); 
        for x in range(W):
            p=a+struct.unpack('<i',f[a+8+4*x:a+12+4*x])[0]
            while f[p]!=255: t,l=f[p],f[p+1]; c=np.frombuffer(f,np.uint8,l,p+3); e=min(H,t+l); im[t:e,x,:3]=pal[c[:e-t]]; im[t:e,x,3]=255; p+=l+4
        k=m[:4]
        if k in GL or (k=='MISL' and m[4] in 'BCD'): P.append(im)
        elif k in TOR: # flame on a stand: only its bright, coloured top glows
            q=im.astype(int); v=q[...,:3].max(2); g=(v>120)&(np.arange(H)[:,None]<H*.45)&(im[...,3]>0); im=im.copy(); P.append(np.dstack([im[...,:3],np.where(g,255,np.where(im[...,3]>0,128,0)).astype(np.uint8)]))
        elif k not in('CEYE','FSKU','SKUL','MISL','PUFF','VILE','CYBR'): N.append(im)
T='/home/claude/dl/tux/mods/tuxemon/'; bg=[]
for f in glob.glob(T+'**/*.png',recursive=True):
    i=cv2.imread(f,-1)
    if i is None or i.ndim<3: continue
    if i.shape[2]==4: i=i[...,[2,1,0,3]]
    else: i=np.dstack([i[...,::-1],np.full(i.shape[:2],255,np.uint8)])
    if 'tilesets' in f: bg.append(i)
    elif 'sprites' in f and 6<=min(i.shape[:2]) and max(i.shape[:2])<=260 and (i[...,3]<128).mean()>.05: N.append(i)
print(len(P),len(N),len(bg)); pickle.dump((P,N,bg),open('v8/spr.pkl','wb'))
def sh(L,n,r): 
    o=np.zeros((n*64,16*64,3),np.uint8)+30
    for k in range(n*16): i=L[r.integers(len(L))]; s=min(1,60/max(i.shape[:2])); i=cv2.resize(i,None,fx=s,fy=s,interpolation=0)[:64,:64]; h,w=i.shape[:2]; q=o[k//16*64:k//16*64+h,k%16*64:k%16*64+w]; q[:]=np.where(i[...,3:]>0,i[...,:3],q)
    return o
r=np.random.default_rng(0); cv2.imwrite('/tmp/s/sp.png',np.vstack([sh(P,6,r),sh(N,6,r)])[...,::-1])
