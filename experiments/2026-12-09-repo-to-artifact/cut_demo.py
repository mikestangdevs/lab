import subprocess
# (start, end, speed, label)
segs=[(3.4,6.4,1,None),(6.4,228.0,63,"sped up 63x"),(228.6,230.8,1,None),
      (240.4,243.0,1,None),(253.2,256.4,1,None),(265.2,271.0,2,"sped up 2x"),
      (280.5,290.5,4,"sped up 4x"),(314.3,315.6,1,None),(315.6,729.0,138,"sped up 138x"),(729.0,731.5,1,None),
      (746.5,756.5,2.5,"sped up 2.5x"),(771.0,776.5,1.5,"sped up 1.5x")]
F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
parts=[]
for i,(a,b,sp,lab) in enumerate(segs):
    f=f"[0:v]trim=start={a}:end={b},setpts=(PTS-STARTPTS)/{sp},crop=1264:784:0:0,fps=30"
    if lab: f+=f",drawtext=fontfile={F}:text='{lab}':fontcolor=white:fontsize=26:box=1:boxcolor=black@0.65:boxborderw=10:x=w-tw-24:y=24"
    parts.append(f+f"[v{i}]")
n=len(segs)
fc=";".join(parts)+";"+"".join(f"[v{i}]" for i in range(n))+f"concat=n={n}:v=1:a=0,format=yuv420p[out]"
subprocess.run(["ffmpeg","-loglevel","error","-y","-i","raw.mp4","-filter_complex",fc,"-map","[out]","-c:v","libx264","-preset","slow","-crf","18","-r","30","-movflags","+faststart","-pix_fmt","yuv420p","demo.mp4"],check=True)
