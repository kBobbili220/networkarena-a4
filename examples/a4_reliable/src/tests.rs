use super::*;
use wire::*;

fn info() -> A4InfoW {
    A4InfoW {
        as_id: 1,
        switches: vec![11, 12, 13],
        queue_bytes: 12500,
        internal: vec![
            A4LinkW {
                a: 11,
                a_port: 1,
                b: 12,
                b_port: 1,
            },
            A4LinkW {
                a: 11,
                a_port: 2,
                b: 13,
                b_port: 1,
            },
        ],
        own: vec![A4PrefixW {
            addr: 0x0a018000,
            len: 17,
            switch: 12,
            port: 9,
            class: 1,
        }],
        ..Default::default()
    }
}
fn route(addr: u32, len: u8, switch: u32, port: u16, rel: u8, med: u32) -> A4RouteW {
    A4RouteW {
        addr,
        len,
        switch,
        port,
        rel,
        med,
        as_path: vec![3],
    }
}

#[test]
fn own_destination_uses_backup_only_when_crossing_is_down() {
    let mut i = info();
    i.routes = vec![
        route(0, 0, 11, 8, A4_TIER1, 0),
        route(0x0a018000, 17, 11, 7, A4_BACKUP, 0),
    ];
    assert!(forwarding(&i, 11, &BTreeSet::new()).contains(&(0x0a018000, 17, 1)));
    let down = BTreeSet::from([(11, 1)]);
    assert!(forwarding(&i, 11, &down).contains(&(0x0a018000, 17, 7)));
    i.routes.pop();
    let table = forwarding(&i, 11, &down);
    assert!(!table.iter().any(|r| r.1 == 17));
    assert!(table.contains(&(0, 0, 8))); // Tier-1 LPM fallback, no stale own route
}

#[test]
fn med_prevents_backup_seller_bouncing_traffic_to_wrong_town() {
    let mut i = info();
    i.own.clear();
    i.routes = vec![
        route(0x0a038000, 17, 11, 7, A4_CUSTOMER, 1),
        route(0x0a038000, 17, 12, 7, A4_CUSTOMER, 0),
    ];
    let expected = if cfg!(feature = "nearest-exit") { 7 } else { 1 };
    assert!(forwarding(&i, 11, &BTreeSet::new()).contains(&(0x0a038000, 17, expected)));
}

#[test]
fn failure_propagates_and_restoration_needs_two_hellos() {
    let i = info();
    let mut west = Health::new(&i, 11);
    let mut east = Health::new(&i, 12);
    west.tick(0, DEAD_NS);
    east.tick(0, DEAD_NS);
    west.receive(1, 11, 1, &east.encode(1, 12), 1);
    assert!(west.tick(200_000_000, DEAD_NS));
    assert!(west.down().contains(&(11, 1)));
    east.tick(200_000_000, DEAD_NS);
    west.receive(1, 11, 1, &east.encode(1, 12), 210_000_000);
    assert!(west.down().contains(&(11, 1)));
    // The remote endpoint also restores only after seeing us twice.
    east.receive(1, 12, 1, &west.encode(1, 11), 220_000_000);
    west.tick(230_000_000, DEAD_NS);
    east.receive(1, 12, 1, &west.encode(1, 11), 240_000_000);
    east.tick(250_000_000, DEAD_NS);
    west.receive(1, 11, 1, &east.encode(1, 12), 260_000_000);
    assert!(!west.down().contains(&(11, 1)));
    assert!(!west.down().contains(&(12, 1)));
}

#[test]
fn internal_control_is_validated_and_truncation_never_changes_state() {
    let i = info();
    let mut west = Health::new(&i, 11);
    let mut east = Health::new(&i, 12);
    east.tick(0, DEAD_NS);
    let bytes = east.encode(1, 12);
    for n in 0..bytes.len() {
        assert!(!west.receive(1, 11, 1, &bytes[..n], 1));
    }
    assert!(!west.receive(1, 11, 99, &bytes, 1)); // border spoof
    assert!(!west.receive(2, 11, 1, &bytes, 1)); // other AS
    assert!(west.down().is_empty());
}

#[test]
fn link_state_reaches_access_switch_and_stale_snapshot_cannot_undo_failure() {
    let i = info();
    let mut hub = Health::new(&i, 11);
    let mut access = Health::new(&i, 13);
    hub.tick(0, DEAD_NS);
    let stale = hub.encode(1, 11);
    hub.tick(200_000_000, DEAD_NS);
    access.receive(1, 13, 1, &hub.encode(1, 11), 210_000_000);
    assert!(access.down().contains(&(11, 1)));
    access.receive(1, 13, 1, &stale, 220_000_000);
    assert!(access.down().contains(&(11, 1)));
}

