// Legacy-ABI economic model of the published terms, not a website agreement.
use switch_program_sdk::wire::{self, SettleInputW};
fn settle(i: &SettleInputW) -> i64 {
    if i.term("backup") != 0 {
        i.readings
            .iter()
            .filter(|r| r.from == i.a && r.to == i.b)
            .map(|r| {
                let price = i.term(&format!("price_{}", r.class));
                wire::per_mb(
                    if price == 0 { i.term("price") } else { price },
                    r.returned_on_time,
                )
            })
            .sum()
    } else {
        let n = i.sum(i.a, i.b, |_| true).on_time + i.sum(i.b, i.a, |_| true).on_time;
        wire::per_mb(i.term("price"), n)
    }
}
switch_program_sdk::settlement_program!(settle);
