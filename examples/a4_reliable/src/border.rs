//! Small synthetic probes bounce through an internal neighbour to their
//! originating switch, which marks them and emits them on an announced border.
//! SDK trace replies return over that border without requiring peer cooperation.
use std::collections::{BTreeMap, BTreeSet};
use switch_program_sdk::*;

pub const PROTO: u8 = 90;
pub const TABLE: u32 = 4;
const META: u32 = 9;
const INTERVAL: u64 = 100_000_000;
const TIMEOUT: u64 = 300_000_000;

struct Monitor {
    destination: u32,
    key: u32,
    pending: Option<u64>,
    last_sent: Option<u64>,
    last_reply: Option<u64>,
    good: u8,
    down: bool,
}

pub struct Borders {
    me: u32,
    targets: Vec<(u32, u16, u32)>,
    monitors: BTreeMap<u16, Monitor>,
}

impl Borders {
    pub fn new(info: &wire::A4InfoW, me: u32) -> Self {
        let mut offered: BTreeMap<(u32, u16), &wire::A4RouteW> = BTreeMap::new();
        for r in &info.routes {
            if r.rel == wire::A4_TIER1 {
                continue;
            }
            let key = (r.switch, r.port);
            if offered.get(&key).is_none_or(|old| {
                (r.as_path.len(), r.med, r.addr) < (old.as_path.len(), old.med, old.addr)
            }) {
                offered.insert(key, r);
            }
        }
        let mut targets = vec![];
        let mut monitors = BTreeMap::new();
        // The source key is just control metadata, never a claimed customer.
        for (index, (&(switch, port), r)) in offered.iter().enumerate() {
            if index >= 4096 || info.as_id >= 4096 {
                break;
            }
            let key = 0xe0000000 | (info.as_id << 12) | index as u32;
            targets.push((switch, port, key));
            if switch == me {
                monitors.insert(
                    port,
                    Monitor {
                        destination: r.addr,
                        key,
                        pending: None,
                        last_sent: None,
                        last_reply: None,
                        good: 0,
                        down: false,
                    },
                );
            }
        }
        Self {
            me,
            targets,
            monitors,
        }
    }

    pub fn entries(&self, info: &wire::A4InfoW, down: &BTreeSet<(u32, u16)>) -> Vec<TableEntry> {
        self.targets
            .iter()
            .enumerate()
            .filter_map(|(i, &(switch, port, key))| {
                let egress = if switch == self.me {
                    port
                } else {
                    super::router::next_hop(info, self.me, switch, down)?
                };
                Some(TableEntry {
                    id: wire::EntryIdW((i as u64 + 1) + if switch == self.me { 0 } else { 65536 }),
                    key: key as u64,
                    prefix_len: 32,
                    priority: 0,
                    action: TableAction::SetEgress {
                        port: wire::PortIdW(egress),
                    },
                })
            })
            .collect()
    }

    pub fn down(&self) -> BTreeSet<u16> {
        self.monitors
            .iter()
            .filter_map(|(&p, m)| m.down.then_some(p))
            .collect()
    }

    pub fn tick(&mut self, now: u64, via: Option<u16>) -> Vec<Action> {
        let mut out = vec![];
        for m in self.monitors.values_mut() {
            if let Some(via) = via {
                if m.last_sent
                    .is_none_or(|t| now.saturating_sub(t) >= INTERVAL)
                {
                    // One ingress at our internal neighbour, one back at us.
                    // TTL then expires at the direct border neighbour, so the
                    // trace proves this link without probing downstream ASes.
                    out.push(actions::inject_packet(
                        via,
                        m.key,
                        m.destination,
                        PROTO,
                        2,
                        vec![],
                    ));
                    m.last_sent = Some(now);
                    m.pending.get_or_insert(now);
                }
                if m.pending.is_some_and(|t| now.saturating_sub(t) >= TIMEOUT) {
                    m.down = true;
                    m.good = 0;
                }
            } else {
                // No working internal bounce path: infer nothing about borders.
                m.pending = None;
            }
        }
        out
    }

    pub fn reply(&mut self, ev: &PuntEvent) -> bool {
        if ev.ip_proto != 254 || ev.reason != PuntReason::Custom(0xffff_fffe) {
            return false;
        }
        let Ok(reply) = postcard::from_bytes::<wire::TraceReplyW>(&ev.payload) else {
            return false;
        };
        if reply.mark_switch != self.me || reply.mark_port != ev.ingress_port {
            return false;
        }
        let Some(m) = self.monitors.get_mut(&reply.mark_port) else {
            return false;
        };
        if m.last_sent.is_none() {
            return false;
        }
        // Any genuine SDK reply crossing the link proves link liveness. Delivery
        // failures farther downstream must not falsely withdraw this border.
        if m.last_reply
            .is_none_or(|t| ev.now_ns.saturating_sub(t) >= INTERVAL / 2)
        {
            m.good = m.good.saturating_add(1);
            m.last_reply = Some(ev.now_ns);
        }
        m.pending = None;
        if m.good >= 2 {
            m.down = false;
        }
        true
    }
}

