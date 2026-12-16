set -uo pipefail
cp /job/evidence/libgit2sharp-build.sh /tmp/libgit2sharp-build.sh
cp /job/evidence/mongocrypt-build.sh /tmp/mongocrypt-build.sh
bash /tmp/libgit2sharp-build.sh > /job/targets/libgit2sharp-nativebinaries/bullseye-retry.log 2>&1
git_result=$?
bash /tmp/mongocrypt-build.sh 1.21.1 > /job/targets/libmongocrypt/bullseye.log 2>&1
mongo_result=$?
printf 'LibGit2Sharp.NativeBinaries=%s\nlibmongocrypt=%s\n' "$git_result" "$mongo_result"
test "$git_result" -eq 0 && test "$mongo_result" -eq 0
