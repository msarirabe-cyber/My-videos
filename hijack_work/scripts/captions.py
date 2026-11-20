"""word-timed captions (Whisper) -> ASS: white bold, black outline, 2-3 words, lower-middle"""
import json, re
ROOT='/home/user/My-videos/hijack_work'
W=json.load(open(ROOT+'/work/words.json'))
def ts(t):
    h=int(t//3600); m=int(t%3600//60); s=t%60
    return f'{h}:{m:02d}:{s:05.2f}'
GROUPS="""They were|watching TV|when suddenly|the screen|went black.|And then,|a man in|a rubber mask|and sunglasses|appeared,|swaying|in front of|a spinning|metal wall|with a|horrible,|eerie sound.|After 25|seconds,|he was gone.|Two hours later,|people watching|a different channel|got the same|creepy man again.|This time|he stayed|for 90 seconds,|laughing,|mumbling nonsense,|and humming|cartoon songs|in a distorted|voice.|And at the end,|someone spanked him|with a flyswatter.|Then the|screen went black.|The FBI|investigated.|The government|investigated.|But nobody|ever found out|who he was|or why|he did it.|So somewhere|out there,|he might|still be|watching.|If you've|ever had|a creepy encounter,|post it|in the comments,|and I'll make|the spookiest one|into my|next video.""".split('|')
chunks=[]; i=0
for g in GROUPS:
    n=len(g.split()); chunks.append(W[i:i+n]); i+=n
assert i==len(W), (i,len(W))
lines=[]
for k,c in enumerate(chunks):
    a=c[0][1]; b=c[-1][2]
    nxt=chunks[k+1][0][1] if k+1<len(chunks) else b+0.6
    b=min(max(b+0.15,a+0.45),nxt)
    txt=' '.join(x[0] for x in c).upper().replace('25','TWENTY-FIVE').replace('90','NINETY')
    lines.append(f'Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{txt}')
hdr='''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Display,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,7,2,2,60,60,520,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
open(ROOT+'/work/captions.ass','w').write(hdr+'\n'.join(lines)+'\n')
print(len(lines)); print('\n'.join(lines[:12]))
