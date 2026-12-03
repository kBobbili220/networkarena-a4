// Offline opponent fixtures only. Never packaged as the submission.
use switch_program_sdk::*;

pub struct Opponent {
    ports: Vec<u16>,
    cap: u32,
    started: bool,
}

fn announce(i: &wire::AnnounceInputW) -> bool {
    policy::announce(i)
        || ((cfg!(feature = "leak") || cfg!(feature = "blackhole")) && i.to_rel == wire::A4_PEER)
}

impl SwitchProgram for Opponent {
    fn init(_: u32, ports: Vec<u16>) -> (Self, ProgramSetup) {
        (
            Self {
                ports,
                cap: 12,
                started: false,
            },
            router::setup(&[], true),
        )
    }
    fn init_with(input: InitInput) -> (Self, ProgramSetup) {
        let Some(info) = input.a4 else {
            return Self::init(input.switch_id, input.local_ports);
        };
        let me = input.switch_id;
        let mut routes = router::table(&info, me, &Default::default(), |r, d| {
            if r.rel == wire::A4_BACKUP {
                None
            } else {
                Some((d + r.med) as u64)
            }
        });
        if cfg!(feature = "dump") {
            let target = if info.as_id != 7
                && info
                    .borders
                    .iter()
                    .any(|b| b.peer_as == 7 && b.rel == wire::A4_PEER)
            {
                7
            } else {
                info.borders
                    .iter()
                    .filter(|b| b.rel == wire::A4_PEER)
                    .map(|b| b.peer_as)
                    .min()
                    .unwrap_or(0)
            };
            if let Some(b) = info
                .borders
                .iter()
                .filter(|b| b.peer_as == target)
                .min_by_key(|b| {
                    router::inside(&info, me, b.switch, &Default::default()).unwrap_or(99)
                })
            {
                let port = if b.switch == me {
                    Some(b.port)
                } else {
                    router::next_hop(&info, me, b.switch, &Default::default())
                };
                if let Some(port) = port {
                    routes.retain(|r| (r.0, r.1) != (0, 0));
                    routes.push((0, 0, port));
                }
            }
        }
        let mut setup = router::setup(&routes, true);
        if cfg!(feature = "blackhole") || cfg!(feature = "throttle") {
            let own = 0x0a000000u64 | (info.as_id as u64) << 16;
            let mut program = setup.clone().into_wire().program;
            let action = if cfg!(feature = "blackhole") {
                "drop"
            } else {
                "queue 2"
            };
            let text = format!(
                "
                stage alu=16 mem=0
                    load r0, ip_src
                    load r1, ip_dst
                    const r2, 4294901760
                    and r0, r0, r2
                    and r1, r1, r2
                    const r2, {own}
                    eq r0, r0, r2
                    eq r1, r1, r2
                    or r0, r0, r1
                    bif r0 -> 16
                    load r0, ip_dscp
                    const r1, 4
                    eq r0, r0, r1
                    const r1, 0
                    eq r0, r0, r1
                    bif r0 -> 16
                    {action}
                    noop
            "
            );
            // Own traffic skips the action; for transit only Trading is
            // blackholed/throttled in this fixture.
            let mut stage = text::parse_tiny_program(&text).unwrap().stages.remove(0);
            if let Instr::BranchIf { target, .. } = &mut stage.instrs[9] {
                *target = 17;
            }
            if let Instr::BranchIf { target, .. } = &mut stage.instrs[15] {
                *target = 17;
            }
            program.stages.push(stage);
            setup.set_program(program);
        }
        (
            Self {
                ports: input.local_ports,
                cap: (info.queue_bytes / 1000).max(1) as u32,
                started: false,
            },
            setup,
        )
    }
    fn on_timer(&mut self, _: TimerEvent) -> Vec<Action> {
        if self.started {
            return vec![];
        }
        self.started = true;
        self.ports
            .iter()
            .map(|&p| {
                actions::set_queues(
                    p,
                    Discipline::StrictPriority,
                    vec![QueueSpec::new(self.cap); if cfg!(feature = "throttle") { 3 } else { 2 }],
                )
            })
            .collect()
    }
}
switch_program!(Opponent);
switch_program_sdk::policy_program!(policy::rank, announce);
