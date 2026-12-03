#!/bin/bash
# The engine screenshots of docs/images/m1/ (three M1 scenes, a quiet room and the 150-shot
# readability check), 4x = 1920x1080. Needs a display: runs Godot under Xvfb, memory-capped.
# Usage: tools/art/screenshots.sh <outdir>
set -u
out=${1:?outdir}
mkdir -p "$out"
cd "$(dirname "$0")/../.."
shot() {
  local file=$1; shift
  timeout 150 systemd-run --user --scope -q -p MemoryMax=2G -p MemorySwapMax=0 \
    xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --rendering-driver opengl3 -- \
    --locale=nl "$@" --screenshot="$out/$file" 2>&1 | grep -E "SCRIPT ERROR|screenshot saved"
}
shot tickets-vs-bad-tickets.png --seed=TCKETS2H --god --waves=40,40 --frames=300 \
  --items=b_cc_iedereen,b_cc_iedereen,b_achterdeur,b_reply_all,b_gemorste_koffie,b_wachtmuziek
shot synergy-swarm.png --seed=HEPDESK7 --god --waves=40,40 --frames=200 \
  --items=b_cc_iedereen,b_cc_iedereen,b_cc_iedereen,b_recursief_ticket,b_recursief_ticket,b_mulder,b_tentakel_muis,b_achterdeur,b_automatisch_antwoord,b_glasvezel,b_gemorste_koffie,b_stroompiek
shot laser-splinters.png --seed=ASERPTRH --god --waves=40,40 --frames=100 \
  --items=b_laserpointer,b_recursief_ticket,b_cc_iedereen,b_tentakel_muis,b_gemorste_koffie,b_stroompiek,b_bedrijfstelefoon,b_spaghetticode,b_wachtmuziek,b_reply_all
shot quiet-room.png --seed=KANTRFGH --waves=5,6 --frames=150
shot stress-150.png --seed=HEPDESK7 --god --waves=50,50 --frames=90 --stress=150 \
  --items=b_cc_iedereen,b_cc_iedereen,b_cc_iedereen,b_recursief_ticket,b_recursief_ticket,b_achterdeur,b_automatisch_antwoord,b_glasvezel,b_gemorste_koffie,b_stroompiek
# the harder case: bad tickets over the pale cloud of mouse-skin shots (synergy build)
shot stress-swarm.png --seed=HEPDESK7 --god --waves=50,50 --frames=64 --stress=150 \
  --items=b_cc_iedereen,b_cc_iedereen,b_cc_iedereen,b_recursief_ticket,b_recursief_ticket,b_mulder,b_tentakel_muis,b_achterdeur,b_automatisch_antwoord,b_glasvezel,b_gemorste_koffie,b_stroompiek
# a later room (another of the three room bases): small waves, the bot walks on
shot room-2.png --seed=KANTRFGH --god --waves=2,2 --frames=1500
