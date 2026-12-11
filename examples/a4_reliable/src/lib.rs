//! A4: priority admission, destination-aware exits, and internal link-state failover.
mod border;
mod diagnostics;
mod filter;
mod guard;
mod health;
mod policy;
mod router;

use health::Health;
use std::collections::BTreeSet;
use switch_program_sdk::*;

const TICK_NS: u64 = 50_000_000;
const DEAD_NS: u64 = 3 * TICK_NS;

pub struct Reliable {
    info: wire::A4InfoW,
    me: u32,
    ports: Vec<u16>,
    routes: Vec<(u64, u32, u8, u16)>,
    next_id: u64,
    health: Health,
    known_down: BTreeSet<(u32, u16)>,
    first_timer: bool,
    borders: border::Borders,
    probe_ids: Vec<u64>,
    guard_ids: Vec<u64>,
    diagnostics: diagnostics::Diagnostics,
    port_capacity_bps: Vec<u64>,
}

fn forwarding(info: &wire::A4InfoW, me: u32, down: &BTreeSet<(u32, u16)>) -> Vec<(u32, u8, u16)> {
    router::table(info, me, down, |r, inside| {
        // Own prefixes are handled by router::table first. A backup therefore
        // wins only when the owning switch is unreachable inside the AS.
        if r.rel == wire::A4_BACKUP {
            return Some((1u64 << 60) + inside as u64);
        }
        let med = if cfg!(feature = "nearest-exit") {
            0
        } else {
            r.med
        };
        // On equal total distance prefer the destination-near entry. This is
        // essential when selling backup: returning a remote-town packet on
        // the incoming west border would bounce it back to the buyer.
        Some((inside as u64 + med as u64) * (1u64 << 32) + med as u64)
    })
}

impl Reliable {
    fn update(&mut self, now: u64) -> Vec<Action> {
        let down = self.health.down();
        let routes = forwarding(&self.info, self.me, &down);
        let previous: std::collections::BTreeMap<_, _> = self
            .routes
            .iter()
            .map(|&(_, a, l, p)| ((a, l), p))
            .collect();
        let mut out = router::reinstall(&mut self.routes, &routes, &mut self.next_id);
        for &(s, p) in down.symmetric_difference(&self.known_down) {
            out.extend(self.diagnostics.emit(
                2,
                format!(
                    "LINK_STATE endpoint={}:{} state={} source={} observed_ms={}",
                    s,
                    p,
                    if down.contains(&(s, p)) { "down" } else { "up" },
                    if s == self.me {
                        "local_detection"
                    } else {
                        "remote_report"
                    },
                    now / 1_000_000
                ),
            ));
            if s == self.me {
                out.push(if down.contains(&(s, p)) {
                    actions::link_down(p)
                } else {
                    actions::link_up(p)
                });
            }
        }
        self.known_down = down;
        if !cfg!(feature = "no-border-probes") {
            for id in self.probe_ids.drain(..) {
                out.push(actions::delete_entry(border::TABLE, id));
            }
            for entry in self.borders.entries(&self.info, &self.known_down) {
                self.probe_ids.push(entry.id.0);
                out.push(actions::install_entry(border::TABLE, entry));
            }
        }
        for id in self.guard_ids.drain(..) {
            out.push(actions::delete_entry(guard::TABLE, id));
        }
        let guard_entries = guard::entries(&self.info, self.me, &routes, &self.known_down);
        let drops = guard_entries
            .iter()
            .filter(|e| matches!(e.action, TableAction::Drop))
            .count();
        for entry in guard_entries {
            self.guard_ids.push(entry.id.0);
            out.push(actions::install_entry(guard::TABLE, entry));
        }
        // Table installs append in this SDK; delete before replacing the
        // one-entry fallback table, or its old next hop would remain forever.
        out.push(actions::delete_entry(guard::FALLBACK, 1));
        out.push(actions::install_entry(
            guard::FALLBACK,
            guard::fallback(&routes),
        ));
        let next: std::collections::BTreeMap<_, _> =
            routes.iter().map(|&(a, l, p)| ((a, l), p)).collect();
        let changed: Vec<_> = previous
            .keys()
            .chain(next.keys())
            .copied()
            .collect::<BTreeSet<_>>()
            .into_iter()
            .filter(|k| previous.get(k) != next.get(k))
            .collect();
        out.extend(self.diagnostics.emit(2,format!("FIB_UPDATE changed_prefixes={} installed_prefixes={} unreachable_prefix_guards={} default_port={:?} route_counts_not_traffic",
            changed.len(),routes.len(),drops,routes.iter().find(|&&(a,l,_)|a==0 && l==0).map(|r|r.2))));
        for &(a, l) in changed.iter().take(6) {
            out.extend(self.diagnostics.emit(1,format!("FIB_CHANGE prefix={} old_port={:?} new_exact_port={:?}; removed_prefix_uses_LPM_or_unreachable_guard",
                diagnostics::prefix(a,l),previous.get(&(a,l)),next.get(&(a,l)))));
        }
        out
    }

