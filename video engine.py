import os, re, time, glob, subprocess, urllib.parse
import requests

def safisha(t):
    t = re.sub(r'\[.*?\]', ' ', t, flags=re.S)
    t = re.sub(r'\(.*?\)', ' ', t, flags=re.S)
    t = re.sub(r'[*#_~`>]+', ' ', t)
    t = re.sub(r'-{2,}', ' ', t)
    t = re.sub(r'^\s*[A-Z][A-Z ]{2,20}:\s*', '', t, flags=re.M)
    return re.sub(r'\s+', ' ', t).strip()

def duration(path):
    try:
        r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
                            "-of","default=noprint_wrappers=1:nokey=1", path],
                           capture_output=True, text=True, timeout=30)
        return float(r.stdout.strip())
    except:
        return 360.0

def main():
    txts = sorted(glob.glob("vipindi/simulizi_*.txt") + glob.glob("vipindi/historia_*.txt"),
                  key=lambda p: os.path.getmtime(p), reverse=True)
    if not txts:
        print("VIDEO: Hakuna simulizi/historia, naruka")
        return
    txt_path = txts[0]
    mp3_path = txt_path.replace(".txt", ".mp3")
    mp4_path = txt_path.replace(".txt", ".mp4")
    if not os.path.exists(mp3_path):
        print("VIDEO: Hakuna mp3")
        return

    kipindi = "simulizi" if "simulizi_" in txt_path else "historia"
    text = safisha(open(txt_path, encoding="utf-8").read())
    sentensi = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if len(s.strip()) > 25]
    if not sentensi:
        print("VIDEO: Hadithi fupi mno")
        return

    muda = duration(mp3_path)
    idadi = int(max(40, min(90, muda // 6)))
    hatua = max(1, len(sentensi) // idadi)
    scenes = sentensi[::hatua][:idadi]
    idadi = len(scenes)
    muda_scene = muda / idadi
    print(f"VIDEO: {kipindi} dakika {muda/60:.1f} scenes {idadi}")

    if kipindi == "simulizi":
        bible = "same young Tanzanian man Juma, 26 years old, short black hair, brown skin, blue shirt, cinematic african storytelling, warm light, photorealistic"
        title = "SAFARI YA MATUMAINI"
    else:
        bible = "ancient african mystery story, old village, dramatic dark cinematic light, photorealistic, historical clothes"
        title = "HISTORIA NA FUMBO"

    picha = []
    for i, scene in enumerate(scenes):
        img = f"vipindi/scene_{i:03d}.jpg"
        prompt = f"{bible}, scene: {scene[:140]}"
        url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt) + f"?width=1920&height=1080&nologo=true&seed={1000+i}"
        ok = False
        for _ in range(3):
            try:
                r = requests.get(url, timeout=90)
                if r.status_code == 200 and len(r.content) > 20000:
                    open(img, "wb").write(r.content)
                    ok = True
                    break
            except:
                time.sleep(3)
        if not ok:
            subprocess.run(["ffmpeg","-y","-f","lavfi","-i","color=c=0x1a1a2e:s=1920x1080","-frames:v","1",img], capture_output=True)
        picha.append(img)
        print(f"VIDEO: Picha {i+1}/{idadi}")

    def srt_time(s):
        return f"{int(s//3600):02d}:{int((s%3600)//60):02d}:{int(s%60):02d},{int((s%1)*1000):03d}"

    srt_path = "vipindi/captions.srt"
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, scene in enumerate(scenes):
            f.write(f"{i+1}\n{srt_time(i*muda_scene)} --> {srt_time((i+1)*muda_scene)}\n{scene[:110]}\n\n")

    inputs, filters = [], []
    frames = int(muda_scene * 25)
    for i, img in enumerate(picha):
        inputs += ["-loop","1","-t",str(muda_scene),"-i",img]
        if i % 4 == 0:
            zp = f"zoompan=z='min(zoom+0.0008,1.25)':d={frames}:s=1920x1080:fps=25"
        elif i % 4 == 1:
            zp = f"zoompan=z='if(eq(on,1),1.25,max(zoom-0.0008,1.0))':d={frames}:s=1920x1080:fps=25"
        elif i % 4 == 2:
            zp = f"zoompan=z=1.15:x='iw/2-(iw/zoom/2)+on*0.5':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=25"
        else:
            zp = f"zoompan=z=1.15:x='iw/2-(iw/zoom/2)-on*0.5':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=25"
        filters.append(f"[{i}:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,{zp}[v{i}]")

    concat = "".join([f"[v{i}]" for i in range(idadi)])
    fc = ";".join(filters) + f";{concat}concat=n={idadi}:v=1:a=0," \
         f"drawtext=text='{title}':fontsize=42:fontcolor=white:borderw=3:bordercolor=black:x=40:y=35," \
         f"subtitles={srt_path}:force_style='FontSize=22,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,BorderStyle=3,BackColour=&H80000000,Alignment=2,MarginV=35'[vout]"

    cmd = ["ffmpeg","-y"] + inputs + ["-i", mp3_path, "-filter_complex", fc,
           "-map","[vout]","-map",f"{idadi}:a","-shortest",
           "-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k", mp4_path]
    subprocess.run(cmd)
    print("VIDEO:", "IMEFANIKIWA - " + mp4_path if os.path.exists(mp4_path) else "IMEFEL")

if __name__ == "__main__":
    main()
