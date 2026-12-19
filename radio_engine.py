import os, time, requests

def get_keys():
    keys = []
    for i in range(1, 11):
        k = os.environ.get(f"AI_KEY_{i}")
        if k and k.strip():
            keys.append(k.strip())
    return keys

def get_gemini_flash_models(key):
    try:
        r = requests.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={key}", timeout=15)
        if r.status_code == 200:
            out = []
            for m in r.json().get("models", []):
                name = m.get("name", "").replace("models/", "")
                low = name.lower()
                if "flash" in low and not any(x in low for x in ["tts","image","audio","embedding","pro","preview"]):
                    if "generateContent" in (m.get("supportedGenerationMethods") or []):
                        out.append(name)
            return out
    except:
        pass
    return []

def get_openai_models(key, url):
    try:
        base = url.replace("/chat/completions", "/models")
        r = requests.get(base, headers={"Authorization": f"Bearer {key}"}, timeout=15)
        if r.status_code == 200:
            out = []
            for m in r.json().get("data", []):
                mid = m.get("id", "")
                low = mid.lower()
                if not any(x in low for x in ["whisper","tts","dall","embed","image","audio"]):
                    out.append(mid)
            return out[:5]
    except:
        pass
    return []

def call_ai(prompt, keys):
    endpoints = [
        "https://api.groq.com/openai/v1/chat/completions",
        "https://openrouter.ai/api/v1/chat/completions",
        "https://api.openai.com/v1/chat/completions",
    ]
    for key in keys:
        # 1. Jaribu Gemini - na models za Flash zilizojitafuta zenyewe
        for model in get_gemini_flash_models(key)[:3]:
            for wait in [0, 5, 10]:
                if wait: time.sleep(wait)
                try:
                    r = requests.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                        json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.8}},
                        timeout=30)
                    if r.status_code == 200:
                        txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                        if len(txt) > 200 and any(w in txt.lower() for w in ["na","ya","kwa","katika","kuwa"]):
                            return txt
                    elif r.status_code == 429:
                        continue
                    else:
                        break
                except:
                    break
        # 2. Jaribu Groq / OpenRouter / OpenAI - na models zilizojitafuta zenyewe, sio kuandika jina
        for url in endpoints:
            models = get_openai_models(key, url)
            for model in models[:2]:
                for wait in [0, 5]:
                    if wait: time.sleep(wait)
                    try:
                        r = requests.post(url, headers={"Authorization": f"Bearer {key}"},
                            json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.8}, timeout=30)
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
        print("Hakuna AI_KEY")
    else:
        t = call_ai("Andika sentensi 2 za Kiswahili kuhusu redio.", keys)
        print("TEST:", "IMEFANIKIWA" if t else "IMEFEL")
        if t: print(t[:300])