pub fn setup(setup: &mut ProgramSetup, entries: Vec<TableEntry>, internal: Vec<u16>) {
    // The special probe lookup runs before normal routing. Its hit skips that
    // lookup; at the target switch its small entry ID enables MarkTrace.
    setup.declare_table(TABLE, MatchKind::Exact, 4096);
    for entry in entries {
        setup.add_entry(TABLE, entry);
    }
    setup.declare_table(5, MatchKind::Exact, 256);
    for port in internal {
        setup.add_entry(
            5,
            TableEntry {
                id: wire::EntryIdW(1 + port as u64),
                key: port as u64,
                prefix_len: 16,
                priority: 0,
                action: TableAction::SetMeta {
                    key: wire::MetaKeyW(8),
                    value: 1,
                },
            },
        );
    }
    let mut pipeline =
        text::parse_tiny_program("stage alu=4 mem=1\n load r0, ip_proto\n table t3, r0 -> m0\n")
            .unwrap();
    use Instr::*;
    use wire::{MetaKeyW as M, RegW as R, TableIdW as T};
    // Packet metadata survives hops, including hops through other teams.
    // Lookup misses do not clear it, so initialize our scratch flags explicitly.
    pipeline.stages[0].instrs.splice(
        0..0,
        vec![
            Const {
                dst: R(7),
                value: 0,
            },
            StoreMeta {
                key: M(8),
                src: R(7),
            },
            StoreMeta {
                key: M(9),
                src: R(7),
            },
        ],
    );
    pipeline.stages.push(StageProgram {
        max_alu_ops: 0,
        max_memory_accesses: 1,
        instrs: vec![
            LoadField {
                dst: R(0),
                field: wire::PacketFieldW::IngressPort,
            },
            TableLookup {
                table_id: T(5),
                key_reg: R(0),
                result_meta: M(8),
            },
        ],
    });
    pipeline.stages.push(StageProgram {
        max_alu_ops: 6,
        max_memory_accesses: 1,
        instrs: vec![
            LoadMeta {
                dst: R(3),
                key: M(8),
            },
            Const {
                dst: R(4),
                value: 0,
            },
            Eq {
                dst: R(3),
                a: R(3),
                b: R(4),
            },
            BranchIf {
                cond: R(3),
                target: 12,
            },
            LoadField {
                dst: R(0),
                field: wire::PacketFieldW::IpProto,
            },
            Const {
                dst: R(1),
                value: PROTO as u64,
            },
            Eq {
                dst: R(2),
                a: R(0),
                b: R(1),
            },
            Const {
                dst: R(1),
                value: 0,
            },
            Eq {
                dst: R(2),
                a: R(2),
                b: R(1),
            },
            BranchIf {
                cond: R(2),
                target: 12,
            },
            LoadField {
                dst: R(0),
                field: wire::PacketFieldW::IpSrc,
            },
            TableLookup {
                table_id: T(TABLE),
                key_reg: R(0),
                result_meta: M(META),
            },
            Noop,
        ],
    });
    pipeline.stages.push(StageProgram {
        max_alu_ops: 0,
        max_memory_accesses: 1,
        instrs: vec![
            LoadMeta {
                dst: R(0),
                key: M(META),
            },
            BranchIf {
                cond: R(0),
                target: 4,
            },
            LoadField {
                dst: R(1),
                field: wire::PacketFieldW::IpDst,
            },
            TableLookup {
                table_id: T(super::router::T_ROUTE),
                key_reg: R(1),
                result_meta: M(1),
            },
            Noop,
        ],
    });
    pipeline.stages.push(StageProgram {
        max_alu_ops: 0,
        max_memory_accesses: 1,
        instrs: vec![
            LoadField {
                dst: R(0),
                field: wire::PacketFieldW::IpDscp,
            },
            TableLookup {
                table_id: T(super::router::T_CLASS),
                key_reg: R(0),
                result_meta: M(2),
            },
        ],
    });
    // Mark only locally originated probes (IDs < 65536), not transit probes.
    pipeline.stages.push(StageProgram {
        max_alu_ops: 6,
        max_memory_accesses: 0,
        instrs: vec![
            LoadMeta {
                dst: R(0),
                key: M(META),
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
                target: 11,
            },
            SetQueue {
                queue: wire::QueueIdW(0),
            },
            Const {
                dst: R(1),
                value: 65536,
            },
            Lt {
                dst: R(2),
                a: R(0),
                b: R(1),
            },
            Const {
                dst: R(1),
                value: 0,
            },
            Eq {
                dst: R(2),
                a: R(2),
                b: R(1),
            },
            BranchIf {
                cond: R(2),
                target: 11,
            },
            MarkTrace,
            Noop,
        ],
    });
    setup.set_program(pipeline);
}
