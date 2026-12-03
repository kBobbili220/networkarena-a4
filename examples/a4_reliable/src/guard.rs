//! Do not send a packet straight back over the border it arrived on. A broken
//! backup seller can otherwise bounce our own destination between the two ASes.
use std::collections::BTreeSet;
use switch_program_sdk::*;

pub const TABLE: u32 = 6;
pub const FALLBACK: u32 = 7;
pub const TIER1: u64 = 1u64 << 32;

/// At the published prices, an outgoing home Web/Video Mb through Tier-1
/// costs $1.50 and earns at most $1. Avoid this only for our own source
/// addresses and destinations outside our sector. Local company deliveries,
/// backups, incoming traffic and other ASes' transit are left unchanged.
/// An opt-in experiment, selected for release only after paired validation.
pub fn economic_bulk(setup: &mut ProgramSetup, as_id: u32) {
    if !(1..=32).contains(&as_id) { return }
    let source = 0x0a00_0000u64 | (as_id as u64) << 16;
    let first = ((as_id - 1) / 4) * 4 + 1;
    let low = 0x0a00_0000u64 | (first as u64) << 16;
    let high = low + (4 << 16);
    let text = format!("
        stage alu=24 mem=0
            loadm r0, m10
            const r1, {TIER1}
            eq r0, r0, r1
            const r7, 0
            eq r0, r0, r7
            bif r0 -> 32
            load r0, ip_dscp
            const r1, 1
            eq r2, r0, r1
            const r1, 2
            eq r3, r0, r1
            or r2, r2, r3
            eq r2, r2, r7
            bif r2 -> 32
            load r0, ip_src
            const r1, 4294901760
            and r0, r0, r1
            const r1, {source}
            eq r0, r0, r1
            eq r0, r0, r7
            bif r0 -> 32
            load r0, ip_dst
            const r1, {low}
            lt r2, r0, r1
            const r1, {high}
            lt r3, r0, r1
            const r4, 0
            eq r3, r3, r4
            or r2, r2, r3
            eq r2, r2, r4
            bif r2 -> 32
            drop
            noop
    ");
    let extra = text::parse_tiny_program(&text).unwrap().stages.remove(0);
    let mut program = setup.clone().into_wire().program;
    let stage = program.stages.last_mut().unwrap();
    let offset = stage.instrs.len() as u32;
    stage.max_alu_ops += extra.max_alu_ops;
    for mut instruction in extra.instrs {
        if let Instr::BranchIf { target, .. } = &mut instruction { *target += offset; }
        stage.instrs.push(instruction);
    }
    setup.set_program(program);
}

pub fn entries(
    info: &wire::A4InfoW,
    me: u32,
    routes: &[(u32, u8, u16)],
    down: &BTreeSet<(u32, u16)>,
) -> Vec<TableEntry> {
    let mut entries: Vec<TableEntry> = routes
        .iter()
        .enumerate()
        .map(|(i, &(addr, len, port))| {
            let border = info
                .borders
                .iter()
                .any(|b| b.switch == me && b.port == port && b.rel != wire::A4_TIER1);
            TableEntry {
                id: wire::EntryIdW(1000 + i as u64),
                key: addr as u64,
                prefix_len: len,
                priority: 0,
                action: TableAction::SetMeta {
                    key: wire::MetaKeyW(10),
                    value: if addr == 0 && len == 0 {
                        TIER1
                    } else if border {
                        port as u64 + 1
                    } else {
                        0
                    },
                },
            }
        })
        .collect();
    for (i, p) in info.own.iter().enumerate() {
        // A disconnected access/hosting switch cannot be reached through any
        // external path either. Do not pay the Tier-1 to bounce its packets.
        if super::router::inside(info, me, p.switch, down).is_none()
            && !info
                .borders
                .iter()
                .filter(|b| b.rel == wire::A4_TIER1)
                .any(|b| super::router::inside(info, b.switch, p.switch, down).is_some())
        {
            entries.push(TableEntry {
                id: wire::EntryIdW(1_000_000 + i as u64),
                key: p.addr as u64,
                prefix_len: p.len,
                priority: 1,
                action: TableAction::Drop,
            });
        }
    }
    entries
}

pub fn fallback(routes: &[(u32, u8, u16)]) -> TableEntry {
    TableEntry {
        id: wire::EntryIdW(1),
        key: 0,
        prefix_len: 8,
        priority: 0,
        action: routes.iter().find(|&&(a, l, _)| a == 0 && l == 0).map_or(
            TableAction::Drop,
            |&(_, _, p)| TableAction::SetEgress {
                port: wire::PortIdW(p),
            },
        ),
    }
}

pub fn setup(
    setup: &mut ProgramSetup,
    entries: Vec<TableEntry>,
    fallback: TableEntry,
    tier1_calls_bulk: Option<u16>,
) {
    let tier1_port = match &fallback.action {
        TableAction::SetEgress { port } => Some(port.0),
        _ => None,
    };
    setup.declare_table(TABLE, MatchKind::Lpm, 4096);
    setup.declare_table(FALLBACK, MatchKind::Exact, 1);
    for entry in entries {
        setup.add_entry(TABLE, entry);
    }
    setup.add_entry(FALLBACK, fallback);
    let mut program = setup.clone().into_wire().program;
    use Instr::*;
    use wire::{MetaKeyW as M, RegW as R, TableIdW as T};
    program.stages.push(StageProgram {
        max_alu_ops: 1,
        max_memory_accesses: 1,
        instrs: vec![
            Const {
                dst: R(1),
                value: 0,
            },
            StoreMeta {
                key: M(10),
                src: R(1),
            },
            LoadField {
                dst: R(0),
                field: wire::PacketFieldW::IpDst,
            },
            TableLookup {
                table_id: T(TABLE),
                key_reg: R(0),
                result_meta: M(11),
            },
        ],
    });
    // Trading over two 32 ms Tier-1 links can never meet its 30 ms target.
    // Discard it before it consumes paid capacity; other classes retain failover.
    program.stages.push(StageProgram {
        max_alu_ops: 16,
        max_memory_accesses: 1,
        instrs: vec![
            LoadMeta {
                dst: R(0),
                key: M(10),
            },
            LoadField {
                dst: R(3),
                field: wire::PacketFieldW::IpDscp,
            },
            Const {
                dst: R(4),
                value: wire::A4_TRADING as u64,
            },
            Eq {
                dst: R(3),
                a: R(3),
                b: R(4),
            },
            Const {
                dst: R(1),
                value: TIER1,
            },
            Eq {
                dst: R(2),
                a: R(0),
                b: R(1),
            },
            And {
                dst: R(2),
                a: R(2),
                b: R(3),
            },
            BranchIf {
                cond: R(2),
                target: 26,
            },
            Const {
                dst: R(1),
                value: 0,
            },
            Eq {
                dst: R(2),
                a: R(0),
                b: R(1),
            },
            BranchIf {
                cond: R(2),
                target: 27,
            },
            Const {
                dst: R(1),
                value: TIER1,
            },
            Eq {
                dst: R(2),
                a: R(0),
                b: R(1),
            },
            BranchIf {
                cond: R(2),
                target: 27,
            },
            LoadField {
                dst: R(1),
                field: wire::PacketFieldW::IngressPort,
            },
            Const {
                dst: R(2),
                value: 1,
            },
            Add {
                dst: R(1),
                a: R(1),
                b: R(2),
            },
            Eq {
                dst: R(0),
                a: R(0),
                b: R(1),
            },
            Const {
                dst: R(1),
                value: 0,
            },
            Eq {
                dst: R(0),
                a: R(0),
                b: R(1),
            },
            BranchIf {
                cond: R(0),
                target: 27,
            },
            BranchIf {
                cond: R(3),
                target: 26,
            },
            Const {
                dst: R(0),
                value: 0,
            },
            TableLookup {
                table_id: T(FALLBACK),
                key_reg: R(0),
                result_meta: M(12),
            },
            Const {
                dst: R(0),
                value: 1,
            },
            BranchIf {
                cond: R(0),
                target: 27,
            },
            Drop,
            Noop,
        ],
    });
    if let Some(port) = tier1_port {
        let stage = program.stages.last_mut().unwrap();
        for instruction in &mut stage.instrs {
            if let BranchIf { target, .. } = instruction {
                if *target == 26 {
                    *target = 32;
                } else if *target == 27 {
                    *target = 33;
                }
            }
        }
        // Default-routed packets arriving from that same Tier-1 exit must
        // terminate instead of making another trip around the loop.
        stage.instrs[13] = BranchIf {
            cond: R(2),
            target: 26,
        };
        stage.instrs.splice(
            26..26,
            vec![
                LoadField {
                    dst: R(5),
                    field: wire::PacketFieldW::IngressPort,
                },
                Const {
                    dst: R(6),
                    value: port as u64,
                },
                Eq {
                    dst: R(5),
                    a: R(5),
                    b: R(6),
                },
                BranchIf {
                    cond: R(5),
                    target: 32,
                },
                Const {
                    dst: R(5),
                    value: 1,
                },
                BranchIf {
                    cond: R(5),
                    target: 33,
                },
            ],
        );
        stage.max_alu_ops += 3;
    }
    if let Some(queue) = tier1_calls_bulk {
        let stage = program.stages.last_mut().unwrap();
        for instruction in &mut stage.instrs {
            if let BranchIf { target, .. } = instruction {
                if *target >= 8 {
                    *target += 10;
                }
            }
        }
        stage.instrs.splice(
            8..8,
            vec![
                LoadField {
                    dst: R(5),
                    field: wire::PacketFieldW::IpDscp,
                },
                Const {
                    dst: R(6),
                    value: wire::A4_CALLS as u64,
                },
                Eq {
                    dst: R(5),
                    a: R(5),
                    b: R(6),
                },
                Const {
                    dst: R(6),
                    value: TIER1,
                },
                Eq {
                    dst: R(6),
                    a: R(0),
                    b: R(6),
                },
                And {
                    dst: R(5),
                    a: R(5),
                    b: R(6),
                },
                Const {
                    dst: R(6),
                    value: 0,
                },
                Eq {
                    dst: R(5),
                    a: R(5),
                    b: R(6),
                },
                BranchIf {
                    cond: R(5),
                    target: 18,
                },
                SetQueue {
                    queue: wire::QueueIdW(queue),
                },
            ],
        );
        stage.max_alu_ops += 7;
    }
    setup.set_program(program);
}
