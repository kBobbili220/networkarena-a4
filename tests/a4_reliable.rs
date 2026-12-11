//! Real TinyVM tests of the submitted WASM's pipeline, including foreign metadata.
#![cfg(feature = "wasm")]
use competitive_net_sim::{
    packet::{IpAddr, Packet},
    switch::{PipelineOutcome, Switch, SwitchConfig},
    types::{MetaKey, PacketId, SwitchId},
    wasm::{WasmLimits, load_program_observed},
};
use std::{sync::OnceLock, time::Duration};
use switch_program_types as wire;

fn wasm() -> &'static [u8] {
    static BYTES: OnceLock<Vec<u8>> = OnceLock::new();
    BYTES.get_or_init(|| {
        if let Ok(path) = std::env::var("A4_TEST_WASM") { return std::fs::read(path).unwrap(); }
        let root = env!("CARGO_MANIFEST_DIR");
        assert!(
            std::process::Command::new(env!("CARGO"))
                .args([
                    "build",
                    "--offline",
                    "--release",
                    "--target",
                    "wasm32-unknown-unknown",
                    "--manifest-path",
                    &format!("{root}/examples/a4_reliable/Cargo.toml")
                ])
                .status()
                .unwrap()
                .success()
        );
        std::fs::read(format!(
            "{root}/examples/a4_reliable/target/wasm32-unknown-unknown/release/a4_reliable.wasm"
        ))
        .unwrap()
    })
}

fn switch(capacity: u64) -> Switch {
    let info = wire::A4InfoW {
        as_id: 1,
        switches: vec![11],
        queue_bytes: 12500,
        own: vec![wire::A4PrefixW {
            addr: 0x0a010100,
            len: 24,
            switch: 11,
            port: 2,
            class: 1,
        }],
        borders: vec![wire::A4BorderW {
            switch: 11,
            port: 1,
            peer_as: 100,
            rel: wire::A4_TIER1,
        }],
        routes: vec![wire::A4RouteW {
            addr: 0,
            len: 0,
            switch: 11,
            port: 1,
            rel: wire::A4_TIER1,
            as_path: vec![100],
            med: 0,
        }],
        ..Default::default()
    };
    switch_info(info, vec![1, 2], vec![capacity, 1_000_000_000])
}

fn switch_info(info: wire::A4InfoW, ports: Vec<u16>, capacities: Vec<u64>) -> Switch {
    let port_count = ports.len() + 1;
    let loaded = load_program_observed(
        wasm(),
        11,
        ports,
        capacities,
        vec![],
        None,
        None,
        Some(info),
        WasmLimits {
            fuel_per_call: 400_000_000,
            max_output_bytes: 1 << 20,
            max_table_entries: 1 << 16,
            ..Default::default()
        },
    )
    .unwrap();
    Switch::new(
        SwitchConfig::defaults(SwitchId::new(11)),
        loaded.program,
        loaded.state,
        Box::new(loaded.controller),
        port_count,
        12500,
    )
}

fn packet(destination: u32, class: u8) -> Packet {
    let mut p = Packet::new(PacketId::new(1), Duration::ZERO, 1000);
    p.ip_dst = IpAddr(destination);
    // Website replays encode real customer packets with protocol 0.
    p.ip_proto = 0;
    p.ip_dscp = class;
    p
}

#[test]
fn foreign_scratch_metadata_cannot_suppress_our_routing_lookup() {
    let mut sw = switch(40_000_000);
    let mut p = packet(0x0a010101, wire::A4_WEB);
    for key in [8, 9, 10, 16, 17, 18, 19] {
        p.metadata.insert(MetaKey::new(key), 12345);
    }
    assert!(
        matches!(sw.process_pipeline(&mut p),PipelineOutcome::Forward {port,..} if port.raw()==2)
    );
}

#[test]
fn tier1_return_to_an_unknown_destination_cannot_bounce_back() {
    for capacity in [4_000_000, 40_000_000] {
        let mut sw = switch(capacity);
        let mut p = packet(0x0a016301, wire::A4_WEB);
        p.ingress_port = Some(competitive_net_sim::types::PortId::new(1));
        assert!(matches!(sw.process_pipeline(&mut p), PipelineOutcome::Drop));
    }
}

#[test]
fn only_tier1_trading_is_dropped_and_calls_queue_adapts_to_capacity() {
    for capacity in [4_000_000, 40_000_000] {
        let mut sw = switch(capacity);
        assert!(matches!(
            sw.process_pipeline(&mut packet(0x08080808, wire::A4_TRADING)),
            PipelineOutcome::Drop
        ));
        assert!(
            matches!(sw.process_pipeline(&mut packet(0x0a010101,wire::A4_TRADING)),
                         PipelineOutcome::Forward {port,queue} if port.raw()==2 && queue.raw()==0)
        );
        assert!(
            matches!(sw.process_pipeline(&mut packet(0x08080808,wire::A4_CALLS)),
                         PipelineOutcome::Forward {port,queue} if port.raw()==1 && queue.raw()==if capacity==4_000_000 && std::env::var("A4_TEST_CALLS_PRIORITY").as_deref()!=Ok("1") {1} else {0})
        );
    }
}

