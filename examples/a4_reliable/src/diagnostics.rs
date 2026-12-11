//! Bounded event logs. No packet-by-packet writes or inferred financial metrics.
use std::collections::{BTreeMap, BTreeSet};
use switch_program_sdk::*;

pub const BUILD: &str = if cfg!(feature = "r8-release") {
    "a4-r8-calls-v1"
} else if cfg!(feature = "tier1-calls-priority") {
    "a4-r7-calls-v1"
} else {
    "a4-r6-filter-v1"
};
const SECOND: u64 = 1_000_000_000;

pub struct Diagnostics {
    as_id: u32,
    switch: u32,
    remaining: [usize; 3], // routine, route details, critical events
    suppressed: [bool; 3],
    next_summary: u64,
    hello_seen: u64,
    probe_replies: u64,
    no_route: u64,
    other_punts: u64,
    drops: BTreeMap<u16, (u64, u64, Vec<u64>)>,
}

impl Diagnostics {
    pub fn new(as_id: u32, switch: u32, switches: usize) -> Self {
        let n = switches.max(1);
        Self {
            as_id,
            switch,
            remaining: [24 * 1024 / n, 12 * 1024 / n, 12 * 1024 / n],
            suppressed: [false; 3],
            next_summary: SECOND,
            hello_seen: 0,
            probe_replies: 0,
            no_route: 0,
            other_punts: 0,
            drops: BTreeMap::new(),
        }
    }

    pub fn emit(&mut self, category: usize, message: String) -> Vec<Action> {
        if self.suppressed[category] {
            return vec![];
        }
        let mut bytes = format!("as={} sw={} {}", self.as_id, self.switch, message).into_bytes();
        bytes.truncate(480);
        // Also reserve space for host-added timestamps and switch labels.
        let cost = bytes.len() + 96;
        if cost + 256 > self.remaining[category] {
            self.suppressed[category] = true;
            let notice=format!("as={} sw={} LOG_LIMIT category={} further_writes_suppressed; budgets_are_per_category",
                self.as_id,self.switch,category).into_bytes();
            if notice.len() + 96 <= self.remaining[category] {
                self.remaining[category] -= notice.len() + 96;
                return vec![actions::log_write(notice)];
            }
            return vec![];
        }
        self.remaining[category] -= cost;
        vec![actions::log_write(bytes)]
    }

    pub fn boot(
        &mut self,
        info: &wire::A4InfoW,
        ports: &[u16],
        capacities: &[u64],
        routes: &[(u64, u32, u8, u16)],
    ) -> Vec<Action> {
        let mut out=self.emit(0,format!("BOOT build={} policy=usual buffer_bytes_per_port={} own_prefixes={} fib_prefixes={} trading_via_tier1=drop economic_bulk={} tier1_calls_priority={}",
            BUILD,info.queue_bytes,info.own.len(),routes.len(),cfg!(feature="economic-bulk"),cfg!(feature="tier1-calls-priority")));
        let regular: BTreeSet<_> = info
            .routes
            .iter()
            .filter(|r| matches!(r.rel, wire::A4_PEER | wire::A4_CUSTOMER | wire::A4_PROVIDER))
            .map(|r| (r.addr, r.len))
            .collect();
        let backup: BTreeSet<_> = info
            .routes
            .iter()
            .filter(|r| r.rel == wire::A4_BACKUP)
            .map(|r| (r.addr, r.len))
            .collect();
        out.extend(self.emit(0,format!("CONNECTIVITY regular_external_prefixes={} backup_prefixes={} counts_are_routes_not_traffic{}",
            regular.len(),backup.len(),if regular.is_empty(){"; no_regular_interconnect_routes: check_peering_or_transit_agreements"}else{""})));
        for (i, &port) in ports.iter().enumerate() {
            let bps = capacities.get(i).copied().unwrap_or(0);
            if let Some(b) = info
                .borders
                .iter()
                .find(|b| b.switch == self.switch && b.port == port)
            {
                if b.rel == 0 {
                    continue;
                }
                out.extend(self.emit(
                    0,
                    format!(
                        "PORT port={} kind={} peer_as={} capacity_bps={}{}",
                        port,
                        relation(b.rel),
                        b.peer_as,
                        bps,
                        if b.rel == wire::A4_TIER1 {
                            if !cfg!(feature="tier1-calls-priority") && bps > 0 && bps < 5_000_000 {
                                " calls_queue=bulk_scaled_link"
                            } else {
                                " calls_queue=priority"
                            }
                        } else {
                            ""
                        }
                    ),
                ));
            } else if info.internal.iter().any(|l| {
                (l.a == self.switch && l.a_port == port) || (l.b == self.switch && l.b_port == port)
            }) {
                out.extend(self.emit(
                    0,
                    format!("PORT port={} kind=internal capacity_bps={}", port, bps),
                ));
            }
        }
        out
    }

