#!/bin/bash
# one part of the page-load campaign: campaign-part.sh "app:level:dark ..." (app 137|136|main|minimal)
O=${OUTDIR:-/opt/audit/results/load}; mkdir -p $O; chmod 777 $O; U=/opt/audit/urls-main.txt
for c in $1; do
  IFS=: read app level dark <<< "$c"
  case $app in 137) A=/work/ike-137 ;; 136) A=/work/ike-136 ;; main) A=/work/ike ;; minimal) A=minimal ;; esac
  echo "$(date +%T) $c" >> $O/progress.txt
  /opt/audit/bin/runload.sh $A $level $dark $U $O/${app}_${level}_${dark}.json 2
done
echo "$(date +%T) DONE" >> $O/progress.txt
