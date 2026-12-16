set -euo pipefail
. /job/evidence/build-space.sh
space_available
exec bash /job/evidence/libgit2sharp-build.sh builtin
