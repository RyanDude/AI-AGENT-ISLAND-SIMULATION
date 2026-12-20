#!/bin/bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
TRIAL_ONLY=1 ISLAND_COMPARE=1 bash "$here/Run-Island.command"
echo '试验结束，按回车退出'
read -r
