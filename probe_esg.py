import io,json,urllib.request,zipfile,csv
UA={"User-Agent":"apurion-data-bot/1.0 (+https://apurion.com)"}
def get(u,t=300):return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=t).read()
for q in ["laerm","larm","noise"]:
    try:
        d=json.loads(get("https://data.geo.admin.ch/api/stac/v0.9/collections?limit=500"))
        for c in d["collections"]:
            if "laerm" in c["id"] or "fluglaerm" in c["id"]:print("COLL",c["id"],c.get("title","")[:80])
        break
    except Exception as e:print("ERR stac",e)
for cid in ["ch.bafu.laerm-strassenlaerm_tag","ch.bafu.laerm-strassenlaerm_nacht","ch.bafu.laerm-bahnlaerm_tag","ch.bafu.laerm-fluglaerm_tag"]:
    try:
        d=json.loads(get(f"https://data.geo.admin.ch/api/stac/v0.9/collections/{cid}/items?limit=5"))
        for it in d["features"]:
            for k,a in it["assets"].items():print("ASSET",cid,it["id"],k,a.get("type"),a["href"][:160])
    except Exception as e:print("ERR",cid,e)
# identify test (Dübendorf point)
for lay in ["ch.bafu.laerm-strassenlaerm_tag"]:
    try:
        u=f"https://api3.geo.admin.ch/rest/services/all/MapServer/identify?geometry=2688500,1250500&geometryType=esriGeometryPoint&layers=all:{lay}&tolerance=0&sr=2056&returnGeometry=false&mapExtent=2688000,1250000,2689000,1251000&imageDisplay=100,100,96"
        print("IDENT",get(u)[:400])
    except Exception as e:print("ERR ident",e)
z=zipfile.ZipFile(io.BytesIO(get("https://public.madd.bfs.admin.ch/zh.zip",900)))
print(z.namelist())
n=next(n for n in z.namelist() if n.lower().startswith("gebaeude"))
with z.open(n) as fh:
    r=csv.DictReader(io.TextIOWrapper(fh,encoding="utf-8"),delimiter="\t");print(r.fieldnames)
    from collections import Counter;c=Counter();cw=Counter()
    for i,row in enumerate(r):
        w=int(row.get("GANZWHG") or 0)
        c[row.get("GENH1")]+=1;cw[row.get("GENH1")]+=w
    print("GENH1 buildings",c.most_common(25));print("GENH1 dwellings",cw.most_common(25))
