"""글을 안 본 사람 판정이 실제 클릭과 맞나. 짝을 섞어 낱개로 보여 주고(어느 쪽인지 모름) 이긴 쪽이 '멈춤' 을 더 받는지 센다."""
import sys,json,random,math; sys.path.insert(0,"scripts")
import cover, readers
from concurrent.futures import ThreadPoolExecutor
random.seed(26); W={"멈춤":2,"그래서?":1,"뭔 소리":0}; J=[]
for k,n in (("ab2",150),("news",90),("comm",90)):
    for i,p in enumerate(random.sample(json.load(open(f"work/formula/pairs_{k}.json")),n)): J+= [(k,i,"win",p["win"]),(k,i,"lose",p["lose"])]
random.shuffle(J); B=[J[i:i+15] for i in range(0,len(J),15)]
def go(b):
    try: r={x["n"]:W.get(x.get("kind")) for x in cover.arr(readers.ask(cover.BLIND.replace("사진 위에 적힌 두 줄만","제목 한 줄만").replace("두 줄이 왜 붙었는지","무슨 말인지").format(items="\n".join(f"{i+1}. {x[3]}" for i,x in enumerate(b))))) if isinstance(x,dict)}
    except Exception: r={}
    return [(x[:3],r.get(i+1)) for i,x in enumerate(b)]
with ThreadPoolExecutor(8) as ex: S=dict(y for g in ex.map(go,B) for y in g)
for k in ("ab2","news","comm"):
    w=l=t=0
    for (kk,i,s),v in S.items():
        if kk!=k or s!="win" or v is None or S.get((k,i,"lose")) is None: continue
        o=S[(k,i,"lose")]; w+=v>o; l+=v<o; t+=v==o
    n=w+l; z=(w-l)/math.sqrt(n) if n else 0
    print(k,"맞음",w,"틀림",l,"비김",t,"맞힌 비율",round(w/n,2) if n else None,"z",round(z,2),"멈춤 비율 이긴쪽",round(sum(v==2 for (kk,_,s),v in S.items() if kk==k and s=="win")/sum(kk==k and s=="win" for kk,_,s in S),2),"진쪽",round(sum(v==2 for (kk,_,s),v in S.items() if kk==k and s=="lose")/sum(kk==k and s=="lose" for kk,_,s in S),2))
