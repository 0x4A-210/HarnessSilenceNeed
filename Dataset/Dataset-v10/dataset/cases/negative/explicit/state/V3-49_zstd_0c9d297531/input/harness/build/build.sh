# custom recipe: zstd's OSS-Fuzz build.sh runs `make -j seedcorpora`, which builds decodecorpus and
# generates a large seed corpus every build (~15 min). We only need the fuzz-target binaries plus a
# small valid seed corpus. So build with fuzz.py and synthesise a handful of valid zstd frames (via
# the system zstd CLI) as the seed corpus, which lets the pipeline's corpus_for() skip the slow
# empty-corpus fuzz and gives decompress targets real frames to replay.
set -u
cd "$SRC/zstd/tests/fuzz"
./fuzz.py build all
for t in $(./fuzz.py list); do
  cp "$t" "$OUT" 2>/dev/null || true
  [ -f "$t.dict" ] && cp "$t.dict" "$OUT" 2>/dev/null || true
done

# --- synthesise a small valid seed corpus (raw payloads + their zstd frames) ---
ZS="$(command -v zstd || true)"
SEED="$(mktemp -d)"
printf 'hello world hello world hello world\n'            > "$SEED/a"
printf '{"k":[1,2,3,4,5],"s":"aaaaaaaaaaaaaaaaaaaa","n":12345,"b":true}' > "$SEED/c"
( yes abcdefgh 2>/dev/null | head -c 4000 )               > "$SEED/d" || true
seq 1 800                                                 > "$SEED/e" || true
( head -c 1500 /dev/urandom )                             > "$SEED/b" || true
mkdir -p "$SEED/all"
cp "$SEED/a" "$SEED/c" "$SEED/d" "$SEED/e" "$SEED/all/" 2>/dev/null || true
if [ -n "$ZS" ]; then
  i=0
  for f in a b c d e; do
    for lvl in 1 3 9 19; do "$ZS" -q -$lvl -c "$SEED/$f" > "$SEED/all/fr_${i}_${lvl}.zst" 2>/dev/null || true; done
    "$ZS" -q -3 --long=20 -c "$SEED/$f" > "$SEED/all/frl_${i}.zst" 2>/dev/null || true
    "$ZS" -q -9 --no-check -c "$SEED/$f" > "$SEED/all/frn_${i}.zst" 2>/dev/null || true
    i=$((i+1))
  done
fi
for t in $(./fuzz.py list); do
  ( cd "$SEED/all" && zip -q -j "$OUT/${t}_seed_corpus.zip" ./* ) 2>/dev/null || true
done
rm -rf "$SEED"