    fn queues(&self) -> Vec<Action> {
        // Queues share the switch's hard byte pool. Preserve the starter's
        // bulk capacity while reserving at least one full urgent packet across
        // that pool; fractional per-port budgets usually already provide it.
        let packets = (self.info.queue_bytes / 1000).max(1) as u32;
        let count = self.ports.len().max(1) as u64;
        let bulk = ((self.info.queue_bytes * count).saturating_sub(1000) / count / 1000) as u32;
        self.ports
            .iter()
            .map(|&port| {
                if cfg!(feature = "fifo") {
                    actions::set_queues(port, Discipline::Fifo, vec![QueueSpec::new(packets)])
                } else if cfg!(feature = "split-priority") {
                    let urgent = (packets / 4).max(1);
                    actions::set_queues(
                        port,
                        Discipline::StrictPriority,
                        vec![
                            QueueSpec::new(urgent),
                            QueueSpec::new(urgent),
                            QueueSpec::new(bulk),
                        ],
                    )
                } else {
                    let urgent = (packets / 3).max(1);
                    actions::set_queues(
                        port,
                        Discipline::StrictPriority,
                        vec![QueueSpec::new(urgent), QueueSpec::new(bulk)],
                    )
                }
            })
            .collect()
    }
}

impl SwitchProgram for Reliable {
    fn init(me: u32, ports: Vec<u16>) -> (Self, ProgramSetup) {
        let info = wire::A4InfoW::default();
        let health = Health::new(&info, me);
        let borders = border::Borders::new(&info, me);
        let capacities = vec![0; ports.len()];
        (
            Self {
                info,
                me,
                ports,
                routes: vec![],
                next_id: 100_000,
                health,
                known_down: BTreeSet::new(),
                first_timer: true,
                borders,
                probe_ids: vec![],
                guard_ids: vec![],
                diagnostics: diagnostics::Diagnostics::new(0, me, 1),
                port_capacity_bps: capacities,
            },
            router::setup(&[], false),
        )
    }

