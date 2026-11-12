use std::collections::{BTreeMap, BTreeSet};
use switch_program_sdk::wire::A4InfoW;

#[derive(Clone, Default)]
struct Record {
    seq: u64,
    down: BTreeSet<u16>,
}

pub struct Link {
    peer: u32,
    last: u64,
    good: u8,
    down: bool,
}

pub struct Health {
    me: u32,
    pub local: BTreeMap<u16, Link>,
    records: BTreeMap<u32, Record>,
    valid: BTreeMap<u32, BTreeSet<u16>>,
    border_down: BTreeSet<u16>,
}

impl Health {
    pub fn new(info: &A4InfoW, me: u32) -> Self {
        let mut valid: BTreeMap<u32, BTreeSet<u16>> = BTreeMap::new();
        let mut local = BTreeMap::new();
        for l in &info.internal {
            valid.entry(l.a).or_default().insert(l.a_port);
            valid.entry(l.b).or_default().insert(l.b_port);
            for (s, port, peer) in [(l.a, l.a_port, l.b), (l.b, l.b_port, l.a)] {
                if s == me {
                    local.insert(
                        port,
                        Link {
                            peer,
                            last: 0,
                            good: 0,
                            down: false,
                        },
                    );
                }
            }
        }
        for b in &info.borders {
            valid.entry(b.switch).or_default().insert(b.port);
        }
        Self {
            me,
            local,
            records: BTreeMap::new(),
            valid,
            border_down: BTreeSet::new(),
        }
    }

    fn own(&mut self, now: u64) {
        self.records.insert(
            self.me,
            Record {
                seq: now + 1,
                down: self
                    .local
                    .iter()
                    .filter_map(|(&p, l)| l.down.then_some(p))
                    .chain(self.border_down.iter().copied())
                    .collect(),
            },
        );
    }

    pub fn borders(&mut self, now: u64, down: BTreeSet<u16>) {
        self.border_down = down;
        self.own(now);
    }

    pub fn tick(&mut self, now: u64, dead: u64) -> bool {
        let mut changed = false;
        for l in self.local.values_mut() {
            if now.saturating_sub(l.last) >= dead {
                changed |= !l.down;
                l.down = true;
                l.good = 0;
            }
        }
        self.own(now);
        changed
    }

    pub fn down(&self) -> BTreeSet<(u32, u16)> {
        self.records
            .iter()
            .flat_map(|(&s, r)| r.down.iter().map(move |&p| (s, p)))
            .collect()
    }

    pub fn encode(&self, as_id: u32, sender: u32) -> Vec<u8> {
        let mut b = b"A4R1".to_vec();
        b.extend(as_id.to_le_bytes());
        b.extend(sender.to_le_bytes());
        b.extend((self.records.len() as u16).to_le_bytes());
        for (&s, r) in &self.records {
            b.extend(s.to_le_bytes());
            b.extend(r.seq.to_le_bytes());
            b.extend((r.down.len() as u16).to_le_bytes());
            for &p in &r.down {
                b.extend(p.to_le_bytes());
            }
        }
        b
    }

    pub fn receive(&mut self, as_id: u32, me: u32, port: u16, bytes: &[u8], now: u64) -> bool {
        // Accept control packets only from an expected internal neighbour.
        let Some(link) = self.local.get(&port) else {
            return false;
        };
        let peer = link.peer;
        let Some(records) = self.decode(as_id, peer, bytes, now) else {
            return false;
        };
        let before = self.down();
        let link = self.local.get_mut(&port).unwrap();
        // Two fresh, spaced heartbeats are needed to restore a dead link.
        if now > link.last {
            link.good = if now.saturating_sub(link.last) > super::DEAD_NS {
                1
            } else {
                link.good.saturating_add(1)
            };
            link.last = now;
        }
        if link.down && link.good >= 2 {
            link.down = false;
        }
        for (s, r) in records {
            if s != me && self.records.get(&s).is_none_or(|old| r.seq > old.seq) {
                self.records.insert(s, r);
            }
        }
        self.own(now);
        before != self.down()
    }

    fn decode(
        &self,
        as_id: u32,
        peer: u32,
        bytes: &[u8],
        now: u64,
    ) -> Option<BTreeMap<u32, Record>> {
        fn take<const N: usize>(b: &mut &[u8]) -> Option<[u8; N]> {
            let (head, tail) = b.split_at_checked(N)?;
            *b = tail;
            head.try_into().ok()
        }
        let mut b = bytes;
        if take::<4>(&mut b)? != *b"A4R1"
            || u32::from_le_bytes(take(&mut b)?) != as_id
            || u32::from_le_bytes(take(&mut b)?) != peer
        {
            return None;
        }
        let count = u16::from_le_bytes(take(&mut b)?) as usize;
        if count > self.valid.len() {
            return None;
        }
        let mut out = BTreeMap::new();
        for _ in 0..count {
            let origin = u32::from_le_bytes(take(&mut b)?);
            let seq = u64::from_le_bytes(take(&mut b)?);
            if seq > now + 1 {
                return None;
            }
            let valid = self.valid.get(&origin)?;
            let n = u16::from_le_bytes(take(&mut b)?) as usize;
            if n > valid.len() {
                return None;
            }
            let mut down = BTreeSet::new();
            for _ in 0..n {
                let p = u16::from_le_bytes(take(&mut b)?);
                if !valid.contains(&p) || !down.insert(p) {
                    return None;
                }
            }
            if out.insert(origin, Record { seq, down }).is_some() {
                return None;
            }
        }
        if !b.is_empty() || !out.contains_key(&peer) {
            return None;
        }
        Some(out)
    }
}
