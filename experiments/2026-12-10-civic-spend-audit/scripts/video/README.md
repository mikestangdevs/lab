# how demo.mp4 was shot (all real footage)

- `take_terminal.sh`: xfce4-terminal inside Xvfb (1920x1000), ssh into the box that has Claude Code, tmux (status bar off), real `claude` running `/civic-spend-audit` on the real CSV. recorded with `ffmpeg x11grab`. needs `SPARK_SSH=user@host`, `terminalrc.txt` installed as `cfg/xfce4/terminal/terminalrc`, `tmux.conf` copied to `/tmp/csa.conf` on the remote, and `claude` on its PATH. dumps the tmux pane to `*.pane.txt`.
- `take_chrome.sh`: real Chrome (app window, 1.5x scale) on the html report Claude generated, real mouse clicks and scrolls via `xdotool`.
- `check_names.py`: fails if any cardholder/approver string from the CSV shows up in the captured terminal text or report files.
- `cut_demo.py`: trims, one labelled 9x speed-up of the Claude wait, an 80px caption bar stacked above the footage, H.264 yuv420p, +faststart.
