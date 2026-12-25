#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
rev=dc7bcb6d6acd4a015e1b044ed262fe6dfe7f75db
: "${NX_TEAM:?Set NX_TEAM to your Apple team ID}"
: "${NX_DEVICE:?Set NX_DEVICE to the paired phone UDID}"
export NX_TEAM NX_DEVICE
if [ ! -d nxnative ]; then
 git init -q nxnative
 git -C nxnative remote add origin https://github.com/seedds/nxnative.git
 git -C nxnative fetch --depth=1 origin "$rev"
 git -C nxnative checkout -q --detach FETCH_HEAD
fi
test "$(git -C nxnative rev-parse HEAD)" = "$rev" || { echo "Unexpected NxNative revision"; exit 1; }
if ! git -C nxnative apply -R --check ../renderer.patch 2>/dev/null; then
 git -C nxnative apply ../renderer.patch
fi
python3 -m venv venv
venv/bin/python -m pip install -r nxnative/.github/requirements/tools.txt
mkdir -p Builds
umask 077
venv/bin/python - <<'PY'
import json,os,re
team,device=os.environ['NX_TEAM'],os.environ['NX_DEVICE']
if not re.fullmatch('[A-Z0-9]{10}',team) or not re.fullmatch('[0-9a-fA-F-]{20,40}',device):
    raise SystemExit('Invalid team ID or device UDID')
with open('local.json','w') as f:json.dump(dict(team=team,device=device),f)
PY
bash Launchpad/build.sh
