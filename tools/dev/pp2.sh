set -e
trap 'echo FAILED line $LINENO' ERR
cd /home/user/ranbagh/tools/native
python3 pack_people.py mesh tex kalu raju jagan
echo PPLOK
