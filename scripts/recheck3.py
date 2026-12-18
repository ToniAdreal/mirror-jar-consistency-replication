import hashlib, http.client, ssl, time, json
targets=[
 ("org/apache/kafka/kafka-clients/3.9.2/kafka-clients-3.9.2.jar","kafka-clients 3.9.2"),
 ("org/xerial/sqlite-jdbc/3.31.1/sqlite-jdbc-3.31.1.jar","sqlite-jdbc 3.31.1"),
 ("org/xerial/sqlite-jdbc/3.53.1.0/sqlite-jdbc-3.53.1.0.jar","sqlite-jdbc 3.53.1.0"),
]
for path,label in targets:
    for host,base in [("maven-central.storage-download.googleapis.com","/maven2"),("repo.maven.apache.org","/maven2")]:
        t0=time.time(); h=hashlib.sha256(); n=0; status=None
        try:
            c=http.client.HTTPSConnection(host,timeout=60,context=ssl.create_default_context())
            c.request("GET",base+"/"+path,headers={"User-Agent":"JSS-mirror-consistency-study/1.0"})
            r=c.getresponse(); status=r.status
            while True:
                if time.time()-t0>900: raise TimeoutError("900s")
                chunk=r.read(1<<16)
                if not chunk: break
                h.update(chunk); n+=len(chunk)
            print(label,host,status,n,h.hexdigest(),f"{time.time()-t0:.1f}s",flush=True)
        except Exception as e:
            print(label,host,"ERR",repr(e),n,f"{time.time()-t0:.1f}s",flush=True)
print("RECHECK_DONE")
