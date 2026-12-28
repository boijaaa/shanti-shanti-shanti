#![feature(explicit_tail_calls)]
#![allow(incomplete_features)]
#![allow(long_running_const_eval)]

const CIRCUITS: &[u8; 480 * 6] = include_bytes!("circuit.bin");
const PERIOD: usize = 7680;
const LAYERS: u64 = 5_000_000_000;
const Q_MASK: u64 = (1u64 << 36) - 1;

#[derive(Clone, Copy)]
struct Step {
    action: u8,
    delta: u8,
    shift: u8,
    increment: u8,
}

const fn read_word(offset: usize) -> u16 {
    u16::from_le_bytes([CIRCUITS[offset], CIRCUITS[offset + 1]])
}

const fn build_table() -> [Step; PERIOD] {
    let mut table = [Step {
        action: 0,
        delta: 0,
        shift: 0,
        increment: 0,
    }; PERIOD];

    let mut x = 0;
    while x < PERIOD {
        let offset = (x % 480) * 6;
        let input = (x + x / 480) % 16;
        let y = ((read_word(offset) >> input) & 1) as u8;
        let b1 = ((read_word(offset + 2) >> input) & 1) as u8;
        let b2 = ((read_word(offset + 4) >> input) & 1) as u8;

        let action = if b1 == 1 {
            1
        } else if b2 == 1 {
            2
        } else {
            0
        };

        table[x] = Step {
            action,
            delta: (4 * y + b1 + 2 * b2 + 2 * action) & 7,
            shift: (3 * (x % 12)) as u8,
            increment: action + (x + 1 == PERIOD) as u8,
        };
        x += 1;
    }
    table
}

static TABLE: [Step; PERIOD] = build_table();

#[derive(Clone, Copy)]
struct Position {
    q: u64,
    x: u32,
    step: Step,
}

struct PassedLayers(u64);

impl Drop for PassedLayers {
    #[inline(always)]
    fn drop(&mut self) {
        std::hint::black_box(self.0);
    }
}

#[inline(never)]
fn advance(
    positions: &mut [Position; 8],
    counts: &mut [u64; 3],
    h: usize,
    passed: u64,
) -> usize {
    let completed = passed + 1;
    let guard = PassedLayers(completed);

    let pos = &mut positions[h];
    let step = pos.step;
    let d = ((pos.q >> step.shift) & 7) as usize;

    counts[step.action as usize] += 1;

    let next_h = (h + step.delta as usize + d) & 7;
    let next_x = if pos.x + 1 == PERIOD as u32 {
        0
    } else {
        pos.x + 1
    };

    pos.q = (pos.q + step.increment as u64) & Q_MASK;
    pos.x = next_x;
    pos.step = TABLE[next_x as usize];

    drop(guard);

    if completed == LAYERS {
        return next_h;
    }

    become advance(positions, counts, next_h, completed)
}

fn main() {
    let mut positions: [Position; 8] = std::array::from_fn(|j| {
        let x = 961 * j;
        Position {
            q: 0,
            x: x as u32,
            step: TABLE[x],
        }
    });

    let mut counts = [0u64; 3];
    let h = advance(&mut positions, &mut counts, 0, 0);

    print!("{} {} {} {}", counts[0], counts[1], counts[2], h);
    for pos in positions {
        let p = pos.q * PERIOD as u64 + pos.x as u64;
        print!(" {}", p);
    }
    println!();
}
