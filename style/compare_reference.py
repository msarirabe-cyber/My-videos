#!/usr/bin/env python3
"""Compare a rendered video against the 9 reference Shorts (numbers in style/ref_stats.json).
Usage: python3 style/compare_reference.py my_video.mp4
Prints FULL-VIDEO and FIRST-4-SECONDS tables with PASS / TOO LOW / TOO HIGH for every measure.
Target = inside the reference range (min-max of the 9 references). Needs opencv-python + numpy."""
import cv2,numpy as np,json,sys,os,subprocess,tempfile
def analyze(p):
    cap=cv2.VideoCapture(p); fps=cap.get(cv2.CAP_PROP_FPS); prev=None; Z=[];P=[];SH=[];CM=[];CUT=[];D=[]
    while True:
        ok,f=cap.read()
        if not ok: break
        g=cv2.resize(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),(180,320))
        SH.append(cv2.Laplacian(g[20:220],cv2.CV_64F).var())
        e=np.abs(cv2.Laplacian(g[:225],cv2.CV_64F)); e=cv2.GaussianBlur(e,(0,0),8); ys,xs=np.mgrid[0:225,0:180]; t=e.sum()+1e-6
        CM.append(((e*xs).sum()/t/180,(e*ys).sum()/t/320))
        if prev is not None:
            sc,tx,ty=1,0,0
            pts=cv2.goodFeaturesToTrack(prev,250,0.01,5)
            if pts is not None and len(pts)>15:
                nxt,st,_=cv2.calcOpticalFlowPyrLK(prev,g,pts,None); a=pts[st.ravel()==1]; b=nxt[st.ravel()==1]
                if len(a)>12:
                    M,inl=cv2.estimateAffinePartial2D(a,b)
                    if M is not None and inl.sum()>8:
                        sc=float(np.hypot(M[0,0],M[1,0])); tx=float(M[0,2]+(sc-1)*90)/180; ty=float(M[1,2]+(sc-1)*160)/320
            hc=cv2.compareHist(cv2.calcHist([g],[0],None,[32],[0,256]),cv2.calcHist([prev],[0],None,[32],[0,256]),cv2.HISTCMP_CORREL)
            Z.append(np.log(sc)*fps*100); P.append(np.hypot(tx,ty)*fps*100); CUT.append(hc<0.6); D.append(float(np.mean(cv2.absdiff(g,prev))))
        else: Z.append(0);P.append(0);CUT.append(False);D.append(0)
        prev=g
    Z=np.array(Z);P=np.array(P);SH=np.array(SH);CM=np.array(CM);dur=len(Z)/fps
    k=max(1,int(fps/3)); zs=np.convolve(Z,np.ones(k)/k,'same'); ps=np.convolve(P,np.ones(k)/k,'same')
    az=np.abs(zs); sp=az+ps*0.6
    still=np.mean((np.abs(Z)<0.08*fps)&(P<0.12*fps)&(np.array(D)<1.2))
    s3=np.convolve(np.abs(Z)+P*0.6,np.ones(3)/3,'same'); fast=s3>70
    B=[];i=0
    while i<len(fast):
        if fast[i]:
            j=i
            while j<len(fast) and fast[j]: j+=1
            if j-i>=3: B.append((i,j))
            i=j
        else: i+=1
    lens=[(b-a)/fps for a,b in B]; prof=[]
    for a,b in B:
        seg=s3[a:b]; prof.append(np.interp(np.linspace(0,1,10),np.linspace(0,1,len(seg)),seg/seg.max()))
    calm=sp<30
    cuts=[i for i in range(1,len(CUT)) if CUT[i] and not CUT[i-1]]
    return dict(still=still*100,zmed=np.median(az),z90=np.percentile(az,90),pmed=np.median(ps),p90=np.percentile(ps,90),
        every=dur/max(1,len(B)),flen=np.median(lens) if lens else 0,
        sharp=np.median(SH[fast])/np.median(SH[calm]) if fast.any() and calm.any() else 1,
        cx=np.median(CM[calm,0]) if calm.any() else 0.5,cy=np.median(CM[calm,1]) if calm.any() else 0.4,centre=np.mean(np.abs(CM[calm,0]-0.5)<0.12)*100 if calm.any() else 0,
        cutrate=len(cuts)/dur*30,push=np.mean(zs>4)*100,pull=np.mean(zs<-4)*100,
        jerk=np.median(np.abs(np.diff(sp))[calm[1:]]) if calm[1:].any() else 0,
        ease=list(np.mean(prof,axis=0)) if prof else [0]*10, cut_times=[round(c/fps,2) for c in cuts])
NAMES={"still":"% still frames","zmed":"zoom speed median %/s","z90":"zoom speed p90 %/s","pmed":"sideways speed median %/s","p90":"sideways speed p90 %/s",
 "every":"a fast move every (s)","flen":"fast move length (s)","sharp":"sharpness in fast moves (x calm)","cx":"subject x (0.5=centre)","cy":"subject y (0.35-0.45)",
 "centre":"% calm frames subject in middle third","cutrate":"hard cuts per 30 s","push":"% time pushing in","pull":"% time pulling back","jerk":"speed jitter in calm"}
def table(tag,ref,o):
    print(f"\n=== {tag} ===\n{'measure':40s} {'REF range':>16s} {'OURS':>8s}  RESULT"); bad=0
    for k,n in NAMES.items():
        lo,hi=ref[k]['min'],ref[k]['max']; v=o[k]; r="PASS" if lo<=v<=hi else ("TOO LOW" if v<lo else "TOO HIGH"); bad+=r!="PASS"
        print(f"{n:40s} {lo:7.2f}-{hi:7.2f} {v:8.2f}  {r}")
    print("ease REF :"," ".join(f"{x:.2f}" for x in ref['ease'])); print("ease OURS:"," ".join(f"{x:.2f}" for x in o['ease']))
    print("cut times:",o['cut_times']); print(f"OUT OF RANGE: {bad}"); return bad
if __name__=="__main__":
    v=sys.argv[1]; ref=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ref_stats.json')))
    tmp=os.path.join(tempfile.mkdtemp(),'first4.mp4'); subprocess.run(['ffmpeg','-v','error','-y','-t','4','-i',v,'-an','-c:v','libx264','-crf','12',tmp],check=True)
    b=table("FULL VIDEO",ref['full'],analyze(v))+table("FIRST 4 SECONDS",ref['first4s'],analyze(tmp))
    sys.exit(0 if b==0 else 1)
