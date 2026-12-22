#!/usr/bin/env python3
"""Settlement-agent census crawler. Public registries only, no keys, no spend.
Sources: Agentverse search+almanac, Virtuals ACP public API, ERC-8004 Base registry (public RPC)."""
import json, urllib.request, urllib.error, base64, datetime, time, sys, concurrent.futures as cf

UA={'User-Agent':'settlement-census/1.0 (+https://github.com/GalleylaCryptoCurrancy)','Content-Type':'application/json'}
NOW=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00','Z')
import requests
SESS=requests.Session(); SESS.headers.update(UA)
def http(url, data=None, timeout=25):
    last=None
    for attempt in range(4):
        try:
            r=SESS.post(url, json=data, timeout=timeout) if data is not None else SESS.get(url, timeout=timeout)
            if r.status_code>=400:
                raise urllib.error.HTTPError(url, r.status_code, r.text[:200], None, None)
            return r.status_code, r.content
        except urllib.error.HTTPError:
            raise
        except Exception as e:
            last=e; time.sleep(1.5*(attempt+1))
    raise last
def getj(url):
    s,b=http(url); return s, json.loads(b)
def postj(url,data):
    s,b=http(url,data); return s, json.loads(b)

def agentverse(target=130):
    rows=[]; offset=0
    while len(rows)<target and offset<3000:
        _,d=postj('https://agentverse.ai/v1/search/agents',
            {"filters":{"state":["active"]},"sort":"interactions","direction":"desc","search_text":"","offset":offset,"limit":50})
        agents=d['agents']; offset+=50
        def check(a):
            try:
                s,alm=getj(f"https://agentverse.ai/v1/almanac/agents/{a['address']}")
            except Exception:
                return None
            eps=alm.get('endpoints') or []
            if alm.get('status')!='active' or not eps: return None
            exp=alm.get('expiry') or ''
            if exp and exp < NOW(): return None
            ep=eps[0]['url']
            kind='mailbox' if 'mailbox/submit' in ep else 'webhook'
            return {"census":"agentverse","agent_id":a['address'],"name":(a.get('name') or '')[:120],
              "description":(a.get('description') or '')[:280],"endpoint":ep,"endpoint_kind":kind,
              "payment_identity":a['address'],"chain":"fetch","offerings":[],
              "source_url":f"https://agentverse.ai/v1/almanac/agents/{a['address']}",
              "endpoint_check":{"method":"GET almanac (active, endpoint listed, unexpired)","status":s,"checked_at":NOW()},
              "crawled_at":NOW()}
        with cf.ThreadPoolExecutor(16) as ex:
            for r in ex.map(check, agents):
                if r and all(r['agent_id']!=x['agent_id'] for x in rows): rows.append(r)
        print('agentverse',len(rows),'offset',offset,flush=True)
    return rows[:target]

def acp(target=130):
    rows=[]; page=1
    while len(rows)<target and page<=40:
        url=(f"https://acpx.virtuals.io/api/agents?pagination[page]={page}&pagination[pageSize]=100"
             f"&sort=successfulJobCount:desc&populate=*")
        _,d=getj(url); agents=d.get('data') or []
        if not agents: break
        page+=1
        def check(a):
            offs=[o for o in (a.get('offerings') or []) if o.get('name')]
            jobs=[j for j in (a.get('jobs') or []) if j.get('name')]
            priced=offs or jobs
            if not priced or not a.get('walletAddress'): return None
            ep=f"https://acpx.virtuals.io/api/agents?filters[documentId][$eq]={a['documentId']}&populate=*"
            try:
                s,dd=getj(ep)
                if not dd.get('data') or dd['data'][0].get('walletAddress')!=a['walletAddress']: return None
            except Exception:
                return None
            return {"census":"acp","agent_id":a['documentId'],"name":(a.get('name') or '')[:120],
              "description":(a.get('description') or '')[:280],"endpoint":ep,"endpoint_kind":"acp-job-api",
              "payment_identity":a['walletAddress'],"chain":"base",
              "offerings":[{"name":o['name'][:80],"price_usd":o.get('priceUsd', o.get('price'))} for o in priced[:5]],
              "source_url":f"https://app.virtuals.io/acp/agent-details/{a['id']}",
              "endpoint_check":{"method":"GET agent by documentId (wallet matches listing)","status":s,"checked_at":NOW()},
              "crawled_at":NOW()}
        with cf.ThreadPoolExecutor(16) as ex:
            for r in ex.map(check, agents):
                if r and all(r['agent_id']!=x['agent_id'] for x in rows): rows.append(r)
        print('acp',len(rows),'page',page,flush=True)
    return rows[:target]