#[test]
fn a4_logs_boot_and_queue_loss_without_electing_a_logging_switch() {
    use competitive_net_sim::controller::{ControllerAction, PortDrops};
    let mut sw = switch(4_000_000);
    let boot = sw.controller.on_timer(Duration::ZERO);
    let build = std::env::var("A4_TEST_BUILD").unwrap_or_else(|_| {
        if std::env::var("A4_TEST_CALLS_PRIORITY").as_deref() == Ok("1") {
            "a4-r7-calls-v1".into()
        } else {
            "a4-r6-filter-v1".into()
        }
    });
    let build = format!("BOOT build={build}");
    assert!(boot.iter().any(|a|matches!(a,ControllerAction::LogWrite {bytes} if String::from_utf8_lossy(bytes).contains(&build))));
    assert!(
        !boot
            .iter()
            .any(|a| matches!(a, ControllerAction::NameLoggingSwitch))
    );
    let next = sw.controller.on_timer_with_drops(
        Duration::from_secs(1),
        vec![PortDrops {
            port: competitive_net_sim::types::PortId::new(1),
            dropped: 7,
            policy: 0,
            queues: vec![1, 6],
        }],
    );
    assert!(next.iter().any(|a|matches!(a,ControllerAction::LogWrite {bytes} if String::from_utf8_lossy(bytes).contains("QUEUE_LOSS port=1 dropped=7"))));
}


fn filtered_switch() -> Switch {
    let mut info = wire::A4InfoW {
        as_id: 1, switches: vec![11], queue_bytes: 12500,
        own: vec![wire::A4PrefixW { addr: 0x0a010100, len: 24, switch: 11, port: 2, class: 1 }],
        ..Default::default()
    };
    for (port, peer_as, rel) in [(1,100,wire::A4_TIER1),(3,2,wire::A4_PEER),
        (4,3,wire::A4_PROVIDER),(5,4,wire::A4_CUSTOMER),(6,5,0),(7,6,wire::A4_BACKUP)] {
        info.borders.push(wire::A4BorderW { switch:11,port,peer_as,rel });
    }
    for (addr,port,rel,as_path) in [(0,1,wire::A4_TIER1,vec![100]),
        (0x0a020000,3,wire::A4_PEER,vec![2]),
        (0x0a030000,4,wire::A4_PROVIDER,vec![3]),
        (0x0a040000,5,wire::A4_CUSTOMER,vec![4]),
        (0x0a090000,3,wire::A4_PEER,vec![2,9])] {
        info.routes.push(wire::A4RouteW {addr,len:if addr==0 {0} else {16},switch:11,port,rel,as_path,med:0});
    }
    switch_info(info,(1..=7).collect(),vec![40_000_000;7])
}

#[test]
fn border_filter_obeys_exports_on_actual_wasm_pipeline() {
    use competitive_net_sim::types::PortId;
    // (ingress, destination, permitted). Every case is evaluated with hostile
    // metadata, so a miss must not inherit permission from a prior AS.
    for (ingress,dest,permit) in [
        (3,0x0a010101,true),  // our home from a peer
        (6,0x0a010101,true),  // our home even without an agreement
        (3,0x0a040101,true),  // customer route exported to peer
        (3,0x0a030101,false), // provider route not exported to peer
        (4,0x0a090101,false), // peer route not exported to provider
        (5,0x0a090101,true),  // peer route exported to customer
        (3,0x08080808,false), // no default transit for peers
        (5,0x08080808,false), // host never exports Tier-1 routes
        (6,0x0a030101,false), // physical port without agreement
        (6,0x0a050101,true),  // neighbour's own destination exception
        (1,0x0a030101,true),  // Tier-1 bypass
        (7,0x0a010101,true),  // backup delivery to our own blocks
    ] {
        let mut sw=filtered_switch();
        let mut p=packet(dest,wire::A4_WEB);
        p.ingress_port=Some(PortId::new(ingress));
        for key in [8,9,10,16,17,18,19] {p.metadata.insert(MetaKey::new(key),u64::MAX);}
        let outcome=sw.process_pipeline(&mut p);
        assert_eq!(matches!(outcome,PipelineOutcome::Forward {..}),permit,
            "ingress={ingress} dest={dest:08x} outcome={outcome:?}");
    }
}

#[test]
fn probe_protocol_from_a_border_cannot_bypass_filter_or_routing() {
    use competitive_net_sim::types::PortId;
    let mut sw=filtered_switch();
    let mut p=packet(0x08080808,wire::A4_WEB);
    p.ingress_port=Some(PortId::new(3));
    p.ip_proto=90;
    p.ip_src=IpAddr(0xe0001000);
    for key in [8,9,16,17] {p.metadata.insert(MetaKey::new(key),u64::MAX);}
    assert!(matches!(sw.process_pipeline(&mut p),PipelineOutcome::Drop));
}


#[test]
fn economic_admission_preserves_company_calls_and_foreign_traffic() {
    let economic = std::env::var("A4_TEST_ECONOMIC").as_deref() == Ok("1");
    for (src,dst,class,should_drop) in [
        (0x0a010101,0x0a080101,wire::A4_WEB,economic),
        (0x0a018101,0x0a080101,wire::A4_VIDEO,economic),
        (0x0a010101,0x0a020101,wire::A4_WEB,false),
        (0x0a010101,0x0a020101,wire::A4_VIDEO,false),
        (0x0a020101,0x0a080101,wire::A4_VIDEO,false),
        (0x0a010101,0x0a080101,wire::A4_CALLS,false),
    ] {
        let mut sw=switch(40_000_000);
        let mut p=packet(dst,class); p.ip_src=IpAddr(src);
        let outcome=sw.process_pipeline(&mut p);
        assert_eq!(matches!(outcome,PipelineOutcome::Drop),should_drop,
            "src={src:08x} dst={dst:08x} class={class} outcome={outcome:?}");
    }
}
