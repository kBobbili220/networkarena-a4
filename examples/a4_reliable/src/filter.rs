//! Admit border traffic using the same export policy as policy_program!.
//! Forwarding reachability alone is not permission to use our transit.
use std::collections::BTreeMap;
use switch_program_sdk::wire::{self, AnnounceInputW, PolicyRouteW};
use switch_program_sdk::*;

pub const T_PORT: u32 = 8;
pub const T_ANNOUNCED: u32 = 9;

fn meta(id: u64, key: u64, len: u8, slot: u32, value: u64) -> TableEntry {
    TableEntry {
        id: wire::EntryIdW(id),
        key,
        prefix_len: len,
        priority: 0,
        action: TableAction::SetMeta {
            key: wire::MetaKeyW(slot),
            value,
        },
    }
}

pub fn setup(setup: &mut ProgramSetup, info: &wire::A4InfoW, me: u32) {
    let mut neighbours: Vec<_> = info
        .borders
        .iter()
        .filter(|b| b.rel != wire::A4_TIER1)
        .map(|b| b.peer_as)
        .collect();
    neighbours.sort_unstable();
    neighbours.dedup();
    // The game has 32 ASes. Refuse an unsupported topology rather than silently
    // letting shifts alias two neighbours' permissions.
    assert!(neighbours.len() <= 64);
    let bit = |n: u32| 1u64 << neighbours.binary_search(&n).unwrap();
    setup.declare_table(T_PORT, MatchKind::Exact, 256);
    setup.declare_table(T_ANNOUNCED, MatchKind::Lpm, 4096);
    for b in info
        .borders
        .iter()
        .filter(|b| b.switch == me && !matches!(b.rel, wire::A4_TIER1 | wire::A4_BACKUP))
    {
        setup.add_entry(
            T_PORT,
            meta(b.port as u64 + 1, b.port as u64, 0, 16, bit(b.peer_as)),
        );
    }

    let mut destinations: BTreeMap<(u32, u8), (u32, PolicyRouteW)> = BTreeMap::new();
    let own = PolicyRouteW {
        neighbour: info.as_id,
        rel: wire::A4_OWN,
        as_path: vec![],
    };
    for p in &info.own {
        destinations.insert((p.addr, p.len), (info.as_id, own.clone()));
    }
    for r in info
        .routes
        .iter()
        .filter(|r| !matches!(r.rel, wire::A4_TIER1 | wire::A4_BACKUP))
    {
        let (Some(&destination), Some(&neighbour)) = (r.as_path.last(), r.as_path.first()) else {
            continue;
        };
        destinations.entry((r.addr, r.len)).or_insert_with(|| {
            (
                destination,
                PolicyRouteW {
                    neighbour,
                    rel: r.rel,
                    as_path: r.as_path.clone(),
                },
            )
        });
    }
    let relation = |n| {
        info.borders
            .iter()
            .find(|b| {
                b.peer_as == n
                    && matches!(b.rel, wire::A4_CUSTOMER | wire::A4_PEER | wire::A4_PROVIDER)
            })
            .map(|b| b.rel)
    };
    let mut masks = BTreeMap::new();
    // Each game's AS owns both /17s of 10.AS.0.0/16, even when we have no
    // selected route to it. A neighbour may always send its own destinations.
    for &n in &neighbours {
        if (1..=32).contains(&n) {
            masks.insert((0x0a00_0000 | n << 16, 16), bit(n));
        }
    }
    if (1..=32).contains(&info.as_id) {
        masks.insert((0x0a00_0000 | info.as_id << 16, 16), u64::MAX);
    }
    for ((addr, len), (destination, route)) in destinations {
        let mut mask = if destination == info.as_id {
            u64::MAX
        } else {
            0
        };
        if neighbours.binary_search(&destination).is_ok() {
            mask |= bit(destination);
        }
        for &n in &neighbours {
            let Some(to_rel) = relation(n) else { continue };
            // Match the platform's split-horizon and Tier-1 exclusions.
            if destination == n || route.as_path.contains(&n) {
                continue;
            }
            if crate::policy::announce(&AnnounceInputW {
                as_id: info.as_id,
                dest: destination,
                route: route.clone(),
                to: n,
                to_rel,
            }) {
                mask |= bit(n);
            }
        }
        masks.insert((addr, len), mask);
    }
    for (i, ((addr, len), mask)) in masks.into_iter().enumerate() {
        setup.add_entry(T_ANNOUNCED, meta(i as u64 + 1, addr as u64, len, 17, mask));
    }
    let mut pipeline = setup.clone().into_wire().program;
    let stages = text::parse_tiny_program(
        "
        stage alu=4 mem=1
            const r0, 0
            storem m16, r0
            storem m17, r0
            load r1, ingress_port
            table t8, r1 -> m18
        stage alu=4 mem=1
            load r2, ip_dst
            table t9, r2 -> m19
        stage alu=4 mem=0
            loadm r3, m16
            loadm r4, m17
            and r5, r3, r4
            eq r5, r5, r3
            bif r5 -> 6
            drop
            noop
    ",
    )
    .unwrap();
    pipeline.stages.extend(stages.stages);
    assert!(pipeline.stages.len() <= 8);
    setup.set_program(pipeline);
}
