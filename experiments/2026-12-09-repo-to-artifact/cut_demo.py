import subprocess
# (start, end, speed, label)
segs=[(4.4,7.0,1.3,None),(7.0,169.5,45,"sped up 45x"),(171.0,173.5,1,None),
      (183.0,185.8,1,None),(195.2,198.7,1.3,None),
      (204.4,215.6,2.5,"sped up 2.5x"),(215.6,519.8,76,"sped up 76x"),(520.2,522.4,1,None),(540.2,545.6,1.2,None)]
F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
parts=[]
for i,(a,b,sp,lab) in enumerate(segs):
    f=f"[0:v]trim=start={a}:end={b},setpts=(PTS-STARTPTS)/{sp},crop=1264:784:0:0,fps=30"
    if lab: f+=f",drawtext=fontfile={F}:text='{lab}':fontcolor=white:fontsize=26:box=1:boxcolor=black@0.65:boxborderw=10:x=w-tw-24:y=24"
    parts.append(f+f"[v{i}]")
n=len(segs)
fc=";".join(parts)+";"+"".join(f"[v{i}]" for i in range(n))+f"concat=n={n}:v=1:a=0,format=yuv420p[out]"
subprocess.run(["ffmpeg","-loglevel","error","-y","-i","raw.mp4","-filter_complex",fc,"-map","[out]","-c:v","libx264","-preset","slow","-crf","18","-r","30","-movflags","+faststart","-pix_fmt","yuv420p","demo.mp4"],check=True)
