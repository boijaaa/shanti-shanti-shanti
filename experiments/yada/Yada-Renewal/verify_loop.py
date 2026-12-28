"""Independent check of the single-seed mutual arm with whole-ring integer masks.

Run python3 -B verify_loop.py [1024|4096]. The window contains the last 256
decisions, including 255 potential consecutive transitions. No input files.
Cycle onset is the number of completed updates, with the seed at step 0.
"""
import csv
import sys

N = 257
FULL = (1 << N) - 1
RULES = (0, 22, 54, 90, 94, 122, 126, 218, 222, 250, 254)


def right(a):
    return ((a << 1) & FULL) | (a >> (N - 1))


def left(a):
    return (a >> 1) | ((a & 1) << (N - 1))


def bits(a):
    while a:
        bit = a & -a
        yield bit
        a ^= bit


def simulate(rule, end):
    # A tuple (m, l, r) represents marks and the two sending permissions.
    active = tuple(i for i in range(8) if (rule >> i) & 1)

    def deliver(m, l, r):
        a = right(m & r)
        b = left(m & l)
        out = 0
        for k in active:
            out |= (a if k & 4 else ~a) & (m if k & 2 else ~m) & (b if k & 1 else ~b)
        return out & FULL

    def choices(m, l, r):
        # Each receiver has only one donor in a given direction. Toggling
        # every donor on that side evaluates all unilateral changes at once.
        hold = deliver(m, l, r)
        dl = right(deliver(m, ~l, r) & ~hold)
        dr = left(deliver(m, l, ~r) & ~hold)
        return dl, dr

    def advance(state, dl, dr):
        m, l, r = state
        l ^= dl
        r ^= dr
        return deliver(m, l, r), l, r

    start, period = None, None
    seen = {}
    state = 1 << (N // 2), FULL, FULL
    updates = full = marks = events = 0
    link_steps = links = longest = 0
    paths = {}
    # Run until the window has finished and until any first repeat (<=4096).
    for t in range(1, 4097):
        if period is None:
            if state in seen:
                start = seen[state]
                period = t - 1 - start
            else:
                seen[state] = t - 1
        if t > end and period is not None:
            break
        dl, dr = choices(*state)
        actual = advance(state, dl, dr)
        if end - 255 <= t <= end:
            full += actual[0] == FULL
            marks += actual[0].bit_count()
            updates += bool(dl | dr)
            actors = list(bits(dl | dr))
            events += len(actors)
            if actors:
                longest = max(longest, max(paths.get(i, 1) for i in actors))
            if t < end:
                nxt_l, nxt_r = choices(*actual)
                next_paths = {}
                for i in actors:
                    # Keep all other senders unchanged. Test both routes to
                    # j: suppress the decision or suppress only its delivered
                    # mark effect while retaining the chosen policy.
                    cancel = advance(state, dl & ~i, dr & ~i)
                    c_l, c_r = choices(*cancel)
                    h_l, h_r = choices(cancel[0], actual[1], actual[2])
                    children = (nxt_l | nxt_r) & ~(c_l | c_r | h_l | h_r)
                    links += children.bit_count()
                    for j in bits(children):
                        next_paths[j] = max(next_paths.get(j, 0), 1 + paths.get(i, 1))
                link_steps += bool(next_paths)
                paths = next_paths
        state = actual
    return (rule, start, period, updates, events, full, marks, link_steps, links, longest)


def main():
    end = int(sys.argv[1]) if len(sys.argv) > 1 else 1024
    if end not in (1024, 4096):
        raise SystemExit("Expected window endpoint 1024 or 4096")
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow("rule,cycle_start,period,update_steps,update_sites,full_steps,mark_sum,link_steps,links,longest_chain_steps".split(","))
    for rule in RULES:
        out.writerow(simulate(rule, end))


if __name__ == "__main__":
    main()
