# Set Cover Blitz: exact minimum set cover, least CPU wins.
# Per instance: drop empty/duplicate/dominated subsets, take essential sets,
# greedy upper bound, then branch-and-bound on the uncovered element with the
# fewest covering sets, pruned by a packing lower bound (elements no single
# subset covers two of) and a max-gain ceiling bound. Bitmasks throughout.
import os


def solve_one(universe, masks):
    full = (1 << universe) - 1
    masks = [m for m in set(masks) if m]
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1
    # Drop dominated subsets (subset of another).
    masks.sort(key=lambda m: -m.bit_count())
    kept = []
    for m in masks:
        if not any(m | k == k for k in kept):
            kept.append(m)
    masks = kept

    chosen = 0
    covered = 0
    # Essential sets: an element in exactly one subset forces that subset.
    while True:
        counts = [0] * universe
        owner = [-1] * universe
        for i, m in enumerate(masks):
            rest = m & ~covered
            while rest:
                lsb = rest & -rest
                e = lsb.bit_length() - 1
                counts[e] += 1
                owner[e] = i
                rest ^= lsb
        forced = {owner[e] for e in range(universe)
                  if not covered >> e & 1 and counts[e] == 1}
        if not forced:
            break
        for i in forced:
            covered |= masks[i]
            chosen += 1
        masks = [m for i, m in enumerate(masks) if i not in forced]
        if covered == full:
            return chosen

    uncovered = full & ~covered
    masks = [m & uncovered for m in masks]
    masks = [m for m in masks if m]
    # Re-drop dominated after masking.
    masks.sort(key=lambda m: -m.bit_count())
    kept = []
    for m in masks:
        if not any(m | k == k for k in kept):
            kept.append(m)
    masks = tuple(kept)

    # Multi-start greedy upper bound (plain greedy, then each large set first).
    ub = 10 ** 9
    for start in (0,) + masks[:10]:
        rest = uncovered & ~start
        cnt = 1 if start else 0
        while rest:
            pick = max(masks, key=lambda m: (m & rest).bit_count())
            rest &= ~pick
            cnt += 1
            if cnt >= ub:
                break
        if cnt < ub:
            ub = cnt

    # Element -> covering set indices; co-coverable masks for packing bound.
    coverers = [[] for _ in range(universe)]
    co = [0] * universe  # elements sharing a subset with e
    for i, m in enumerate(masks):
        r = m
        while r:
            lsb = r & -r
            e = lsb.bit_length() - 1
            coverers[e].append(i)
            co[e] |= m
            r ^= lsb
    coverers = [tuple(c) for c in coverers]

    best = [ub]
    memo = {}

    def search(rest, depth):
        if not rest:
            if depth < best[0]:
                best[0] = depth
            return
        limit = best[0] - depth
        if limit <= 1:
            return
        seen = memo.get(rest)
        if seen is not None and seen <= depth:
            return
        memo[rest] = depth
        # Ceiling bound from the largest gain any subset still offers.
        max_gain = 0
        for m in masks:
            g = (m & rest).bit_count()
            if g > max_gain:
                max_gain = g
        if -(-rest.bit_count() // max_gain) >= limit:
            return
        # Packing bound: pairwise non-co-coverable elements each need a set.
        cnt = 0
        r = rest
        while r:
            lsb = r & -r
            cnt += 1
            if cnt >= limit:
                return
            r &= ~co[lsb.bit_length() - 1]
        # Branch on the uncovered element with fewest coverers.
        cand = rest
        pick_coverers = None
        while cand:
            lsb = cand & -cand
            cov = coverers[lsb.bit_length() - 1]
            if pick_coverers is None or len(cov) < len(pick_coverers):
                pick_coverers = cov
                if len(cov) <= 2:
                    break
            cand ^= lsb
        for i in sorted(pick_coverers,
                        key=lambda i: -(masks[i] & rest).bit_count()):
            search(rest & ~masks[i], depth + 1)

    search(uncovered, 0)
    return chosen + best[0]


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR') or '/input'
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), 'rb') as fh:
        data = list(map(int, fh.read().split()))
    pos = 0
    t = data[pos]
    pos += 1
    answers = []
    for _ in range(t):
        universe, m = data[pos], data[pos + 1]
        pos += 2
        masks = []
        for _ in range(m):
            k = data[pos]
            pos += 1
            mask = 0
            for e in data[pos:pos + k]:
                mask |= 1 << e
            pos += k
            masks.append(mask)
        answers.append(str(solve_one(universe, masks)))
    out_name = name[:-3] + '.out' if name.endswith('.in') else name + '.out'
    with open(os.path.join(out_dir, out_name), 'w') as fh:
        fh.write('\n'.join(answers) + '\n')


if __name__ == '__main__':
    main()