#[test]
fn border_probes_continue_during_outage_and_need_two_replies_to_restore() {
    let mut i = info();
    i.routes.push(route(0x0a030000, 17, 11, 7, A4_PEER, 0));
    let mut b = border::Borders::new(&i, 11);
    assert_eq!(b.tick(0, Some(2)).len(), 1);
    assert_eq!(b.tick(300_000_000, Some(2)).len(), 1);
    assert!(b.down().contains(&7));
    let reply = TraceReplyW {
        mark_switch: 11,
        mark_port: 7,
        hops: vec![],
        delivered: true,
        drop_reason: 0,
    };
    let mut ev = PuntEvent {
        now_ns: 310_000_000,
        switch_id: 11,
        ingress_port: 7,
        reason: PuntReason::Custom(0xffff_fffe),
        packet_size: 40,
        ip_src: 0,
        ip_dst: 0,
        ip_proto: 254,
        ip_ttl: 1,
        payload: postcard::to_allocvec(&reply).unwrap(),
        seq: 0,
        harness_egress: None,
        arrived_ns: 310_000_000,
    };
    assert!(b.reply(&ev));
    assert!(b.down().contains(&7));
    ev.now_ns = 410_000_000;
    assert!(b.reply(&ev));
    assert!(b.down().is_empty());
    ev.reason = PuntReason::Custom(89);
    assert!(!b.reply(&ev));
}

#[test]
fn no_internal_probe_path_does_not_falsely_declare_border_dead() {
    let mut i = info();
    i.routes.push(route(0x0a030000, 17, 11, 7, A4_PEER, 0));
    let mut b = border::Borders::new(&i, 11);
    b.tick(0, Some(2));
    b.tick(500_000_000, None);
    assert!(b.down().is_empty());
}

#[test]
fn split_horizon_guard_keeps_local_prefixes_and_has_a_tier1_fallback() {
    let mut i = info();
    i.borders.push(A4BorderW {
        switch: 11,
        port: 7,
        peer_as: 3,
        rel: A4_BACKUP,
    });
    let routes = vec![(0x0a010100, 24, 9), (0x0a010000, 17, 7), (0, 0, 8)];
    let entries = guard::entries(&i, 11, &routes, &BTreeSet::new());
    let value = |e: &TableEntry| match e.action {
        TableAction::SetMeta { value, .. } => value,
        _ => panic!(),
    };
    assert_eq!(value(&entries[0]), 0); // Specific local delivery must override aggregate guard.
    assert_eq!(value(&entries[1]), 8); // Border 7 encoded as port+1.
    assert_eq!(value(&entries[2]), guard::TIER1);
    assert!(matches!(
        guard::fallback(&routes).action,
        TableAction::SetEgress { port: PortIdW(8) }
    ));
    assert!(matches!(guard::fallback(&[]).action, TableAction::Drop));
}

#[test]
fn bulk_caps_preserve_capacity_and_leave_a_full_packet_in_the_shared_pool() {
    if cfg!(feature = "fifo") {
        return;
    }
    for count in [1u16, 2, 3, 15] {
        let (mut p, _) = Reliable::init(11, (0..count).collect());
        p.info.queue_bytes = 12500;
        let actions = p.queues();
        let mut bulk = 0;
        for action in actions {
            let Action::SetQueueConfig { queues, .. } = action else {
                panic!()
            };
            bulk += queues.last().unwrap().max_packets as u64 * 1000;
        }
        assert!(bulk <= 12500 * count as u64 - 1000);
        if count >= 2 {
            assert_eq!(bulk, 12000 * count as u64);
        }
    }
}

#[test]
fn replacing_fallback_deletes_the_previous_entry_before_installing() {
    let (mut p, _) = Reliable::init(11, vec![1, 2]);
    p.info = info();
    let actions = p.update(0);
    let delete = actions
        .iter()
        .position(|a| {
            matches!(a,Action::DeleteTableEntry {table_id,entry_id}
        if table_id.0==guard::FALLBACK && entry_id.0==1)
        })
        .unwrap();
    let install = actions
        .iter()
        .position(|a| {
            matches!(a,Action::InstallTableEntry {table_id,..}
        if table_id.0==guard::FALLBACK)
        })
        .unwrap();
    assert!(delete < install);
}


#[test]
fn release_pipeline_fits_eight_stages_without_recirculation() {
    let (_, setup) = Reliable::init_with(InitInput {
        switch_id: 11, local_ports: vec![1,2], port_capacity_bps: vec![40_000_000;2],
        a4: Some(info()), customers: vec![], observe: None, harness: None,
    });
    let program=setup.into_wire().program;
    assert_eq!(program.stages.len(),8);
    assert!(!program.stages.iter().flat_map(|s| &s.instrs).any(|i| matches!(i,Instr::Recirculate)));
}
