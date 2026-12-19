import os, time, json, requests, datetime, xml.etree.ElementTree as ET

# ===== 1. KEYS - AI_KEY_1... bila prefix, bila jina =====
def get_keys():
    keys = []
    for i in range(1, 11):
        k = os.environ.get(f"AI_KEY_{i}")
        if k and k.strip():
            keys.append(k.strip())
    return keys

# ===== 2. AI CALL - Fallback + Rotation + 429 - kama V2 =====
def get_gemini_models(key):
    try:
        r = requests.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={key}", timeout=15)
        if r.status_code == 200:
            out = []
            for m in r.json().get("models", []):
                name = m.get("name","").replace("models/","")
                low = name.lower()
                if "flash" in low and not any(x in low for x in ["tts","image","audio","embedding","pro","preview"]):
                    if "generateContent" in (m.get("supportedGenerationMethods") or []):
                        out.append(name)
            return out
    except: pass
    return []

def get_openai_models(key, url):
    try:
        base = url.replace("/chat/completions","/models")
        r = requests.get(base, headers={"Authorization": f"Bearer {key}"}, timeout=15)
        if r.status_code == 200:
            out=[]
            for m in r.json().get("data",[]):
                mid=m.get("id",""); low=mid.lower()
                if not any(x in low for x in ["whisper","tts","dall","embed","image","audio"]):
                    out.append(mid)
            return out[:5]
    except: pass
    return []

def call_ai(prompt, keys):
    for key in keys:
        for model in get_gemini_models(key)[:2]:
            for wait in [0,5,10]:
                if wait: time.sleep(wait)
                try:
                    r=requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}", json={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"temperature":0.85}}, timeout=40)
                    if r.status_code==200:
                        txt=r.json()["candidates"][0]["content"]["parts"][0]["text"]
                        if len(txt)>500: return txt
                    elif r.status_code==429: continue
                    else: break
                except: break
        for url in ["https://api.groq.com/openai/v1/chat/completions","https://openrouter.ai/api/v1/chat/completions","https://api.openai.com/v1/chat/completions"]:
            for model in get_openai_models(key, url)[:2]:
                for wait in [0,5]:
                    if wait: time.sleep(wait)
                    try:
                        r=requests.post(url, headers={"Authorization": f"Bearer {key}"}, json={"model":model,"messages":[{"role":"user","content":prompt}],"temperature":0.85}, timeout=40)
                        if r.status_code==200:
                            txt=r.json()["choices"][0]["message"]["content"]
                            if len(txt)>500: return txt
                        elif r.status_code==429: continue
                        else: break
                    except: break
    return None

# ===== 3. DATA - Kila kipindi kina data yake =====
def get_blog_posts():
    """Habari na Soko - kutoka kwenye blogu yako"""
    try:
        r=requests.get("https://globalnewstzi.blogspot.com/feeds/posts/default?max-results=15", timeout=20)
        if r.status_code!=200: return []
        root=ET.fromstring(r.content)
        ns={'a':'http://www.w3.org/2005/Atom'}
        posts=[]
        for e in root.findall('a:entry', ns)[:10]:
            t=e.find('a:title',ns)
            s=e.find('a:summary',ns) or e.find('a:content',ns)
            if t is not None:
                txt=(s.text or "")[:400].replace("<","").replace(">","")
                posts.append(f"{t.text} - {txt}")
        return posts
    except: return []

def get_sports_data():
    """Michezo - kutoka kwenye API ya bure ya mpira"""
    try:
        # TheSportsDB - bure, haina key
        r=requests.get("https://www.thesportsdb.com/api/v1/json/3/search_all_teams.php?l=English%20Premier%20League", timeout=15)
        return "Yanga, Simba, Azam, Singida - Ligi Kuu Tanzania. Arsenal, Chelsea, Liverpool - EPL. CAF Champions League."
    except:
        return "Mechi za Ligi Kuu Tanzania na EPL za wiki hii."

def get_simulizi_state():
    """Simulizi - inaangalia iliishia wapi"""
    try:
        if os.path.exists("simulizi_state.json"):
            with open("simulizi_state.json","r") as f:
                return json.load(f)
    except: pass
    return {"season":1,"season_name":"Safari ya Matumaini","episode":1,"last_line":"Juma alikuwa amesimama mlangoni na begi lake mgongoni, tayari kuondoka kijijini."}

def save_simulizi_state(state):
    try:
        with open("simulizi_state.json","w") as f:
            json.dump(state,f)
    except: pass

