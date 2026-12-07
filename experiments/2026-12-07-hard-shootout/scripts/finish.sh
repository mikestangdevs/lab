#!/bin/bash
# Post-run pipeline (resumable; steps skip when their output exists). tmux `v2finish` on the Spark.
# Waits for the counted runner, analyze, picks the reply-clip task (clearest split in COUNTED results),
# records SHOWCASE runs (not counted): best harness until it fixes it, worst until it fails (max 3 attempts each),
# composes the side-by-side clip, renders Opus + Hermes log replays. Log: ~/lab/v2work/logs/finish.log
set -u
S=~/lab/experiments/2026-12-07-hard-shootout/scripts; SH=~/lab/v2work/showcase; mkdir -p $SH; cd $S
log(){ echo "$(date '+%m-%d %H:%M:%S') $*" | tee -a ~/lab/v2work/logs/finish.log; }
while pgrep -f "python3 run_v2.py" >/dev/null; do sleep 30; done
log "runner gone; $(ls ~/lab/runs-v2/*/*/*/result.json | wc -l) result.json files"
python3 analyze.py > /dev/null && log "analyze done"
[ -f $SH/PICK ] || python3 pick_showcase.py > $SH/PICK
read T BEST WORST < $SH/PICK; log "clip task $T: fix=$BEST flail=$WORST"
rec(){  # arm want(pass|fail) -> prints dir of the first attempt matching want (or the last attempt)
  arm=$1; want=$2; last=""
  for n in 1 2 3; do
    tool=showcase.py; [ $arm = ds-claude ] && tool=claude_tui.py
    d=$SH/$arm-$T-a$n; [ $arm = ds-claude ] && d=$SH/$arm-tui-$T-a$n
    if [ ! -f $d/result.json ]; then
      log "showcase $arm attempt $n"
      if [ $arm = ds-claude ]; then SHOW_TAG=-a$n timeout 2100 python3 claude_tui.py $arm $T >> ~/lab/v2work/logs/finish.log 2>&1
      else SHOW_TAG=-a$n timeout 2100 python3 showcase.py $T $arm >> ~/lab/v2work/logs/finish.log 2>&1; fi
    fi
    last=$d
    p=$(python3 -c "import json; print('pass' if json.load(open('$d/result.json'))['passed'] else 'fail')" 2>/dev/null)
    log "  $arm a$n -> $p"
    [ "$p" = "$want" ] && { echo $d > $SH/$arm.$want.dir; return; }
  done
  echo $last > $SH/$arm.$want.dir
}
[ -f $SH/$BEST.pass.dir ] || rec $BEST pass
[ -f $SH/$WORST.fail.dir ] || rec $WORST fail
L=$(cat $SH/$BEST.pass.dir); R=$(cat $SH/$WORST.fail.dir)
name(){ case $1 in ds-opencode) echo OpenCode;; ds-claude) echo "Claude Code";; ds-hermes) echo Hermes;; ds-freehand) echo FreeHand;; esac; }
verdict(){ python3 -c "import json; r=json.load(open('$1/result.json')); print(('fixed it: hidden tests pass' if r['passed'] else 'did not fix it: %d/%d hidden tests still fail' % (len(r['f2p_failed']), r['f2p_total'])) + ' · %.1f min real time' % (r['wall_s']/60))"; }
if false; then  # side-by-side clip dropped (final visual plan: leaderboard image only)
  python3 sidebyside.py $(ls $L/*.cast) "$(name $BEST) · DeepSeek V4.1 Flash" "$(verdict $L)" $(ls $R/*.cast) "$(name $WORST) · DeepSeek V4.1 Flash" "$(verdict $R)" $SH/clip-$T "same model, same prompt · $T" >> ~/lab/v2work/logs/finish.log 2>&1 && log "clip done"
fi
mkdir -p $SH/replays
for arm in opus-claude ds-hermes; do
  out=$SH/replays/$arm-$T; [ -f $out.mp4 ] && continue
  R=""; for n in 1 2 3; do python3 -c "import json,sys; sys.exit(0 if json.load(open('$HOME/lab/runs-v2/$arm/$T/$n/result.json'))['passed'] else 1)" && { R=$n; break; }; done; R=${R:-1}
  python3 logreplay.py $arm ~/lab/runs-v2/$arm/$T/$R $out.cast "LOG REPLAY · $arm · $T · counted run #$R" >> ~/lab/v2work/logs/finish.log 2>&1
  ~/lab/tools/bin/agg --speed 1.5 --idle-time-limit 1 --font-size 14 --theme monokai $out.cast $out.gif > /dev/null 2>&1
  docker run --rm --user $(id -u) -v $SH/replays:/w -w /w mwader/static-ffmpeg:7.1 -y -loglevel error -i $arm-$T.gif -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2" -pix_fmt yuv420p -movflags +faststart $arm-$T.mp4
  log "replay $arm run #$R done"
done
log "FINISH PIPELINE DONE"