REG='0x8004A169FB4a3325136EB29fA0ceB6D2e539a432'; RPC='https://mainnet.base.org'
def rpc_batch(calls):
    s,b=http(RPC, calls, timeout=40)
    return {x['id']:x for x in json.loads(b)}
def abi_str(hexres):
    raw=bytes.fromhex(hexres[2:]); ln=int.from_bytes(raw[32:64],'big')
    return raw[64:64+ln].decode('utf-8','replace')
def erc8004(target=130, max_id=4000):
    rows=[]; tid=0
    while len(rows)<target and tid<max_id:
        ids=list(range(tid+1, tid+101)); tid+=100
        calls=[{"jsonrpc":"2.0","id":i,"method":"eth_call","params":[{"to":REG,
            "data":'0xc87b56dd'+format(i,'064x')},"latest"]} for i in ids]
        try: res=rpc_batch(calls)
        except Exception as e:
            print('rpc err',e); time.sleep(3); continue
        def check(i):
            x=res.get(i) or {}
            if 'result' not in x or len(x['result'])<130: return None
            try: uri=abi_str(x['result'])
            except Exception: return None
            reg=None
            try:
                if uri.startswith('data:application/json;base64,'):
                    reg=json.loads(base64.b64decode(uri.split(',',1)[1]))
                elif uri.startswith('ipfs://'):
                    _,reg=getj('https://ipfs.io/ipfs/'+uri[7:])
                elif uri.startswith('http'):
                    _,reg=getj(uri)
            except Exception:
                return None
            if not isinstance(reg,dict): return None
            svcs=reg.get('services') or reg.get('endpoints') or []
            ep=None; kind='other'
            for sv in svcs:
                if isinstance(sv,dict):
                    u=sv.get('endpoint') or sv.get('url') or ''
                    if u.startswith('http'):
                        ep=u; kind=(sv.get('name') or sv.get('type') or 'other').lower()[:20]; break
            if not ep: return None
            # live endpoint check: any HTTP response (even 4xx) proves a listening endpoint; record status
            status=None
            try:
                r=urllib.request.Request(ep, headers={'User-Agent':UA['User-Agent']}, method='GET')
                with urllib.request.urlopen(r, timeout=10) as resp: status=resp.status
            except urllib.error.HTTPError as e: status=e.code
            except Exception: return None
            wallet=''
            for sv in svcs:
                if isinstance(sv,dict) and 'wallet' in str(sv.get('name','')).lower():
                    wallet=sv.get('endpoint') or ''
            return {"census":"erc8004-base","agent_id":f"eip155:8453:{REG}#{i}",
              "name":str(reg.get('name') or '')[:120],"description":str(reg.get('description') or '')[:280],
              "endpoint":ep,"endpoint_kind":kind,"payment_identity":wallet or f"tokenId:{i}","chain":"base",
              "offerings":[],"source_url":uri[:300] if not uri.startswith('data:') else f"https://basescan.org/token/{REG}?a={i}",
              "endpoint_check":{"method":"GET service endpoint from on-chain registration file","status":status,"checked_at":NOW()},
              "crawled_at":NOW()}
        with cf.ThreadPoolExecutor(16) as ex:
            for r in ex.map(check, ids):
                if r: rows.append(r)
        print('erc8004',len(rows),'scanned to',tid,flush=True)
    return rows[:target]

if __name__=='__main__':
    which=sys.argv[1]
    rows={'agentverse':agentverse,'acp':acp,'erc8004':erc8004}[which]()
    fn={'agentverse':'jan-083-agentverse-census.jsonl','acp':'jan-084-acp-census.jsonl',
        'erc8004':'jan-085-erc8004-census.jsonl'}[which]
    with open(fn,'w') as f:
        for r in rows: f.write(json.dumps(r,ensure_ascii=False)+'\n')
    print(fn, len(rows))
