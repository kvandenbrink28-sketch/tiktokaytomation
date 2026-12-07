import json,base64,re,hashlib,sys
out=sys.argv[1]; files=sys.argv[2:]
s=""
for f in files:
    r=json.load(open(f))["result"].replace("Shell Response: ","",1).rsplit("Status Code",1)[0]
    s+=re.sub(r"[^A-Za-z0-9+/=]","",r)
b=base64.b64decode(s); open(out,"wb").write(b); print(hashlib.md5(b).hexdigest())
