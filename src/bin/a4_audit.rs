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
    for f in frames {
        match f.event {
            LogEvent::SwitchAdded { id, owner, .. } => {
                owners.insert(id, owner);
            }
            LogEvent::LinkAdded {
                id,
                a,
                a_port,
                b,
                b_port,
                ..
            } => {
                if let (NodeRefW::Switch(a), NodeRefW::Switch(b)) = (a, b) {
                    links.insert(id, [(a, a_port), (b, b_port)]);
                }
            }
            LogEvent::LinkFailed { id } => {
                event_time = f.at_ns;
                if let Some(ends) = links.get(&id) {
                    for &end in ends {
                        changed.insert(end, f.at_ns);
                        failed_ends.insert(end);
                    }
                }
            }
            LogEvent::LinkRestored { id } => {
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
                    && ![89, 90].contains(&packet.ip_proto) =>
            {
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
            LogEvent::PacketDropped {
                at: NodeRefW::Switch(switch),
                reason: DropReasonW::Ttl,
                packet_id,
            } if owners.get(&switch) == Some(&Some(seat)) && visited.contains_key(&packet_id) => {
                ttl.insert(packet_id);
                visited.remove(&packet_id);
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
    println!(
        "{}",
        serde_json::to_string_pretty(&serde_json::json!({
            "as_id":seat,"link_declarations":declarations,"route_mutations":changes,
            "false_link_declarations":false_declarations,
            "packets_revisiting_own_switch":looped.len(),"packets_with_persistent_revisits":steady_loops.len(),
            "ttl_drops_at_own_switches":ttl.len(),
            "note":"Declaration delay is link detection, not delivery recovery. Persistent revisits require at least three visits to the same own switch outside the 500 ms transition window; a single partner U-turn is reported separately."
        }))?
    );
    Ok(())
}
