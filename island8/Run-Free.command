#!/bin/bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
ISLAND_DIFFICULTY=free bash "$here/Run-Island.command"
