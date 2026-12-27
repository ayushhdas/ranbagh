set -e
trap 'echo FAILED line $LINENO' ERR
cd /home/user/ranbagh/tools/native
python3 beast2.py tex calf 2>&1 | tail -2
python3 beast3.py tex peacock 2>&1 | tail -2
python3 sites.py geo 2>&1 | tail -2
python3 bake.py 2>&1 | tail -2
python3 tex.py light 2>&1 | tail -3
echo CHAINOK
