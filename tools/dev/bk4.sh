set -e
trap 'echo FAILED line $LINENO' ERR
cd /home/user/ranbagh/tools/native
python3 world.py 2>&1 | tail -4
python3 sites.py geo 2>&1 | tail -2
python3 bake.py 2>&1 | tail -2
python3 sky.py 2>&1 | tail -2
python3 tex.py light 2>&1 | tail -3
echo CHAINOK