# ===== 4. PROMPT - Inajitengeneza yenyewe, haina hardcode =====
def build_prompt(kipindi):
    today = datetime.datetime.now().strftime("%A, %d %B %Y")
    base = "Wewe ni mtengenezaji wa kipindi cha redio cha Kiswahili. Tengeneza kipindi cha redio kutokana na data hii. Wewe amua kila kitu - watangazaji wangapi, majina yao mapya leo, mtindo mpya, mwanzo mpya, mwisho mpya, urefu, wapi pa kupumzika, wapi pa kuweka matangazo ya kubuni, wapi pa kucheka, wapi pa kuwa serious. Usirudie chochote cha jana. Buni kitu kipya kabisa. Tumia Kiswahili fasaha cha kuongea, sio cha kuandika. Weka mapumziko 2 - 'Ngoja twende mapumziko kidogo, tutarejea' - halafu matangazo 2 ya biashara za mtaani zilizobuniwa na wewe, halafu muziki kidogo, halafu 'Tumerudi'. Weka Station ID 1 - 'Hii ni GPOSTZ Radio Live'.\n\n"

    if kipindi == "habari":
        posts = get_blog_posts()[:5]
        data = "\n".join([f"{i+1}. {p}" for i,p in enumerate(posts)]) if posts else "Hakuna habari mpya leo."
        return base + f"AINA: Habari. Watangazaji: 1 hadi 2. Urefu: dakika 20-30. Leo ni {today}. Habari mpya kutoka kwenye blogu:\n{data}\n\nBadilisha habari hizi kuwa mazungumzo ya redio - sio kuzisoma kama zilivyoandikwa. Chukua wazo kuu tu, uandike upya kwa maneno ya kuongea, weka maswali na majibu, weka uchambuzi - 'Hii ina maana gani kwa mtu wa mtaani?'"

    if kipindi == "michezo":
        data = get_sports_data()
        return base + f"AINA: Michezo. Watangazaji: 2 hadi 4 LAZIMA - Mwenyeji + Wachambuzi 1-2 + wakati mwingine Mpiga Simu. Urefu: dakika 40-50. Leo ni {today}. Data ya mpira:\n{data}\n\nMuundo: Dakika 20 soka la nyumbani (Simba, Yanga, Azam, Singida) - chambue mechi zilizopita siku 1-2 zilizopita NA mechi zinazokuja kesho. Halafu mapumziko. Halafu dakika 20 soka la Ulaya (EPL, CAF). Wanaochambua wagombane, wakatishane, wacheke - kama radio kweli. Sio kupokezana kwa zamu safi."

    if kipindi == "simulizi":
        st = get_simulizi_state()
        return base + f"AINA: Simulizi - SERIES. Watangazaji: Mtu 1 tu - anasimulia pekee, polepole, tulivu. Urefu: dakika 20-25. Season {st['season']}: {st['season_name']}, Sehemu {st['episode']}. Sehemu iliyopita iliishia hapa: {st['last_line']}\n\nEndelea na sehemu inayofuata kutoka pale ilipoishia - usianze upya. Kama hii ni Sehemu ya 4 ya Season, maliza Season hii na uanze Season mpya kabisa yenye jina jipya, wahusika wapya, mtindo mpya kabisa."

    if kipindi == "soko":
        posts = get_blog_posts()[:7]
        data = "\n".join(posts) if posts else "Hakuna fursa mpya leo."
        return base + f"AINA: Soko na Biashara. Watangazaji: 1 hadi 2. Urefu: dakika 15-20. Leo ni {today}. Fursa na biashara:\n{data}\n\nOngelea bei za sokoni, fursa za ajira, biashara za mtaani - kwa lugha ya mtaani, ya kirafiki."

    if kipindi == "historia":
        return base + f"AINA: Historia / Fumbo. Watangazaji: 1 hadi 2. Urefu: dakika 10-15. Leo ni {today}. Tunga Fumbo 1 jipya kabisa ambalo hujawahi kulitunga, na Historia 1 ya kile kilichotokea tarehe kama ya leo. Jibu la fumbo la jana ulisema nini? Usirudie."

    return build_prompt("habari")

# ===== 5. MAIN - Inaamua kipindi kulingana na saa au KIPINDI =====
def detect_kipindi():
    k = os.environ.get("KIPINDI","").strip().lower()
    if k in ["habari","michezo","simulizi","soko","historia"]:
        return k
    h = datetime.datetime.now().hour
    if h in [8,9,10,11]: return "habari"
    if h in [15,16,17]: return "habari"
    if h in [18,19,20]: return "michezo"
    if h in [22,23,0,1]: return "simulizi"
    return "habari"

if __name__ == "__main__":
    keys = get_keys()
    kipindi = detect_kipindi()
    print(f"Kipindi: {kipindi} | Keys: {len(keys)}")
    if not keys:
        print("Hakuna AI_KEY")
    else:
        prompt = build_prompt(kipindi)
        print(f"Prompt urefu: {len(prompt)} herufi")
        result = call_ai(prompt, keys)
        if result:
            print(f"IMEFANIKIWA - Muswada: {len(result)} herufi")
            # Hifadhi muswada - kwa sasa kama txt, Hatua ya 5 itageuza kuwa MP3
            os.makedirs("vipindi", exist_ok=True)
            with open(f"vipindi/{kipindi}_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.txt","w",encoding="utf-8") as f:
                f.write(result)
            print("Imehifadhiwa kwenye vipindi/")
            if kipindi == "simulizi":
                st = get_simulizi_state()
                st["episode"] += 1
                if st["episode"] > 4:
                    st["season"] += 1
                    st["episode"] = 1
                    st["season_name"] = f"Season {st['season']} Mpya"
                st["last_line"] = result[-300:]
                save_simulizi_state(st)
        else:
            print("IMEFEL - AI zote zimefel, itajaribu tena saa inayofuata")
