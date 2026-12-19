import os, time, json, requests

# 1. Chukua keys zote AI_KEY_1, AI_KEY_2... bila kuangalia prefix au jina
def get_keys():
    keys = []
    for i in range(1, 11):
        k = os.environ.get(f"AI_KEY_{i}")
        if k and k.strip():
            keys.append(k.strip())
    return keys

# 2. Milango yote - hatujui key ni ya nani, tunajaribu yote
ENDPOINTS = [
    ("gemini", "https://generativelanguage.googleapis.com/v1beta/models"),
    ("groq", "https://api.groq.com/openai/v1/chat/completions"),
    ("openrouter", "https://openrouter.ai/api/v1/chat/completions"),
    ("openai", "https://api.openai.com/v1/chat/completions"),
]

def get_flash_models(key):
    """Tafuta models za Flash zenyewe, usiandike jina la model"""
    try:
        r = requests.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={key}", timeout=15)
        if r.status_code == 200:
            models = []
            for m in r.json().get("models", []):
                name = m.get("name", "").replace("models/", "").lower()
                if "flash" in name and not any(x in name for x in ["tts","image","audio","embedding","pro","preview"]):
                    if m.get("supportedGenerationMethods") and "generateContent" in m["supportedGenerationMethods"]:
                        models.append(m.get("name","").replace("models/",""))
            if models:
                return models
    except:
        pass
    return []

def call_ai(prompt, keys):
    """Jaribu kila key, kila mlango, na rotation + backoff kwa 429"""
    for key in keys:
        # Kwanza jaribu Gemini na Flash models zilizojitafuta zenyewe
        models = get_flash_models(key)
        for model in models[:3]:
            for wait in [0, 5, 10]:
                if wait:
                    time.sleep(wait)
                try:
                    r = requests.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                        json={"contents":[{"parts":[{"text":prompt}]}], "generationConfig":{"temperature":0.8}},
                        timeout=30
                    )
                    if r.status_code == 200:
                        txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                        if len(txt) > 200 and any(w in txt.lower() for w in ["na","ya","kwa","katika","kuwa"]):
                            return txt
                    elif r.status_code == 429:
                        continue  # Msongamano - subiri na jaribu tena
                    else:
                        break
                except:
                    break
        # Kama Gemini imefel, jaribu milango ya OpenAI-Compatible (Groq/OpenRouter/OpenAI) na key ile ile
        for name, url in ENDPOINTS[1:]:
            for wait in [0, 5]:
                if wait:
                    time.sleep(wait)
                try:
                    # Tafuta model ya kwanza inayofanya kazi - hatuandiki jina
                    r = requests.post(url, headers={"Authorization": f"Bearer {key}"},
                        json={"model":"llama-3.3-70b-versatile","messages":[{"role":"user","content":prompt}],"temperature":0.8}, timeout=30)
                    if r.status_code == 200:
                        txt = r.json()["choices"][0]["message"]["content"]
                        if len(txt) > 200:
                            return txt
                    elif r.status_code == 429:
                        continue
                    else:
                        break
                except:
                    break
    return None

if __name__ == "__main__":
    keys = get_keys()
    print(f"Nimepata keys: {len(keys)}")
    if not keys:
        print("Hakuna AI_KEY - weka AI_KEY_1 kwenye Secrets")
    else:
        test = call_ai("Andika sentensi 2 za Kiswahili kuhusu redio.", keys)
        print("TEST:", "IMEFANIKIWA" if test else "IMEFEL - jaribu tena")
        if test:
            print(test[:300])