    fn init_with(input: InitInput) -> (Self, ProgramSetup) {
        let info = input.a4.unwrap_or_default();
        let routes = forwarding(&info, input.switch_id, &BTreeSet::new());
        let mut setup = router::setup(&routes, !cfg!(feature = "fifo"));
        if cfg!(feature = "split-priority") && !cfg!(feature = "fifo") {
            // Override the helper's class entries using the same entry IDs.
            // setup.add_entry appends; instead build the helper with no class rules.
            setup = router::setup(&routes, false);
            for (i, class) in [0u64, 1, 2, 3, 4].into_iter().enumerate() {
                let queue = match class {
                    4 => 0,
                    3 => 1,
                    _ => 2,
                };
                setup.add_entry(
                    router::T_CLASS,
                    TableEntry {
                        id: wire::EntryIdW(10 + i as u64),
                        key: class,
                        prefix_len: 8,
                        priority: 0,
                        action: TableAction::SetQueue {
                            queue: wire::QueueIdW(queue),
                        },
                    },
                );
            }
        }
        let old = routes
            .iter()
            .enumerate()
            .map(|(i, &(a, l, p))| (1000 + i as u64, a, l, p))
            .collect();
        let health = Health::new(&info, input.switch_id);
        let borders = border::Borders::new(&info, input.switch_id);
        let probe_entries = borders.entries(&info, &BTreeSet::new());
        let probe_ids = probe_entries.iter().map(|e| e.id.0).collect();
        if !cfg!(feature = "no-border-probes") {
            border::setup(
                &mut setup,
                probe_entries,
                router::internal_ports(&info, input.switch_id),
            );
        }
        let guard_entries = guard::entries(&info, input.switch_id, &routes, &BTreeSet::new());
        let guard_ids = guard_entries.iter().map(|e| e.id.0).collect();
        // Legacy heuristic assumes both remote access links have their base
        // latency. Real R6 W4 had on-time Tier-1 Calls even at 4 Mb/s, so
        // evaluate retaining priority when remote hardware makes them viable.
        let slow_tier1 = !cfg!(feature = "tier1-calls-priority") && info.borders.iter().any(|b| {
            b.switch == input.switch_id
                && b.rel == wire::A4_TIER1
                && input
                    .local_ports
                    .iter()
                    .position(|&p| p == b.port)
                    .and_then(|i| input.port_capacity_bps.get(i))
                    .is_some_and(|&bps| bps > 0 && bps < 5_000_000)
        });
        let bulk_queue = if cfg!(feature = "split-priority") {
            2
        } else {
            1
        };
        guard::setup(
            &mut setup,
            guard_entries,
            guard::fallback(&routes),
            slow_tier1.then_some(bulk_queue),
        );
        if cfg!(feature = "economic-bulk") {
            guard::economic_bulk(&mut setup, info.as_id);
        }
        filter::setup(&mut setup, &info, input.switch_id);
        let diagnostics =
            diagnostics::Diagnostics::new(info.as_id, input.switch_id, info.switches.len());
        (
            Self {
                me: input.switch_id,
                ports: input.local_ports,
                info,
                routes: old,
                next_id: 100_000,
                health,
                known_down: BTreeSet::new(),
                first_timer: true,
                borders,
                probe_ids,
                guard_ids,
                diagnostics,
                port_capacity_bps: input.port_capacity_bps,
            },
            setup,
        )
    }

    fn on_timer(&mut self, ev: TimerEvent) -> Vec<Action> {
        let mut out = Vec::new();
        if self.first_timer {
            out.extend(self.queues());
            out.extend(self.diagnostics.boot(
                &self.info,
                &self.ports,
                &self.port_capacity_bps,
                &self.routes,
            ));
            self.first_timer = false;
        }
        let changed = self.health.tick(ev.now_ns, DEAD_NS);
        let before = self.health.down();
        if !cfg!(feature = "no-border-probes") {
            let via = self
                .health
                .local
                .keys()
                .find(|&&p| !before.contains(&(self.me, p)))
                .copied();
            out.extend(self.borders.tick(ev.now_ns, via));
            self.health.borders(ev.now_ns, self.borders.down());
        }
        if changed || before != self.health.down() {
            out.extend(self.update(ev.now_ns));
        }
        let payload = self.health.encode(self.info.as_id, self.me);
        // Keep aggregate injection below 10,000 B/s, even for larger topologies.
        let count = self.health.local.len().max(1);
        let period =
            TICK_NS.max((payload.len() as u64 + 20) * count as u64 * 1_000_000_000 / 8_000);
        for &port in self.health.local.keys() {
            out.push(actions::inject_packet(
                port,
                self.me,
                router::CTRL_IP,
                router::PROTO_HELLO,
                1,
                payload.clone(),
            ));
        }
        out.extend(
            self.diagnostics
                .tick(&ev, self.known_down.len(), self.routes.len()),
        );
        out.push(actions::schedule_timer(period));
        out
    }

    fn on_punt(&mut self, ev: PuntEvent) -> Vec<Action> {
        if !cfg!(feature = "no-border-probes") && self.borders.reply(&ev) {
            self.diagnostics.probe();
            let before = self.health.down();
            self.health.borders(ev.now_ns, self.borders.down());
            return if before != self.health.down() {
                self.update(ev.now_ns)
            } else {
                vec![]
            };
        }
        if ev.ip_proto != router::PROTO_HELLO {
            if ![90, 254].contains(&ev.ip_proto) {
                self.diagnostics.punt(&ev.reason);
            }
            return vec![];
        }
        if self.health.local.contains_key(&ev.ingress_port) {
            self.diagnostics.hello();
        }
        if self.health.receive(
            self.info.as_id,
            self.me,
            ev.ingress_port,
            &ev.payload,
            ev.now_ns,
        ) {
            self.update(ev.now_ns)
        } else {
            vec![]
        }
    }
}

switch_program!(Reliable);
switch_program_sdk::policy_program!(policy::rank, policy::announce);

#[cfg(test)]
mod tests;
