//! Read-only replay audit. It distinguishes detection timing from end-to-end recovery.
use competitive_net_sim::sim_log::{self, DropReasonW, LogEvent, NodeRefW};
use std::collections::{BTreeMap, BTreeSet};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = std::env::args().skip(1);
    let path = args.next().ok_or("usage: a4_audit RUN.simlog AS_ID")?;
    let seat: u32 = args.next().ok_or("missing AS_ID")?.parse()?;
    let frames = sim_log::writer::decode_all(&std::fs::read(path)?)
        .map_err(|e| std::io::Error::other(format!("invalid replay: {e:?}")))?;
    let mut owners = BTreeMap::new();
    let mut links = BTreeMap::new();
    let mut changed = BTreeMap::new();
    let mut declarations = Vec::new();
    let mut visited: BTreeMap<u64, BTreeMap<u32,u32>> = BTreeMap::new();
    let mut looped = BTreeSet::new();
    let mut steady_loops = BTreeSet::new();
    let mut ttl = BTreeSet::new();
    let mut event_time = 0;
    let mut changes = 0u64;
    let mut failed_ends = BTreeSet::new();
    let mut false_declarations = 0;
    let mut topology = Vec::new();
    let mut switch_configs = Vec::new();
    let mut failures = Vec::new();
    let mut initial_fib = BTreeMap::new();
    let mut drops: BTreeMap<String, u64> = BTreeMap::new();
    let mut ingress = BTreeMap::new();
    let mut waits: BTreeMap<(u32, u16), Vec<u64>> = BTreeMap::new();
    for f in frames {
        match f.event {
            LogEvent::SwitchAdded { id, owner, num_ports, config } => {
                owners.insert(id, owner);
                if owner == Some(seat) {
                    switch_configs.push(serde_json::json!({"id":id,"ports":num_ports,"config":config}));
                }
            }
            LogEvent::LinkAdded {
                id,
                a,
                a_port,
                b,
                b_port,
                config,
            } => {
                if let (NodeRefW::Switch(a), NodeRefW::Switch(b)) = (a, b) {
                    links.insert(id, [(a, a_port), (b, b_port)]);
                    topology.push(serde_json::json!({"id":id,"a":a,"a_port":a_port,
                        "a_owner":owners.get(&a),"b":b,"b_port":b_port,
                        "b_owner":owners.get(&b),"config":config}));
                }
            }
            LogEvent::LinkFailed { id } => {
                failures.push(serde_json::json!({"id":id,"at_ms":f.at_ns as f64/1e6,"up":false}));
                event_time = f.at_ns;
                if let Some(ends) = links.get(&id) {
                    for &end in ends {
                        changed.insert(end, f.at_ns);
                        failed_ends.insert(end);
                    }
                }
            }
            LogEvent::LinkRestored { id } => {
                failures.push(serde_json::json!({"id":id,"at_ms":f.at_ns as f64/1e6,"up":true}));
                event_time = f.at_ns;
                if let Some(ends) = links.get(&id) {
                    for &end in ends {
                        changed.insert(end, f.at_ns);
                        failed_ends.remove(&end);
                    }
                }
            }
            LogEvent::LinkDeclared { switch, port, up }
                if owners.get(&switch) == Some(&Some(seat)) =>
            {
                let delay = changed
                    .get(&(switch, port))
                    .map(|&at| (f.at_ns - at) as f64 / 1e6);
                let correct = up != failed_ends.contains(&(switch, port));
                if !correct {
                    false_declarations += 1;
                }
                declarations.push(serde_json::json!({"switch":switch,"port":port,"up":up,
                    "at_ms": f.at_ns as f64 / 1e6,"since_link_event_ms":delay,"correct":correct}));
            }
            LogEvent::PacketIngress { switch, packet, .. }
                if owners.get(&switch) == Some(&Some(seat))
                    && packet.kind == 0
                    // Filtered website replays use ID 0 for unrelated
                    // synthetic/control packets. It is not one looping flow.
                    && packet.id != 0
                    && ![89, 90].contains(&packet.ip_proto) =>
            {
                ingress.insert((switch, packet.id), f.at_ns);
                let count = visited.entry(packet.id).or_default().entry(switch).or_default();
                *count += 1;
                if *count >= 2 {
                    looped.insert(packet.id);
                    // One return can be a broken partner's U-turn, contained
                    // by our guard. Three visits prove continued cycling.
                    if *count >= 3 && f.at_ns.saturating_sub(event_time) > 500_000_000 {
                        steady_loops.insert(packet.id);
                    }
                }
            }
            LogEvent::PacketEgress { switch, port, packet_id, .. }
                if owners.get(&switch) == Some(&Some(seat)) && packet_id != 0 => {
                if let Some(at) = ingress.remove(&(switch, packet_id)) {
                    waits.entry((switch,port)).or_default().push(f.at_ns.saturating_sub(at));
                }
            }
            LogEvent::PacketDropped { at: NodeRefW::Switch(switch), reason, packet_id }
                if packet_id != 0 && owners.get(&switch) == Some(&Some(seat)) => {
                if matches!(reason, DropReasonW::Ttl) && visited.contains_key(&packet_id) {
                    ttl.insert(packet_id);
                }
                *drops.entry(format!("{reason:?}")).or_default() += 1;
                visited.remove(&packet_id);
                ingress.remove(&(switch,packet_id));
            }
            LogEvent::ProgramInstalled { switch, tables, .. }
                if owners.get(&switch) == Some(&Some(seat)) => {
                if let Some(table) = tables.into_iter().find(|t| t.table_id == 1) {
                    initial_fib.insert(switch, table.entries);
                }
            }
            LogEvent::TableEntryInstalled {
                switch, table: 1, ..
            }
            | LogEvent::TableEntryDeleted {
                switch, table: 1, ..
            } if owners.get(&switch) == Some(&Some(seat)) => {
                changes += 1;
            }
            // Release completed packets to keep the audit's live state bounded.
            LogEvent::PacketDelivered { packet_id, .. }
            | LogEvent::PacketDropped { packet_id, .. } => {
                visited.remove(&packet_id);
            }
            _ => {}
        }
    }
    let egress_timing: Vec<_> = waits.into_iter().map(|((switch,port),mut ns)| {
        ns.sort_unstable();
        serde_json::json!({"switch":switch,"port":port,"packets":ns.len(),
            "p50_ms":ns[ns.len()/2] as f64/1e6,
            "p99_ms":ns[(ns.len()-1)*99/100] as f64/1e6,
            "max_ms":ns[ns.len()-1] as f64/1e6})
    }).collect();
    println!(
        "{}",
        serde_json::to_string_pretty(&serde_json::json!({
            "as_id":seat,"link_declarations":declarations,"route_mutations":changes,
            "false_link_declarations":false_declarations,
            "packets_revisiting_own_switch":looped.len(),"packets_with_persistent_revisits":steady_loops.len(),
            "ttl_drops_at_own_switches":ttl.len(),
            "profile":{"switches":switch_configs,"links":topology,"failures":failures,
                "initial_fib":initial_fib,"own_nonzero_id_drops":drops,"egress_timing":egress_timing,
                "timing_note":"Own ingress-to-wire delay, not end-to-end latency; packet class is absent from replay snapshots."},
            "note":"Declaration delay is link detection, not delivery recovery. Persistent revisits require at least three visits to the same own switch outside the 500 ms transition window; a single partner U-turn is reported separately."
        }))?
    );
    Ok(())
}
