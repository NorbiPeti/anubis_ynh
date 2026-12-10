#!/bin/bash

set -euo pipefail

# We can't let the script fail because YunoHost doesn't automatically recover (doesn't delete the temp dir)
python __INSTALL_DIR__/regen-hook.py "$@" || exit 0
exit 0
