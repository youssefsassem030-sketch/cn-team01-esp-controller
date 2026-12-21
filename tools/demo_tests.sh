#!/usr/bin/env bash
# Runs the same commands the TA uses in the demo. Laptop must be on CN-TeamNN
# and its MAC must be on the allow-list. (Windows: run in Git Bash.)
B=http://192.168.4.1
echo "== 1. status (expect 200)";            curl -i $B/api/status; echo
echo "== 2. LED on (expect 200)";            curl -i -X POST -H "Content-Type: application/json" -d '{"state":"on"}' $B/api/led; echo
echo "== 3. LED off (expect 200)";           curl -i -X POST -H "Content-Type: application/json" -d '{"state":"off"}' $B/api/led; echo
echo "== 4. not JSON (expect 400)";          curl -i -X POST -H "Content-Type: application/json" -d 'hello' $B/api/led; echo
echo "== 5. unknown state (expect 400)";     curl -i -X POST -H "Content-Type: application/json" -d '{"state":"blue"}' $B/api/led; echo
echo "== 6. unknown path (expect 404)";      curl -i $B/nothing-here; echo
echo "== 7. wrong method (expect 404)";      curl -i -X DELETE $B/api/status; echo
echo "== 8. clients (expect 200)";           curl -i $B/api/clients; echo
echo "== 9. 10x latency";
for i in $(seq 1 10); do curl -o /dev/null -s -w "%{time_total}\n" $B/api/status; done
echo "== 10. half request: type GET / then Ctrl+C, then check the server still answers"
echo "   nc 192.168.4.1 80"
