import subprocess,time
from playwright.sync_api import sync_playwright
srv=subprocess.Popen(['python3','-m','http.server','8813','-d','/tmp/site'],stderr=subprocess.DEVNULL); time.sleep(1)
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--no-proxy-server']); pg=b.new_page(viewport=dict(width=1280,height=900)); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    pg.goto('http://localhost:8813/genshin-team-optimizer/'); pg.wait_for_selector('.drop',timeout=60000)
    pg.set_input_files('input[type=file]','/root/gc/testdata/real.json'); pg.wait_for_selector('text=Three teams for Stygian',timeout=30000)
    ids=pg.evaluate("""async()=>{const id=(await browserApi('/api/start',{kind:'compare',share:true,weapons:false,settings:{},teams:[{name:'x',gear:'best',members:[{key:'Flins',carry:true},{key:'Ineffa'}]}]})).id;let j;const t=Date.now();do{await new Promise(r=>setTimeout(r,500));j=await browserApi('/api/job?id='+id)}while(!j.done&&Date.now()-t<240000);return [j.error,j.text,j.result&&j.result.teams.map(t=>[t.dps,t.low])]}""")
    print('page ok',ids,errs); b.close()
finally: srv.terminate()
