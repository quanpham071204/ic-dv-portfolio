#!/usr/bin/env bash
# Every 5 min: RAM/swap, Magic RSS. Stop container if Magic > 2 h AND swap > 90%.
out=~/soc-teleport-logs/06L-mem.log
magic_start=""
sleep 60
while :; do
  cid=$(docker ps --format '{{.ID}} {{.Image}}' | awk '/openlane2/{print $1; exit}')
  now=$(date +%s)
  read -r _ mt mu _ < <(free -m | awk '/^Mem:/')
  read -r _ st su _ < <(free -m | awk '/^Swap:/')
  sp=$(( st>0 ? su*100/st : 0 ))
  [ -z "$cid" ] && { echo "$(date '+%F %T') container gone; mon exit" >> $out; exit 0; }
  mag=$(docker top "$cid" -eo pid,rss,etimes,comm 2>/dev/null | awk '$4 ~ /magic/ {printf "%s:%dMB:%ds ", $1, $2/1024, $3}')
  if [ -n "$mag" ] && [ -z "$magic_start" ]; then magic_start=$now; fi
  [ -z "$mag" ] && magic_start=""
  mel=$(( magic_start ? (now-magic_start)/60 : 0 ))
  echo "$(date '+%F %T') ram ${mu}/${mt}MB swap ${su}/${st}MB (${sp}%) magic[${mag:-none}] magic_seen_min=${mel}" >> $out
  if [ -n "$magic_start" ] && [ $((now-magic_start)) -gt 7200 ] && [ $sp -gt 90 ]; then
    echo "$(date '+%F %T') STOP: magic >2h and swap ${sp}% >90%; docker stop $cid" >> $out
    docker stop "$cid" >> $out 2>&1; exit 0
  fi
  sleep 300
done
