/* Synthetic records for an offline current-budget comparison. No approved packs. */
#include "replay_path.h"
#include "monitor.h"
#include <stdio.h>

static void show(const char *name, Node n, Evidence e) {
    CurrentBudget b=budget(&n,&e);
    printf("%s,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,HOLD,%u,%u,%u,%u,%s,%u,%u,%u\n",name,
           e.post_low_mv,e.loaded_high_mv,e.characterized_ma,e.auxiliary_high_ma,e.tracking_ma,
           b.branch_mw,e.reachable_command_ma,b.battery_ma,b.system_ma,
           b.post_ma,b.boost_ma,b.command_ma,authorized_w(),n.board.id,
           e.efficiency_high_permille,b.branch_mean_ma,n.board.power_mw,
           n.policy==USER_LIMIT?"USER_LIMIT":"USE_QUALIFIED",n.programmed_ma,(unsigned)b.isolated,e.branch_floor_mv);
}

int main(void) {
    Node n={.serial=1,.calibration=1,.firmware=1,.min_mv=15000,.max_mv=31500,
            .max_ma=15000,.pack_id=1001,.profile_id=1,.policy_revision=1,.policy=USE_QUALIFIED,
            .path=REPLAY_PATH,.board={.id=10,.post={10000,11000,15000},.boost={11000,12000,15500},
                    .branch={7000,7200,8400},.power_mode=PHYSICAL_POWER,.power_mw=216000}};
    Evidence e={.serial=1,.pack_id=1001,.profile_id=1,.verified=true,.fresh=true,
        .characterized_ma=12000,.bms_ma=14000,.post_low_mv=17500,
        .loaded_high_mv=18000,.current_low_ma=1000,.current_high_ma=1050,.floor_mv=15500,
        .margin_mv=200,.resistance_high_mohm=100,.wiring_ma=11000,.thermal_ma=11000,
        .converter_ma=10000,.reachable_command_ma=10000,.auxiliary_high_ma=800,
        .tracking_ma=100,.board_id=n.board.id,.policy_revision=1,.age_us=100,.valid_for_us=3000,
        .post={210,400,true},.boost={600,1300,true},.branch={400,850,true},
        .branch_hot_ma=6500,.efficiency_high_permille=1000,.branch_floor_mv=46000};
    puts("case,post_low_mV,upper_mV,characterized_mA,aux_high_mA,tracking_mA,branch_mW,command_range_mA,"
         "battery_mA,system_mA,post_limit_mA,boost_upper_mA,command_limit_mA,authorized_W,release,"
         "board_id,efficiency_high_permille,branch_mean_mA,physical_power_mW,policy,programmed_mA,isolated,branch_floor_mV");
    show("system",n,e);
    e.characterized_ma=6000;
    show("battery",n,e);
    e.thermal_ma=4500;
    show("hot_path",n,e);
    e.thermal_ma=11000;
    e.floor_mv=17100;
    show("sag",n,e);
    e.floor_mv=15500;
    e.characterized_ma=12000;
    e.auxiliary_high_ma=300;
    show("lower_aux",n,e);
    e.auxiliary_high_ma=800;
    e.loaded_high_mv=24400;
    e.post_low_mv=24000;
    show("power",n,e);
    e.reachable_command_ma=5500;
    show("restricted_range",n,e);
    e.fresh=false;
    show("expired",n,e);

    /* Synthetic higher-current assembly to test that no goal becomes a ceiling. */
    n.board=(BoardSpec){.id=11,.post={15000,15500,19000},.boost={14000,14500,17000},
                        .branch={7500,7600,9000},.power_mode=CURRENT_ONLY};
    e.board_id=n.board.id;
    e.fresh=true;
    e.wiring_ma=e.thermal_ma=15000;
    e.converter_ma=e.reachable_command_ma=14000;
    show("synthetic_higher_current",n,e);
    e.branch_hot_ma=5400;
    show("hot_output",n,e);
    e.efficiency_high_permille=970;
    show("verified_efficiency_example",n,e);
    n.policy=USER_LIMIT;
    n.programmed_ma=7000;
    show("pack_program",n,e);
    n.programmed_ma=0;
    e.isolated=true;
    e.current_low_ma=e.current_high_ma=0;
    show("pack_disabled",n,e);
    return 0;
}
