set -e
trap 'echo FAILED line $LINENO' ERR
cd /home/user/ranbagh/tools/native
python3 sites.py geo
echo SGOK