    pub fn hello(&mut self) {
        self.hello_seen = self.hello_seen.saturating_add(1);
    }
    pub fn probe(&mut self) {
        self.probe_replies = self.probe_replies.saturating_add(1);
    }
    pub fn punt(&mut self, reason: &PuntReason) {
        if *reason == PuntReason::NoRoute {
            self.no_route = self.no_route.saturating_add(1);
        } else {
            self.other_punts = self.other_punts.saturating_add(1);
        }
    }

    pub fn tick(&mut self, ev: &TimerEvent, down: usize, fib: usize) -> Vec<Action> {
        for d in &ev.port_drops {
            let row = self
                .drops
                .entry(d.port)
                .or_insert_with(|| (0, 0, vec![0; 4]));
            row.0 += d.dropped as u64;
            row.1 += d.policy as u64;
            for (i, &n) in d.queues.iter().take(4).enumerate() {
                row.2[i] += n as u64;
            }
        }
        if ev.now_ns < self.next_summary {
            return vec![];
        }
        self.next_summary = ev.now_ns.saturating_add(SECOND);
        let mut out=self.emit(0,format!("HEALTH known_down_endpoints={} fib_prefixes={} hello_packets_seen={} probe_replies={} no_route_punts={} other_data_punts={}",
            down,fib,self.hello_seen,self.probe_replies,self.no_route,self.other_punts));
        for (port, (n, early, queues)) in std::mem::take(&mut self.drops) {
            if n > 0 {
                out.extend(self.emit(0,format!("QUEUE_LOSS port={} dropped={} early_queue_drops={} by_queue={:?} interval_since_previous_summary",port,n,early,queues)));
            }
        }
        out
    }
}

pub fn relation(rel: u8) -> &'static str {
    match rel {
        wire::A4_TIER1 => "tier1",
        wire::A4_BACKUP => "backup",
        wire::A4_PEER => "peer",
        wire::A4_CUSTOMER => "customer",
        wire::A4_PROVIDER => "provider",
        _ => "closed",
    }
}

pub fn prefix(addr: u32, len: u8) -> String {
    let b = addr.to_be_bytes();
    format!("{}.{}.{}.{}/{}", b[0], b[1], b[2], b[3], len)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn budgets_bound_all_switches_and_reserve_event_writes() {
        for count in [4, 7] {
            let mut bytes = 0;
            for sw in 0..count {
                let mut d = Diagnostics::new(1, sw as u32, count);
                for cat in [0, 1, 2] {
                    for _ in 0..1000 {
                        for a in d.emit(cat, "x".repeat(500)) {
                            if let Action::LogWrite { bytes: b } = a {
                                bytes += b.len() + 96;
                            }
                        }
                    }
                }
            }
            assert!(bytes <= 48 * 1024);
        }
    }
    #[test]
    fn queue_deltas_are_aggregated_once_per_summary() {
        let mut d = Diagnostics::new(1, 11, 4);
        let event = |now| TimerEvent {
            now_ns: now,
            port_drops: vec![wire::PortDropsW {
                port: 2,
                dropped: 3,
                policy: 1,
                queues: vec![1, 2],
            }],
            counters: vec![],
        };
        assert!(d.tick(&event(50_000_000), 0, 1).is_empty());
        let out = d.tick(&event(SECOND), 0, 1);
        assert!(out.iter().any(|a|matches!(a,Action::LogWrite {bytes} if String::from_utf8_lossy(bytes).contains("dropped=6"))));
        assert!(d.drops.is_empty());
    }
}
