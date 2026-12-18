import csv
RECHECK={
 ("org.apache.kafka","kafka-clients","3.9.2"):(9220052,"014b4ef36884478a932641818b080c36a8f8e2e92dc771e800c9d2694f4f83d8"),
 ("org.xerial","sqlite-jdbc","3.31.1"):(7180428,"e15e75d49d2939a3c4c2146397c2d45f914f89d4abf5207465832afcfb1035e0"),
 ("org.xerial","sqlite-jdbc","3.53.1.0"):(11967093,"28aceecfcc9535645bd19fa988385703c7b89982c1506a6855f5942b4032eca6"),
}
rows=list(csv.DictReader(open('data/file_records.csv')))
fields=list(rows[0].keys())
n=0
for r in rows:
    k=(r['groupId'],r['artifactId'],r['version'])
    if k in RECHECK and r['file_kind']=='jar' and r['source']=='google' and not r['sha256']:
        r['bytes'],r['sha256']=RECHECK[k]
        r['classification']='IDENTICAL'
        r['error']='resolved by extended-deadline recheck (recheck3.log); original: deadline 120s exceeded'
        r['recheck_classification']='RECHECK_IDENTICAL'
        n+=1
with open('data/file_records.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
print('patched',n)
