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
    let loaded = load_program_observed(
        wasm(),
        11,
        vec![1, 2],
        vec![capacity, 1_000_000_000],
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
        3,
        12500,
    )
}

fn packet(destination: u32, class: u8) -> Packet {
    let mut p = Packet::new(PacketId::new(1), Duration::ZERO, 1000);
    p.ip_dst = IpAddr(destination);
    p.ip_proto = 17;
    p.ip_dscp = class;
    p
}

#[test]
fn foreign_scratch_metadata_cannot_suppress_our_routing_lookup() {
    let mut sw = switch(40_000_000);
    let mut p = packet(0x0a010101, wire::A4_WEB);
    for key in [8, 9, 10] {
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
                         PipelineOutcome::Forward {port,queue} if port.raw()==1 && queue.raw()==if capacity==4_000_000 {1} else {0})
        );
    }
}

#[test]
fn a4_logs_boot_and_queue_loss_without_electing_a_logging_switch() {
    use competitive_net_sim::controller::{ControllerAction, PortDrops};
    let mut sw = switch(4_000_000);
    let boot = sw.controller.on_timer(Duration::ZERO);
    assert!(boot.iter().any(|a|matches!(a,ControllerAction::LogWrite {bytes} if String::from_utf8_lossy(bytes).contains("BOOT build=a4-reliable-log-v2"))));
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
