"""
Python model 'Gujarat_DC_Twin_PLE_View1_Pipeline.py'
Translated using PySD
"""

from pathlib import Path
import numpy as np

from pysd.py_backend.functions import if_then_else, step, ramp, xidz
from pysd.py_backend.statefuls import Delay, Initial, Smooth, Integ
from pysd import Component

__pysd_version__ = "3.14.3"

__data = {"scope": None, "time": lambda: 0}

_root = Path(__file__).parent


component = Component()

#######################################################################
#                          CONTROL VARIABLES                          #
#######################################################################

_control_vars = {
    "initial_time": lambda: 2026,
    "final_time": lambda: 2036,
    "time_step": lambda: 0.25,
    "saveper": lambda: time_step(),
}


def _init_outer_references(data):
    for key in data:
        __data[key] = data[key]


@component.add(name="Time")
def time():
    """
    Current time of the model.
    """
    return __data["time"]()


@component.add(
    name="FINAL TIME", units="Year", comp_type="Constant", comp_subtype="Normal"
)
def final_time():
    """
    The final time for the simulation.
    """
    return __data["time"].final_time()


@component.add(
    name="INITIAL TIME", units="Year", comp_type="Constant", comp_subtype="Normal"
)
def initial_time():
    """
    The initial time for the simulation.
    """
    return __data["time"].initial_time()


@component.add(
    name="SAVEPER",
    units="Year",
    limits=(0.0, np.nan),
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"time_step": 1},
)
def saveper():
    """
    The frequency with which output is stored.
    """
    return __data["time"].saveper()


@component.add(
    name="TIME STEP",
    units="Year",
    limits=(0.0, np.nan),
    comp_type="Constant",
    comp_subtype="Normal",
)
def time_step():
    """
    Quarterly (decision 10). Integration: Euler.
    """
    return __data["time"].time_step()


#######################################################################
#                           MODEL VARIABLES                           #
#######################################################################


@component.add(
    name="Digital demand",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_national_demand": 1,
        "ai_surge_active": 1,
        "initial_time": 1,
        "s4_surge_end_year": 1,
        "s4_extra_demand_growth": 1,
        "national_demand_growth": 1,
        "time": 2,
        "policy_start_year": 1,
    },
)
def digital_demand():
    """
    National demand level for data-centre capacity (outside driver). In S4 the growth rate is raised from the policy year until the surge end year.
    """
    return initial_national_demand() * float(
        np.exp(
            national_demand_growth() * (time() - initial_time())
            + ai_surge_active()
            * s4_extra_demand_growth()
            * float(
                np.maximum(
                    0,
                    float(np.minimum(time(), s4_surge_end_year()))
                    - policy_start_year(),
                )
            )
        )
    )


@component.add(
    name="Rest of India attractiveness",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"base_rest_of_india_attractiveness": 1},
)
def rest_of_india_attractiveness():
    """
    Outside driver; constant in the baseline.
    """
    return base_rest_of_india_attractiveness()


@component.add(
    name="Gujarat attractiveness",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "zone_attractiveness_z1": 2,
        "operating_capacity_z1": 2,
        "operating_capacity_z2": 2,
        "zone_attractiveness_z2": 2,
        "zone_attractiveness_z3": 2,
        "operating_capacity_z3": 2,
        "zone_attractiveness_z4": 2,
        "operating_capacity_z4": 2,
        "zone_attractiveness_z5": 2,
        "operating_capacity_z5": 2,
    },
)
def gujarat_attractiveness():
    """
    Capacity-weighted mean of zone attractiveness (decision 8).
    """
    return xidz(
        zone_attractiveness_z1() * operating_capacity_z1()
        + zone_attractiveness_z2() * operating_capacity_z2()
        + zone_attractiveness_z3() * operating_capacity_z3()
        + zone_attractiveness_z4() * operating_capacity_z4()
        + zone_attractiveness_z5() * operating_capacity_z5(),
        operating_capacity_z1()
        + operating_capacity_z2()
        + operating_capacity_z3()
        + operating_capacity_z4()
        + operating_capacity_z5(),
        (
            zone_attractiveness_z1()
            + zone_attractiveness_z2()
            + zone_attractiveness_z3()
            + zone_attractiveness_z4()
            + zone_attractiveness_z5()
        )
        / 5,
    )


@component.add(
    name="Gujarat share of national intake",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_gujarat_share": 1,
        "rest_of_india_attractiveness": 1,
        "gujarat_attractiveness": 1,
        "initial_attractiveness_ratio": 1,
        "effect_of_gujarat_attractiveness_on_share": 1,
    },
)
def gujarat_share_of_national_intake():
    """
    Equals the base share in 2026; moves as Gujarat becomes more or less attractive than the rest of India.
    """
    return float(
        np.minimum(
            0.9,
            base_gujarat_share()
            * (
                (gujarat_attractiveness() / rest_of_india_attractiveness())
                / initial_attractiveness_ratio()
            )
            ** effect_of_gujarat_attractiveness_on_share(),
        )
    )


@component.add(
    name="Gujarat intake",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"digital_demand": 1, "gujarat_share_of_national_intake": 1},
)
def gujarat_intake():
    """
    Demand level allocated to Gujarat.
    """
    return digital_demand() * gujarat_share_of_national_intake()


@component.add(
    name="Zone share of intake Z1",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "relative_zone_pull_z1": 2,
        "relative_zone_pull_z2": 1,
        "relative_zone_pull_z4": 1,
        "relative_zone_pull_z5": 1,
        "relative_zone_pull_z3": 1,
    },
)
def zone_share_of_intake_z1():
    """
    Kutch. Share of Gujarat intake going to each zone.
    """
    return relative_zone_pull_z1() / (
        relative_zone_pull_z1()
        + relative_zone_pull_z2()
        + relative_zone_pull_z3()
        + relative_zone_pull_z4()
        + relative_zone_pull_z5()
    )


@component.add(
    name="Zone share of intake Z2",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "relative_zone_pull_z2": 2,
        "relative_zone_pull_z3": 1,
        "relative_zone_pull_z1": 1,
        "relative_zone_pull_z4": 1,
        "relative_zone_pull_z5": 1,
    },
)
def zone_share_of_intake_z2():
    """
    North Gujarat and Ahmedabad. Share of Gujarat intake going to each zone.
    """
    return relative_zone_pull_z2() / (
        relative_zone_pull_z1()
        + relative_zone_pull_z2()
        + relative_zone_pull_z3()
        + relative_zone_pull_z4()
        + relative_zone_pull_z5()
    )


@component.add(
    name="Zone share of intake Z3",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "relative_zone_pull_z3": 2,
        "relative_zone_pull_z2": 1,
        "relative_zone_pull_z1": 1,
        "relative_zone_pull_z4": 1,
        "relative_zone_pull_z5": 1,
    },
)
def zone_share_of_intake_z3():
    """
    Saurashtra. Share of Gujarat intake going to each zone.
    """
    return relative_zone_pull_z3() / (
        relative_zone_pull_z1()
        + relative_zone_pull_z2()
        + relative_zone_pull_z3()
        + relative_zone_pull_z4()
        + relative_zone_pull_z5()
    )


@component.add(
    name="Zone share of intake Z4",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "relative_zone_pull_z4": 2,
        "relative_zone_pull_z2": 1,
        "relative_zone_pull_z1": 1,
        "relative_zone_pull_z5": 1,
        "relative_zone_pull_z3": 1,
    },
)
def zone_share_of_intake_z4():
    """
    Central Gujarat. Share of Gujarat intake going to each zone.
    """
    return relative_zone_pull_z4() / (
        relative_zone_pull_z1()
        + relative_zone_pull_z2()
        + relative_zone_pull_z3()
        + relative_zone_pull_z4()
        + relative_zone_pull_z5()
    )


@component.add(
    name="Zone share of intake Z5",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "relative_zone_pull_z5": 2,
        "relative_zone_pull_z2": 1,
        "relative_zone_pull_z1": 1,
        "relative_zone_pull_z4": 1,
        "relative_zone_pull_z3": 1,
    },
)
def zone_share_of_intake_z5():
    """
    South Gujarat. Share of Gujarat intake going to each zone.
    """
    return relative_zone_pull_z5() / (
        relative_zone_pull_z1()
        + relative_zone_pull_z2()
        + relative_zone_pull_z3()
        + relative_zone_pull_z4()
        + relative_zone_pull_z5()
    )


@component.add(
    name="Zone allocated demand Z1",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"gujarat_intake": 1, "zone_share_of_intake_z1": 1},
)
def zone_allocated_demand_z1():
    """
    Kutch.
    """
    return gujarat_intake() * zone_share_of_intake_z1()


@component.add(
    name="Zone allocated demand Z2",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"gujarat_intake": 1, "zone_share_of_intake_z2": 1},
)
def zone_allocated_demand_z2():
    """
    North Gujarat and Ahmedabad.
    """
    return gujarat_intake() * zone_share_of_intake_z2()


@component.add(
    name="Zone allocated demand Z3",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"gujarat_intake": 1, "zone_share_of_intake_z3": 1},
)
def zone_allocated_demand_z3():
    """
    Saurashtra.
    """
    return gujarat_intake() * zone_share_of_intake_z3()


@component.add(
    name="Zone allocated demand Z4",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"gujarat_intake": 1, "zone_share_of_intake_z4": 1},
)
def zone_allocated_demand_z4():
    """
    Central Gujarat.
    """
    return gujarat_intake() * zone_share_of_intake_z4()


@component.add(
    name="Zone allocated demand Z5",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"gujarat_intake": 1, "zone_share_of_intake_z5": 1},
)
def zone_allocated_demand_z5():
    """
    South Gujarat.
    """
    return gujarat_intake() * zone_share_of_intake_z5()


@component.add(
    name="Capacity gap Z1",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "zone_allocated_demand_z1": 1,
        "operating_capacity_z1": 1,
        "under_construction_capacity_z1": 1,
    },
)
def capacity_gap_z1():
    """
    Kutch. Can be negative (overbuilt zone).
    """
    return (
        zone_allocated_demand_z1()
        - operating_capacity_z1()
        - under_construction_capacity_z1()
    )


@component.add(
    name="Capacity gap Z2",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "zone_allocated_demand_z2": 1,
        "operating_capacity_z2": 1,
        "under_construction_capacity_z2": 1,
    },
)
def capacity_gap_z2():
    """
    North Gujarat and Ahmedabad. Can be negative (overbuilt zone).
    """
    return (
        zone_allocated_demand_z2()
        - operating_capacity_z2()
        - under_construction_capacity_z2()
    )


@component.add(
    name="Capacity gap Z3",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "zone_allocated_demand_z3": 1,
        "operating_capacity_z3": 1,
        "under_construction_capacity_z3": 1,
    },
)
def capacity_gap_z3():
    """
    Saurashtra. Can be negative (overbuilt zone).
    """
    return (
        zone_allocated_demand_z3()
        - operating_capacity_z3()
        - under_construction_capacity_z3()
    )


@component.add(
    name="Capacity gap Z4",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "zone_allocated_demand_z4": 1,
        "operating_capacity_z4": 1,
        "under_construction_capacity_z4": 1,
    },
)
def capacity_gap_z4():
    """
    Central Gujarat. Can be negative (overbuilt zone).
    """
    return (
        zone_allocated_demand_z4()
        - operating_capacity_z4()
        - under_construction_capacity_z4()
    )


@component.add(
    name="Capacity gap Z5",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "zone_allocated_demand_z5": 1,
        "operating_capacity_z5": 1,
        "under_construction_capacity_z5": 1,
    },
)
def capacity_gap_z5():
    """
    South Gujarat. Can be negative (overbuilt zone).
    """
    return (
        zone_allocated_demand_z5()
        - operating_capacity_z5()
        - under_construction_capacity_z5()
    )


@component.add(
    name="Investor interest Z1",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "capacity_gap_z1": 1,
        "zone_allocated_demand_z1": 1,
        "utilisation_of_built_capacity_z1": 1,
        "weight_attractiveness": 1,
        "weight_utilisation": 1,
        "weight_gap": 1,
        "zone_attractiveness_z1": 1,
    },
)
def investor_interest_z1():
    """
    Kutch. 0 to 1. No interest without a gap; the gap is scaled by zone demand and weighted up by attractiveness and utilisation.
    """
    return float(
        np.minimum(
            1,
            float(
                np.maximum(0, xidz(capacity_gap_z1(), zone_allocated_demand_z1(), 0))
            ),
        )
    ) * (
        weight_gap()
        + weight_attractiveness() * zone_attractiveness_z1()
        + weight_utilisation() * utilisation_of_built_capacity_z1()
    )


@component.add(
    name="Investor interest Z2",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "capacity_gap_z2": 1,
        "zone_allocated_demand_z2": 1,
        "zone_attractiveness_z2": 1,
        "weight_attractiveness": 1,
        "weight_utilisation": 1,
        "weight_gap": 1,
        "utilisation_of_built_capacity_z2": 1,
    },
)
def investor_interest_z2():
    """
    North Gujarat and Ahmedabad. 0 to 1. No interest without a gap; the gap is scaled by zone demand and weighted up by attractiveness and utilisation.
    """
    return float(
        np.minimum(
            1,
            float(
                np.maximum(0, xidz(capacity_gap_z2(), zone_allocated_demand_z2(), 0))
            ),
        )
    ) * (
        weight_gap()
        + weight_attractiveness() * zone_attractiveness_z2()
        + weight_utilisation() * utilisation_of_built_capacity_z2()
    )


@component.add(
    name="Investor interest Z3",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "capacity_gap_z3": 1,
        "zone_allocated_demand_z3": 1,
        "zone_attractiveness_z3": 1,
        "weight_attractiveness": 1,
        "weight_utilisation": 1,
        "weight_gap": 1,
        "utilisation_of_built_capacity_z3": 1,
    },
)
def investor_interest_z3():
    """
    Saurashtra. 0 to 1. No interest without a gap; the gap is scaled by zone demand and weighted up by attractiveness and utilisation.
    """
    return float(
        np.minimum(
            1,
            float(
                np.maximum(0, xidz(capacity_gap_z3(), zone_allocated_demand_z3(), 0))
            ),
        )
    ) * (
        weight_gap()
        + weight_attractiveness() * zone_attractiveness_z3()
        + weight_utilisation() * utilisation_of_built_capacity_z3()
    )


@component.add(
    name="Investor interest Z4",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "capacity_gap_z4": 1,
        "zone_allocated_demand_z4": 1,
        "weight_gap": 1,
        "utilisation_of_built_capacity_z4": 1,
        "weight_attractiveness": 1,
        "weight_utilisation": 1,
        "zone_attractiveness_z4": 1,
    },
)
def investor_interest_z4():
    """
    Central Gujarat. 0 to 1. No interest without a gap; the gap is scaled by zone demand and weighted up by attractiveness and utilisation.
    """
    return float(
        np.minimum(
            1,
            float(
                np.maximum(0, xidz(capacity_gap_z4(), zone_allocated_demand_z4(), 0))
            ),
        )
    ) * (
        weight_gap()
        + weight_attractiveness() * zone_attractiveness_z4()
        + weight_utilisation() * utilisation_of_built_capacity_z4()
    )


@component.add(
    name="Investor interest Z5",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "capacity_gap_z5": 1,
        "zone_allocated_demand_z5": 1,
        "utilisation_of_built_capacity_z5": 1,
        "weight_attractiveness": 1,
        "weight_utilisation": 1,
        "weight_gap": 1,
        "zone_attractiveness_z5": 1,
    },
)
def investor_interest_z5():
    """
    South Gujarat. 0 to 1. No interest without a gap; the gap is scaled by zone demand and weighted up by attractiveness and utilisation.
    """
    return float(
        np.minimum(
            1,
            float(
                np.maximum(0, xidz(capacity_gap_z5(), zone_allocated_demand_z5(), 0))
            ),
        )
    ) * (
        weight_gap()
        + weight_attractiveness() * zone_attractiveness_z5()
        + weight_utilisation() * utilisation_of_built_capacity_z5()
    )


@component.add(
    name="Announcements Z1",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "investor_interest_z1": 1,
        "zone_allocated_demand_z1": 1,
        "announcement_response_time": 1,
    },
)
def announcements_z1():
    """
    Kutch. New SFD flow into Announced pipeline.
    """
    return (
        investor_interest_z1()
        * zone_allocated_demand_z1()
        / announcement_response_time()
    )


@component.add(
    name="Announcements Z2",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "investor_interest_z2": 1,
        "zone_allocated_demand_z2": 1,
        "announcement_response_time": 1,
    },
)
def announcements_z2():
    """
    North Gujarat and Ahmedabad. New SFD flow into Announced pipeline.
    """
    return (
        investor_interest_z2()
        * zone_allocated_demand_z2()
        / announcement_response_time()
    )


@component.add(
    name="Announcements Z3",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "investor_interest_z3": 1,
        "zone_allocated_demand_z3": 1,
        "announcement_response_time": 1,
    },
)
def announcements_z3():
    """
    Saurashtra. New SFD flow into Announced pipeline.
    """
    return (
        investor_interest_z3()
        * zone_allocated_demand_z3()
        / announcement_response_time()
    )


@component.add(
    name="Announcements Z4",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "investor_interest_z4": 1,
        "zone_allocated_demand_z4": 1,
        "announcement_response_time": 1,
    },
)
def announcements_z4():
    """
    Central Gujarat. New SFD flow into Announced pipeline.
    """
    return (
        investor_interest_z4()
        * zone_allocated_demand_z4()
        / announcement_response_time()
    )


@component.add(
    name="Announcements Z5",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "investor_interest_z5": 1,
        "zone_allocated_demand_z5": 1,
        "announcement_response_time": 1,
    },
)
def announcements_z5():
    """
    South Gujarat. New SFD flow into Announced pipeline.
    """
    return (
        investor_interest_z5()
        * zone_allocated_demand_z5()
        / announcement_response_time()
    )


@component.add(
    name="Announced pipeline Z1",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_announced_pipeline_z1": 1},
    other_deps={
        "_integ_announced_pipeline_z1": {
            "initial": {"initial_announced_pipeline_z1": 1},
            "step": {"announcements_z1": 1, "construction_starts_z1": 1},
        }
    },
)
def announced_pipeline_z1():
    """
    Kutch. Stock.
    """
    return _integ_announced_pipeline_z1()


_integ_announced_pipeline_z1 = Integ(
    lambda: announcements_z1() - construction_starts_z1(),
    lambda: initial_announced_pipeline_z1(),
    "_integ_announced_pipeline_z1",
)


@component.add(
    name="Announced pipeline Z2",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_announced_pipeline_z2": 1},
    other_deps={
        "_integ_announced_pipeline_z2": {
            "initial": {"initial_announced_pipeline_z2": 1},
            "step": {"announcements_z2": 1, "construction_starts_z2": 1},
        }
    },
)
def announced_pipeline_z2():
    """
    North Gujarat and Ahmedabad. Stock.
    """
    return _integ_announced_pipeline_z2()


_integ_announced_pipeline_z2 = Integ(
    lambda: announcements_z2() - construction_starts_z2(),
    lambda: initial_announced_pipeline_z2(),
    "_integ_announced_pipeline_z2",
)


@component.add(
    name="Announced pipeline Z3",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_announced_pipeline_z3": 1},
    other_deps={
        "_integ_announced_pipeline_z3": {
            "initial": {"initial_announced_pipeline_z3": 1},
            "step": {"announcements_z3": 1, "construction_starts_z3": 1},
        }
    },
)
def announced_pipeline_z3():
    """
    Saurashtra. Stock.
    """
    return _integ_announced_pipeline_z3()


_integ_announced_pipeline_z3 = Integ(
    lambda: announcements_z3() - construction_starts_z3(),
    lambda: initial_announced_pipeline_z3(),
    "_integ_announced_pipeline_z3",
)


@component.add(
    name="Announced pipeline Z4",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_announced_pipeline_z4": 1},
    other_deps={
        "_integ_announced_pipeline_z4": {
            "initial": {"initial_announced_pipeline_z4": 1},
            "step": {"announcements_z4": 1, "construction_starts_z4": 1},
        }
    },
)
def announced_pipeline_z4():
    """
    Central Gujarat. Stock.
    """
    return _integ_announced_pipeline_z4()


_integ_announced_pipeline_z4 = Integ(
    lambda: announcements_z4() - construction_starts_z4(),
    lambda: initial_announced_pipeline_z4(),
    "_integ_announced_pipeline_z4",
)


@component.add(
    name="Announced pipeline Z5",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_announced_pipeline_z5": 1},
    other_deps={
        "_integ_announced_pipeline_z5": {
            "initial": {"initial_announced_pipeline_z5": 1},
            "step": {"announcements_z5": 1, "construction_starts_z5": 1},
        }
    },
)
def announced_pipeline_z5():
    """
    South Gujarat. Stock.
    """
    return _integ_announced_pipeline_z5()


_integ_announced_pipeline_z5 = Integ(
    lambda: announcements_z5() - construction_starts_z5(),
    lambda: initial_announced_pipeline_z5(),
    "_integ_announced_pipeline_z5",
)


@component.add(
    name="Approval delay Z1",
    units="Year",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "base_approval_delay_z1": 1,
        "_smooth_approval_delay_z1": 1,
        "congestion_reference_starts_z1": 1,
        "learning_effect_on_approval_delay": 1,
        "_smooth_approval_delay_z1_1": 1,
        "learning_reference_capacity": 2,
        "initial_operating_capacity_z1": 1,
    },
    other_deps={
        "_smooth_approval_delay_z1": {
            "initial": {"congestion_reference_starts_z1": 1},
            "step": {"construction_starts_z1": 1, "congestion_averaging_time": 1},
        },
        "_smooth_approval_delay_z1_1": {
            "initial": {"initial_operating_capacity_z1": 1},
            "step": {"operating_capacity_z1": 1, "learning_smoothing_time": 1},
        },
    },
)
def approval_delay_z1():
    """
    Kutch. Rises with recent construction starts (congestion), falls as capacity builds up (learning, loop R5).
    """
    return (
        base_approval_delay_z1()
        * (0.5 + 0.5 * _smooth_approval_delay_z1() / congestion_reference_starts_z1())
        * (
            float(
                np.maximum(_smooth_approval_delay_z1_1(), learning_reference_capacity())
            )
            / float(
                np.maximum(
                    initial_operating_capacity_z1(), learning_reference_capacity()
                )
            )
        )
        ** (float(np.log(1 - learning_effect_on_approval_delay())) / float(np.log(2)))
    )


_smooth_approval_delay_z1 = Smooth(
    lambda: construction_starts_z1(),
    lambda: congestion_averaging_time(),
    lambda: congestion_reference_starts_z1(),
    lambda: 1,
    "_smooth_approval_delay_z1",
)

_smooth_approval_delay_z1_1 = Smooth(
    lambda: operating_capacity_z1(),
    lambda: learning_smoothing_time(),
    lambda: initial_operating_capacity_z1(),
    lambda: 1,
    "_smooth_approval_delay_z1_1",
)


@component.add(
    name="Approval delay Z2",
    units="Year",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "base_approval_delay_z2": 1,
        "congestion_reference_starts_z2": 1,
        "_smooth_approval_delay_z2": 1,
        "_smooth_approval_delay_z2_1": 1,
        "learning_reference_capacity": 2,
        "initial_operating_capacity_z2": 1,
        "learning_effect_on_approval_delay": 1,
    },
    other_deps={
        "_smooth_approval_delay_z2": {
            "initial": {"congestion_reference_starts_z2": 1},
            "step": {"construction_starts_z2": 1, "congestion_averaging_time": 1},
        },
        "_smooth_approval_delay_z2_1": {
            "initial": {"initial_operating_capacity_z2": 1},
            "step": {"operating_capacity_z2": 1, "learning_smoothing_time": 1},
        },
    },
)
def approval_delay_z2():
    """
    North Gujarat and Ahmedabad. Rises with recent construction starts (congestion), falls as capacity builds up (learning, loop R5).
    """
    return (
        base_approval_delay_z2()
        * (0.5 + 0.5 * _smooth_approval_delay_z2() / congestion_reference_starts_z2())
        * (
            float(
                np.maximum(_smooth_approval_delay_z2_1(), learning_reference_capacity())
            )
            / float(
                np.maximum(
                    initial_operating_capacity_z2(), learning_reference_capacity()
                )
            )
        )
        ** (float(np.log(1 - learning_effect_on_approval_delay())) / float(np.log(2)))
    )


_smooth_approval_delay_z2 = Smooth(
    lambda: construction_starts_z2(),
    lambda: congestion_averaging_time(),
    lambda: congestion_reference_starts_z2(),
    lambda: 1,
    "_smooth_approval_delay_z2",
)

_smooth_approval_delay_z2_1 = Smooth(
    lambda: operating_capacity_z2(),
    lambda: learning_smoothing_time(),
    lambda: initial_operating_capacity_z2(),
    lambda: 1,
    "_smooth_approval_delay_z2_1",
)


@component.add(
    name="Approval delay Z3",
    units="Year",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "base_approval_delay_z3": 1,
        "_smooth_approval_delay_z3": 1,
        "congestion_reference_starts_z3": 1,
        "learning_effect_on_approval_delay": 1,
        "initial_operating_capacity_z3": 1,
        "learning_reference_capacity": 2,
        "_smooth_approval_delay_z3_1": 1,
    },
    other_deps={
        "_smooth_approval_delay_z3": {
            "initial": {"congestion_reference_starts_z3": 1},
            "step": {"construction_starts_z3": 1, "congestion_averaging_time": 1},
        },
        "_smooth_approval_delay_z3_1": {
            "initial": {"initial_operating_capacity_z3": 1},
            "step": {"operating_capacity_z3": 1, "learning_smoothing_time": 1},
        },
    },
)
def approval_delay_z3():
    """
    Saurashtra. Rises with recent construction starts (congestion), falls as capacity builds up (learning, loop R5).
    """
    return (
        base_approval_delay_z3()
        * (0.5 + 0.5 * _smooth_approval_delay_z3() / congestion_reference_starts_z3())
        * (
            float(
                np.maximum(_smooth_approval_delay_z3_1(), learning_reference_capacity())
            )
            / float(
                np.maximum(
                    initial_operating_capacity_z3(), learning_reference_capacity()
                )
            )
        )
        ** (float(np.log(1 - learning_effect_on_approval_delay())) / float(np.log(2)))
    )


_smooth_approval_delay_z3 = Smooth(
    lambda: construction_starts_z3(),
    lambda: congestion_averaging_time(),
    lambda: congestion_reference_starts_z3(),
    lambda: 1,
    "_smooth_approval_delay_z3",
)

_smooth_approval_delay_z3_1 = Smooth(
    lambda: operating_capacity_z3(),
    lambda: learning_smoothing_time(),
    lambda: initial_operating_capacity_z3(),
    lambda: 1,
    "_smooth_approval_delay_z3_1",
)


@component.add(
    name="Approval delay Z4",
    units="Year",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "base_approval_delay_z4": 1,
        "congestion_reference_starts_z4": 1,
        "_smooth_approval_delay_z4": 1,
        "learning_effect_on_approval_delay": 1,
        "learning_reference_capacity": 2,
        "initial_operating_capacity_z4": 1,
        "_smooth_approval_delay_z4_1": 1,
    },
    other_deps={
        "_smooth_approval_delay_z4": {
            "initial": {"congestion_reference_starts_z4": 1},
            "step": {"construction_starts_z4": 1, "congestion_averaging_time": 1},
        },
        "_smooth_approval_delay_z4_1": {
            "initial": {"initial_operating_capacity_z4": 1},
            "step": {"operating_capacity_z4": 1, "learning_smoothing_time": 1},
        },
    },
)
def approval_delay_z4():
    """
    Central Gujarat. Rises with recent construction starts (congestion), falls as capacity builds up (learning, loop R5).
    """
    return (
        base_approval_delay_z4()
        * (0.5 + 0.5 * _smooth_approval_delay_z4() / congestion_reference_starts_z4())
        * (
            float(
                np.maximum(_smooth_approval_delay_z4_1(), learning_reference_capacity())
            )
            / float(
                np.maximum(
                    initial_operating_capacity_z4(), learning_reference_capacity()
                )
            )
        )
        ** (float(np.log(1 - learning_effect_on_approval_delay())) / float(np.log(2)))
    )


_smooth_approval_delay_z4 = Smooth(
    lambda: construction_starts_z4(),
    lambda: congestion_averaging_time(),
    lambda: congestion_reference_starts_z4(),
    lambda: 1,
    "_smooth_approval_delay_z4",
)

_smooth_approval_delay_z4_1 = Smooth(
    lambda: operating_capacity_z4(),
    lambda: learning_smoothing_time(),
    lambda: initial_operating_capacity_z4(),
    lambda: 1,
    "_smooth_approval_delay_z4_1",
)


@component.add(
    name="Approval delay Z5",
    units="Year",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "base_approval_delay_z5": 1,
        "_smooth_approval_delay_z5": 1,
        "congestion_reference_starts_z5": 1,
        "learning_effect_on_approval_delay": 1,
        "learning_reference_capacity": 2,
        "_smooth_approval_delay_z5_1": 1,
        "initial_operating_capacity_z5": 1,
    },
    other_deps={
        "_smooth_approval_delay_z5": {
            "initial": {"congestion_reference_starts_z5": 1},
            "step": {"construction_starts_z5": 1, "congestion_averaging_time": 1},
        },
        "_smooth_approval_delay_z5_1": {
            "initial": {"initial_operating_capacity_z5": 1},
            "step": {"operating_capacity_z5": 1, "learning_smoothing_time": 1},
        },
    },
)
def approval_delay_z5():
    """
    South Gujarat. Rises with recent construction starts (congestion), falls as capacity builds up (learning, loop R5).
    """
    return (
        base_approval_delay_z5()
        * (0.5 + 0.5 * _smooth_approval_delay_z5() / congestion_reference_starts_z5())
        * (
            float(
                np.maximum(_smooth_approval_delay_z5_1(), learning_reference_capacity())
            )
            / float(
                np.maximum(
                    initial_operating_capacity_z5(), learning_reference_capacity()
                )
            )
        )
        ** (float(np.log(1 - learning_effect_on_approval_delay())) / float(np.log(2)))
    )


_smooth_approval_delay_z5 = Smooth(
    lambda: construction_starts_z5(),
    lambda: congestion_averaging_time(),
    lambda: congestion_reference_starts_z5(),
    lambda: 1,
    "_smooth_approval_delay_z5",
)

_smooth_approval_delay_z5_1 = Smooth(
    lambda: operating_capacity_z5(),
    lambda: learning_smoothing_time(),
    lambda: initial_operating_capacity_z5(),
    lambda: 1,
    "_smooth_approval_delay_z5_1",
)


@component.add(
    name="Construction starts Z1",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "announced_pipeline_z1": 1,
        "approval_delay_z1": 1,
        "infrastructure_margin_z1": 1,
    },
)
def construction_starts_z1():
    """
    Kutch. Flow. Infrastructure margin (0 to 1) holds projects back when grid, water or land run short.
    """
    return announced_pipeline_z1() / approval_delay_z1() * infrastructure_margin_z1()


@component.add(
    name="Construction starts Z2",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "announced_pipeline_z2": 1,
        "approval_delay_z2": 1,
        "infrastructure_margin_z2": 1,
    },
)
def construction_starts_z2():
    """
    North Gujarat and Ahmedabad. Flow. Infrastructure margin (0 to 1) holds projects back when grid, water or land run short.
    """
    return announced_pipeline_z2() / approval_delay_z2() * infrastructure_margin_z2()


@component.add(
    name="Construction starts Z3",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "announced_pipeline_z3": 1,
        "approval_delay_z3": 1,
        "infrastructure_margin_z3": 1,
    },
)
def construction_starts_z3():
    """
    Saurashtra. Flow. Infrastructure margin (0 to 1) holds projects back when grid, water or land run short.
    """
    return announced_pipeline_z3() / approval_delay_z3() * infrastructure_margin_z3()


@component.add(
    name="Construction starts Z4",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "announced_pipeline_z4": 1,
        "approval_delay_z4": 1,
        "infrastructure_margin_z4": 1,
    },
)
def construction_starts_z4():
    """
    Central Gujarat. Flow. Infrastructure margin (0 to 1) holds projects back when grid, water or land run short.
    """
    return announced_pipeline_z4() / approval_delay_z4() * infrastructure_margin_z4()


@component.add(
    name="Construction starts Z5",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "announced_pipeline_z5": 1,
        "approval_delay_z5": 1,
        "infrastructure_margin_z5": 1,
    },
)
def construction_starts_z5():
    """
    South Gujarat. Flow. Infrastructure margin (0 to 1) holds projects back when grid, water or land run short.
    """
    return announced_pipeline_z5() / approval_delay_z5() * infrastructure_margin_z5()


@component.add(
    name="Under construction capacity Z1",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_under_construction_capacity_z1": 1},
    other_deps={
        "_integ_under_construction_capacity_z1": {
            "initial": {"initial_under_construction_capacity_z1": 1},
            "step": {"construction_starts_z1": 1, "commissioning_z1": 1},
        }
    },
)
def under_construction_capacity_z1():
    """
    Kutch. Stock.
    """
    return _integ_under_construction_capacity_z1()


_integ_under_construction_capacity_z1 = Integ(
    lambda: construction_starts_z1() - commissioning_z1(),
    lambda: initial_under_construction_capacity_z1(),
    "_integ_under_construction_capacity_z1",
)


@component.add(
    name="Under construction capacity Z2",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_under_construction_capacity_z2": 1},
    other_deps={
        "_integ_under_construction_capacity_z2": {
            "initial": {"initial_under_construction_capacity_z2": 1},
            "step": {"construction_starts_z2": 1, "commissioning_z2": 1},
        }
    },
)
def under_construction_capacity_z2():
    """
    North Gujarat and Ahmedabad. Stock.
    """
    return _integ_under_construction_capacity_z2()


_integ_under_construction_capacity_z2 = Integ(
    lambda: construction_starts_z2() - commissioning_z2(),
    lambda: initial_under_construction_capacity_z2(),
    "_integ_under_construction_capacity_z2",
)


@component.add(
    name="Under construction capacity Z3",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_under_construction_capacity_z3": 1},
    other_deps={
        "_integ_under_construction_capacity_z3": {
            "initial": {"initial_under_construction_capacity_z3": 1},
            "step": {"construction_starts_z3": 1, "commissioning_z3": 1},
        }
    },
)
def under_construction_capacity_z3():
    """
    Saurashtra. Stock.
    """
    return _integ_under_construction_capacity_z3()


_integ_under_construction_capacity_z3 = Integ(
    lambda: construction_starts_z3() - commissioning_z3(),
    lambda: initial_under_construction_capacity_z3(),
    "_integ_under_construction_capacity_z3",
)


@component.add(
    name="Under construction capacity Z4",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_under_construction_capacity_z4": 1},
    other_deps={
        "_integ_under_construction_capacity_z4": {
            "initial": {"initial_under_construction_capacity_z4": 1},
            "step": {"construction_starts_z4": 1, "commissioning_z4": 1},
        }
    },
)
def under_construction_capacity_z4():
    """
    Central Gujarat. Stock.
    """
    return _integ_under_construction_capacity_z4()


_integ_under_construction_capacity_z4 = Integ(
    lambda: construction_starts_z4() - commissioning_z4(),
    lambda: initial_under_construction_capacity_z4(),
    "_integ_under_construction_capacity_z4",
)


@component.add(
    name="Under construction capacity Z5",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_under_construction_capacity_z5": 1},
    other_deps={
        "_integ_under_construction_capacity_z5": {
            "initial": {"initial_under_construction_capacity_z5": 1},
            "step": {"construction_starts_z5": 1, "commissioning_z5": 1},
        }
    },
)
def under_construction_capacity_z5():
    """
    South Gujarat. Stock.
    """
    return _integ_under_construction_capacity_z5()


_integ_under_construction_capacity_z5 = Integ(
    lambda: construction_starts_z5() - commissioning_z5(),
    lambda: initial_under_construction_capacity_z5(),
    "_integ_under_construction_capacity_z5",
)


@component.add(
    name="Commissioning Z1",
    units="MW/Year",
    comp_type="Stateful",
    comp_subtype="Delay",
    depends_on={"_delay_commissioning_z1": 1},
    other_deps={
        "_delay_commissioning_z1": {
            "initial": {
                "initial_under_construction_capacity_z1": 1,
                "construction_time": 2,
                "equipment_lead_time": 2,
            },
            "step": {
                "construction_starts_z1": 1,
                "construction_time": 1,
                "equipment_lead_time": 1,
            },
        }
    },
)
def commissioning_z1():
    """
    Kutch. Third-order delay; its internal content always equals Under construction capacity.
    """
    return _delay_commissioning_z1()


_delay_commissioning_z1 = Delay(
    lambda: construction_starts_z1(),
    lambda: construction_time() + equipment_lead_time(),
    lambda: initial_under_construction_capacity_z1()
    / (construction_time() + equipment_lead_time()),
    lambda: 3,
    time_step,
    "_delay_commissioning_z1",
)


@component.add(
    name="Commissioning Z2",
    units="MW/Year",
    comp_type="Stateful",
    comp_subtype="Delay",
    depends_on={"_delay_commissioning_z2": 1},
    other_deps={
        "_delay_commissioning_z2": {
            "initial": {
                "initial_under_construction_capacity_z2": 1,
                "construction_time": 2,
                "equipment_lead_time": 2,
            },
            "step": {
                "construction_starts_z2": 1,
                "construction_time": 1,
                "equipment_lead_time": 1,
            },
        }
    },
)
def commissioning_z2():
    """
    North Gujarat and Ahmedabad. Third-order delay; its internal content always equals Under construction capacity.
    """
    return _delay_commissioning_z2()


_delay_commissioning_z2 = Delay(
    lambda: construction_starts_z2(),
    lambda: construction_time() + equipment_lead_time(),
    lambda: initial_under_construction_capacity_z2()
    / (construction_time() + equipment_lead_time()),
    lambda: 3,
    time_step,
    "_delay_commissioning_z2",
)


@component.add(
    name="Commissioning Z3",
    units="MW/Year",
    comp_type="Stateful",
    comp_subtype="Delay",
    depends_on={"_delay_commissioning_z3": 1},
    other_deps={
        "_delay_commissioning_z3": {
            "initial": {
                "initial_under_construction_capacity_z3": 1,
                "construction_time": 2,
                "equipment_lead_time": 2,
            },
            "step": {
                "construction_starts_z3": 1,
                "construction_time": 1,
                "equipment_lead_time": 1,
            },
        }
    },
)
def commissioning_z3():
    """
    Saurashtra. Third-order delay; its internal content always equals Under construction capacity.
    """
    return _delay_commissioning_z3()


_delay_commissioning_z3 = Delay(
    lambda: construction_starts_z3(),
    lambda: construction_time() + equipment_lead_time(),
    lambda: initial_under_construction_capacity_z3()
    / (construction_time() + equipment_lead_time()),
    lambda: 3,
    time_step,
    "_delay_commissioning_z3",
)


@component.add(
    name="Commissioning Z4",
    units="MW/Year",
    comp_type="Stateful",
    comp_subtype="Delay",
    depends_on={"_delay_commissioning_z4": 1},
    other_deps={
        "_delay_commissioning_z4": {
            "initial": {
                "initial_under_construction_capacity_z4": 1,
                "construction_time": 2,
                "equipment_lead_time": 2,
            },
            "step": {
                "construction_starts_z4": 1,
                "construction_time": 1,
                "equipment_lead_time": 1,
            },
        }
    },
)
def commissioning_z4():
    """
    Central Gujarat. Third-order delay; its internal content always equals Under construction capacity.
    """
    return _delay_commissioning_z4()


_delay_commissioning_z4 = Delay(
    lambda: construction_starts_z4(),
    lambda: construction_time() + equipment_lead_time(),
    lambda: initial_under_construction_capacity_z4()
    / (construction_time() + equipment_lead_time()),
    lambda: 3,
    time_step,
    "_delay_commissioning_z4",
)


@component.add(
    name="Commissioning Z5",
    units="MW/Year",
    comp_type="Stateful",
    comp_subtype="Delay",
    depends_on={"_delay_commissioning_z5": 1},
    other_deps={
        "_delay_commissioning_z5": {
            "initial": {
                "initial_under_construction_capacity_z5": 1,
                "construction_time": 2,
                "equipment_lead_time": 2,
            },
            "step": {
                "construction_starts_z5": 1,
                "construction_time": 1,
                "equipment_lead_time": 1,
            },
        }
    },
)
def commissioning_z5():
    """
    South Gujarat. Third-order delay; its internal content always equals Under construction capacity.
    """
    return _delay_commissioning_z5()


_delay_commissioning_z5 = Delay(
    lambda: construction_starts_z5(),
    lambda: construction_time() + equipment_lead_time(),
    lambda: initial_under_construction_capacity_z5()
    / (construction_time() + equipment_lead_time()),
    lambda: 3,
    time_step,
    "_delay_commissioning_z5",
)


@component.add(
    name="Operating capacity Z1",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_operating_capacity_z1": 1},
    other_deps={
        "_integ_operating_capacity_z1": {
            "initial": {"initial_operating_capacity_z1": 1},
            "step": {"commissioning_z1": 1, "retirement_and_refresh_z1": 1},
        }
    },
)
def operating_capacity_z1():
    """
    Kutch. Stock.
    """
    return _integ_operating_capacity_z1()


_integ_operating_capacity_z1 = Integ(
    lambda: commissioning_z1() - retirement_and_refresh_z1(),
    lambda: initial_operating_capacity_z1(),
    "_integ_operating_capacity_z1",
)


@component.add(
    name="Operating capacity Z2",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_operating_capacity_z2": 1},
    other_deps={
        "_integ_operating_capacity_z2": {
            "initial": {"initial_operating_capacity_z2": 1},
            "step": {"commissioning_z2": 1, "retirement_and_refresh_z2": 1},
        }
    },
)
def operating_capacity_z2():
    """
    North Gujarat and Ahmedabad. Stock.
    """
    return _integ_operating_capacity_z2()


_integ_operating_capacity_z2 = Integ(
    lambda: commissioning_z2() - retirement_and_refresh_z2(),
    lambda: initial_operating_capacity_z2(),
    "_integ_operating_capacity_z2",
)


@component.add(
    name="Operating capacity Z3",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_operating_capacity_z3": 1},
    other_deps={
        "_integ_operating_capacity_z3": {
            "initial": {"initial_operating_capacity_z3": 1},
            "step": {"commissioning_z3": 1, "retirement_and_refresh_z3": 1},
        }
    },
)
def operating_capacity_z3():
    """
    Saurashtra. Stock.
    """
    return _integ_operating_capacity_z3()


_integ_operating_capacity_z3 = Integ(
    lambda: commissioning_z3() - retirement_and_refresh_z3(),
    lambda: initial_operating_capacity_z3(),
    "_integ_operating_capacity_z3",
)


@component.add(
    name="Operating capacity Z4",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_operating_capacity_z4": 1},
    other_deps={
        "_integ_operating_capacity_z4": {
            "initial": {"initial_operating_capacity_z4": 1},
            "step": {"commissioning_z4": 1, "retirement_and_refresh_z4": 1},
        }
    },
)
def operating_capacity_z4():
    """
    Central Gujarat. Stock.
    """
    return _integ_operating_capacity_z4()


_integ_operating_capacity_z4 = Integ(
    lambda: commissioning_z4() - retirement_and_refresh_z4(),
    lambda: initial_operating_capacity_z4(),
    "_integ_operating_capacity_z4",
)


@component.add(
    name="Operating capacity Z5",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_operating_capacity_z5": 1},
    other_deps={
        "_integ_operating_capacity_z5": {
            "initial": {"initial_operating_capacity_z5": 1},
            "step": {"commissioning_z5": 1, "retirement_and_refresh_z5": 1},
        }
    },
)
def operating_capacity_z5():
    """
    South Gujarat. Stock.
    """
    return _integ_operating_capacity_z5()


_integ_operating_capacity_z5 = Integ(
    lambda: commissioning_z5() - retirement_and_refresh_z5(),
    lambda: initial_operating_capacity_z5(),
    "_integ_operating_capacity_z5",
)


@component.add(
    name="Retirement and refresh Z1",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"operating_capacity_z1": 1, "asset_life": 1},
)
def retirement_and_refresh_z1():
    """
    Kutch. Flow.
    """
    return operating_capacity_z1() / asset_life()


@component.add(
    name="Retirement and refresh Z2",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"operating_capacity_z2": 1, "asset_life": 1},
)
def retirement_and_refresh_z2():
    """
    North Gujarat and Ahmedabad. Flow.
    """
    return operating_capacity_z2() / asset_life()


@component.add(
    name="Retirement and refresh Z3",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"operating_capacity_z3": 1, "asset_life": 1},
)
def retirement_and_refresh_z3():
    """
    Saurashtra. Flow.
    """
    return operating_capacity_z3() / asset_life()


@component.add(
    name="Retirement and refresh Z4",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"operating_capacity_z4": 1, "asset_life": 1},
)
def retirement_and_refresh_z4():
    """
    Central Gujarat. Flow.
    """
    return operating_capacity_z4() / asset_life()


@component.add(
    name="Retirement and refresh Z5",
    units="MW/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"operating_capacity_z5": 1, "asset_life": 1},
)
def retirement_and_refresh_z5():
    """
    South Gujarat. Flow.
    """
    return operating_capacity_z5() / asset_life()


@component.add(
    name="Gujarat operating capacity",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z1": 1,
        "operating_capacity_z2": 1,
        "operating_capacity_z3": 1,
        "operating_capacity_z4": 1,
        "operating_capacity_z5": 1,
    },
)
def gujarat_operating_capacity():
    """
    KPI.
    """
    return (
        operating_capacity_z1()
        + operating_capacity_z2()
        + operating_capacity_z3()
        + operating_capacity_z4()
        + operating_capacity_z5()
    )


@component.add(
    name="Zone share of capacity Z1",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"operating_capacity_z1": 1, "gujarat_operating_capacity": 1},
)
def zone_share_of_capacity_z1():
    """
    Kutch. KPI (new).
    """
    return xidz(operating_capacity_z1(), gujarat_operating_capacity(), 0)


@component.add(
    name="Zone share of capacity Z2",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"operating_capacity_z2": 1, "gujarat_operating_capacity": 1},
)
def zone_share_of_capacity_z2():
    """
    North Gujarat and Ahmedabad. KPI (new).
    """
    return xidz(operating_capacity_z2(), gujarat_operating_capacity(), 0)


@component.add(
    name="Zone share of capacity Z3",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"operating_capacity_z3": 1, "gujarat_operating_capacity": 1},
)
def zone_share_of_capacity_z3():
    """
    Saurashtra. KPI (new).
    """
    return xidz(operating_capacity_z3(), gujarat_operating_capacity(), 0)


@component.add(
    name="Zone share of capacity Z4",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"operating_capacity_z4": 1, "gujarat_operating_capacity": 1},
)
def zone_share_of_capacity_z4():
    """
    Central Gujarat. KPI (new).
    """
    return xidz(operating_capacity_z4(), gujarat_operating_capacity(), 0)


@component.add(
    name="Zone share of capacity Z5",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"operating_capacity_z5": 1, "gujarat_operating_capacity": 1},
)
def zone_share_of_capacity_z5():
    """
    South Gujarat. KPI (new).
    """
    return xidz(operating_capacity_z5(), gujarat_operating_capacity(), 0)


@component.add(
    name="Chip and hardware availability",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"base_chip_availability": 1},
)
def chip_and_hardware_availability():
    """
    Outside driver (index, 1 = no shortage).
    """
    return base_chip_availability()


@component.add(
    name="Equipment lead time",
    units="Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"base_equipment_lead_time": 1},
)
def equipment_lead_time():
    """
    Outside driver.
    """
    return base_equipment_lead_time()


@component.add(
    name="IT hardware cost",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"it_hardware_cost_decline": 1, "time": 1, "initial_time": 1},
)
def it_hardware_cost():
    """
    Index, 1 in 2026.
    """
    return float(np.exp(-it_hardware_cost_decline() * (time() - initial_time())))


@component.add(
    name="AI share of load Z1",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"ai_share_2026": 1, "time": 1, "initial_time": 1, "ai_share_growth": 1},
)
def ai_share_of_load_z1():
    """
    Kutch. Outside driver. Already follows Wood Mackenzie (55 per cent AI-dedicated by 2030), so S4 does not change it.
    """
    return float(
        np.minimum(0.8, ai_share_2026() + ai_share_growth() * (time() - initial_time()))
    )


@component.add(
    name="AI share of load Z2",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"ai_share_2026": 1, "time": 1, "initial_time": 1, "ai_share_growth": 1},
)
def ai_share_of_load_z2():
    """
    North Gujarat and Ahmedabad. Outside driver. Already follows Wood Mackenzie (55 per cent AI-dedicated by 2030), so S4 does not change it.
    """
    return float(
        np.minimum(0.8, ai_share_2026() + ai_share_growth() * (time() - initial_time()))
    )


@component.add(
    name="AI share of load Z3",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"ai_share_2026": 1, "time": 1, "initial_time": 1, "ai_share_growth": 1},
)
def ai_share_of_load_z3():
    """
    Saurashtra. Outside driver. Already follows Wood Mackenzie (55 per cent AI-dedicated by 2030), so S4 does not change it.
    """
    return float(
        np.minimum(0.8, ai_share_2026() + ai_share_growth() * (time() - initial_time()))
    )


@component.add(
    name="AI share of load Z4",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"ai_share_2026": 1, "time": 1, "initial_time": 1, "ai_share_growth": 1},
)
def ai_share_of_load_z4():
    """
    Central Gujarat. Outside driver. Already follows Wood Mackenzie (55 per cent AI-dedicated by 2030), so S4 does not change it.
    """
    return float(
        np.minimum(0.8, ai_share_2026() + ai_share_growth() * (time() - initial_time()))
    )


@component.add(
    name="AI share of load Z5",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"ai_share_2026": 1, "time": 1, "initial_time": 1, "ai_share_growth": 1},
)
def ai_share_of_load_z5():
    """
    South Gujarat. Outside driver. Already follows Wood Mackenzie (55 per cent AI-dedicated by 2030), so S4 does not change it.
    """
    return float(
        np.minimum(0.8, ai_share_2026() + ai_share_growth() * (time() - initial_time()))
    )


@component.add(
    name="Utilisation of built capacity Z1",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "_smooth_utilisation_of_built_capacity_z1": 1,
        "operating_capacity_z1": 1,
        "chip_and_hardware_availability": 1,
    },
    other_deps={
        "_smooth_utilisation_of_built_capacity_z1": {
            "initial": {
                "chip_and_hardware_availability": 1,
                "initial_operating_capacity_z1": 1,
            },
            "step": {
                "chip_and_hardware_availability": 1,
                "operating_capacity_z1": 1,
                "hardware_delivery_lag": 1,
            },
        }
    },
)
def utilisation_of_built_capacity_z1():
    """
    Kutch. hardware-supported capacity = chip availability x operating capacity delayed by the hardware delivery lag.
    """
    return float(
        np.minimum(
            1,
            xidz(
                _smooth_utilisation_of_built_capacity_z1(),
                operating_capacity_z1(),
                chip_and_hardware_availability(),
            ),
        )
    )


_smooth_utilisation_of_built_capacity_z1 = Smooth(
    lambda: chip_and_hardware_availability() * operating_capacity_z1(),
    lambda: hardware_delivery_lag(),
    lambda: chip_and_hardware_availability() * initial_operating_capacity_z1(),
    lambda: 1,
    "_smooth_utilisation_of_built_capacity_z1",
)


@component.add(
    name="Utilisation of built capacity Z2",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "_smooth_utilisation_of_built_capacity_z2": 1,
        "operating_capacity_z2": 1,
        "chip_and_hardware_availability": 1,
    },
    other_deps={
        "_smooth_utilisation_of_built_capacity_z2": {
            "initial": {
                "chip_and_hardware_availability": 1,
                "initial_operating_capacity_z2": 1,
            },
            "step": {
                "chip_and_hardware_availability": 1,
                "operating_capacity_z2": 1,
                "hardware_delivery_lag": 1,
            },
        }
    },
)
def utilisation_of_built_capacity_z2():
    """
    North Gujarat and Ahmedabad. hardware-supported capacity = chip availability x operating capacity delayed by the hardware delivery lag.
    """
    return float(
        np.minimum(
            1,
            xidz(
                _smooth_utilisation_of_built_capacity_z2(),
                operating_capacity_z2(),
                chip_and_hardware_availability(),
            ),
        )
    )


_smooth_utilisation_of_built_capacity_z2 = Smooth(
    lambda: chip_and_hardware_availability() * operating_capacity_z2(),
    lambda: hardware_delivery_lag(),
    lambda: chip_and_hardware_availability() * initial_operating_capacity_z2(),
    lambda: 1,
    "_smooth_utilisation_of_built_capacity_z2",
)


@component.add(
    name="Utilisation of built capacity Z3",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "_smooth_utilisation_of_built_capacity_z3": 1,
        "operating_capacity_z3": 1,
        "chip_and_hardware_availability": 1,
    },
    other_deps={
        "_smooth_utilisation_of_built_capacity_z3": {
            "initial": {
                "chip_and_hardware_availability": 1,
                "initial_operating_capacity_z3": 1,
            },
            "step": {
                "chip_and_hardware_availability": 1,
                "operating_capacity_z3": 1,
                "hardware_delivery_lag": 1,
            },
        }
    },
)
def utilisation_of_built_capacity_z3():
    """
    Saurashtra. hardware-supported capacity = chip availability x operating capacity delayed by the hardware delivery lag.
    """
    return float(
        np.minimum(
            1,
            xidz(
                _smooth_utilisation_of_built_capacity_z3(),
                operating_capacity_z3(),
                chip_and_hardware_availability(),
            ),
        )
    )


_smooth_utilisation_of_built_capacity_z3 = Smooth(
    lambda: chip_and_hardware_availability() * operating_capacity_z3(),
    lambda: hardware_delivery_lag(),
    lambda: chip_and_hardware_availability() * initial_operating_capacity_z3(),
    lambda: 1,
    "_smooth_utilisation_of_built_capacity_z3",
)


@component.add(
    name="Utilisation of built capacity Z4",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "_smooth_utilisation_of_built_capacity_z4": 1,
        "operating_capacity_z4": 1,
        "chip_and_hardware_availability": 1,
    },
    other_deps={
        "_smooth_utilisation_of_built_capacity_z4": {
            "initial": {
                "chip_and_hardware_availability": 1,
                "initial_operating_capacity_z4": 1,
            },
            "step": {
                "chip_and_hardware_availability": 1,
                "operating_capacity_z4": 1,
                "hardware_delivery_lag": 1,
            },
        }
    },
)
def utilisation_of_built_capacity_z4():
    """
    Central Gujarat. hardware-supported capacity = chip availability x operating capacity delayed by the hardware delivery lag.
    """
    return float(
        np.minimum(
            1,
            xidz(
                _smooth_utilisation_of_built_capacity_z4(),
                operating_capacity_z4(),
                chip_and_hardware_availability(),
            ),
        )
    )


_smooth_utilisation_of_built_capacity_z4 = Smooth(
    lambda: chip_and_hardware_availability() * operating_capacity_z4(),
    lambda: hardware_delivery_lag(),
    lambda: chip_and_hardware_availability() * initial_operating_capacity_z4(),
    lambda: 1,
    "_smooth_utilisation_of_built_capacity_z4",
)


@component.add(
    name="Utilisation of built capacity Z5",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "_smooth_utilisation_of_built_capacity_z5": 1,
        "operating_capacity_z5": 1,
        "chip_and_hardware_availability": 1,
    },
    other_deps={
        "_smooth_utilisation_of_built_capacity_z5": {
            "initial": {
                "chip_and_hardware_availability": 1,
                "initial_operating_capacity_z5": 1,
            },
            "step": {
                "chip_and_hardware_availability": 1,
                "operating_capacity_z5": 1,
                "hardware_delivery_lag": 1,
            },
        }
    },
)
def utilisation_of_built_capacity_z5():
    """
    South Gujarat. hardware-supported capacity = chip availability x operating capacity delayed by the hardware delivery lag.
    """
    return float(
        np.minimum(
            1,
            xidz(
                _smooth_utilisation_of_built_capacity_z5(),
                operating_capacity_z5(),
                chip_and_hardware_availability(),
            ),
        )
    )


_smooth_utilisation_of_built_capacity_z5 = Smooth(
    lambda: chip_and_hardware_availability() * operating_capacity_z5(),
    lambda: hardware_delivery_lag(),
    lambda: chip_and_hardware_availability() * initial_operating_capacity_z5(),
    lambda: 1,
    "_smooth_utilisation_of_built_capacity_z5",
)


@component.add(
    name="Skilled workforce Z1",
    units="persons",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_skilled_workforce_z1": 1},
    other_deps={
        "_smooth_skilled_workforce_z1": {
            "initial": {"workers_per_mw": 1, "initial_operating_capacity_z1": 1},
            "step": {
                "workers_per_mw": 1,
                "operating_capacity_z1": 1,
                "skills_formation_time": 1,
            },
        }
    },
)
def skilled_workforce_z1():
    """
    Kutch. Smoothed index (decision 5).
    """
    return _smooth_skilled_workforce_z1()


_smooth_skilled_workforce_z1 = Smooth(
    lambda: workers_per_mw() * operating_capacity_z1(),
    lambda: skills_formation_time(),
    lambda: workers_per_mw() * initial_operating_capacity_z1(),
    lambda: 1,
    "_smooth_skilled_workforce_z1",
)


@component.add(
    name="Skilled workforce Z2",
    units="persons",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_skilled_workforce_z2": 1},
    other_deps={
        "_smooth_skilled_workforce_z2": {
            "initial": {"workers_per_mw": 1, "initial_operating_capacity_z2": 1},
            "step": {
                "workers_per_mw": 1,
                "operating_capacity_z2": 1,
                "skills_formation_time": 1,
            },
        }
    },
)
def skilled_workforce_z2():
    """
    North Gujarat and Ahmedabad. Smoothed index (decision 5).
    """
    return _smooth_skilled_workforce_z2()


_smooth_skilled_workforce_z2 = Smooth(
    lambda: workers_per_mw() * operating_capacity_z2(),
    lambda: skills_formation_time(),
    lambda: workers_per_mw() * initial_operating_capacity_z2(),
    lambda: 1,
    "_smooth_skilled_workforce_z2",
)


@component.add(
    name="Skilled workforce Z3",
    units="persons",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_skilled_workforce_z3": 1},
    other_deps={
        "_smooth_skilled_workforce_z3": {
            "initial": {"workers_per_mw": 1, "initial_operating_capacity_z3": 1},
            "step": {
                "workers_per_mw": 1,
                "operating_capacity_z3": 1,
                "skills_formation_time": 1,
            },
        }
    },
)
def skilled_workforce_z3():
    """
    Saurashtra. Smoothed index (decision 5).
    """
    return _smooth_skilled_workforce_z3()


_smooth_skilled_workforce_z3 = Smooth(
    lambda: workers_per_mw() * operating_capacity_z3(),
    lambda: skills_formation_time(),
    lambda: workers_per_mw() * initial_operating_capacity_z3(),
    lambda: 1,
    "_smooth_skilled_workforce_z3",
)


@component.add(
    name="Skilled workforce Z4",
    units="persons",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_skilled_workforce_z4": 1},
    other_deps={
        "_smooth_skilled_workforce_z4": {
            "initial": {"workers_per_mw": 1, "initial_operating_capacity_z4": 1},
            "step": {
                "workers_per_mw": 1,
                "operating_capacity_z4": 1,
                "skills_formation_time": 1,
            },
        }
    },
)
def skilled_workforce_z4():
    """
    Central Gujarat. Smoothed index (decision 5).
    """
    return _smooth_skilled_workforce_z4()


_smooth_skilled_workforce_z4 = Smooth(
    lambda: workers_per_mw() * operating_capacity_z4(),
    lambda: skills_formation_time(),
    lambda: workers_per_mw() * initial_operating_capacity_z4(),
    lambda: 1,
    "_smooth_skilled_workforce_z4",
)


@component.add(
    name="Skilled workforce Z5",
    units="persons",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_skilled_workforce_z5": 1},
    other_deps={
        "_smooth_skilled_workforce_z5": {
            "initial": {"workers_per_mw": 1, "initial_operating_capacity_z5": 1},
            "step": {
                "workers_per_mw": 1,
                "operating_capacity_z5": 1,
                "skills_formation_time": 1,
            },
        }
    },
)
def skilled_workforce_z5():
    """
    South Gujarat. Smoothed index (decision 5).
    """
    return _smooth_skilled_workforce_z5()


_smooth_skilled_workforce_z5 = Smooth(
    lambda: workers_per_mw() * operating_capacity_z5(),
    lambda: skills_formation_time(),
    lambda: workers_per_mw() * initial_operating_capacity_z5(),
    lambda: 1,
    "_smooth_skilled_workforce_z5",
)


@component.add(
    name="Ecosystem maturity Z1",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_ecosystem_maturity_z1": 1},
    other_deps={
        "_smooth_ecosystem_maturity_z1": {
            "initial": {"initial_ecosystem_maturity_z1": 1},
            "step": {
                "workforce_weight": 2,
                "capacity_for_full_ecosystem_z1": 2,
                "operating_capacity_z1": 1,
                "workers_per_mw": 1,
                "skilled_workforce_z1": 1,
                "ecosystem_build_up_time": 1,
            },
        }
    },
)
def ecosystem_maturity_z1():
    """
    Kutch. Smoothed index, 0 to 1.
    """
    return _smooth_ecosystem_maturity_z1()


_smooth_ecosystem_maturity_z1 = Smooth(
    lambda: (1 - workforce_weight())
    * float(np.minimum(1, operating_capacity_z1() / capacity_for_full_ecosystem_z1()))
    + workforce_weight()
    * float(
        np.minimum(
            1,
            skilled_workforce_z1()
            / (workers_per_mw() * capacity_for_full_ecosystem_z1()),
        )
    ),
    lambda: ecosystem_build_up_time(),
    lambda: initial_ecosystem_maturity_z1(),
    lambda: 1,
    "_smooth_ecosystem_maturity_z1",
)


@component.add(
    name="Ecosystem maturity Z2",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_ecosystem_maturity_z2": 1},
    other_deps={
        "_smooth_ecosystem_maturity_z2": {
            "initial": {"initial_ecosystem_maturity_z2": 1},
            "step": {
                "workforce_weight": 2,
                "operating_capacity_z2": 1,
                "capacity_for_full_ecosystem_z2": 2,
                "workers_per_mw": 1,
                "skilled_workforce_z2": 1,
                "ecosystem_build_up_time": 1,
            },
        }
    },
)
def ecosystem_maturity_z2():
    """
    North Gujarat and Ahmedabad. Smoothed index, 0 to 1.
    """
    return _smooth_ecosystem_maturity_z2()


_smooth_ecosystem_maturity_z2 = Smooth(
    lambda: (1 - workforce_weight())
    * float(np.minimum(1, operating_capacity_z2() / capacity_for_full_ecosystem_z2()))
    + workforce_weight()
    * float(
        np.minimum(
            1,
            skilled_workforce_z2()
            / (workers_per_mw() * capacity_for_full_ecosystem_z2()),
        )
    ),
    lambda: ecosystem_build_up_time(),
    lambda: initial_ecosystem_maturity_z2(),
    lambda: 1,
    "_smooth_ecosystem_maturity_z2",
)


@component.add(
    name="Ecosystem maturity Z3",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_ecosystem_maturity_z3": 1},
    other_deps={
        "_smooth_ecosystem_maturity_z3": {
            "initial": {"initial_ecosystem_maturity_z3": 1},
            "step": {
                "workforce_weight": 2,
                "capacity_for_full_ecosystem_z3": 2,
                "operating_capacity_z3": 1,
                "workers_per_mw": 1,
                "skilled_workforce_z3": 1,
                "ecosystem_build_up_time": 1,
            },
        }
    },
)
def ecosystem_maturity_z3():
    """
    Saurashtra. Smoothed index, 0 to 1.
    """
    return _smooth_ecosystem_maturity_z3()


_smooth_ecosystem_maturity_z3 = Smooth(
    lambda: (1 - workforce_weight())
    * float(np.minimum(1, operating_capacity_z3() / capacity_for_full_ecosystem_z3()))
    + workforce_weight()
    * float(
        np.minimum(
            1,
            skilled_workforce_z3()
            / (workers_per_mw() * capacity_for_full_ecosystem_z3()),
        )
    ),
    lambda: ecosystem_build_up_time(),
    lambda: initial_ecosystem_maturity_z3(),
    lambda: 1,
    "_smooth_ecosystem_maturity_z3",
)


@component.add(
    name="Ecosystem maturity Z4",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_ecosystem_maturity_z4": 1},
    other_deps={
        "_smooth_ecosystem_maturity_z4": {
            "initial": {"initial_ecosystem_maturity_z4": 1},
            "step": {
                "workforce_weight": 2,
                "capacity_for_full_ecosystem_z4": 2,
                "operating_capacity_z4": 1,
                "skilled_workforce_z4": 1,
                "workers_per_mw": 1,
                "ecosystem_build_up_time": 1,
            },
        }
    },
)
def ecosystem_maturity_z4():
    """
    Central Gujarat. Smoothed index, 0 to 1.
    """
    return _smooth_ecosystem_maturity_z4()


_smooth_ecosystem_maturity_z4 = Smooth(
    lambda: (1 - workforce_weight())
    * float(np.minimum(1, operating_capacity_z4() / capacity_for_full_ecosystem_z4()))
    + workforce_weight()
    * float(
        np.minimum(
            1,
            skilled_workforce_z4()
            / (workers_per_mw() * capacity_for_full_ecosystem_z4()),
        )
    ),
    lambda: ecosystem_build_up_time(),
    lambda: initial_ecosystem_maturity_z4(),
    lambda: 1,
    "_smooth_ecosystem_maturity_z4",
)


@component.add(
    name="Ecosystem maturity Z5",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_ecosystem_maturity_z5": 1},
    other_deps={
        "_smooth_ecosystem_maturity_z5": {
            "initial": {"initial_ecosystem_maturity_z5": 1},
            "step": {
                "workforce_weight": 2,
                "operating_capacity_z5": 1,
                "capacity_for_full_ecosystem_z5": 2,
                "workers_per_mw": 1,
                "skilled_workforce_z5": 1,
                "ecosystem_build_up_time": 1,
            },
        }
    },
)
def ecosystem_maturity_z5():
    """
    South Gujarat. Smoothed index, 0 to 1.
    """
    return _smooth_ecosystem_maturity_z5()


_smooth_ecosystem_maturity_z5 = Smooth(
    lambda: (1 - workforce_weight())
    * float(np.minimum(1, operating_capacity_z5() / capacity_for_full_ecosystem_z5()))
    + workforce_weight()
    * float(
        np.minimum(
            1,
            skilled_workforce_z5()
            / (workers_per_mw() * capacity_for_full_ecosystem_z5()),
        )
    ),
    lambda: ecosystem_build_up_time(),
    lambda: initial_ecosystem_maturity_z5(),
    lambda: 1,
    "_smooth_ecosystem_maturity_z5",
)


@component.add(
    name="Solar capacity Z1",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_solar_z1": 1,
        "time": 2,
        "solar_additions_z1": 2,
        "initial_time": 1,
        "policy_start_year": 1,
        "renewable_additions_multiplier": 1,
        "renewable_push_zones_z1": 1,
        "final_time": 1,
    },
)
def solar_capacity_z1():
    """
    Kutch. Outside driver; S3 raises additions from the policy year in Kutch and Saurashtra.
    """
    return (
        initial_solar_z1()
        + solar_additions_z1() * (time() - initial_time())
        + ramp(
            __data["time"],
            solar_additions_z1()
            * (renewable_additions_multiplier() - 1)
            * renewable_push_zones_z1(),
            policy_start_year(),
            final_time(),
        )
    )


@component.add(
    name="Solar capacity Z2",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_solar_z2": 1,
        "time": 2,
        "initial_time": 1,
        "solar_additions_z2": 2,
        "policy_start_year": 1,
        "renewable_push_zones_z2": 1,
        "renewable_additions_multiplier": 1,
        "final_time": 1,
    },
)
def solar_capacity_z2():
    """
    North Gujarat and Ahmedabad. Outside driver; S3 raises additions from the policy year in Kutch and Saurashtra.
    """
    return (
        initial_solar_z2()
        + solar_additions_z2() * (time() - initial_time())
        + ramp(
            __data["time"],
            solar_additions_z2()
            * (renewable_additions_multiplier() - 1)
            * renewable_push_zones_z2(),
            policy_start_year(),
            final_time(),
        )
    )


@component.add(
    name="Solar capacity Z3",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_solar_z3": 1,
        "time": 2,
        "initial_time": 1,
        "solar_additions_z3": 2,
        "renewable_push_zones_z3": 1,
        "policy_start_year": 1,
        "renewable_additions_multiplier": 1,
        "final_time": 1,
    },
)
def solar_capacity_z3():
    """
    Saurashtra. Outside driver; S3 raises additions from the policy year in Kutch and Saurashtra.
    """
    return (
        initial_solar_z3()
        + solar_additions_z3() * (time() - initial_time())
        + ramp(
            __data["time"],
            solar_additions_z3()
            * (renewable_additions_multiplier() - 1)
            * renewable_push_zones_z3(),
            policy_start_year(),
            final_time(),
        )
    )


@component.add(
    name="Solar capacity Z4",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_solar_z4": 1,
        "time": 2,
        "initial_time": 1,
        "solar_additions_z4": 2,
        "policy_start_year": 1,
        "renewable_additions_multiplier": 1,
        "renewable_push_zones_z4": 1,
        "final_time": 1,
    },
)
def solar_capacity_z4():
    """
    Central Gujarat. Outside driver; S3 raises additions from the policy year in Kutch and Saurashtra.
    """
    return (
        initial_solar_z4()
        + solar_additions_z4() * (time() - initial_time())
        + ramp(
            __data["time"],
            solar_additions_z4()
            * (renewable_additions_multiplier() - 1)
            * renewable_push_zones_z4(),
            policy_start_year(),
            final_time(),
        )
    )


@component.add(
    name="Solar capacity Z5",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_solar_z5": 1,
        "time": 2,
        "initial_time": 1,
        "solar_additions_z5": 2,
        "policy_start_year": 1,
        "renewable_push_zones_z5": 1,
        "renewable_additions_multiplier": 1,
        "final_time": 1,
    },
)
def solar_capacity_z5():
    """
    South Gujarat. Outside driver; S3 raises additions from the policy year in Kutch and Saurashtra.
    """
    return (
        initial_solar_z5()
        + solar_additions_z5() * (time() - initial_time())
        + ramp(
            __data["time"],
            solar_additions_z5()
            * (renewable_additions_multiplier() - 1)
            * renewable_push_zones_z5(),
            policy_start_year(),
            final_time(),
        )
    )


@component.add(
    name="Wind capacity Z1",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_wind_z1": 1,
        "time": 2,
        "initial_time": 1,
        "wind_additions_z1": 2,
        "policy_start_year": 1,
        "renewable_additions_multiplier": 1,
        "renewable_push_zones_z1": 1,
        "final_time": 1,
    },
)
def wind_capacity_z1():
    """
    Kutch. Outside driver.
    """
    return (
        initial_wind_z1()
        + wind_additions_z1() * (time() - initial_time())
        + ramp(
            __data["time"],
            wind_additions_z1()
            * (renewable_additions_multiplier() - 1)
            * renewable_push_zones_z1(),
            policy_start_year(),
            final_time(),
        )
    )


@component.add(
    name="Wind capacity Z2",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_wind_z2": 1,
        "wind_additions_z2": 2,
        "time": 2,
        "initial_time": 1,
        "policy_start_year": 1,
        "renewable_push_zones_z2": 1,
        "renewable_additions_multiplier": 1,
        "final_time": 1,
    },
)
def wind_capacity_z2():
    """
    North Gujarat and Ahmedabad. Outside driver.
    """
    return (
        initial_wind_z2()
        + wind_additions_z2() * (time() - initial_time())
        + ramp(
            __data["time"],
            wind_additions_z2()
            * (renewable_additions_multiplier() - 1)
            * renewable_push_zones_z2(),
            policy_start_year(),
            final_time(),
        )
    )


@component.add(
    name="Wind capacity Z3",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_wind_z3": 1,
        "time": 2,
        "initial_time": 1,
        "wind_additions_z3": 2,
        "renewable_push_zones_z3": 1,
        "policy_start_year": 1,
        "renewable_additions_multiplier": 1,
        "final_time": 1,
    },
)
def wind_capacity_z3():
    """
    Saurashtra. Outside driver.
    """
    return (
        initial_wind_z3()
        + wind_additions_z3() * (time() - initial_time())
        + ramp(
            __data["time"],
            wind_additions_z3()
            * (renewable_additions_multiplier() - 1)
            * renewable_push_zones_z3(),
            policy_start_year(),
            final_time(),
        )
    )


@component.add(
    name="Wind capacity Z4",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_wind_z4": 1,
        "time": 2,
        "initial_time": 1,
        "wind_additions_z4": 2,
        "policy_start_year": 1,
        "renewable_additions_multiplier": 1,
        "renewable_push_zones_z4": 1,
        "final_time": 1,
    },
)
def wind_capacity_z4():
    """
    Central Gujarat. Outside driver.
    """
    return (
        initial_wind_z4()
        + wind_additions_z4() * (time() - initial_time())
        + ramp(
            __data["time"],
            wind_additions_z4()
            * (renewable_additions_multiplier() - 1)
            * renewable_push_zones_z4(),
            policy_start_year(),
            final_time(),
        )
    )


@component.add(
    name="Wind capacity Z5",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_wind_z5": 1,
        "wind_additions_z5": 2,
        "time": 2,
        "initial_time": 1,
        "policy_start_year": 1,
        "renewable_push_zones_z5": 1,
        "renewable_additions_multiplier": 1,
        "final_time": 1,
    },
)
def wind_capacity_z5():
    """
    South Gujarat. Outside driver.
    """
    return (
        initial_wind_z5()
        + wind_additions_z5() * (time() - initial_time())
        + ramp(
            __data["time"],
            wind_additions_z5()
            * (renewable_additions_multiplier() - 1)
            * renewable_push_zones_z5(),
            policy_start_year(),
            final_time(),
        )
    )


@component.add(
    name="Hydro capacity Z1",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_hydro_z1": 1,
        "time": 1,
        "initial_time": 1,
        "hydro_additions_z1": 1,
    },
)
def hydro_capacity_z1():
    """
    Kutch. Outside driver.
    """
    return initial_hydro_z1() + hydro_additions_z1() * (time() - initial_time())


@component.add(
    name="Hydro capacity Z2",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_hydro_z2": 1,
        "time": 1,
        "initial_time": 1,
        "hydro_additions_z2": 1,
    },
)
def hydro_capacity_z2():
    """
    North Gujarat and Ahmedabad. Outside driver.
    """
    return initial_hydro_z2() + hydro_additions_z2() * (time() - initial_time())


@component.add(
    name="Hydro capacity Z3",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_hydro_z3": 1,
        "time": 1,
        "initial_time": 1,
        "hydro_additions_z3": 1,
    },
)
def hydro_capacity_z3():
    """
    Saurashtra. Outside driver.
    """
    return initial_hydro_z3() + hydro_additions_z3() * (time() - initial_time())


@component.add(
    name="Hydro capacity Z4",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_hydro_z4": 1,
        "time": 1,
        "initial_time": 1,
        "hydro_additions_z4": 1,
    },
)
def hydro_capacity_z4():
    """
    Central Gujarat. Outside driver.
    """
    return initial_hydro_z4() + hydro_additions_z4() * (time() - initial_time())


@component.add(
    name="Hydro capacity Z5",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_hydro_z5": 1,
        "time": 1,
        "initial_time": 1,
        "hydro_additions_z5": 1,
    },
)
def hydro_capacity_z5():
    """
    South Gujarat. Outside driver.
    """
    return initial_hydro_z5() + hydro_additions_z5() * (time() - initial_time())


@component.add(
    name="Reliable renewable supply Z1",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "solar_capacity_z1": 1,
        "firm_factor_solar": 1,
        "firm_factor_wind": 1,
        "wind_capacity_z1": 1,
        "firm_factor_hydro": 1,
        "hydro_capacity_z1": 1,
    },
)
def reliable_renewable_supply_z1():
    """
    Kutch.
    """
    return (
        solar_capacity_z1() * firm_factor_solar()
        + wind_capacity_z1() * firm_factor_wind()
        + hydro_capacity_z1() * firm_factor_hydro()
    )


@component.add(
    name="Reliable renewable supply Z2",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "solar_capacity_z2": 1,
        "firm_factor_solar": 1,
        "firm_factor_wind": 1,
        "wind_capacity_z2": 1,
        "firm_factor_hydro": 1,
        "hydro_capacity_z2": 1,
    },
)
def reliable_renewable_supply_z2():
    """
    North Gujarat and Ahmedabad.
    """
    return (
        solar_capacity_z2() * firm_factor_solar()
        + wind_capacity_z2() * firm_factor_wind()
        + hydro_capacity_z2() * firm_factor_hydro()
    )


@component.add(
    name="Reliable renewable supply Z3",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "solar_capacity_z3": 1,
        "firm_factor_solar": 1,
        "firm_factor_wind": 1,
        "wind_capacity_z3": 1,
        "firm_factor_hydro": 1,
        "hydro_capacity_z3": 1,
    },
)
def reliable_renewable_supply_z3():
    """
    Saurashtra.
    """
    return (
        solar_capacity_z3() * firm_factor_solar()
        + wind_capacity_z3() * firm_factor_wind()
        + hydro_capacity_z3() * firm_factor_hydro()
    )


@component.add(
    name="Reliable renewable supply Z4",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "solar_capacity_z4": 1,
        "firm_factor_solar": 1,
        "wind_capacity_z4": 1,
        "firm_factor_wind": 1,
        "firm_factor_hydro": 1,
        "hydro_capacity_z4": 1,
    },
)
def reliable_renewable_supply_z4():
    """
    Central Gujarat.
    """
    return (
        solar_capacity_z4() * firm_factor_solar()
        + wind_capacity_z4() * firm_factor_wind()
        + hydro_capacity_z4() * firm_factor_hydro()
    )


@component.add(
    name="Reliable renewable supply Z5",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "solar_capacity_z5": 1,
        "firm_factor_solar": 1,
        "firm_factor_wind": 1,
        "wind_capacity_z5": 1,
        "hydro_capacity_z5": 1,
        "firm_factor_hydro": 1,
    },
)
def reliable_renewable_supply_z5():
    """
    South Gujarat.
    """
    return (
        solar_capacity_z5() * firm_factor_solar()
        + wind_capacity_z5() * firm_factor_wind()
        + hydro_capacity_z5() * firm_factor_hydro()
    )


@component.add(
    name="Competing electricity load Z1",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_competing_load_z1": 1,
        "time": 1,
        "initial_time": 1,
        "competing_load_growth": 1,
    },
)
def competing_electricity_load_z1():
    """
    Kutch. Outside driver.
    """
    return initial_competing_load_z1() * float(
        np.exp(competing_load_growth() * (time() - initial_time()))
    )


@component.add(
    name="Competing electricity load Z2",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_competing_load_z2": 1,
        "time": 1,
        "initial_time": 1,
        "competing_load_growth": 1,
    },
)
def competing_electricity_load_z2():
    """
    North Gujarat and Ahmedabad. Outside driver.
    """
    return initial_competing_load_z2() * float(
        np.exp(competing_load_growth() * (time() - initial_time()))
    )


@component.add(
    name="Competing electricity load Z3",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_competing_load_z3": 1,
        "time": 1,
        "initial_time": 1,
        "competing_load_growth": 1,
    },
)
def competing_electricity_load_z3():
    """
    Saurashtra. Outside driver.
    """
    return initial_competing_load_z3() * float(
        np.exp(competing_load_growth() * (time() - initial_time()))
    )


@component.add(
    name="Competing electricity load Z4",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_competing_load_z4": 1,
        "time": 1,
        "initial_time": 1,
        "competing_load_growth": 1,
    },
)
def competing_electricity_load_z4():
    """
    Central Gujarat. Outside driver.
    """
    return initial_competing_load_z4() * float(
        np.exp(competing_load_growth() * (time() - initial_time()))
    )


@component.add(
    name="Competing electricity load Z5",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "initial_competing_load_z5": 1,
        "time": 1,
        "initial_time": 1,
        "competing_load_growth": 1,
    },
)
def competing_electricity_load_z5():
    """
    South Gujarat. Outside driver.
    """
    return initial_competing_load_z5() * float(
        np.exp(competing_load_growth() * (time() - initial_time()))
    )


@component.add(
    name="Electricity demand Z1",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z1": 1,
        "utilisation_of_built_capacity_z1": 1,
        "power_per_mw": 1,
        "ai_power_uplift": 1,
        "ai_share_of_load_z1": 1,
        "dry_cooling_power_uplift": 1,
        "dry_cooling_share_z1": 1,
    },
)
def electricity_demand_z1():
    """
    Kutch.
    """
    return (
        operating_capacity_z1()
        * utilisation_of_built_capacity_z1()
        * power_per_mw()
        * (1 + ai_power_uplift() * ai_share_of_load_z1())
        * (1 + dry_cooling_power_uplift() * dry_cooling_share_z1())
    )


@component.add(
    name="Electricity demand Z2",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z2": 1,
        "utilisation_of_built_capacity_z2": 1,
        "power_per_mw": 1,
        "ai_power_uplift": 1,
        "ai_share_of_load_z2": 1,
        "dry_cooling_share_z2": 1,
        "dry_cooling_power_uplift": 1,
    },
)
def electricity_demand_z2():
    """
    North Gujarat and Ahmedabad.
    """
    return (
        operating_capacity_z2()
        * utilisation_of_built_capacity_z2()
        * power_per_mw()
        * (1 + ai_power_uplift() * ai_share_of_load_z2())
        * (1 + dry_cooling_power_uplift() * dry_cooling_share_z2())
    )


@component.add(
    name="Electricity demand Z3",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z3": 1,
        "utilisation_of_built_capacity_z3": 1,
        "power_per_mw": 1,
        "ai_power_uplift": 1,
        "ai_share_of_load_z3": 1,
        "dry_cooling_share_z3": 1,
        "dry_cooling_power_uplift": 1,
    },
)
def electricity_demand_z3():
    """
    Saurashtra.
    """
    return (
        operating_capacity_z3()
        * utilisation_of_built_capacity_z3()
        * power_per_mw()
        * (1 + ai_power_uplift() * ai_share_of_load_z3())
        * (1 + dry_cooling_power_uplift() * dry_cooling_share_z3())
    )


@component.add(
    name="Electricity demand Z4",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z4": 1,
        "utilisation_of_built_capacity_z4": 1,
        "power_per_mw": 1,
        "ai_power_uplift": 1,
        "ai_share_of_load_z4": 1,
        "dry_cooling_power_uplift": 1,
        "dry_cooling_share_z4": 1,
    },
)
def electricity_demand_z4():
    """
    Central Gujarat.
    """
    return (
        operating_capacity_z4()
        * utilisation_of_built_capacity_z4()
        * power_per_mw()
        * (1 + ai_power_uplift() * ai_share_of_load_z4())
        * (1 + dry_cooling_power_uplift() * dry_cooling_share_z4())
    )


@component.add(
    name="Electricity demand Z5",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z5": 1,
        "utilisation_of_built_capacity_z5": 1,
        "power_per_mw": 1,
        "ai_power_uplift": 1,
        "ai_share_of_load_z5": 1,
        "dry_cooling_power_uplift": 1,
        "dry_cooling_share_z5": 1,
    },
)
def electricity_demand_z5():
    """
    South Gujarat.
    """
    return (
        operating_capacity_z5()
        * utilisation_of_built_capacity_z5()
        * power_per_mw()
        * (1 + ai_power_uplift() * ai_share_of_load_z5())
        * (1 + dry_cooling_power_uplift() * dry_cooling_share_z5())
    )


@component.add(
    name="Grid headroom Z1",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "grid_capacity_z1": 1,
        "reliable_renewable_supply_z1": 1,
        "electricity_demand_z1": 1,
        "competing_electricity_load_z1": 1,
    },
)
def grid_headroom_z1():
    """
    Kutch. Margin, not a stock (decision 2).
    """
    return (
        grid_capacity_z1()
        + reliable_renewable_supply_z1()
        - electricity_demand_z1()
        - competing_electricity_load_z1()
    )


@component.add(
    name="Grid headroom Z2",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "grid_capacity_z2": 1,
        "reliable_renewable_supply_z2": 1,
        "electricity_demand_z2": 1,
        "competing_electricity_load_z2": 1,
    },
)
def grid_headroom_z2():
    """
    North Gujarat and Ahmedabad. Margin, not a stock (decision 2).
    """
    return (
        grid_capacity_z2()
        + reliable_renewable_supply_z2()
        - electricity_demand_z2()
        - competing_electricity_load_z2()
    )


@component.add(
    name="Grid headroom Z3",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "grid_capacity_z3": 1,
        "reliable_renewable_supply_z3": 1,
        "electricity_demand_z3": 1,
        "competing_electricity_load_z3": 1,
    },
)
def grid_headroom_z3():
    """
    Saurashtra. Margin, not a stock (decision 2).
    """
    return (
        grid_capacity_z3()
        + reliable_renewable_supply_z3()
        - electricity_demand_z3()
        - competing_electricity_load_z3()
    )


@component.add(
    name="Grid headroom Z4",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "grid_capacity_z4": 1,
        "reliable_renewable_supply_z4": 1,
        "electricity_demand_z4": 1,
        "competing_electricity_load_z4": 1,
    },
)
def grid_headroom_z4():
    """
    Central Gujarat. Margin, not a stock (decision 2).
    """
    return (
        grid_capacity_z4()
        + reliable_renewable_supply_z4()
        - electricity_demand_z4()
        - competing_electricity_load_z4()
    )


@component.add(
    name="Grid headroom Z5",
    units="MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "grid_capacity_z5": 1,
        "reliable_renewable_supply_z5": 1,
        "electricity_demand_z5": 1,
        "competing_electricity_load_z5": 1,
    },
)
def grid_headroom_z5():
    """
    South Gujarat. Margin, not a stock (decision 2).
    """
    return (
        grid_capacity_z5()
        + reliable_renewable_supply_z5()
        - electricity_demand_z5()
        - competing_electricity_load_z5()
    )


@component.add(
    name="Grid reliability Z1",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"headroom_fraction_z1": 1, "headroom_for_full_reliability": 1},
)
def grid_reliability_z1():
    """
    Kutch.
    """
    return float(
        np.minimum(
            1,
            float(
                np.maximum(0, headroom_fraction_z1() / headroom_for_full_reliability())
            ),
        )
    )


@component.add(
    name="Grid reliability Z2",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"headroom_fraction_z2": 1, "headroom_for_full_reliability": 1},
)
def grid_reliability_z2():
    """
    North Gujarat and Ahmedabad.
    """
    return float(
        np.minimum(
            1,
            float(
                np.maximum(0, headroom_fraction_z2() / headroom_for_full_reliability())
            ),
        )
    )


@component.add(
    name="Grid reliability Z3",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"headroom_fraction_z3": 1, "headroom_for_full_reliability": 1},
)
def grid_reliability_z3():
    """
    Saurashtra.
    """
    return float(
        np.minimum(
            1,
            float(
                np.maximum(0, headroom_fraction_z3() / headroom_for_full_reliability())
            ),
        )
    )


@component.add(
    name="Grid reliability Z4",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"headroom_fraction_z4": 1, "headroom_for_full_reliability": 1},
)
def grid_reliability_z4():
    """
    Central Gujarat.
    """
    return float(
        np.minimum(
            1,
            float(
                np.maximum(0, headroom_fraction_z4() / headroom_for_full_reliability())
            ),
        )
    )


@component.add(
    name="Grid reliability Z5",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"headroom_fraction_z5": 1, "headroom_for_full_reliability": 1},
)
def grid_reliability_z5():
    """
    South Gujarat.
    """
    return float(
        np.minimum(
            1,
            float(
                np.maximum(0, headroom_fraction_z5() / headroom_for_full_reliability())
            ),
        )
    )


@component.add(
    name="Grid investment Z1",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "fiscal_capacity": 1,
        "grid_spending_share": 1,
        "dedicated_grid_budget": 1,
        "grid_need_z2": 1,
        "grid_need_z4": 1,
        "grid_need_z5": 1,
        "grid_need_z3": 1,
        "grid_need_z1": 2,
    },
)
def grid_investment_z1():
    """
    Kutch. Sent to the zones whose headroom is below target. Two sources: a share of Fiscal capacity (flows out of that stock) and, in Grid-first, a fixed dedicated grid budget funded through the utility outside Fiscal capacity.
    """
    return (
        float(np.maximum(0, fiscal_capacity())) * grid_spending_share()
        + dedicated_grid_budget()
    ) * xidz(
        grid_need_z1(),
        grid_need_z1()
        + grid_need_z2()
        + grid_need_z3()
        + grid_need_z4()
        + grid_need_z5(),
        0.2,
    )


@component.add(
    name="Grid investment Z2",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "fiscal_capacity": 1,
        "grid_spending_share": 1,
        "dedicated_grid_budget": 1,
        "grid_need_z4": 1,
        "grid_need_z1": 1,
        "grid_need_z5": 1,
        "grid_need_z3": 1,
        "grid_need_z2": 2,
    },
)
def grid_investment_z2():
    """
    North Gujarat and Ahmedabad. Sent to the zones whose headroom is below target. Two sources: a share of Fiscal capacity (flows out of that stock) and, in Grid-first, a fixed dedicated grid budget funded through the utility outside Fiscal capacity.
    """
    return (
        float(np.maximum(0, fiscal_capacity())) * grid_spending_share()
        + dedicated_grid_budget()
    ) * xidz(
        grid_need_z2(),
        grid_need_z1()
        + grid_need_z2()
        + grid_need_z3()
        + grid_need_z4()
        + grid_need_z5(),
        0.2,
    )


@component.add(
    name="Grid investment Z3",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "fiscal_capacity": 1,
        "grid_spending_share": 1,
        "dedicated_grid_budget": 1,
        "grid_need_z2": 1,
        "grid_need_z4": 1,
        "grid_need_z5": 1,
        "grid_need_z3": 2,
        "grid_need_z1": 1,
    },
)
def grid_investment_z3():
    """
    Saurashtra. Sent to the zones whose headroom is below target. Two sources: a share of Fiscal capacity (flows out of that stock) and, in Grid-first, a fixed dedicated grid budget funded through the utility outside Fiscal capacity.
    """
    return (
        float(np.maximum(0, fiscal_capacity())) * grid_spending_share()
        + dedicated_grid_budget()
    ) * xidz(
        grid_need_z3(),
        grid_need_z1()
        + grid_need_z2()
        + grid_need_z3()
        + grid_need_z4()
        + grid_need_z5(),
        0.2,
    )


@component.add(
    name="Grid investment Z4",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "fiscal_capacity": 1,
        "grid_spending_share": 1,
        "dedicated_grid_budget": 1,
        "grid_need_z2": 1,
        "grid_need_z4": 2,
        "grid_need_z5": 1,
        "grid_need_z3": 1,
        "grid_need_z1": 1,
    },
)
def grid_investment_z4():
    """
    Central Gujarat. Sent to the zones whose headroom is below target. Two sources: a share of Fiscal capacity (flows out of that stock) and, in Grid-first, a fixed dedicated grid budget funded through the utility outside Fiscal capacity.
    """
    return (
        float(np.maximum(0, fiscal_capacity())) * grid_spending_share()
        + dedicated_grid_budget()
    ) * xidz(
        grid_need_z4(),
        grid_need_z1()
        + grid_need_z2()
        + grid_need_z3()
        + grid_need_z4()
        + grid_need_z5(),
        0.2,
    )


@component.add(
    name="Grid investment Z5",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "fiscal_capacity": 1,
        "grid_spending_share": 1,
        "dedicated_grid_budget": 1,
        "grid_need_z2": 1,
        "grid_need_z4": 1,
        "grid_need_z5": 2,
        "grid_need_z3": 1,
        "grid_need_z1": 1,
    },
)
def grid_investment_z5():
    """
    South Gujarat. Sent to the zones whose headroom is below target. Two sources: a share of Fiscal capacity (flows out of that stock) and, in Grid-first, a fixed dedicated grid budget funded through the utility outside Fiscal capacity.
    """
    return (
        float(np.maximum(0, fiscal_capacity())) * grid_spending_share()
        + dedicated_grid_budget()
    ) * xidz(
        grid_need_z5(),
        grid_need_z1()
        + grid_need_z2()
        + grid_need_z3()
        + grid_need_z4()
        + grid_need_z5(),
        0.2,
    )


@component.add(
    name="Grid additions Z1",
    units="MW/Year",
    comp_type="Stateful",
    comp_subtype="Delay",
    depends_on={"_delay_grid_additions_z1": 1},
    other_deps={
        "_delay_grid_additions_z1": {
            "initial": {
                "grid_investment_z1": 1,
                "grid_cost_per_mw": 1,
                "grid_build_time": 1,
            },
            "step": {
                "grid_investment_z1": 1,
                "grid_cost_per_mw": 1,
                "grid_build_time": 1,
            },
        }
    },
)
def grid_additions_z1():
    """
    Kutch. New SFD flow.
    """
    return _delay_grid_additions_z1()


_delay_grid_additions_z1 = Delay(
    lambda: grid_investment_z1() / grid_cost_per_mw(),
    lambda: grid_build_time(),
    lambda: grid_investment_z1() / grid_cost_per_mw(),
    lambda: 3,
    time_step,
    "_delay_grid_additions_z1",
)


@component.add(
    name="Grid additions Z2",
    units="MW/Year",
    comp_type="Stateful",
    comp_subtype="Delay",
    depends_on={"_delay_grid_additions_z2": 1},
    other_deps={
        "_delay_grid_additions_z2": {
            "initial": {
                "grid_investment_z2": 1,
                "grid_cost_per_mw": 1,
                "grid_build_time": 1,
            },
            "step": {
                "grid_investment_z2": 1,
                "grid_cost_per_mw": 1,
                "grid_build_time": 1,
            },
        }
    },
)
def grid_additions_z2():
    """
    North Gujarat and Ahmedabad. New SFD flow.
    """
    return _delay_grid_additions_z2()


_delay_grid_additions_z2 = Delay(
    lambda: grid_investment_z2() / grid_cost_per_mw(),
    lambda: grid_build_time(),
    lambda: grid_investment_z2() / grid_cost_per_mw(),
    lambda: 3,
    time_step,
    "_delay_grid_additions_z2",
)


@component.add(
    name="Grid additions Z3",
    units="MW/Year",
    comp_type="Stateful",
    comp_subtype="Delay",
    depends_on={"_delay_grid_additions_z3": 1},
    other_deps={
        "_delay_grid_additions_z3": {
            "initial": {
                "grid_investment_z3": 1,
                "grid_cost_per_mw": 1,
                "grid_build_time": 1,
            },
            "step": {
                "grid_investment_z3": 1,
                "grid_cost_per_mw": 1,
                "grid_build_time": 1,
            },
        }
    },
)
def grid_additions_z3():
    """
    Saurashtra. New SFD flow.
    """
    return _delay_grid_additions_z3()


_delay_grid_additions_z3 = Delay(
    lambda: grid_investment_z3() / grid_cost_per_mw(),
    lambda: grid_build_time(),
    lambda: grid_investment_z3() / grid_cost_per_mw(),
    lambda: 3,
    time_step,
    "_delay_grid_additions_z3",
)


@component.add(
    name="Grid additions Z4",
    units="MW/Year",
    comp_type="Stateful",
    comp_subtype="Delay",
    depends_on={"_delay_grid_additions_z4": 1},
    other_deps={
        "_delay_grid_additions_z4": {
            "initial": {
                "grid_investment_z4": 1,
                "grid_cost_per_mw": 1,
                "grid_build_time": 1,
            },
            "step": {
                "grid_investment_z4": 1,
                "grid_cost_per_mw": 1,
                "grid_build_time": 1,
            },
        }
    },
)
def grid_additions_z4():
    """
    Central Gujarat. New SFD flow.
    """
    return _delay_grid_additions_z4()


_delay_grid_additions_z4 = Delay(
    lambda: grid_investment_z4() / grid_cost_per_mw(),
    lambda: grid_build_time(),
    lambda: grid_investment_z4() / grid_cost_per_mw(),
    lambda: 3,
    time_step,
    "_delay_grid_additions_z4",
)


@component.add(
    name="Grid additions Z5",
    units="MW/Year",
    comp_type="Stateful",
    comp_subtype="Delay",
    depends_on={"_delay_grid_additions_z5": 1},
    other_deps={
        "_delay_grid_additions_z5": {
            "initial": {
                "grid_investment_z5": 1,
                "grid_cost_per_mw": 1,
                "grid_build_time": 1,
            },
            "step": {
                "grid_investment_z5": 1,
                "grid_cost_per_mw": 1,
                "grid_build_time": 1,
            },
        }
    },
)
def grid_additions_z5():
    """
    South Gujarat. New SFD flow.
    """
    return _delay_grid_additions_z5()


_delay_grid_additions_z5 = Delay(
    lambda: grid_investment_z5() / grid_cost_per_mw(),
    lambda: grid_build_time(),
    lambda: grid_investment_z5() / grid_cost_per_mw(),
    lambda: 3,
    time_step,
    "_delay_grid_additions_z5",
)


@component.add(
    name="Grid capacity Z1",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_grid_capacity_z1": 1},
    other_deps={
        "_integ_grid_capacity_z1": {
            "initial": {"initial_grid_capacity_z1": 1},
            "step": {"grid_additions_z1": 1},
        }
    },
)
def grid_capacity_z1():
    """
    Kutch. New stock.
    """
    return _integ_grid_capacity_z1()


_integ_grid_capacity_z1 = Integ(
    lambda: grid_additions_z1(),
    lambda: initial_grid_capacity_z1(),
    "_integ_grid_capacity_z1",
)


@component.add(
    name="Grid capacity Z2",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_grid_capacity_z2": 1},
    other_deps={
        "_integ_grid_capacity_z2": {
            "initial": {"initial_grid_capacity_z2": 1},
            "step": {"grid_additions_z2": 1},
        }
    },
)
def grid_capacity_z2():
    """
    North Gujarat and Ahmedabad. New stock.
    """
    return _integ_grid_capacity_z2()


_integ_grid_capacity_z2 = Integ(
    lambda: grid_additions_z2(),
    lambda: initial_grid_capacity_z2(),
    "_integ_grid_capacity_z2",
)


@component.add(
    name="Grid capacity Z3",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_grid_capacity_z3": 1},
    other_deps={
        "_integ_grid_capacity_z3": {
            "initial": {"initial_grid_capacity_z3": 1},
            "step": {"grid_additions_z3": 1},
        }
    },
)
def grid_capacity_z3():
    """
    Saurashtra. New stock.
    """
    return _integ_grid_capacity_z3()


_integ_grid_capacity_z3 = Integ(
    lambda: grid_additions_z3(),
    lambda: initial_grid_capacity_z3(),
    "_integ_grid_capacity_z3",
)


@component.add(
    name="Grid capacity Z4",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_grid_capacity_z4": 1},
    other_deps={
        "_integ_grid_capacity_z4": {
            "initial": {"initial_grid_capacity_z4": 1},
            "step": {"grid_additions_z4": 1},
        }
    },
)
def grid_capacity_z4():
    """
    Central Gujarat. New stock.
    """
    return _integ_grid_capacity_z4()


_integ_grid_capacity_z4 = Integ(
    lambda: grid_additions_z4(),
    lambda: initial_grid_capacity_z4(),
    "_integ_grid_capacity_z4",
)


@component.add(
    name="Grid capacity Z5",
    units="MW",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_grid_capacity_z5": 1},
    other_deps={
        "_integ_grid_capacity_z5": {
            "initial": {"initial_grid_capacity_z5": 1},
            "step": {"grid_additions_z5": 1},
        }
    },
)
def grid_capacity_z5():
    """
    South Gujarat. New stock.
    """
    return _integ_grid_capacity_z5()


_integ_grid_capacity_z5 = Integ(
    lambda: grid_additions_z5(),
    lambda: initial_grid_capacity_z5(),
    "_integ_grid_capacity_z5",
)


@component.add(
    name="Electricity cost Z1",
    units="INR/kWh",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "base_electricity_cost": 1,
        "scarcity_effect_on_cost": 1,
        "grid_reliability_z1": 1,
        "renewable_effect_on_cost": 1,
        "grid_capacity_z1": 1,
        "reliable_renewable_supply_z1": 2,
        "tariff_pass_through": 1,
        "_smooth_electricity_cost_z1": 1,
    },
    other_deps={
        "_smooth_electricity_cost_z1": {
            "initial": {"grid_investment_z1": 1},
            "step": {"grid_investment_z1": 1, "tariff_recovery_lag": 1},
        }
    },
)
def electricity_cost_z1():
    """
    Kutch.
    """
    return (
        base_electricity_cost()
        * (1 + scarcity_effect_on_cost() * (1 - grid_reliability_z1()))
        * (
            1
            - renewable_effect_on_cost()
            * xidz(
                reliable_renewable_supply_z1(),
                grid_capacity_z1() + reliable_renewable_supply_z1(),
                0,
            )
        )
        + tariff_pass_through() * _smooth_electricity_cost_z1()
    )


_smooth_electricity_cost_z1 = Smooth(
    lambda: grid_investment_z1(),
    lambda: tariff_recovery_lag(),
    lambda: grid_investment_z1(),
    lambda: 1,
    "_smooth_electricity_cost_z1",
)


@component.add(
    name="Electricity cost Z2",
    units="INR/kWh",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "base_electricity_cost": 1,
        "grid_reliability_z2": 1,
        "scarcity_effect_on_cost": 1,
        "renewable_effect_on_cost": 1,
        "grid_capacity_z2": 1,
        "reliable_renewable_supply_z2": 2,
        "_smooth_electricity_cost_z2": 1,
        "tariff_pass_through": 1,
    },
    other_deps={
        "_smooth_electricity_cost_z2": {
            "initial": {"grid_investment_z2": 1},
            "step": {"grid_investment_z2": 1, "tariff_recovery_lag": 1},
        }
    },
)
def electricity_cost_z2():
    """
    North Gujarat and Ahmedabad.
    """
    return (
        base_electricity_cost()
        * (1 + scarcity_effect_on_cost() * (1 - grid_reliability_z2()))
        * (
            1
            - renewable_effect_on_cost()
            * xidz(
                reliable_renewable_supply_z2(),
                grid_capacity_z2() + reliable_renewable_supply_z2(),
                0,
            )
        )
        + tariff_pass_through() * _smooth_electricity_cost_z2()
    )


_smooth_electricity_cost_z2 = Smooth(
    lambda: grid_investment_z2(),
    lambda: tariff_recovery_lag(),
    lambda: grid_investment_z2(),
    lambda: 1,
    "_smooth_electricity_cost_z2",
)


@component.add(
    name="Electricity cost Z3",
    units="INR/kWh",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "base_electricity_cost": 1,
        "scarcity_effect_on_cost": 1,
        "grid_reliability_z3": 1,
        "renewable_effect_on_cost": 1,
        "grid_capacity_z3": 1,
        "reliable_renewable_supply_z3": 2,
        "_smooth_electricity_cost_z3": 1,
        "tariff_pass_through": 1,
    },
    other_deps={
        "_smooth_electricity_cost_z3": {
            "initial": {"grid_investment_z3": 1},
            "step": {"grid_investment_z3": 1, "tariff_recovery_lag": 1},
        }
    },
)
def electricity_cost_z3():
    """
    Saurashtra.
    """
    return (
        base_electricity_cost()
        * (1 + scarcity_effect_on_cost() * (1 - grid_reliability_z3()))
        * (
            1
            - renewable_effect_on_cost()
            * xidz(
                reliable_renewable_supply_z3(),
                grid_capacity_z3() + reliable_renewable_supply_z3(),
                0,
            )
        )
        + tariff_pass_through() * _smooth_electricity_cost_z3()
    )


_smooth_electricity_cost_z3 = Smooth(
    lambda: grid_investment_z3(),
    lambda: tariff_recovery_lag(),
    lambda: grid_investment_z3(),
    lambda: 1,
    "_smooth_electricity_cost_z3",
)


@component.add(
    name="Electricity cost Z4",
    units="INR/kWh",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "base_electricity_cost": 1,
        "grid_reliability_z4": 1,
        "scarcity_effect_on_cost": 1,
        "renewable_effect_on_cost": 1,
        "reliable_renewable_supply_z4": 2,
        "grid_capacity_z4": 1,
        "_smooth_electricity_cost_z4": 1,
        "tariff_pass_through": 1,
    },
    other_deps={
        "_smooth_electricity_cost_z4": {
            "initial": {"grid_investment_z4": 1},
            "step": {"grid_investment_z4": 1, "tariff_recovery_lag": 1},
        }
    },
)
def electricity_cost_z4():
    """
    Central Gujarat.
    """
    return (
        base_electricity_cost()
        * (1 + scarcity_effect_on_cost() * (1 - grid_reliability_z4()))
        * (
            1
            - renewable_effect_on_cost()
            * xidz(
                reliable_renewable_supply_z4(),
                grid_capacity_z4() + reliable_renewable_supply_z4(),
                0,
            )
        )
        + tariff_pass_through() * _smooth_electricity_cost_z4()
    )


_smooth_electricity_cost_z4 = Smooth(
    lambda: grid_investment_z4(),
    lambda: tariff_recovery_lag(),
    lambda: grid_investment_z4(),
    lambda: 1,
    "_smooth_electricity_cost_z4",
)


@component.add(
    name="Electricity cost Z5",
    units="INR/kWh",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={
        "base_electricity_cost": 1,
        "scarcity_effect_on_cost": 1,
        "grid_reliability_z5": 1,
        "renewable_effect_on_cost": 1,
        "grid_capacity_z5": 1,
        "reliable_renewable_supply_z5": 2,
        "tariff_pass_through": 1,
        "_smooth_electricity_cost_z5": 1,
    },
    other_deps={
        "_smooth_electricity_cost_z5": {
            "initial": {"grid_investment_z5": 1},
            "step": {"grid_investment_z5": 1, "tariff_recovery_lag": 1},
        }
    },
)
def electricity_cost_z5():
    """
    South Gujarat.
    """
    return (
        base_electricity_cost()
        * (1 + scarcity_effect_on_cost() * (1 - grid_reliability_z5()))
        * (
            1
            - renewable_effect_on_cost()
            * xidz(
                reliable_renewable_supply_z5(),
                grid_capacity_z5() + reliable_renewable_supply_z5(),
                0,
            )
        )
        + tariff_pass_through() * _smooth_electricity_cost_z5()
    )


_smooth_electricity_cost_z5 = Smooth(
    lambda: grid_investment_z5(),
    lambda: tariff_recovery_lag(),
    lambda: grid_investment_z5(),
    lambda: 1,
    "_smooth_electricity_cost_z5",
)


@component.add(
    name="Dry cooling share Z1",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_dry_cooling_share_z1": 1},
    other_deps={
        "_smooth_dry_cooling_share_z1": {
            "initial": {"base_dry_cooling_share": 1},
            "step": {"dry_cooling_target_z1": 1, "cooling_adjustment_time": 1},
        }
    },
)
def dry_cooling_share_z1():
    """
    Kutch. Cooling choices change gradually.
    """
    return _smooth_dry_cooling_share_z1()


_smooth_dry_cooling_share_z1 = Smooth(
    lambda: dry_cooling_target_z1(),
    lambda: cooling_adjustment_time(),
    lambda: base_dry_cooling_share(),
    lambda: 1,
    "_smooth_dry_cooling_share_z1",
)


@component.add(
    name="Dry cooling share Z2",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_dry_cooling_share_z2": 1},
    other_deps={
        "_smooth_dry_cooling_share_z2": {
            "initial": {"base_dry_cooling_share": 1},
            "step": {"dry_cooling_target_z2": 1, "cooling_adjustment_time": 1},
        }
    },
)
def dry_cooling_share_z2():
    """
    North Gujarat and Ahmedabad. Cooling choices change gradually.
    """
    return _smooth_dry_cooling_share_z2()


_smooth_dry_cooling_share_z2 = Smooth(
    lambda: dry_cooling_target_z2(),
    lambda: cooling_adjustment_time(),
    lambda: base_dry_cooling_share(),
    lambda: 1,
    "_smooth_dry_cooling_share_z2",
)


@component.add(
    name="Dry cooling share Z3",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_dry_cooling_share_z3": 1},
    other_deps={
        "_smooth_dry_cooling_share_z3": {
            "initial": {"base_dry_cooling_share": 1},
            "step": {"dry_cooling_target_z3": 1, "cooling_adjustment_time": 1},
        }
    },
)
def dry_cooling_share_z3():
    """
    Saurashtra. Cooling choices change gradually.
    """
    return _smooth_dry_cooling_share_z3()


_smooth_dry_cooling_share_z3 = Smooth(
    lambda: dry_cooling_target_z3(),
    lambda: cooling_adjustment_time(),
    lambda: base_dry_cooling_share(),
    lambda: 1,
    "_smooth_dry_cooling_share_z3",
)


@component.add(
    name="Dry cooling share Z4",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_dry_cooling_share_z4": 1},
    other_deps={
        "_smooth_dry_cooling_share_z4": {
            "initial": {"base_dry_cooling_share": 1},
            "step": {"dry_cooling_target_z4": 1, "cooling_adjustment_time": 1},
        }
    },
)
def dry_cooling_share_z4():
    """
    Central Gujarat. Cooling choices change gradually.
    """
    return _smooth_dry_cooling_share_z4()


_smooth_dry_cooling_share_z4 = Smooth(
    lambda: dry_cooling_target_z4(),
    lambda: cooling_adjustment_time(),
    lambda: base_dry_cooling_share(),
    lambda: 1,
    "_smooth_dry_cooling_share_z4",
)


@component.add(
    name="Dry cooling share Z5",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_dry_cooling_share_z5": 1},
    other_deps={
        "_smooth_dry_cooling_share_z5": {
            "initial": {"base_dry_cooling_share": 1},
            "step": {"dry_cooling_target_z5": 1, "cooling_adjustment_time": 1},
        }
    },
)
def dry_cooling_share_z5():
    """
    South Gujarat. Cooling choices change gradually.
    """
    return _smooth_dry_cooling_share_z5()


_smooth_dry_cooling_share_z5 = Smooth(
    lambda: dry_cooling_target_z5(),
    lambda: cooling_adjustment_time(),
    lambda: base_dry_cooling_share(),
    lambda: 1,
    "_smooth_dry_cooling_share_z5",
)


@component.add(
    name="Water demand Z1",
    units="ML/day",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z1": 1,
        "utilisation_of_built_capacity_z1": 1,
        "water_per_mw": 1,
        "dry_cooling_share_z1": 1,
        "dry_cooling_water_saving": 1,
    },
)
def water_demand_z1():
    """
    Kutch.
    """
    return (
        operating_capacity_z1()
        * utilisation_of_built_capacity_z1()
        * water_per_mw()
        * (1 - dry_cooling_water_saving() * dry_cooling_share_z1())
    )


@component.add(
    name="Water demand Z2",
    units="ML/day",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z2": 1,
        "utilisation_of_built_capacity_z2": 1,
        "water_per_mw": 1,
        "dry_cooling_share_z2": 1,
        "dry_cooling_water_saving": 1,
    },
)
def water_demand_z2():
    """
    North Gujarat and Ahmedabad.
    """
    return (
        operating_capacity_z2()
        * utilisation_of_built_capacity_z2()
        * water_per_mw()
        * (1 - dry_cooling_water_saving() * dry_cooling_share_z2())
    )


@component.add(
    name="Water demand Z3",
    units="ML/day",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z3": 1,
        "utilisation_of_built_capacity_z3": 1,
        "water_per_mw": 1,
        "dry_cooling_share_z3": 1,
        "dry_cooling_water_saving": 1,
    },
)
def water_demand_z3():
    """
    Saurashtra.
    """
    return (
        operating_capacity_z3()
        * utilisation_of_built_capacity_z3()
        * water_per_mw()
        * (1 - dry_cooling_water_saving() * dry_cooling_share_z3())
    )


@component.add(
    name="Water demand Z4",
    units="ML/day",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z4": 1,
        "utilisation_of_built_capacity_z4": 1,
        "water_per_mw": 1,
        "dry_cooling_share_z4": 1,
        "dry_cooling_water_saving": 1,
    },
)
def water_demand_z4():
    """
    Central Gujarat.
    """
    return (
        operating_capacity_z4()
        * utilisation_of_built_capacity_z4()
        * water_per_mw()
        * (1 - dry_cooling_water_saving() * dry_cooling_share_z4())
    )


@component.add(
    name="Water demand Z5",
    units="ML/day",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z5": 1,
        "utilisation_of_built_capacity_z5": 1,
        "water_per_mw": 1,
        "dry_cooling_share_z5": 1,
        "dry_cooling_water_saving": 1,
    },
)
def water_demand_z5():
    """
    South Gujarat.
    """
    return (
        operating_capacity_z5()
        * utilisation_of_built_capacity_z5()
        * water_per_mw()
        * (1 - dry_cooling_water_saving() * dry_cooling_share_z5())
    )


@component.add(
    name="Water margin Z1",
    units="ML/day",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"water_supply_z1": 1, "water_demand_z1": 1},
)
def water_margin_z1():
    """
    Kutch. Margin (decision 3).
    """
    return water_supply_z1() - water_demand_z1()


@component.add(
    name="Water margin Z2",
    units="ML/day",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"water_supply_z2": 1, "water_demand_z2": 1},
)
def water_margin_z2():
    """
    North Gujarat and Ahmedabad. Margin (decision 3).
    """
    return water_supply_z2() - water_demand_z2()


@component.add(
    name="Water margin Z3",
    units="ML/day",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"water_supply_z3": 1, "water_demand_z3": 1},
)
def water_margin_z3():
    """
    Saurashtra. Margin (decision 3).
    """
    return water_supply_z3() - water_demand_z3()


@component.add(
    name="Water margin Z4",
    units="ML/day",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"water_supply_z4": 1, "water_demand_z4": 1},
)
def water_margin_z4():
    """
    Central Gujarat. Margin (decision 3).
    """
    return water_supply_z4() - water_demand_z4()


@component.add(
    name="Water margin Z5",
    units="ML/day",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"water_supply_z5": 1, "water_demand_z5": 1},
)
def water_margin_z5():
    """
    South Gujarat. Margin (decision 3).
    """
    return water_supply_z5() - water_demand_z5()


@component.add(
    name="Infrastructure margin Z1",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "headroom_fraction_z1": 1,
        "reference_headroom_fraction": 1,
        "reference_land_z1": 1,
        "land_available_z1": 1,
        "water_margin_z1": 1,
        "reference_water_margin_z1": 1,
    },
)
def infrastructure_margin_z1():
    """
    Kutch. Minimum of the three scaled margins (decision 6).
    """
    return float(
        np.minimum(
            float(
                np.minimum(
                    1,
                    float(
                        np.maximum(
                            0, headroom_fraction_z1() / reference_headroom_fraction()
                        )
                    ),
                )
            ),
            float(
                np.minimum(
                    float(
                        np.minimum(
                            1,
                            float(
                                np.maximum(
                                    0, water_margin_z1() / reference_water_margin_z1()
                                )
                            ),
                        )
                    ),
                    float(
                        np.minimum(
                            1,
                            float(
                                np.maximum(0, land_available_z1() / reference_land_z1())
                            ),
                        )
                    ),
                )
            ),
        )
    )


@component.add(
    name="Infrastructure margin Z2",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "headroom_fraction_z2": 1,
        "reference_headroom_fraction": 1,
        "land_available_z2": 1,
        "water_margin_z2": 1,
        "reference_land_z2": 1,
        "reference_water_margin_z2": 1,
    },
)
def infrastructure_margin_z2():
    """
    North Gujarat and Ahmedabad. Minimum of the three scaled margins (decision 6).
    """
    return float(
        np.minimum(
            float(
                np.minimum(
                    1,
                    float(
                        np.maximum(
                            0, headroom_fraction_z2() / reference_headroom_fraction()
                        )
                    ),
                )
            ),
            float(
                np.minimum(
                    float(
                        np.minimum(
                            1,
                            float(
                                np.maximum(
                                    0, water_margin_z2() / reference_water_margin_z2()
                                )
                            ),
                        )
                    ),
                    float(
                        np.minimum(
                            1,
                            float(
                                np.maximum(0, land_available_z2() / reference_land_z2())
                            ),
                        )
                    ),
                )
            ),
        )
    )


@component.add(
    name="Infrastructure margin Z3",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "headroom_fraction_z3": 1,
        "reference_headroom_fraction": 1,
        "land_available_z3": 1,
        "water_margin_z3": 1,
        "reference_water_margin_z3": 1,
        "reference_land_z3": 1,
    },
)
def infrastructure_margin_z3():
    """
    Saurashtra. Minimum of the three scaled margins (decision 6).
    """
    return float(
        np.minimum(
            float(
                np.minimum(
                    1,
                    float(
                        np.maximum(
                            0, headroom_fraction_z3() / reference_headroom_fraction()
                        )
                    ),
                )
            ),
            float(
                np.minimum(
                    float(
                        np.minimum(
                            1,
                            float(
                                np.maximum(
                                    0, water_margin_z3() / reference_water_margin_z3()
                                )
                            ),
                        )
                    ),
                    float(
                        np.minimum(
                            1,
                            float(
                                np.maximum(0, land_available_z3() / reference_land_z3())
                            ),
                        )
                    ),
                )
            ),
        )
    )


@component.add(
    name="Infrastructure margin Z4",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "headroom_fraction_z4": 1,
        "reference_headroom_fraction": 1,
        "water_margin_z4": 1,
        "land_available_z4": 1,
        "reference_water_margin_z4": 1,
        "reference_land_z4": 1,
    },
)
def infrastructure_margin_z4():
    """
    Central Gujarat. Minimum of the three scaled margins (decision 6).
    """
    return float(
        np.minimum(
            float(
                np.minimum(
                    1,
                    float(
                        np.maximum(
                            0, headroom_fraction_z4() / reference_headroom_fraction()
                        )
                    ),
                )
            ),
            float(
                np.minimum(
                    float(
                        np.minimum(
                            1,
                            float(
                                np.maximum(
                                    0, water_margin_z4() / reference_water_margin_z4()
                                )
                            ),
                        )
                    ),
                    float(
                        np.minimum(
                            1,
                            float(
                                np.maximum(0, land_available_z4() / reference_land_z4())
                            ),
                        )
                    ),
                )
            ),
        )
    )


@component.add(
    name="Infrastructure margin Z5",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "headroom_fraction_z5": 1,
        "reference_headroom_fraction": 1,
        "reference_land_z5": 1,
        "water_margin_z5": 1,
        "reference_water_margin_z5": 1,
        "land_available_z5": 1,
    },
)
def infrastructure_margin_z5():
    """
    South Gujarat. Minimum of the three scaled margins (decision 6).
    """
    return float(
        np.minimum(
            float(
                np.minimum(
                    1,
                    float(
                        np.maximum(
                            0, headroom_fraction_z5() / reference_headroom_fraction()
                        )
                    ),
                )
            ),
            float(
                np.minimum(
                    float(
                        np.minimum(
                            1,
                            float(
                                np.maximum(
                                    0, water_margin_z5() / reference_water_margin_z5()
                                )
                            ),
                        )
                    ),
                    float(
                        np.minimum(
                            1,
                            float(
                                np.maximum(0, land_available_z5() / reference_land_z5())
                            ),
                        )
                    ),
                )
            ),
        )
    )


@component.add(
    name="Land available Z1",
    units="ha",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_land_available_z1": 1},
    other_deps={
        "_integ_land_available_z1": {
            "initial": {"initial_land_z1": 1},
            "step": {"land_release_z1": 1, "land_use_z1": 1},
        }
    },
)
def land_available_z1():
    """
    Kutch. Stock.
    """
    return _integ_land_available_z1()


_integ_land_available_z1 = Integ(
    lambda: land_release_z1() - land_use_z1(),
    lambda: initial_land_z1(),
    "_integ_land_available_z1",
)


@component.add(
    name="Land available Z2",
    units="ha",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_land_available_z2": 1},
    other_deps={
        "_integ_land_available_z2": {
            "initial": {"initial_land_z2": 1},
            "step": {"land_release_z2": 1, "land_use_z2": 1},
        }
    },
)
def land_available_z2():
    """
    North Gujarat and Ahmedabad. Stock.
    """
    return _integ_land_available_z2()


_integ_land_available_z2 = Integ(
    lambda: land_release_z2() - land_use_z2(),
    lambda: initial_land_z2(),
    "_integ_land_available_z2",
)


@component.add(
    name="Land available Z3",
    units="ha",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_land_available_z3": 1},
    other_deps={
        "_integ_land_available_z3": {
            "initial": {"initial_land_z3": 1},
            "step": {"land_release_z3": 1, "land_use_z3": 1},
        }
    },
)
def land_available_z3():
    """
    Saurashtra. Stock.
    """
    return _integ_land_available_z3()


_integ_land_available_z3 = Integ(
    lambda: land_release_z3() - land_use_z3(),
    lambda: initial_land_z3(),
    "_integ_land_available_z3",
)


@component.add(
    name="Land available Z4",
    units="ha",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_land_available_z4": 1},
    other_deps={
        "_integ_land_available_z4": {
            "initial": {"initial_land_z4": 1},
            "step": {"land_release_z4": 1, "land_use_z4": 1},
        }
    },
)
def land_available_z4():
    """
    Central Gujarat. Stock.
    """
    return _integ_land_available_z4()


_integ_land_available_z4 = Integ(
    lambda: land_release_z4() - land_use_z4(),
    lambda: initial_land_z4(),
    "_integ_land_available_z4",
)


@component.add(
    name="Land available Z5",
    units="ha",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_land_available_z5": 1},
    other_deps={
        "_integ_land_available_z5": {
            "initial": {"initial_land_z5": 1},
            "step": {"land_release_z5": 1, "land_use_z5": 1},
        }
    },
)
def land_available_z5():
    """
    South Gujarat. Stock.
    """
    return _integ_land_available_z5()


_integ_land_available_z5 = Integ(
    lambda: land_release_z5() - land_use_z5(),
    lambda: initial_land_z5(),
    "_integ_land_available_z5",
)


@component.add(
    name="Land price Z1",
    units="INRcr/ha",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_land_price_z1": 1,
        "initial_land_z1": 1,
        "land_available_z1": 1,
        "land_scarcity_effect": 1,
    },
)
def land_price_z1():
    """
    Kutch.
    """
    return (
        base_land_price_z1()
        * (initial_land_z1() / float(np.maximum(land_available_z1(), 1)))
        ** land_scarcity_effect()
    )


@component.add(
    name="Land price Z2",
    units="INRcr/ha",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_land_price_z2": 1,
        "initial_land_z2": 1,
        "land_scarcity_effect": 1,
        "land_available_z2": 1,
    },
)
def land_price_z2():
    """
    North Gujarat and Ahmedabad.
    """
    return (
        base_land_price_z2()
        * (initial_land_z2() / float(np.maximum(land_available_z2(), 1)))
        ** land_scarcity_effect()
    )


@component.add(
    name="Land price Z3",
    units="INRcr/ha",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_land_price_z3": 1,
        "initial_land_z3": 1,
        "land_available_z3": 1,
        "land_scarcity_effect": 1,
    },
)
def land_price_z3():
    """
    Saurashtra.
    """
    return (
        base_land_price_z3()
        * (initial_land_z3() / float(np.maximum(land_available_z3(), 1)))
        ** land_scarcity_effect()
    )


@component.add(
    name="Land price Z4",
    units="INRcr/ha",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_land_price_z4": 1,
        "initial_land_z4": 1,
        "land_available_z4": 1,
        "land_scarcity_effect": 1,
    },
)
def land_price_z4():
    """
    Central Gujarat.
    """
    return (
        base_land_price_z4()
        * (initial_land_z4() / float(np.maximum(land_available_z4(), 1)))
        ** land_scarcity_effect()
    )


@component.add(
    name="Land price Z5",
    units="INRcr/ha",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_land_price_z5": 1,
        "initial_land_z5": 1,
        "land_scarcity_effect": 1,
        "land_available_z5": 1,
    },
)
def land_price_z5():
    """
    South Gujarat.
    """
    return (
        base_land_price_z5()
        * (initial_land_z5() / float(np.maximum(land_available_z5(), 1)))
        ** land_scarcity_effect()
    )


@component.add(
    name="Land release Z1",
    units="ha/Year",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_land_release_z1": 1},
    other_deps={
        "_smooth_land_release_z1": {
            "initial": {"base_land_release_z1": 1},
            "step": {
                "base_land_release_z1": 1,
                "price_effect_on_release": 1,
                "base_land_price_z1": 1,
                "land_price_z1": 1,
                "land_release_lag": 1,
            },
        }
    },
)
def land_release_z1():
    """
    Kutch. New SFD flow.
    """
    return _smooth_land_release_z1()


_smooth_land_release_z1 = Smooth(
    lambda: base_land_release_z1()
    * (land_price_z1() / base_land_price_z1()) ** price_effect_on_release(),
    lambda: land_release_lag(),
    lambda: base_land_release_z1(),
    lambda: 1,
    "_smooth_land_release_z1",
)


@component.add(
    name="Land release Z2",
    units="ha/Year",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_land_release_z2": 1},
    other_deps={
        "_smooth_land_release_z2": {
            "initial": {"base_land_release_z2": 1},
            "step": {
                "base_land_release_z2": 1,
                "base_land_price_z2": 1,
                "price_effect_on_release": 1,
                "land_price_z2": 1,
                "land_release_lag": 1,
            },
        }
    },
)
def land_release_z2():
    """
    North Gujarat and Ahmedabad. New SFD flow.
    """
    return _smooth_land_release_z2()


_smooth_land_release_z2 = Smooth(
    lambda: base_land_release_z2()
    * (land_price_z2() / base_land_price_z2()) ** price_effect_on_release(),
    lambda: land_release_lag(),
    lambda: base_land_release_z2(),
    lambda: 1,
    "_smooth_land_release_z2",
)


@component.add(
    name="Land release Z3",
    units="ha/Year",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_land_release_z3": 1},
    other_deps={
        "_smooth_land_release_z3": {
            "initial": {"base_land_release_z3": 1},
            "step": {
                "base_land_release_z3": 1,
                "land_price_z3": 1,
                "price_effect_on_release": 1,
                "base_land_price_z3": 1,
                "land_release_lag": 1,
            },
        }
    },
)
def land_release_z3():
    """
    Saurashtra. New SFD flow.
    """
    return _smooth_land_release_z3()


_smooth_land_release_z3 = Smooth(
    lambda: base_land_release_z3()
    * (land_price_z3() / base_land_price_z3()) ** price_effect_on_release(),
    lambda: land_release_lag(),
    lambda: base_land_release_z3(),
    lambda: 1,
    "_smooth_land_release_z3",
)


@component.add(
    name="Land release Z4",
    units="ha/Year",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_land_release_z4": 1},
    other_deps={
        "_smooth_land_release_z4": {
            "initial": {"base_land_release_z4": 1},
            "step": {
                "base_land_release_z4": 1,
                "base_land_price_z4": 1,
                "price_effect_on_release": 1,
                "land_price_z4": 1,
                "land_release_lag": 1,
            },
        }
    },
)
def land_release_z4():
    """
    Central Gujarat. New SFD flow.
    """
    return _smooth_land_release_z4()


_smooth_land_release_z4 = Smooth(
    lambda: base_land_release_z4()
    * (land_price_z4() / base_land_price_z4()) ** price_effect_on_release(),
    lambda: land_release_lag(),
    lambda: base_land_release_z4(),
    lambda: 1,
    "_smooth_land_release_z4",
)


@component.add(
    name="Land release Z5",
    units="ha/Year",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_land_release_z5": 1},
    other_deps={
        "_smooth_land_release_z5": {
            "initial": {"base_land_release_z5": 1},
            "step": {
                "base_land_release_z5": 1,
                "land_price_z5": 1,
                "price_effect_on_release": 1,
                "base_land_price_z5": 1,
                "land_release_lag": 1,
            },
        }
    },
)
def land_release_z5():
    """
    South Gujarat. New SFD flow.
    """
    return _smooth_land_release_z5()


_smooth_land_release_z5 = Smooth(
    lambda: base_land_release_z5()
    * (land_price_z5() / base_land_price_z5()) ** price_effect_on_release(),
    lambda: land_release_lag(),
    lambda: base_land_release_z5(),
    lambda: 1,
    "_smooth_land_release_z5",
)


@component.add(
    name="Land use Z1",
    units="ha/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"construction_starts_z1": 1, "land_per_mw": 1},
)
def land_use_z1():
    """
    Kutch. New SFD flow.
    """
    return construction_starts_z1() * land_per_mw()


@component.add(
    name="Land use Z2",
    units="ha/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"construction_starts_z2": 1, "land_per_mw": 1},
)
def land_use_z2():
    """
    North Gujarat and Ahmedabad. New SFD flow.
    """
    return construction_starts_z2() * land_per_mw()


@component.add(
    name="Land use Z3",
    units="ha/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"construction_starts_z3": 1, "land_per_mw": 1},
)
def land_use_z3():
    """
    Saurashtra. New SFD flow.
    """
    return construction_starts_z3() * land_per_mw()


@component.add(
    name="Land use Z4",
    units="ha/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"construction_starts_z4": 1, "land_per_mw": 1},
)
def land_use_z4():
    """
    Central Gujarat. New SFD flow.
    """
    return construction_starts_z4() * land_per_mw()


@component.add(
    name="Land use Z5",
    units="ha/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"construction_starts_z5": 1, "land_per_mw": 1},
)
def land_use_z5():
    """
    South Gujarat. New SFD flow.
    """
    return construction_starts_z5() * land_per_mw()


@component.add(
    name="Capex Z1",
    units="INRcr/MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_capex_per_mw": 1,
        "hardware_share_of_capex": 2,
        "it_hardware_cost": 1,
        "ai_share_of_load_z1": 1,
        "ai_capex_uplift": 1,
        "reference_headroom_fraction": 1,
        "headroom_fraction_z1": 1,
        "tight_grid_capex_uplift": 1,
        "dry_cooling_capex_uplift": 1,
        "dry_cooling_share_z1": 1,
        "land_per_mw": 1,
        "land_price_z1": 1,
    },
)
def capex_z1():
    """
    Kutch.
    """
    return (
        base_capex_per_mw()
        * (
            (1 - hardware_share_of_capex())
            + hardware_share_of_capex() * it_hardware_cost()
        )
        * (1 + ai_capex_uplift() * ai_share_of_load_z1())
        * (
            1
            + tight_grid_capex_uplift()
            * (
                1
                - float(
                    np.minimum(
                        1,
                        float(
                            np.maximum(
                                0,
                                headroom_fraction_z1() / reference_headroom_fraction(),
                            )
                        ),
                    )
                )
            )
        )
        * (1 + dry_cooling_capex_uplift() * dry_cooling_share_z1())
        + land_per_mw() * land_price_z1()
    )


@component.add(
    name="Capex Z2",
    units="INRcr/MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_capex_per_mw": 1,
        "hardware_share_of_capex": 2,
        "it_hardware_cost": 1,
        "ai_share_of_load_z2": 1,
        "ai_capex_uplift": 1,
        "reference_headroom_fraction": 1,
        "tight_grid_capex_uplift": 1,
        "headroom_fraction_z2": 1,
        "dry_cooling_capex_uplift": 1,
        "dry_cooling_share_z2": 1,
        "land_per_mw": 1,
        "land_price_z2": 1,
    },
)
def capex_z2():
    """
    North Gujarat and Ahmedabad.
    """
    return (
        base_capex_per_mw()
        * (
            (1 - hardware_share_of_capex())
            + hardware_share_of_capex() * it_hardware_cost()
        )
        * (1 + ai_capex_uplift() * ai_share_of_load_z2())
        * (
            1
            + tight_grid_capex_uplift()
            * (
                1
                - float(
                    np.minimum(
                        1,
                        float(
                            np.maximum(
                                0,
                                headroom_fraction_z2() / reference_headroom_fraction(),
                            )
                        ),
                    )
                )
            )
        )
        * (1 + dry_cooling_capex_uplift() * dry_cooling_share_z2())
        + land_per_mw() * land_price_z2()
    )


@component.add(
    name="Capex Z3",
    units="INRcr/MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_capex_per_mw": 1,
        "hardware_share_of_capex": 2,
        "it_hardware_cost": 1,
        "ai_share_of_load_z3": 1,
        "ai_capex_uplift": 1,
        "reference_headroom_fraction": 1,
        "tight_grid_capex_uplift": 1,
        "headroom_fraction_z3": 1,
        "dry_cooling_capex_uplift": 1,
        "dry_cooling_share_z3": 1,
        "land_price_z3": 1,
        "land_per_mw": 1,
    },
)
def capex_z3():
    """
    Saurashtra.
    """
    return (
        base_capex_per_mw()
        * (
            (1 - hardware_share_of_capex())
            + hardware_share_of_capex() * it_hardware_cost()
        )
        * (1 + ai_capex_uplift() * ai_share_of_load_z3())
        * (
            1
            + tight_grid_capex_uplift()
            * (
                1
                - float(
                    np.minimum(
                        1,
                        float(
                            np.maximum(
                                0,
                                headroom_fraction_z3() / reference_headroom_fraction(),
                            )
                        ),
                    )
                )
            )
        )
        * (1 + dry_cooling_capex_uplift() * dry_cooling_share_z3())
        + land_per_mw() * land_price_z3()
    )


@component.add(
    name="Capex Z4",
    units="INRcr/MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_capex_per_mw": 1,
        "hardware_share_of_capex": 2,
        "it_hardware_cost": 1,
        "ai_share_of_load_z4": 1,
        "ai_capex_uplift": 1,
        "reference_headroom_fraction": 1,
        "tight_grid_capex_uplift": 1,
        "headroom_fraction_z4": 1,
        "dry_cooling_capex_uplift": 1,
        "dry_cooling_share_z4": 1,
        "land_per_mw": 1,
        "land_price_z4": 1,
    },
)
def capex_z4():
    """
    Central Gujarat.
    """
    return (
        base_capex_per_mw()
        * (
            (1 - hardware_share_of_capex())
            + hardware_share_of_capex() * it_hardware_cost()
        )
        * (1 + ai_capex_uplift() * ai_share_of_load_z4())
        * (
            1
            + tight_grid_capex_uplift()
            * (
                1
                - float(
                    np.minimum(
                        1,
                        float(
                            np.maximum(
                                0,
                                headroom_fraction_z4() / reference_headroom_fraction(),
                            )
                        ),
                    )
                )
            )
        )
        * (1 + dry_cooling_capex_uplift() * dry_cooling_share_z4())
        + land_per_mw() * land_price_z4()
    )


@component.add(
    name="Capex Z5",
    units="INRcr/MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_capex_per_mw": 1,
        "hardware_share_of_capex": 2,
        "it_hardware_cost": 1,
        "ai_share_of_load_z5": 1,
        "ai_capex_uplift": 1,
        "reference_headroom_fraction": 1,
        "tight_grid_capex_uplift": 1,
        "headroom_fraction_z5": 1,
        "dry_cooling_capex_uplift": 1,
        "dry_cooling_share_z5": 1,
        "land_price_z5": 1,
        "land_per_mw": 1,
    },
)
def capex_z5():
    """
    South Gujarat.
    """
    return (
        base_capex_per_mw()
        * (
            (1 - hardware_share_of_capex())
            + hardware_share_of_capex() * it_hardware_cost()
        )
        * (1 + ai_capex_uplift() * ai_share_of_load_z5())
        * (
            1
            + tight_grid_capex_uplift()
            * (
                1
                - float(
                    np.minimum(
                        1,
                        float(
                            np.maximum(
                                0,
                                headroom_fraction_z5() / reference_headroom_fraction(),
                            )
                        ),
                    )
                )
            )
        )
        * (1 + dry_cooling_capex_uplift() * dry_cooling_share_z5())
        + land_per_mw() * land_price_z5()
    )


@component.add(
    name="Policy incentives",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_policy_incentives": 2,
        "incentive_increase": 2,
        "capex_z3": 1,
        "fiscal_capacity": 1,
        "construction_starts_z2": 1,
        "construction_starts_z3": 1,
        "capex_z2": 1,
        "construction_starts_z1": 1,
        "capex_z1": 1,
        "construction_starts_z4": 1,
        "construction_starts_z5": 1,
        "capex_z4": 1,
        "max_incentive_commitments_per_year": 1,
        "capex_z5": 1,
    },
)
def policy_incentives():
    """
    Fraction of capex; cut back when the budget cannot cover it (loop B10).
    """
    return (base_policy_incentives() + incentive_increase()) * float(
        np.minimum(
            1,
            float(
                np.maximum(
                    0,
                    xidz(
                        max_incentive_commitments_per_year() * fiscal_capacity(),
                        (base_policy_incentives() + incentive_increase())
                        * (
                            capex_z1() * construction_starts_z1()
                            + capex_z2() * construction_starts_z2()
                            + capex_z3() * construction_starts_z3()
                            + capex_z4() * construction_starts_z4()
                            + capex_z5() * construction_starts_z5()
                        ),
                        1,
                    ),
                )
            ),
        )
    )


@component.add(
    name="Zone attractiveness Z1",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "weight_infrastructure_margin": 1,
        "infrastructure_margin_z1": 1,
        "weight_grid_reliability": 1,
        "grid_reliability_z1": 1,
        "base_electricity_cost": 1,
        "weight_electricity_cost": 1,
        "electricity_cost_z1": 1,
        "weight_capex": 1,
        "base_capex_per_mw": 1,
        "capex_z1": 1,
        "ecosystem_maturity_z1": 1,
        "weight_ecosystem": 1,
        "policy_incentives": 1,
        "incentive_level_for_full_effect": 1,
        "weight_incentives": 1,
    },
)
def zone_attractiveness_z1():
    """
    Kutch. Weighted sum, 0 to 1 (decision 7). Cost and capex score 0.5 at the base value.
    """
    return (
        weight_infrastructure_margin() * infrastructure_margin_z1()
        + weight_grid_reliability() * grid_reliability_z1()
        + weight_electricity_cost()
        * float(np.minimum(1, 0.5 * base_electricity_cost() / electricity_cost_z1()))
        + weight_capex() * float(np.minimum(1, 0.5 * base_capex_per_mw() / capex_z1()))
        + weight_ecosystem() * ecosystem_maturity_z1()
        + weight_incentives()
        * float(np.minimum(1, policy_incentives() / incentive_level_for_full_effect()))
    )


@component.add(
    name="Zone attractiveness Z2",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "weight_infrastructure_margin": 1,
        "infrastructure_margin_z2": 1,
        "grid_reliability_z2": 1,
        "weight_grid_reliability": 1,
        "base_electricity_cost": 1,
        "weight_electricity_cost": 1,
        "electricity_cost_z2": 1,
        "capex_z2": 1,
        "base_capex_per_mw": 1,
        "weight_capex": 1,
        "weight_ecosystem": 1,
        "ecosystem_maturity_z2": 1,
        "policy_incentives": 1,
        "incentive_level_for_full_effect": 1,
        "weight_incentives": 1,
    },
)
def zone_attractiveness_z2():
    """
    North Gujarat and Ahmedabad. Weighted sum, 0 to 1 (decision 7). Cost and capex score 0.5 at the base value.
    """
    return (
        weight_infrastructure_margin() * infrastructure_margin_z2()
        + weight_grid_reliability() * grid_reliability_z2()
        + weight_electricity_cost()
        * float(np.minimum(1, 0.5 * base_electricity_cost() / electricity_cost_z2()))
        + weight_capex() * float(np.minimum(1, 0.5 * base_capex_per_mw() / capex_z2()))
        + weight_ecosystem() * ecosystem_maturity_z2()
        + weight_incentives()
        * float(np.minimum(1, policy_incentives() / incentive_level_for_full_effect()))
    )


@component.add(
    name="Zone attractiveness Z3",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "weight_infrastructure_margin": 1,
        "infrastructure_margin_z3": 1,
        "weight_grid_reliability": 1,
        "grid_reliability_z3": 1,
        "base_electricity_cost": 1,
        "electricity_cost_z3": 1,
        "weight_electricity_cost": 1,
        "capex_z3": 1,
        "base_capex_per_mw": 1,
        "weight_capex": 1,
        "weight_ecosystem": 1,
        "ecosystem_maturity_z3": 1,
        "policy_incentives": 1,
        "incentive_level_for_full_effect": 1,
        "weight_incentives": 1,
    },
)
def zone_attractiveness_z3():
    """
    Saurashtra. Weighted sum, 0 to 1 (decision 7). Cost and capex score 0.5 at the base value.
    """
    return (
        weight_infrastructure_margin() * infrastructure_margin_z3()
        + weight_grid_reliability() * grid_reliability_z3()
        + weight_electricity_cost()
        * float(np.minimum(1, 0.5 * base_electricity_cost() / electricity_cost_z3()))
        + weight_capex() * float(np.minimum(1, 0.5 * base_capex_per_mw() / capex_z3()))
        + weight_ecosystem() * ecosystem_maturity_z3()
        + weight_incentives()
        * float(np.minimum(1, policy_incentives() / incentive_level_for_full_effect()))
    )


@component.add(
    name="Zone attractiveness Z4",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "weight_infrastructure_margin": 1,
        "infrastructure_margin_z4": 1,
        "grid_reliability_z4": 1,
        "weight_grid_reliability": 1,
        "base_electricity_cost": 1,
        "weight_electricity_cost": 1,
        "electricity_cost_z4": 1,
        "capex_z4": 1,
        "base_capex_per_mw": 1,
        "weight_capex": 1,
        "weight_ecosystem": 1,
        "ecosystem_maturity_z4": 1,
        "policy_incentives": 1,
        "incentive_level_for_full_effect": 1,
        "weight_incentives": 1,
    },
)
def zone_attractiveness_z4():
    """
    Central Gujarat. Weighted sum, 0 to 1 (decision 7). Cost and capex score 0.5 at the base value.
    """
    return (
        weight_infrastructure_margin() * infrastructure_margin_z4()
        + weight_grid_reliability() * grid_reliability_z4()
        + weight_electricity_cost()
        * float(np.minimum(1, 0.5 * base_electricity_cost() / electricity_cost_z4()))
        + weight_capex() * float(np.minimum(1, 0.5 * base_capex_per_mw() / capex_z4()))
        + weight_ecosystem() * ecosystem_maturity_z4()
        + weight_incentives()
        * float(np.minimum(1, policy_incentives() / incentive_level_for_full_effect()))
    )


@component.add(
    name="Zone attractiveness Z5",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "weight_infrastructure_margin": 1,
        "infrastructure_margin_z5": 1,
        "weight_grid_reliability": 1,
        "grid_reliability_z5": 1,
        "base_electricity_cost": 1,
        "electricity_cost_z5": 1,
        "weight_electricity_cost": 1,
        "weight_capex": 1,
        "base_capex_per_mw": 1,
        "capex_z5": 1,
        "ecosystem_maturity_z5": 1,
        "weight_ecosystem": 1,
        "policy_incentives": 1,
        "incentive_level_for_full_effect": 1,
        "weight_incentives": 1,
    },
)
def zone_attractiveness_z5():
    """
    South Gujarat. Weighted sum, 0 to 1 (decision 7). Cost and capex score 0.5 at the base value.
    """
    return (
        weight_infrastructure_margin() * infrastructure_margin_z5()
        + weight_grid_reliability() * grid_reliability_z5()
        + weight_electricity_cost()
        * float(np.minimum(1, 0.5 * base_electricity_cost() / electricity_cost_z5()))
        + weight_capex() * float(np.minimum(1, 0.5 * base_capex_per_mw() / capex_z5()))
        + weight_ecosystem() * ecosystem_maturity_z5()
        + weight_incentives()
        * float(np.minimum(1, policy_incentives() / incentive_level_for_full_effect()))
    )


@component.add(
    name="Economic benefits Z1",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z1": 1,
        "utilisation_of_built_capacity_z1": 1,
        "economic_value_per_mw": 1,
    },
)
def economic_benefits_z1():
    """
    Kutch.
    """
    return (
        operating_capacity_z1()
        * utilisation_of_built_capacity_z1()
        * economic_value_per_mw()
    )


@component.add(
    name="Economic benefits Z2",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z2": 1,
        "utilisation_of_built_capacity_z2": 1,
        "economic_value_per_mw": 1,
    },
)
def economic_benefits_z2():
    """
    North Gujarat and Ahmedabad.
    """
    return (
        operating_capacity_z2()
        * utilisation_of_built_capacity_z2()
        * economic_value_per_mw()
    )


@component.add(
    name="Economic benefits Z3",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z3": 1,
        "utilisation_of_built_capacity_z3": 1,
        "economic_value_per_mw": 1,
    },
)
def economic_benefits_z3():
    """
    Saurashtra.
    """
    return (
        operating_capacity_z3()
        * utilisation_of_built_capacity_z3()
        * economic_value_per_mw()
    )


@component.add(
    name="Economic benefits Z4",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z4": 1,
        "utilisation_of_built_capacity_z4": 1,
        "economic_value_per_mw": 1,
    },
)
def economic_benefits_z4():
    """
    Central Gujarat.
    """
    return (
        operating_capacity_z4()
        * utilisation_of_built_capacity_z4()
        * economic_value_per_mw()
    )


@component.add(
    name="Economic benefits Z5",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "operating_capacity_z5": 1,
        "utilisation_of_built_capacity_z5": 1,
        "economic_value_per_mw": 1,
    },
)
def economic_benefits_z5():
    """
    South Gujarat.
    """
    return (
        operating_capacity_z5()
        * utilisation_of_built_capacity_z5()
        * economic_value_per_mw()
    )


@component.add(
    name="Tax revenue",
    units="INRcr/Year",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_tax_revenue": 1},
    other_deps={
        "_smooth_tax_revenue": {
            "initial": {
                "tax_share": 1,
                "economic_benefits_z1": 1,
                "economic_benefits_z2": 1,
                "economic_benefits_z3": 1,
                "economic_benefits_z5": 1,
                "economic_benefits_z4": 1,
            },
            "step": {
                "tax_share": 1,
                "economic_benefits_z1": 1,
                "economic_benefits_z2": 1,
                "economic_benefits_z3": 1,
                "economic_benefits_z5": 1,
                "economic_benefits_z4": 1,
                "fiscal_lag": 1,
            },
        }
    },
)
def tax_revenue():
    """
    New SFD flow into Fiscal capacity.
    """
    return _smooth_tax_revenue()


_smooth_tax_revenue = Smooth(
    lambda: tax_share()
    * (
        economic_benefits_z1()
        + economic_benefits_z2()
        + economic_benefits_z3()
        + economic_benefits_z4()
        + economic_benefits_z5()
    ),
    lambda: fiscal_lag(),
    lambda: tax_share()
    * (
        economic_benefits_z1()
        + economic_benefits_z2()
        + economic_benefits_z3()
        + economic_benefits_z4()
        + economic_benefits_z5()
    ),
    lambda: 1,
    "_smooth_tax_revenue",
)


@component.add(
    name="Incentive spending",
    units="INRcr/Year",
    comp_type="Stateful",
    comp_subtype="Smooth",
    depends_on={"_smooth_incentive_spending": 1, "fiscal_lag": 1, "fiscal_capacity": 1},
    other_deps={
        "_smooth_incentive_spending": {
            "initial": {
                "policy_incentives": 1,
                "capex_z3": 1,
                "construction_starts_z3": 1,
                "capex_z2": 1,
                "construction_starts_z1": 1,
                "capex_z5": 1,
                "construction_starts_z4": 1,
                "construction_starts_z5": 1,
                "construction_starts_z2": 1,
                "capex_z4": 1,
                "capex_z1": 1,
            },
            "step": {
                "policy_incentives": 1,
                "capex_z3": 1,
                "construction_starts_z3": 1,
                "capex_z2": 1,
                "construction_starts_z1": 1,
                "capex_z5": 1,
                "construction_starts_z4": 1,
                "construction_starts_z5": 1,
                "construction_starts_z2": 1,
                "capex_z4": 1,
                "capex_z1": 1,
                "incentive_disbursement_time": 1,
            },
        }
    },
)
def incentive_spending():
    """
    New SFD flow out of Fiscal capacity. Subsidy committed at construction start is paid out over time, as the 2026-29 policy disburses over 20 years; payouts cannot exceed the fiscal capacity available within a year.
    """
    return float(
        np.minimum(
            _smooth_incentive_spending(),
            float(np.maximum(0, fiscal_capacity())) / fiscal_lag(),
        )
    )


_smooth_incentive_spending = Smooth(
    lambda: policy_incentives()
    * (
        capex_z1() * construction_starts_z1()
        + capex_z2() * construction_starts_z2()
        + capex_z3() * construction_starts_z3()
        + capex_z4() * construction_starts_z4()
        + capex_z5() * construction_starts_z5()
    ),
    lambda: incentive_disbursement_time(),
    lambda: policy_incentives()
    * (
        capex_z1() * construction_starts_z1()
        + capex_z2() * construction_starts_z2()
        + capex_z3() * construction_starts_z3()
        + capex_z4() * construction_starts_z4()
        + capex_z5() * construction_starts_z5()
    ),
    lambda: 1,
    "_smooth_incentive_spending",
)


@component.add(
    name="Fiscal capacity",
    units="INRcr",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_fiscal_capacity": 1},
    other_deps={
        "_integ_fiscal_capacity": {
            "initial": {"initial_fiscal_capacity": 1},
            "step": {
                "tax_revenue": 1,
                "incentive_spending": 1,
                "grid_investment_z4": 1,
                "grid_investment_z3": 1,
                "grid_investment_z5": 1,
                "grid_investment_z1": 1,
                "dedicated_grid_budget": 1,
                "grid_investment_z2": 1,
            },
        }
    },
)
def fiscal_capacity():
    """
    Stock (decision 4).
    """
    return _integ_fiscal_capacity()


_integ_fiscal_capacity = Integ(
    lambda: tax_revenue()
    - incentive_spending()
    - (
        (
            grid_investment_z1()
            + grid_investment_z2()
            + grid_investment_z3()
            + grid_investment_z4()
            + grid_investment_z5()
        )
        - dedicated_grid_budget()
    ),
    lambda: initial_fiscal_capacity(),
    "_integ_fiscal_capacity",
)


@component.add(
    name="Carbon emissions Z1",
    units="tCO2/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "electricity_demand_z1": 1,
        "hours_per_year": 1,
        "grid_emission_factor": 1,
        "grid_capacity_z1": 1,
        "reliable_renewable_supply_z1": 2,
    },
)
def carbon_emissions_z1():
    """
    Kutch.
    """
    return (
        electricity_demand_z1()
        * hours_per_year()
        * grid_emission_factor()
        * (
            1
            - xidz(
                reliable_renewable_supply_z1(),
                grid_capacity_z1() + reliable_renewable_supply_z1(),
                0,
            )
        )
    )


@component.add(
    name="Carbon emissions Z2",
    units="tCO2/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "electricity_demand_z2": 1,
        "hours_per_year": 1,
        "grid_emission_factor": 1,
        "grid_capacity_z2": 1,
        "reliable_renewable_supply_z2": 2,
    },
)
def carbon_emissions_z2():
    """
    North Gujarat and Ahmedabad.
    """
    return (
        electricity_demand_z2()
        * hours_per_year()
        * grid_emission_factor()
        * (
            1
            - xidz(
                reliable_renewable_supply_z2(),
                grid_capacity_z2() + reliable_renewable_supply_z2(),
                0,
            )
        )
    )


@component.add(
    name="Carbon emissions Z3",
    units="tCO2/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "electricity_demand_z3": 1,
        "hours_per_year": 1,
        "grid_emission_factor": 1,
        "grid_capacity_z3": 1,
        "reliable_renewable_supply_z3": 2,
    },
)
def carbon_emissions_z3():
    """
    Saurashtra.
    """
    return (
        electricity_demand_z3()
        * hours_per_year()
        * grid_emission_factor()
        * (
            1
            - xidz(
                reliable_renewable_supply_z3(),
                grid_capacity_z3() + reliable_renewable_supply_z3(),
                0,
            )
        )
    )


@component.add(
    name="Carbon emissions Z4",
    units="tCO2/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "electricity_demand_z4": 1,
        "hours_per_year": 1,
        "grid_emission_factor": 1,
        "reliable_renewable_supply_z4": 2,
        "grid_capacity_z4": 1,
    },
)
def carbon_emissions_z4():
    """
    Central Gujarat.
    """
    return (
        electricity_demand_z4()
        * hours_per_year()
        * grid_emission_factor()
        * (
            1
            - xidz(
                reliable_renewable_supply_z4(),
                grid_capacity_z4() + reliable_renewable_supply_z4(),
                0,
            )
        )
    )


@component.add(
    name="Carbon emissions Z5",
    units="tCO2/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "electricity_demand_z5": 1,
        "hours_per_year": 1,
        "grid_emission_factor": 1,
        "grid_capacity_z5": 1,
        "reliable_renewable_supply_z5": 2,
    },
)
def carbon_emissions_z5():
    """
    South Gujarat.
    """
    return (
        electricity_demand_z5()
        * hours_per_year()
        * grid_emission_factor()
        * (
            1
            - xidz(
                reliable_renewable_supply_z5(),
                grid_capacity_z5() + reliable_renewable_supply_z5(),
                0,
            )
        )
    )


@component.add(
    name="Total emissions rate",
    units="tCO2/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "carbon_emissions_z1": 1,
        "carbon_emissions_z2": 1,
        "carbon_emissions_z3": 1,
        "carbon_emissions_z4": 1,
        "carbon_emissions_z5": 1,
    },
)
def total_emissions_rate():
    """
    New flow.
    """
    return (
        carbon_emissions_z1()
        + carbon_emissions_z2()
        + carbon_emissions_z3()
        + carbon_emissions_z4()
        + carbon_emissions_z5()
    )


@component.add(
    name="Cumulative carbon emissions",
    units="tCO2",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_cumulative_carbon_emissions": 1},
    other_deps={
        "_integ_cumulative_carbon_emissions": {
            "initial": {},
            "step": {"total_emissions_rate": 1},
        }
    },
)
def cumulative_carbon_emissions():
    """
    New stock.
    """
    return _integ_cumulative_carbon_emissions()


_integ_cumulative_carbon_emissions = Integ(
    lambda: total_emissions_rate(), lambda: 0, "_integ_cumulative_carbon_emissions"
)


@component.add(
    name="Total benefit rate",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "economic_benefits_z1": 1,
        "economic_benefits_z2": 1,
        "economic_benefits_z3": 1,
        "economic_benefits_z4": 1,
        "economic_benefits_z5": 1,
    },
)
def total_benefit_rate():
    """
    New flow.
    """
    return (
        economic_benefits_z1()
        + economic_benefits_z2()
        + economic_benefits_z3()
        + economic_benefits_z4()
        + economic_benefits_z5()
    )


@component.add(
    name="Cumulative economic benefit",
    units="INRcr",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_cumulative_economic_benefit": 1},
    other_deps={
        "_integ_cumulative_economic_benefit": {
            "initial": {},
            "step": {"total_benefit_rate": 1},
        }
    },
)
def cumulative_economic_benefit():
    """
    New stock.
    """
    return _integ_cumulative_economic_benefit()


_integ_cumulative_economic_benefit = Integ(
    lambda: total_benefit_rate(), lambda: 0, "_integ_cumulative_economic_benefit"
)


@component.add(
    name="Total public spending rate",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "incentive_spending": 1,
        "grid_investment_z4": 1,
        "grid_investment_z5": 1,
        "grid_investment_z1": 1,
        "grid_investment_z3": 1,
        "grid_investment_z2": 1,
    },
)
def total_public_spending_rate():
    """
    New flow.
    """
    return incentive_spending() + (
        grid_investment_z1()
        + grid_investment_z2()
        + grid_investment_z3()
        + grid_investment_z4()
        + grid_investment_z5()
    )


@component.add(
    name="Cumulative public spending",
    units="INRcr",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_cumulative_public_spending": 1},
    other_deps={
        "_integ_cumulative_public_spending": {
            "initial": {},
            "step": {"total_public_spending_rate": 1},
        }
    },
)
def cumulative_public_spending():
    """
    New stock.
    """
    return _integ_cumulative_public_spending()


_integ_cumulative_public_spending = Integ(
    lambda: total_public_spending_rate(), lambda: 0, "_integ_cumulative_public_spending"
)


@component.add(
    name="Public spending per MW",
    units="INRcr/MW",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"cumulative_public_spending": 1, "gujarat_operating_capacity": 1},
)
def public_spending_per_mw():
    """
    KPI (new).
    """
    return xidz(cumulative_public_spending(), gujarat_operating_capacity(), 0)


@component.add(
    name="Emissions per unit benefit",
    units="tCO2/INRcr",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"cumulative_carbon_emissions": 1, "cumulative_economic_benefit": 1},
)
def emissions_per_unit_benefit():
    """
    KPI (new).
    """
    return xidz(cumulative_carbon_emissions(), cumulative_economic_benefit(), 0)


@component.add(
    name="Initial attractiveness ratio",
    units="dmnl",
    comp_type="Stateful",
    comp_subtype="Initial",
    depends_on={"_initial_initial_attractiveness_ratio": 1},
    other_deps={
        "_initial_initial_attractiveness_ratio": {
            "initial": {"gujarat_attractiveness": 1, "rest_of_india_attractiveness": 1},
            "step": {},
        }
    },
)
def initial_attractiveness_ratio():
    """
    HELPER. Gujarat attractiveness relative to the rest of India in 2026. Vensim needs INITIAL as an equation of its own.
    """
    return _initial_initial_attractiveness_ratio()


_initial_initial_attractiveness_ratio = Initial(
    lambda: gujarat_attractiveness() / rest_of_india_attractiveness(),
    "_initial_initial_attractiveness_ratio",
)


@component.add(
    name="Relative zone pull Z1",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"zone_attractiveness_z1": 1, "zone_share_sharpness": 1},
)
def relative_zone_pull_z1():
    """
    Kutch. HELPER. Zone share = attractiveness^k / sum over zones (specification form).
    """
    return zone_attractiveness_z1() ** zone_share_sharpness()


@component.add(
    name="Relative zone pull Z2",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"zone_attractiveness_z2": 1, "zone_share_sharpness": 1},
)
def relative_zone_pull_z2():
    """
    North Gujarat and Ahmedabad. HELPER. Zone share = attractiveness^k / sum over zones (specification form).
    """
    return zone_attractiveness_z2() ** zone_share_sharpness()


@component.add(
    name="Relative zone pull Z3",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"zone_attractiveness_z3": 1, "zone_share_sharpness": 1},
)
def relative_zone_pull_z3():
    """
    Saurashtra. HELPER. Zone share = attractiveness^k / sum over zones (specification form).
    """
    return zone_attractiveness_z3() ** zone_share_sharpness()


@component.add(
    name="Relative zone pull Z4",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"zone_attractiveness_z4": 1, "zone_share_sharpness": 1},
)
def relative_zone_pull_z4():
    """
    Central Gujarat. HELPER. Zone share = attractiveness^k / sum over zones (specification form).
    """
    return zone_attractiveness_z4() ** zone_share_sharpness()


@component.add(
    name="Relative zone pull Z5",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"zone_attractiveness_z5": 1, "zone_share_sharpness": 1},
)
def relative_zone_pull_z5():
    """
    South Gujarat. HELPER. Zone share = attractiveness^k / sum over zones (specification form).
    """
    return zone_attractiveness_z5() ** zone_share_sharpness()


@component.add(
    name="Headroom fraction Z1",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "grid_headroom_z1": 1,
        "grid_capacity_z1": 1,
        "reliable_renewable_supply_z1": 1,
    },
)
def headroom_fraction_z1():
    """
    Kutch. HELPER. Headroom as a fraction of supply.
    """
    return xidz(
        grid_headroom_z1(), grid_capacity_z1() + reliable_renewable_supply_z1(), 0
    )


@component.add(
    name="Headroom fraction Z2",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "grid_headroom_z2": 1,
        "grid_capacity_z2": 1,
        "reliable_renewable_supply_z2": 1,
    },
)
def headroom_fraction_z2():
    """
    North Gujarat and Ahmedabad. HELPER. Headroom as a fraction of supply.
    """
    return xidz(
        grid_headroom_z2(), grid_capacity_z2() + reliable_renewable_supply_z2(), 0
    )


@component.add(
    name="Headroom fraction Z3",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "grid_headroom_z3": 1,
        "grid_capacity_z3": 1,
        "reliable_renewable_supply_z3": 1,
    },
)
def headroom_fraction_z3():
    """
    Saurashtra. HELPER. Headroom as a fraction of supply.
    """
    return xidz(
        grid_headroom_z3(), grid_capacity_z3() + reliable_renewable_supply_z3(), 0
    )


@component.add(
    name="Headroom fraction Z4",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "grid_headroom_z4": 1,
        "grid_capacity_z4": 1,
        "reliable_renewable_supply_z4": 1,
    },
)
def headroom_fraction_z4():
    """
    Central Gujarat. HELPER. Headroom as a fraction of supply.
    """
    return xidz(
        grid_headroom_z4(), grid_capacity_z4() + reliable_renewable_supply_z4(), 0
    )


@component.add(
    name="Headroom fraction Z5",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "grid_headroom_z5": 1,
        "grid_capacity_z5": 1,
        "reliable_renewable_supply_z5": 1,
    },
)
def headroom_fraction_z5():
    """
    South Gujarat. HELPER. Headroom as a fraction of supply.
    """
    return xidz(
        grid_headroom_z5(), grid_capacity_z5() + reliable_renewable_supply_z5(), 0
    )


@component.add(
    name="Grid need Z1",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"target_headroom_fraction": 1, "headroom_fraction_z1": 1},
)
def grid_need_z1():
    """
    Kutch. HELPER. Shortfall below the target headroom.
    """
    return float(np.maximum(0, target_headroom_fraction() - headroom_fraction_z1()))


@component.add(
    name="Grid need Z2",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"target_headroom_fraction": 1, "headroom_fraction_z2": 1},
)
def grid_need_z2():
    """
    North Gujarat and Ahmedabad. HELPER. Shortfall below the target headroom.
    """
    return float(np.maximum(0, target_headroom_fraction() - headroom_fraction_z2()))


@component.add(
    name="Grid need Z3",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"target_headroom_fraction": 1, "headroom_fraction_z3": 1},
)
def grid_need_z3():
    """
    Saurashtra. HELPER. Shortfall below the target headroom.
    """
    return float(np.maximum(0, target_headroom_fraction() - headroom_fraction_z3()))


@component.add(
    name="Grid need Z4",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"target_headroom_fraction": 1, "headroom_fraction_z4": 1},
)
def grid_need_z4():
    """
    Central Gujarat. HELPER. Shortfall below the target headroom.
    """
    return float(np.maximum(0, target_headroom_fraction() - headroom_fraction_z4()))


@component.add(
    name="Grid need Z5",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"target_headroom_fraction": 1, "headroom_fraction_z5": 1},
)
def grid_need_z5():
    """
    South Gujarat. HELPER. Shortfall below the target headroom.
    """
    return float(np.maximum(0, target_headroom_fraction() - headroom_fraction_z5()))


@component.add(
    name="Dry cooling target Z1",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_dry_cooling_share": 1,
        "water_scarcity_response": 1,
        "water_margin_z1": 1,
        "reference_water_margin_z1": 1,
        "cost_response": 1,
        "base_electricity_cost": 1,
        "electricity_cost_z1": 1,
        "ai_response": 1,
        "ai_share_of_load_z1": 1,
    },
)
def dry_cooling_target_z1():
    """
    Kutch. HELPER. Signs as in the CLD: water scarcity raises dry cooling; power cost and AI share lower it.
    """
    return float(
        np.maximum(
            0,
            float(
                np.minimum(
                    0.95,
                    base_dry_cooling_share()
                    + water_scarcity_response()
                    * (
                        1
                        - float(
                            np.minimum(
                                1,
                                float(
                                    np.maximum(
                                        0,
                                        water_margin_z1() / reference_water_margin_z1(),
                                    )
                                ),
                            )
                        )
                    )
                    - cost_response()
                    * (electricity_cost_z1() / base_electricity_cost() - 1)
                    - ai_response() * ai_share_of_load_z1(),
                )
            ),
        )
    )


@component.add(
    name="Dry cooling target Z2",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_dry_cooling_share": 1,
        "water_margin_z2": 1,
        "water_scarcity_response": 1,
        "reference_water_margin_z2": 1,
        "cost_response": 1,
        "base_electricity_cost": 1,
        "electricity_cost_z2": 1,
        "ai_share_of_load_z2": 1,
        "ai_response": 1,
    },
)
def dry_cooling_target_z2():
    """
    North Gujarat and Ahmedabad. HELPER. Signs as in the CLD: water scarcity raises dry cooling; power cost and AI share lower it.
    """
    return float(
        np.maximum(
            0,
            float(
                np.minimum(
                    0.95,
                    base_dry_cooling_share()
                    + water_scarcity_response()
                    * (
                        1
                        - float(
                            np.minimum(
                                1,
                                float(
                                    np.maximum(
                                        0,
                                        water_margin_z2() / reference_water_margin_z2(),
                                    )
                                ),
                            )
                        )
                    )
                    - cost_response()
                    * (electricity_cost_z2() / base_electricity_cost() - 1)
                    - ai_response() * ai_share_of_load_z2(),
                )
            ),
        )
    )


@component.add(
    name="Dry cooling target Z3",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_dry_cooling_share": 1,
        "water_scarcity_response": 1,
        "water_margin_z3": 1,
        "reference_water_margin_z3": 1,
        "cost_response": 1,
        "base_electricity_cost": 1,
        "electricity_cost_z3": 1,
        "ai_response": 1,
        "ai_share_of_load_z3": 1,
    },
)
def dry_cooling_target_z3():
    """
    Saurashtra. HELPER. Signs as in the CLD: water scarcity raises dry cooling; power cost and AI share lower it.
    """
    return float(
        np.maximum(
            0,
            float(
                np.minimum(
                    0.95,
                    base_dry_cooling_share()
                    + water_scarcity_response()
                    * (
                        1
                        - float(
                            np.minimum(
                                1,
                                float(
                                    np.maximum(
                                        0,
                                        water_margin_z3() / reference_water_margin_z3(),
                                    )
                                ),
                            )
                        )
                    )
                    - cost_response()
                    * (electricity_cost_z3() / base_electricity_cost() - 1)
                    - ai_response() * ai_share_of_load_z3(),
                )
            ),
        )
    )


@component.add(
    name="Dry cooling target Z4",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_dry_cooling_share": 1,
        "water_scarcity_response": 1,
        "water_margin_z4": 1,
        "reference_water_margin_z4": 1,
        "cost_response": 1,
        "base_electricity_cost": 1,
        "electricity_cost_z4": 1,
        "ai_response": 1,
        "ai_share_of_load_z4": 1,
    },
)
def dry_cooling_target_z4():
    """
    Central Gujarat. HELPER. Signs as in the CLD: water scarcity raises dry cooling; power cost and AI share lower it.
    """
    return float(
        np.maximum(
            0,
            float(
                np.minimum(
                    0.95,
                    base_dry_cooling_share()
                    + water_scarcity_response()
                    * (
                        1
                        - float(
                            np.minimum(
                                1,
                                float(
                                    np.maximum(
                                        0,
                                        water_margin_z4() / reference_water_margin_z4(),
                                    )
                                ),
                            )
                        )
                    )
                    - cost_response()
                    * (electricity_cost_z4() / base_electricity_cost() - 1)
                    - ai_response() * ai_share_of_load_z4(),
                )
            ),
        )
    )


@component.add(
    name="Dry cooling target Z5",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "base_dry_cooling_share": 1,
        "water_scarcity_response": 1,
        "water_margin_z5": 1,
        "reference_water_margin_z5": 1,
        "cost_response": 1,
        "base_electricity_cost": 1,
        "electricity_cost_z5": 1,
        "ai_response": 1,
        "ai_share_of_load_z5": 1,
    },
)
def dry_cooling_target_z5():
    """
    South Gujarat. HELPER. Signs as in the CLD: water scarcity raises dry cooling; power cost and AI share lower it.
    """
    return float(
        np.maximum(
            0,
            float(
                np.minimum(
                    0.95,
                    base_dry_cooling_share()
                    + water_scarcity_response()
                    * (
                        1
                        - float(
                            np.minimum(
                                1,
                                float(
                                    np.maximum(
                                        0,
                                        water_margin_z5() / reference_water_margin_z5(),
                                    )
                                ),
                            )
                        )
                    )
                    - cost_response()
                    * (electricity_cost_z5() / base_electricity_cost() - 1)
                    - ai_response() * ai_share_of_load_z5(),
                )
            ),
        )
    )


@component.add(
    name="Scenario number", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def scenario_number():
    """
    0 Baseline, 1 Grid-first, 2 Incentive-led, 3 Renewable-led growth, 4 AI demand surge. Change this one number to run a scenario.
    """
    return 0


@component.add(
    name="Dedicated grid budget",
    units="INRcr/Year",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "scenario_number": 1,
        "policy_start_year": 1,
        "s1_dedicated_grid_budget": 1,
        "time": 1,
    },
)
def dedicated_grid_budget():
    """
    S1 lever: a fixed grid budget from 2027, funded by the state utility (recovered through tariffs), not from Fiscal capacity. Counted in public spending.
    """
    return if_then_else(
        scenario_number() == 1,
        lambda: step(__data["time"], s1_dedicated_grid_budget(), policy_start_year()),
        lambda: 0,
    )


@component.add(
    name="Incentive increase",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "scenario_number": 1,
        "policy_start_year": 1,
        "time": 1,
        "s2_incentive_increase": 1,
    },
)
def incentive_increase():
    """
    S2 lever.
    """
    return if_then_else(
        scenario_number() == 2,
        lambda: step(__data["time"], s2_incentive_increase(), policy_start_year()),
        lambda: 0,
    )


@component.add(
    name="Renewable additions multiplier",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"scenario_number": 1, "s3_renewable_additions_factor": 1},
)
def renewable_additions_multiplier():
    """
    S3 lever.
    """
    return if_then_else(
        scenario_number() == 3, lambda: s3_renewable_additions_factor(), lambda: 1
    )


@component.add(
    name="AI surge active",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"scenario_number": 1},
)
def ai_surge_active():
    """
    S4 switch: 1 in the AI demand surge scenario, 0 otherwise. It switches on the extra national demand growth.
    """
    return if_then_else(scenario_number() == 4, lambda: 1, lambda: 0)


@component.add(
    name="Initial operating capacity Z1",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_operating_capacity_z1():
    """
    Kutch. I1. Data (estimate). Z2 about 5 MW: Yotta G1 in GIFT City is 2 MW (DCD, Jan 2024) plus small edge sites (CtrlS GIFT City, STT Ahmedabad) whose sizes are not published. Gujarat had no large commercial data centre in early 2025 (Gujarat Samachar citing CRISIL, Mar 2025). Other zones 0.
    """
    return 0


@component.add(
    name="Initial operating capacity Z2",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_operating_capacity_z2():
    """
    North Gujarat and Ahmedabad. I1. Data (estimate). Z2 about 5 MW: Yotta G1 in GIFT City is 2 MW (DCD, Jan 2024) plus small edge sites (CtrlS GIFT City, STT Ahmedabad) whose sizes are not published. Gujarat had no large commercial data centre in early 2025 (Gujarat Samachar citing CRISIL, Mar 2025). Other zones 0.
    """
    return 5


@component.add(
    name="Initial operating capacity Z3",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_operating_capacity_z3():
    """
    Saurashtra. I1. Data (estimate). Z2 about 5 MW: Yotta G1 in GIFT City is 2 MW (DCD, Jan 2024) plus small edge sites (CtrlS GIFT City, STT Ahmedabad) whose sizes are not published. Gujarat had no large commercial data centre in early 2025 (Gujarat Samachar citing CRISIL, Mar 2025). Other zones 0.
    """
    return 0


@component.add(
    name="Initial operating capacity Z4",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_operating_capacity_z4():
    """
    Central Gujarat. I1. Data (estimate). Z2 about 5 MW: Yotta G1 in GIFT City is 2 MW (DCD, Jan 2024) plus small edge sites (CtrlS GIFT City, STT Ahmedabad) whose sizes are not published. Gujarat had no large commercial data centre in early 2025 (Gujarat Samachar citing CRISIL, Mar 2025). Other zones 0.
    """
    return 0


@component.add(
    name="Initial operating capacity Z5",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_operating_capacity_z5():
    """
    South Gujarat. I1. Data (estimate). Z2 about 5 MW: Yotta G1 in GIFT City is 2 MW (DCD, Jan 2024) plus small edge sites (CtrlS GIFT City, STT Ahmedabad) whose sizes are not published. Gujarat had no large commercial data centre in early 2025 (Gujarat Samachar citing CRISIL, Mar 2025). Other zones 0.
    """
    return 0


@component.add(
    name="Initial under construction capacity Z1",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_under_construction_capacity_z1():
    """
    Kutch. I2. Data. Z3: Reliance to commission the first 120 MW of AI compute at Jamnagar by end-2026 (Reliance AGM 2026).
    """
    return 0


@component.add(
    name="Initial under construction capacity Z2",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_under_construction_capacity_z2():
    """
    North Gujarat and Ahmedabad. I2. Data. Z3: Reliance to commission the first 120 MW of AI compute at Jamnagar by end-2026 (Reliance AGM 2026).
    """
    return 0


@component.add(
    name="Initial under construction capacity Z3",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_under_construction_capacity_z3():
    """
    Saurashtra. I2. Data. Z3: Reliance to commission the first 120 MW of AI compute at Jamnagar by end-2026 (Reliance AGM 2026).
    """
    return 120


@component.add(
    name="Initial under construction capacity Z4",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_under_construction_capacity_z4():
    """
    Central Gujarat. I2. Data. Z3: Reliance to commission the first 120 MW of AI compute at Jamnagar by end-2026 (Reliance AGM 2026).
    """
    return 0


@component.add(
    name="Initial under construction capacity Z5",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_under_construction_capacity_z5():
    """
    South Gujarat. I2. Data. Z3: Reliance to commission the first 120 MW of AI compute at Jamnagar by end-2026 (Reliance AGM 2026).
    """
    return 0


@component.add(
    name="Initial announced pipeline Z1",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_announced_pipeline_z1():
    """
    Kutch. I3. Data + assumption. Z3: Reliance Jamnagar, reported as gigawatt-scale (3 GW in Bloomberg reports); first 1,000 MW counted, plus Meta 168 MW (June 2026). Z2: L&T Vyoma 250 MW at Dholera (MoU Feb 2026). Test the full 3 GW as a high case.
    """
    return 0


@component.add(
    name="Initial announced pipeline Z2",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_announced_pipeline_z2():
    """
    North Gujarat and Ahmedabad. I3. Data + assumption. Z3: Reliance Jamnagar, reported as gigawatt-scale (3 GW in Bloomberg reports); first 1,000 MW counted, plus Meta 168 MW (June 2026). Z2: L&T Vyoma 250 MW at Dholera (MoU Feb 2026). Test the full 3 GW as a high case.
    """
    return 250


@component.add(
    name="Initial announced pipeline Z3",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_announced_pipeline_z3():
    """
    Saurashtra. I3. Data + assumption. Z3: Reliance Jamnagar, reported as gigawatt-scale (3 GW in Bloomberg reports); first 1,000 MW counted, plus Meta 168 MW (June 2026). Z2: L&T Vyoma 250 MW at Dholera (MoU Feb 2026). Test the full 3 GW as a high case.
    """
    return 1168


@component.add(
    name="Initial announced pipeline Z4",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_announced_pipeline_z4():
    """
    Central Gujarat. I3. Data + assumption. Z3: Reliance Jamnagar, reported as gigawatt-scale (3 GW in Bloomberg reports); first 1,000 MW counted, plus Meta 168 MW (June 2026). Z2: L&T Vyoma 250 MW at Dholera (MoU Feb 2026). Test the full 3 GW as a high case.
    """
    return 0


@component.add(
    name="Initial announced pipeline Z5",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_announced_pipeline_z5():
    """
    South Gujarat. I3. Data + assumption. Z3: Reliance Jamnagar, reported as gigawatt-scale (3 GW in Bloomberg reports); first 1,000 MW counted, plus Meta 168 MW (June 2026). Z2: L&T Vyoma 250 MW at Dholera (MoU Feb 2026). Test the full 3 GW as a high case.
    """
    return 0


@component.add(
    name="Initial grid capacity Z1",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_grid_capacity_z1():
    """
    Kutch. I4. Derived (assumption). Set so 2026 headroom is about 10% of supply, reflecting tight supply (record 29,822 MW peak in Oct 2026 with emergency purchases). Kutch 0: its firm renewable supply already exceeds its load.
    """
    return 0


@component.add(
    name="Initial grid capacity Z2",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_grid_capacity_z2():
    """
    North Gujarat and Ahmedabad. I4. Derived (assumption). Set so 2026 headroom is about 10% of supply, reflecting tight supply (record 29,822 MW peak in Oct 2026 with emergency purchases). Kutch 0: its firm renewable supply already exceeds its load.
    """
    return 9203


@component.add(
    name="Initial grid capacity Z3",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_grid_capacity_z3():
    """
    Saurashtra. I4. Derived (assumption). Set so 2026 headroom is about 10% of supply, reflecting tight supply (record 29,822 MW peak in Oct 2026 with emergency purchases). Kutch 0: its firm renewable supply already exceeds its load.
    """
    return 3329


@component.add(
    name="Initial grid capacity Z4",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_grid_capacity_z4():
    """
    Central Gujarat. I4. Derived (assumption). Set so 2026 headroom is about 10% of supply, reflecting tight supply (record 29,822 MW peak in Oct 2026 with emergency purchases). Kutch 0: its firm renewable supply already exceeds its load.
    """
    return 1998


@component.add(
    name="Initial grid capacity Z5",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_grid_capacity_z5():
    """
    South Gujarat. I4. Derived (assumption). Set so 2026 headroom is about 10% of supply, reflecting tight supply (record 29,822 MW peak in Oct 2026 with emergency purchases). Kutch 0: its firm renewable supply already exceeds its load.
    """
    return 8158


@component.add(
    name="Initial land Z1", units="ha", comp_type="Constant", comp_subtype="Normal"
)
def initial_land_z1():
    """
    Kutch. I5. Assumption. Land suitable for data centres. Z2 sized for the 7-8 GW Dholera cluster the minister described (at 0.4 ha/MW); others by judgement.
    """
    return 2000


@component.add(
    name="Initial land Z2", units="ha", comp_type="Constant", comp_subtype="Normal"
)
def initial_land_z2():
    """
    North Gujarat and Ahmedabad. I5. Assumption. Land suitable for data centres. Z2 sized for the 7-8 GW Dholera cluster the minister described (at 0.4 ha/MW); others by judgement.
    """
    return 3000


@component.add(
    name="Initial land Z3", units="ha", comp_type="Constant", comp_subtype="Normal"
)
def initial_land_z3():
    """
    Saurashtra. I5. Assumption. Land suitable for data centres. Z2 sized for the 7-8 GW Dholera cluster the minister described (at 0.4 ha/MW); others by judgement.
    """
    return 1500


@component.add(
    name="Initial land Z4", units="ha", comp_type="Constant", comp_subtype="Normal"
)
def initial_land_z4():
    """
    Central Gujarat. I5. Assumption. Land suitable for data centres. Z2 sized for the 7-8 GW Dholera cluster the minister described (at 0.4 ha/MW); others by judgement.
    """
    return 500


@component.add(
    name="Initial land Z5", units="ha", comp_type="Constant", comp_subtype="Normal"
)
def initial_land_z5():
    """
    South Gujarat. I5. Assumption. Land suitable for data centres. Z2 sized for the 7-8 GW Dholera cluster the minister described (at 0.4 ha/MW); others by judgement.
    """
    return 500


@component.add(
    name="Initial fiscal capacity",
    units="INRcr",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_fiscal_capacity():
    """
    I6. Data (proxy). Gujarat Budget 2026-27: Science and Technology Dept Rs 2,634 cr + Energy and Petrochemicals Dept Rs 4,020 cr, used as a proxy for room to fund enabling spend.
    """
    return 6654


@component.add(
    name="Initial ecosystem maturity Z1",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_ecosystem_maturity_z1():
    """
    Kutch. I7. Assumption. GIFT City and Ahmedabad (Z2) highest; Kutch lowest.
    """
    return 0.2


@component.add(
    name="Initial ecosystem maturity Z2",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_ecosystem_maturity_z2():
    """
    North Gujarat and Ahmedabad. I7. Assumption. GIFT City and Ahmedabad (Z2) highest; Kutch lowest.
    """
    return 0.6


@component.add(
    name="Initial ecosystem maturity Z3",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_ecosystem_maturity_z3():
    """
    Saurashtra. I7. Assumption. GIFT City and Ahmedabad (Z2) highest; Kutch lowest.
    """
    return 0.4


@component.add(
    name="Initial ecosystem maturity Z4",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_ecosystem_maturity_z4():
    """
    Central Gujarat. I7. Assumption. GIFT City and Ahmedabad (Z2) highest; Kutch lowest.
    """
    return 0.4


@component.add(
    name="Initial ecosystem maturity Z5",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_ecosystem_maturity_z5():
    """
    South Gujarat. I7. Assumption. GIFT City and Ahmedabad (Z2) highest; Kutch lowest.
    """
    return 0.4


@component.add(
    name="Initial national demand",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_national_demand():
    """
    D1. Data. India operational capacity 1,789 MW in H1 2026 (Cushman and Wakefield); Savills also puts stock at 1.8 GW IT.
    """
    return 1800


@component.add(
    name="National demand growth",
    units="1/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def national_demand_growth():
    """
    D2. Data (range). Continuous rate of 0.22 (about 25% a year), between Savills (23% CAGR to 2030) and Wood Mackenzie (40% CAGR to 2030). Test 0.15 to 0.35.
    """
    return 0.22


@component.add(
    name="Base rest of India attractiveness",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_rest_of_india_attractiveness():
    """
    D3. Assumption.
    """
    return 0.5


@component.add(
    name="Initial competing load Z1",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_competing_load_z1():
    """
    Kutch. D4. Data + split rule. State peak about 28,000 MW in 2026 (26.4 GW in 2025; record 29,822 MW Oct 2026), split by discom consumption shares (PGVCL 30%, DGVCL 22%, UGVCL 22%, MGVCL 10%, others 16%; CMO Oct 2026). PGVCL split 1:2 Kutch:Saurashtra; others split 10% Ahmedabad, 6% Surat (assumption).
    """
    return 2800


@component.add(
    name="Initial competing load Z2",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_competing_load_z2():
    """
    North Gujarat and Ahmedabad. D4. Data + split rule. State peak about 28,000 MW in 2026 (26.4 GW in 2025; record 29,822 MW Oct 2026), split by discom consumption shares (PGVCL 30%, DGVCL 22%, UGVCL 22%, MGVCL 10%, others 16%; CMO Oct 2026). PGVCL split 1:2 Kutch:Saurashtra; others split 10% Ahmedabad, 6% Surat (assumption).
    """
    return 8960


@component.add(
    name="Initial competing load Z3",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_competing_load_z3():
    """
    Saurashtra. D4. Data + split rule. State peak about 28,000 MW in 2026 (26.4 GW in 2025; record 29,822 MW Oct 2026), split by discom consumption shares (PGVCL 30%, DGVCL 22%, UGVCL 22%, MGVCL 10%, others 16%; CMO Oct 2026). PGVCL split 1:2 Kutch:Saurashtra; others split 10% Ahmedabad, 6% Surat (assumption).
    """
    return 5600


@component.add(
    name="Initial competing load Z4",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_competing_load_z4():
    """
    Central Gujarat. D4. Data + split rule. State peak about 28,000 MW in 2026 (26.4 GW in 2025; record 29,822 MW Oct 2026), split by discom consumption shares (PGVCL 30%, DGVCL 22%, UGVCL 22%, MGVCL 10%, others 16%; CMO Oct 2026). PGVCL split 1:2 Kutch:Saurashtra; others split 10% Ahmedabad, 6% Surat (assumption).
    """
    return 2800


@component.add(
    name="Initial competing load Z5",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def initial_competing_load_z5():
    """
    South Gujarat. D4. Data + split rule. State peak about 28,000 MW in 2026 (26.4 GW in 2025; record 29,822 MW Oct 2026), split by discom consumption shares (PGVCL 30%, DGVCL 22%, UGVCL 22%, MGVCL 10%, others 16%; CMO Oct 2026). PGVCL split 1:2 Kutch:Saurashtra; others split 10% Ahmedabad, 6% Surat (assumption).
    """
    return 7840


@component.add(
    name="Competing load growth",
    units="1/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def competing_load_growth():
    """
    D5. Data. State peak rose from 7.7 GW (2002) to 26.4 GW (2025), about 5.4% a year (Governor, Feb 2026).
    """
    return 0.05


@component.add(
    name="Initial solar Z1", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_solar_z1():
    """
    Kutch. D6. Data + split rule. State 32,302.7 MW (May 2026, CMO). Kutch: Khavda 15.54 GW commissioned, about 80% assumed solar. Rooftop 7,408 MW split by consumption share; other ground-mounted split by assumption.
    """
    return 12741


@component.add(
    name="Initial solar Z2", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_solar_z2():
    """
    North Gujarat and Ahmedabad. D6. Data + split rule. State 32,302.7 MW (May 2026, CMO). Kutch: Khavda 15.54 GW commissioned, about 80% assumed solar. Rooftop 7,408 MW split by consumption share; other ground-mounted split by assumption.
    """
    return 7529


@component.add(
    name="Initial solar Z3", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_solar_z3():
    """
    Saurashtra. D6. Data + split rule. State 32,302.7 MW (May 2026, CMO). Kutch: Khavda 15.54 GW commissioned, about 80% assumed solar. Rooftop 7,408 MW split by consumption share; other ground-mounted split by assumption.
    """
    return 5350


@component.add(
    name="Initial solar Z4", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_solar_z4():
    """
    Central Gujarat. D6. Data + split rule. State 32,302.7 MW (May 2026, CMO). Kutch: Khavda 15.54 GW commissioned, about 80% assumed solar. Rooftop 7,408 MW split by consumption share; other ground-mounted split by assumption.
    """
    return 2675


@component.add(
    name="Initial solar Z5", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_solar_z5():
    """
    South Gujarat. D6. Data + split rule. State 32,302.7 MW (May 2026, CMO). Kutch: Khavda 15.54 GW commissioned, about 80% assumed solar. Rooftop 7,408 MW split by consumption share; other ground-mounted split by assumption.
    """
    return 4008


@component.add(
    name="Solar additions Z1",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def solar_additions_z1():
    """
    Kutch. D7. Data + split rule. State target 105 GW renewables by 2030 from 50.4 GW (CMO, Jul 2026) is about 14.6 GW a year; about 85% solar. Khavda has 21.8 GW still to build. Zone split is an assumption.
    """
    return 4600


@component.add(
    name="Solar additions Z2",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def solar_additions_z2():
    """
    North Gujarat and Ahmedabad. D7. Data + split rule. State target 105 GW renewables by 2030 from 50.4 GW (CMO, Jul 2026) is about 14.6 GW a year; about 85% solar. Khavda has 21.8 GW still to build. Zone split is an assumption.
    """
    return 3100


@component.add(
    name="Solar additions Z3",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def solar_additions_z3():
    """
    Saurashtra. D7. Data + split rule. State target 105 GW renewables by 2030 from 50.4 GW (CMO, Jul 2026) is about 14.6 GW a year; about 85% solar. Khavda has 21.8 GW still to build. Zone split is an assumption.
    """
    return 2350


@component.add(
    name="Solar additions Z4",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def solar_additions_z4():
    """
    Central Gujarat. D7. Data + split rule. State target 105 GW renewables by 2030 from 50.4 GW (CMO, Jul 2026) is about 14.6 GW a year; about 85% solar. Khavda has 21.8 GW still to build. Zone split is an assumption.
    """
    return 1175


@component.add(
    name="Solar additions Z5",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def solar_additions_z5():
    """
    South Gujarat. D7. Data + split rule. State target 105 GW renewables by 2030 from 50.4 GW (CMO, Jul 2026) is about 14.6 GW a year; about 85% solar. Khavda has 21.8 GW still to build. Zone split is an assumption.
    """
    return 1175


@component.add(
    name="Initial wind Z1", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_wind_z1():
    """
    Kutch. D8. Data + split rule. State 15,850.56 MW (May 2026); Kutch about 50% (7,477 of 14,821 MW, Dec 2025); the rest is in Saurashtra districts (Jamnagar, Dwarka, Amreli, Rajkot).
    """
    return 7990


@component.add(
    name="Initial wind Z2", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_wind_z2():
    """
    North Gujarat and Ahmedabad. D8. Data + split rule. State 15,850.56 MW (May 2026); Kutch about 50% (7,477 of 14,821 MW, Dec 2025); the rest is in Saurashtra districts (Jamnagar, Dwarka, Amreli, Rajkot).
    """
    return 0


@component.add(
    name="Initial wind Z3", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_wind_z3():
    """
    Saurashtra. D8. Data + split rule. State 15,850.56 MW (May 2026); Kutch about 50% (7,477 of 14,821 MW, Dec 2025); the rest is in Saurashtra districts (Jamnagar, Dwarka, Amreli, Rajkot).
    """
    return 7861


@component.add(
    name="Initial wind Z4", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_wind_z4():
    """
    Central Gujarat. D8. Data + split rule. State 15,850.56 MW (May 2026); Kutch about 50% (7,477 of 14,821 MW, Dec 2025); the rest is in Saurashtra districts (Jamnagar, Dwarka, Amreli, Rajkot).
    """
    return 0


@component.add(
    name="Initial wind Z5", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_wind_z5():
    """
    South Gujarat. D8. Data + split rule. State 15,850.56 MW (May 2026); Kutch about 50% (7,477 of 14,821 MW, Dec 2025); the rest is in Saurashtra districts (Jamnagar, Dwarka, Amreli, Rajkot).
    """
    return 0


@component.add(
    name="Wind additions Z1",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def wind_additions_z1():
    """
    Kutch. D9. Data + split rule. About 15% of the 14.6 GW a year implied by the 2030 target; Kutch and Saurashtra only.
    """
    return 800


@component.add(
    name="Wind additions Z2",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def wind_additions_z2():
    """
    North Gujarat and Ahmedabad. D9. Data + split rule. About 15% of the 14.6 GW a year implied by the 2030 target; Kutch and Saurashtra only.
    """
    return 0


@component.add(
    name="Wind additions Z3",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def wind_additions_z3():
    """
    Saurashtra. D9. Data + split rule. About 15% of the 14.6 GW a year implied by the 2030 target; Kutch and Saurashtra only.
    """
    return 1400


@component.add(
    name="Wind additions Z4",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def wind_additions_z4():
    """
    Central Gujarat. D9. Data + split rule. About 15% of the 14.6 GW a year implied by the 2030 target; Kutch and Saurashtra only.
    """
    return 0


@component.add(
    name="Wind additions Z5",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def wind_additions_z5():
    """
    South Gujarat. D9. Data + split rule. About 15% of the 14.6 GW a year implied by the 2030 target; Kutch and Saurashtra only.
    """
    return 0


@component.add(
    name="Initial hydro Z1", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_hydro_z1():
    """
    Kutch. D10. Data (published plant capacities). Sardar Sarovar about 1,450 MW and Kadana about 240 MW (Z4), Ukai about 300 MW (Z5). No scenario adds hydro.
    """
    return 0


@component.add(
    name="Initial hydro Z2", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_hydro_z2():
    """
    North Gujarat and Ahmedabad. D10. Data (published plant capacities). Sardar Sarovar about 1,450 MW and Kadana about 240 MW (Z4), Ukai about 300 MW (Z5). No scenario adds hydro.
    """
    return 0


@component.add(
    name="Initial hydro Z3", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_hydro_z3():
    """
    Saurashtra. D10. Data (published plant capacities). Sardar Sarovar about 1,450 MW and Kadana about 240 MW (Z4), Ukai about 300 MW (Z5). No scenario adds hydro.
    """
    return 0


@component.add(
    name="Initial hydro Z4", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_hydro_z4():
    """
    Central Gujarat. D10. Data (published plant capacities). Sardar Sarovar about 1,450 MW and Kadana about 240 MW (Z4), Ukai about 300 MW (Z5). No scenario adds hydro.
    """
    return 1690


@component.add(
    name="Initial hydro Z5", units="MW", comp_type="Constant", comp_subtype="Normal"
)
def initial_hydro_z5():
    """
    South Gujarat. D10. Data (published plant capacities). Sardar Sarovar about 1,450 MW and Kadana about 240 MW (Z4), Ukai about 300 MW (Z5). No scenario adds hydro.
    """
    return 300


@component.add(
    name="Hydro additions Z1",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def hydro_additions_z1():
    """
    Kutch. D11. Assumption.
    """
    return 0


@component.add(
    name="Hydro additions Z2",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def hydro_additions_z2():
    """
    North Gujarat and Ahmedabad. D11. Assumption.
    """
    return 0


@component.add(
    name="Hydro additions Z3",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def hydro_additions_z3():
    """
    Saurashtra. D11. Assumption.
    """
    return 0


@component.add(
    name="Hydro additions Z4",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def hydro_additions_z4():
    """
    Central Gujarat. D11. Assumption.
    """
    return 0


@component.add(
    name="Hydro additions Z5",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def hydro_additions_z5():
    """
    South Gujarat. D11. Assumption.
    """
    return 0


@component.add(
    name="Base chip availability",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_chip_availability():
    """
    D12. Assumption.
    """
    return 0.85


@component.add(
    name="Base equipment lead time",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_equipment_lead_time():
    """
    D13. Data. Ministry of Power (Rajya Sabha, Mar 2026): 220 kV transformers 11-15 months, 400 kV about 15 months.
    """
    return 1.25


@component.add(
    name="IT hardware cost decline",
    units="1/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def it_hardware_cost_decline():
    """
    D14. Assumption.
    """
    return 0.03


@component.add(
    name="AI share 2026", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def ai_share_2026():
    """
    D15. Data. Wood Mackenzie: AI-dedicated 275 MW of 2.2 GW in 2025 (12.5%).
    """
    return 0.15


@component.add(
    name="AI share growth", units="1/Year", comp_type="Constant", comp_subtype="Normal"
)
def ai_share_growth():
    """
    D16. Data. Wood Mackenzie: AI-dedicated 6,546 MW of 12 GW by 2030 (55%), about 8 points a year.
    """
    return 0.08


@component.add(
    name="Base Gujarat share", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def base_gujarat_share():
    """
    P1. Assumption (anchored). Gujarat share of India capacity operating or under construction in 2026, counting Reliance phase 1: (125)/(1,789+509), about 5%. Test 0.02 to 0.15.
    """
    return 0.05


@component.add(
    name="Effect of Gujarat attractiveness on share",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def effect_of_gujarat_attractiveness_on_share():
    """
    P2. Assumption.
    """
    return 1


@component.add(
    name="Zone share sharpness",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def zone_share_sharpness():
    """
    P3. Assumption. Zone share = attractiveness^k / sum. k = 2 so that differences in attractiveness matter.
    """
    return 2


@component.add(
    name="Weight gap", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def weight_gap():
    """
    P4. Assumption.
    """
    return 0.5


@component.add(
    name="Weight attractiveness",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def weight_attractiveness():
    """
    P5. Assumption.
    """
    return 0.3


@component.add(
    name="Weight utilisation", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def weight_utilisation():
    """
    P6. Assumption.
    """
    return 0.2


@component.add(
    name="Announcement response time",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def announcement_response_time():
    """
    P7. Assumption. Time in years for investors to turn interest into announcements.
    """
    return 1


@component.add(
    name="Base approval delay Z1",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_approval_delay_z1():
    """
    Kutch. P8. Data (range). Permitting typically 6-18 months in India (industry guide); midpoint 1 year.
    """
    return 1


@component.add(
    name="Base approval delay Z2",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_approval_delay_z2():
    """
    North Gujarat and Ahmedabad. P8. Data (range). Permitting typically 6-18 months in India (industry guide); midpoint 1 year.
    """
    return 1


@component.add(
    name="Base approval delay Z3",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_approval_delay_z3():
    """
    Saurashtra. P8. Data (range). Permitting typically 6-18 months in India (industry guide); midpoint 1 year.
    """
    return 1


@component.add(
    name="Base approval delay Z4",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_approval_delay_z4():
    """
    Central Gujarat. P8. Data (range). Permitting typically 6-18 months in India (industry guide); midpoint 1 year.
    """
    return 1


@component.add(
    name="Base approval delay Z5",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_approval_delay_z5():
    """
    South Gujarat. P8. Data (range). Permitting typically 6-18 months in India (industry guide); midpoint 1 year.
    """
    return 1


@component.add(
    name="Congestion reference starts Z1",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def congestion_reference_starts_z1():
    """
    Kutch. P9. Assumption.
    """
    return 100


@component.add(
    name="Congestion reference starts Z2",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def congestion_reference_starts_z2():
    """
    North Gujarat and Ahmedabad. P9. Assumption.
    """
    return 100


@component.add(
    name="Congestion reference starts Z3",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def congestion_reference_starts_z3():
    """
    Saurashtra. P9. Assumption.
    """
    return 100


@component.add(
    name="Congestion reference starts Z4",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def congestion_reference_starts_z4():
    """
    Central Gujarat. P9. Assumption.
    """
    return 100


@component.add(
    name="Congestion reference starts Z5",
    units="MW/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def congestion_reference_starts_z5():
    """
    South Gujarat. P9. Assumption.
    """
    return 100


@component.add(
    name="Congestion averaging time",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def congestion_averaging_time():
    """
    P9b. Assumption. Avoids a simultaneous equation between starts and approval delay.
    """
    return 1


@component.add(
    name="Learning effect on approval delay",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def learning_effect_on_approval_delay():
    """
    P10. Assumption. Each doubling of operating capacity cuts approval delay by 5%.
    """
    return 0.05


@component.add(
    name="Learning smoothing time",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def learning_smoothing_time():
    """
    P11. Assumption.
    """
    return 2


@component.add(
    name="Learning reference capacity",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def learning_reference_capacity():
    """
    P11b. Assumption. Learning is counted from at least 100 MW, so zones starting near zero do not show unrealistic learning.
    """
    return 100


@component.add(
    name="Construction time", units="Year", comp_type="Constant", comp_subtype="Normal"
)
def construction_time():
    """
    P12. Data. Physical build 10-12 months (CtrlS, 2026). With 1.25 years of equipment lead time, total 2.25 years, matching the 24-30 month greenfield cycle (CapitaLand, AIM 2026).
    """
    return 1


@component.add(
    name="Asset life", units="Year", comp_type="Constant", comp_subtype="Normal"
)
def asset_life():
    """
    P13. Assumption. 15-year service life; plausible range 10 to 20 years.
    """
    return 15


@component.add(
    name="Land per MW", units="ha/MW", comp_type="Constant", comp_subtype="Normal"
)
def land_per_mw():
    """
    P14. Data. About 10 acres for a 10 MW facility including expansion space (Takshashila, Oct 2025). Range 0.04 (dense campus) to 0.6 (AI campus).
    """
    return 0.4


@component.add(
    name="Hardware delivery lag",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def hardware_delivery_lag():
    """
    H1. Assumption.
    """
    return 0.5


@component.add(
    name="Power per MW", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def power_per_mw():
    """
    E1. Data. Indian data centres PUE 1.3-1.6; 1.6 assumed for 2024 (Takshashila, Oct 2025).
    """
    return 1.6


@component.add(
    name="AI power uplift", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def ai_power_uplift():
    """
    E2. Assumption.
    """
    return 0.2


@component.add(
    name="Dry cooling power uplift",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def dry_cooling_power_uplift():
    """
    E3. Assumption.
    """
    return 0.1


@component.add(
    name="Grid spending share",
    units="1/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def grid_spending_share():
    """
    E4. Assumption.
    """
    return 0.1


@component.add(
    name="Target headroom fraction",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def target_headroom_fraction():
    """
    E5. Assumption.
    """
    return 0.15


@component.add(
    name="Grid cost per MW",
    units="INRcr/MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def grid_cost_per_mw():
    """
    E6. Data. Green Energy Corridor Phase II: about Rs 602 crore per GW of generation supported.
    """
    return 0.6


@component.add(
    name="Grid build time", units="Year", comp_type="Constant", comp_subtype="Normal"
)
def grid_build_time():
    """
    E7. Assumption. 3-year grid build time; plausible range 2 to 5 years.
    """
    return 3


@component.add(
    name="Headroom for full reliability",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def headroom_for_full_reliability():
    """
    E8. Assumption.
    """
    return 0.2


@component.add(
    name="Base electricity cost",
    units="INR/kWh",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_electricity_cost():
    """
    E9. Data (range). Gujarat discom average cost of supply Rs 6.25-7.61/kWh (2023-24, GERC data); Dholera power Rs 5.80/unit (NICDC).
    """
    return 6.5


@component.add(
    name="Scarcity effect on cost",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def scarcity_effect_on_cost():
    """
    E10. Assumption.
    """
    return 0.3


@component.add(
    name="Renewable effect on cost",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def renewable_effect_on_cost():
    """
    E11. Assumption.
    """
    return 0.15


@component.add(
    name="Tariff pass through",
    units="INR/kWh/(INRcr/Year)",
    comp_type="Constant",
    comp_subtype="Normal",
)
def tariff_pass_through():
    """
    E12. Assumption.
    """
    return 0.0002


@component.add(
    name="Tariff recovery lag",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def tariff_recovery_lag():
    """
    E13. Assumption.
    """
    return 2


@component.add(
    name="Firm factor solar", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def firm_factor_solar():
    """
    E14. Assumption (evidence). Set at 0.1: the state peak is in the evening and Gujarat buys power at evening peak despite about 10 GW of midday solar (Dec 2025).
    """
    return 0.1


@component.add(
    name="Firm factor wind", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def firm_factor_wind():
    """
    E15. Assumption. Share of installed wind capacity counted as firm supply; plausible range 0.2 to 0.4.
    """
    return 0.3


@component.add(
    name="Firm factor hydro", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def firm_factor_hydro():
    """
    E16. Assumption. Share of installed hydro capacity counted as firm supply; plausible range 0.3 to 0.7.
    """
    return 0.5


@component.add(
    name="Grid emission factor",
    units="tCO2/(MW*h)",
    comp_type="Constant",
    comp_subtype="Normal",
)
def grid_emission_factor():
    """
    E17. Data. CEA CO2 Baseline Database v20: weighted average 0.727 tCO2/MWh (FY 2023-24). A later CEA figure of 0.675 is cited; use as low case.
    """
    return 0.727


@component.add(
    name="Hours per year", units="h/Year", comp_type="Constant", comp_subtype="Normal"
)
def hours_per_year():
    """
    E18. Fixed.
    """
    return 8760


@component.add(
    name="Water supply Z1", units="ML/day", comp_type="Constant", comp_subtype="Normal"
)
def water_supply_z1():
    """
    Kutch. W1. Assumption. Water available to data centres. Sized so the 7.5 GW state target could be cooled; Kutch lowest (water-scarce); Jamnagar includes seawater desalination (Reliance/Meta).
    """
    return 60


@component.add(
    name="Water supply Z2", units="ML/day", comp_type="Constant", comp_subtype="Normal"
)
def water_supply_z2():
    """
    North Gujarat and Ahmedabad. W1. Assumption. Water available to data centres. Sized so the 7.5 GW state target could be cooled; Kutch lowest (water-scarce); Jamnagar includes seawater desalination (Reliance/Meta).
    """
    return 150


@component.add(
    name="Water supply Z3", units="ML/day", comp_type="Constant", comp_subtype="Normal"
)
def water_supply_z3():
    """
    Saurashtra. W1. Assumption. Water available to data centres. Sized so the 7.5 GW state target could be cooled; Kutch lowest (water-scarce); Jamnagar includes seawater desalination (Reliance/Meta).
    """
    return 150


@component.add(
    name="Water supply Z4", units="ML/day", comp_type="Constant", comp_subtype="Normal"
)
def water_supply_z4():
    """
    Central Gujarat. W1. Assumption. Water available to data centres. Sized so the 7.5 GW state target could be cooled; Kutch lowest (water-scarce); Jamnagar includes seawater desalination (Reliance/Meta).
    """
    return 100


@component.add(
    name="Water supply Z5", units="ML/day", comp_type="Constant", comp_subtype="Normal"
)
def water_supply_z5():
    """
    South Gujarat. W1. Assumption. Water available to data centres. Sized so the 7.5 GW state target could be cooled; Kutch lowest (water-scarce); Jamnagar includes seawater desalination (Reliance/Meta).
    """
    return 120


@component.add(
    name="Water per MW", units="ML/day/MW", comp_type="Constant", comp_subtype="Normal"
)
def water_per_mw():
    """
    W2. Data. About 25.5 million litres per MW per year in Indian conditions (Takshashila, Oct 2025) = 0.07 ML/day per MW.
    """
    return 0.07


@component.add(
    name="Dry cooling water saving",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def dry_cooling_water_saving():
    """
    W3. Assumption.
    """
    return 0.8


@component.add(
    name="Base dry cooling share",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_dry_cooling_share():
    """
    W4. Assumption.
    """
    return 0.3


@component.add(
    name="Water scarcity response",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def water_scarcity_response():
    """
    W5. Assumption.
    """
    return 0.5


@component.add(
    name="Cost response", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def cost_response():
    """
    W6. Assumption.
    """
    return 0.2


@component.add(
    name="AI response", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def ai_response():
    """
    W7. Assumption.
    """
    return 0.3


@component.add(
    name="Cooling adjustment time",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def cooling_adjustment_time():
    """
    W8. Assumption. Avoids simultaneous equations through cooling choice.
    """
    return 2


@component.add(
    name="Base land release Z1",
    units="ha/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_land_release_z1():
    """
    Kutch. L1. Assumption. 5% of initial land per year.
    """
    return 100


@component.add(
    name="Base land release Z2",
    units="ha/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_land_release_z2():
    """
    North Gujarat and Ahmedabad. L1. Assumption. 5% of initial land per year.
    """
    return 150


@component.add(
    name="Base land release Z3",
    units="ha/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_land_release_z3():
    """
    Saurashtra. L1. Assumption. 5% of initial land per year.
    """
    return 75


@component.add(
    name="Base land release Z4",
    units="ha/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_land_release_z4():
    """
    Central Gujarat. L1. Assumption. 5% of initial land per year.
    """
    return 25


@component.add(
    name="Base land release Z5",
    units="ha/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_land_release_z5():
    """
    South Gujarat. L1. Assumption. 5% of initial land per year.
    """
    return 25


@component.add(
    name="Base land price Z1",
    units="INRcr/ha",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_land_price_z1():
    """
    Kutch. L2. Data + assumption. Z2: Dholera allotment Rs 2,750/m2 = Rs 2.75 cr/ha (NICDC). GIDC estates range Rs 650-8,420/m2 (FY 2024-25). Other zones by assumption.
    """
    return 1


@component.add(
    name="Base land price Z2",
    units="INRcr/ha",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_land_price_z2():
    """
    North Gujarat and Ahmedabad. L2. Data + assumption. Z2: Dholera allotment Rs 2,750/m2 = Rs 2.75 cr/ha (NICDC). GIDC estates range Rs 650-8,420/m2 (FY 2024-25). Other zones by assumption.
    """
    return 2.75


@component.add(
    name="Base land price Z3",
    units="INRcr/ha",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_land_price_z3():
    """
    Saurashtra. L2. Data + assumption. Z2: Dholera allotment Rs 2,750/m2 = Rs 2.75 cr/ha (NICDC). GIDC estates range Rs 650-8,420/m2 (FY 2024-25). Other zones by assumption.
    """
    return 1.5


@component.add(
    name="Base land price Z4",
    units="INRcr/ha",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_land_price_z4():
    """
    Central Gujarat. L2. Data + assumption. Z2: Dholera allotment Rs 2,750/m2 = Rs 2.75 cr/ha (NICDC). GIDC estates range Rs 650-8,420/m2 (FY 2024-25). Other zones by assumption.
    """
    return 4


@component.add(
    name="Base land price Z5",
    units="INRcr/ha",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_land_price_z5():
    """
    South Gujarat. L2. Data + assumption. Z2: Dholera allotment Rs 2,750/m2 = Rs 2.75 cr/ha (NICDC). GIDC estates range Rs 650-8,420/m2 (FY 2024-25). Other zones by assumption.
    """
    return 5


@component.add(
    name="Land scarcity effect",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def land_scarcity_effect():
    """
    L3. Assumption.
    """
    return 0.5


@component.add(
    name="Price effect on release",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def price_effect_on_release():
    """
    L4. Assumption.
    """
    return 0.5


@component.add(
    name="Land release lag", units="Year", comp_type="Constant", comp_subtype="Normal"
)
def land_release_lag():
    """
    L5. Assumption.
    """
    return 2


@component.add(
    name="Base capex per MW",
    units="INRcr/MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_capex_per_mw():
    """
    C1. Data. Rs 70-75 crore per MW (CRISIL via Gujarat Samachar, 2025); minister: Rs 70,000 cr to 1 lakh cr per GW (Jul 2026); Dholera MoU Rs 25,000 cr for 250 MW.
    """
    return 75


@component.add(
    name="Hardware share of capex",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def hardware_share_of_capex():
    """
    C2. Data. JM Financial: colocation shell about Rs 46.5 cr/MW; the rest of a Rs 75 cr/MW total (about 38%) is IT hardware.
    """
    return 0.4


@component.add(
    name="AI capex uplift", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def ai_capex_uplift():
    """
    C3. Assumption.
    """
    return 0.3


@component.add(
    name="Tight grid capex uplift",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def tight_grid_capex_uplift():
    """
    C4. Assumption.
    """
    return 0.1


@component.add(
    name="Dry cooling capex uplift",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def dry_cooling_capex_uplift():
    """
    C5. Assumption.
    """
    return 0.05


@component.add(
    name="Ecosystem build up time",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def ecosystem_build_up_time():
    """
    X1. Assumption.
    """
    return 3


@component.add(
    name="Capacity for full ecosystem Z1",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def capacity_for_full_ecosystem_z1():
    """
    Kutch. X2. Assumption.
    """
    return 500


@component.add(
    name="Capacity for full ecosystem Z2",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def capacity_for_full_ecosystem_z2():
    """
    North Gujarat and Ahmedabad. X2. Assumption.
    """
    return 500


@component.add(
    name="Capacity for full ecosystem Z3",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def capacity_for_full_ecosystem_z3():
    """
    Saurashtra. X2. Assumption.
    """
    return 500


@component.add(
    name="Capacity for full ecosystem Z4",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def capacity_for_full_ecosystem_z4():
    """
    Central Gujarat. X2. Assumption.
    """
    return 500


@component.add(
    name="Capacity for full ecosystem Z5",
    units="MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def capacity_for_full_ecosystem_z5():
    """
    South Gujarat. X2. Assumption.
    """
    return 500


@component.add(
    name="Workforce weight", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def workforce_weight():
    """
    X3. Assumption.
    """
    return 0.3


@component.add(
    name="Workers per MW",
    units="persons/MW",
    comp_type="Constant",
    comp_subtype="Normal",
)
def workers_per_mw():
    """
    X4. Data (range). About 1,000 permanent jobs per GW (The Week, 2026) to about 150 engineers per 30-50 MW (industry, 2026).
    """
    return 3


@component.add(
    name="Skills formation time",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def skills_formation_time():
    """
    X5. Assumption.
    """
    return 2


@component.add(
    name="Weight infrastructure margin",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def weight_infrastructure_margin():
    """
    A1. Assumption.
    """
    return 0.3


@component.add(
    name="Weight grid reliability",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def weight_grid_reliability():
    """
    A2. Assumption.
    """
    return 0.15


@component.add(
    name="Weight electricity cost",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def weight_electricity_cost():
    """
    A3. Assumption.
    """
    return 0.15


@component.add(
    name="Weight capex", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def weight_capex():
    """
    A4. Assumption.
    """
    return 0.15


@component.add(
    name="Weight ecosystem", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def weight_ecosystem():
    """
    A5. Assumption.
    """
    return 0.15


@component.add(
    name="Weight incentives", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def weight_incentives():
    """
    A6. Assumption.
    """
    return 0.1


@component.add(
    name="Incentive level for full effect",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def incentive_level_for_full_effect():
    """
    A7. Assumption.
    """
    return 0.25


@component.add(
    name="Reference headroom fraction",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def reference_headroom_fraction():
    """
    A8. Assumption.
    """
    return 0.2


@component.add(
    name="Reference water margin Z1",
    units="ML/day",
    comp_type="Constant",
    comp_subtype="Normal",
)
def reference_water_margin_z1():
    """
    Kutch. A9. Assumption. 20% of water supply.
    """
    return 12


@component.add(
    name="Reference water margin Z2",
    units="ML/day",
    comp_type="Constant",
    comp_subtype="Normal",
)
def reference_water_margin_z2():
    """
    North Gujarat and Ahmedabad. A9. Assumption. 20% of water supply.
    """
    return 30


@component.add(
    name="Reference water margin Z3",
    units="ML/day",
    comp_type="Constant",
    comp_subtype="Normal",
)
def reference_water_margin_z3():
    """
    Saurashtra. A9. Assumption. 20% of water supply.
    """
    return 30


@component.add(
    name="Reference water margin Z4",
    units="ML/day",
    comp_type="Constant",
    comp_subtype="Normal",
)
def reference_water_margin_z4():
    """
    Central Gujarat. A9. Assumption. 20% of water supply.
    """
    return 20


@component.add(
    name="Reference water margin Z5",
    units="ML/day",
    comp_type="Constant",
    comp_subtype="Normal",
)
def reference_water_margin_z5():
    """
    South Gujarat. A9. Assumption. 20% of water supply.
    """
    return 24


@component.add(
    name="Reference land Z1", units="ha", comp_type="Constant", comp_subtype="Normal"
)
def reference_land_z1():
    """
    Kutch. A10. Assumption. 20% of initial land.
    """
    return 400


@component.add(
    name="Reference land Z2", units="ha", comp_type="Constant", comp_subtype="Normal"
)
def reference_land_z2():
    """
    North Gujarat and Ahmedabad. A10. Assumption. 20% of initial land.
    """
    return 600


@component.add(
    name="Reference land Z3", units="ha", comp_type="Constant", comp_subtype="Normal"
)
def reference_land_z3():
    """
    Saurashtra. A10. Assumption. 20% of initial land.
    """
    return 300


@component.add(
    name="Reference land Z4", units="ha", comp_type="Constant", comp_subtype="Normal"
)
def reference_land_z4():
    """
    Central Gujarat. A10. Assumption. 20% of initial land.
    """
    return 100


@component.add(
    name="Reference land Z5", units="ha", comp_type="Constant", comp_subtype="Normal"
)
def reference_land_z5():
    """
    South Gujarat. A10. Assumption. 20% of initial land.
    """
    return 100


@component.add(
    name="Economic value per MW",
    units="INRcr/(Year*MW)",
    comp_type="Constant",
    comp_subtype="Normal",
)
def economic_value_per_mw():
    """
    F1. Data. Colocation about Rs 7,700 per kW per month (JM Financial, Mar 2025) = Rs 9.2 cr per MW per year.
    """
    return 9.2


@component.add(
    name="Tax share", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def tax_share():
    """
    F2. Assumption.
    """
    return 0.1


@component.add(
    name="Fiscal lag", units="Year", comp_type="Constant", comp_subtype="Normal"
)
def fiscal_lag():
    """
    F3. Assumption.
    """
    return 1


@component.add(
    name="Base policy incentives",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def base_policy_incentives():
    """
    F4. Data (derived). Data Centre Policy 2026-29: 2.5% capital subsidy (Dholera), up to 4% interest subsidy for 10 years (cap Rs 25 cr a year), Rs 1/unit power subsidy for 20 years, SGST reimbursement; total capped at 75% of eligible investment. Present value estimated at about 15% of capex.
    """
    return 0.15


@component.add(
    name="Max incentive commitments per year",
    units="1/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def max_incentive_commitments_per_year():
    """
    F5. Assumption (derived). New subsidy commitments per year may be up to this multiple of fiscal capacity: payouts of at most 20% of the budget a year (0.2) x 10-year disbursement = 2.
    """
    return 2


@component.add(
    name="Incentive disbursement time",
    units="Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def incentive_disbursement_time():
    """
    F6. Data (derived). Policy 2026-29 disburses incentives over 20 years, at most 5% of the eligible amount a year (Power Peak Digest, Jul 2026); average payout about 10 years.
    """
    return 10


@component.add(
    name="Policy start year", units="Year", comp_type="Constant", comp_subtype="Normal"
)
def policy_start_year():
    """
    S. Scenarios start here.
    """
    return 2027


@component.add(
    name="S1 dedicated grid budget",
    units="INRcr/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def s1_dedicated_grid_budget():
    """
    S1. Grid-first: Rs 1,000 crore a year, about a quarter of the Energy and Petrochemicals Department budget for 2026-27 (Rs 4,020 crore). Assumption; test 500 to 2,000.
    """
    return 1000


@component.add(
    name="S2 incentive increase",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def s2_incentive_increase():
    """
    S2. Incentive-led: +10 points of capex.
    """
    return 0.1


@component.add(
    name="S3 renewable additions factor",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def s3_renewable_additions_factor():
    """
    S3. Renewable-led: solar and wind additions doubled in the push zones.
    """
    return 2


@component.add(
    name="S4 extra demand growth",
    units="1/Year",
    comp_type="Constant",
    comp_subtype="Normal",
)
def s4_extra_demand_growth():
    """
    S4. AI demand surge: national demand grows at about 0.34 a year instead of 0.22, which is the 40 per cent a year (continuous 0.336) that Wood Mackenzie projects for India to 2030. Extra rate = 0.336 - 0.22 = about 0.12. Test 0.06 to 0.18.
    """
    return 0.12


@component.add(
    name="S4 surge end year", units="Year", comp_type="Constant", comp_subtype="Normal"
)
def s4_surge_end_year():
    """
    S4. AI demand surge: the extra growth runs from the policy start year to 2030, the horizon of the Wood Mackenzie forecast; after that growth returns to the base rate.
    """
    return 2030


@component.add(
    name="Renewable push zones Z1",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def renewable_push_zones_z1():
    """
    Kutch. S3b. Kutch and Saurashtra.
    """
    return 1


@component.add(
    name="Renewable push zones Z2",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def renewable_push_zones_z2():
    """
    North Gujarat and Ahmedabad. S3b. Kutch and Saurashtra.
    """
    return 0


@component.add(
    name="Renewable push zones Z3",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def renewable_push_zones_z3():
    """
    Saurashtra. S3b. Kutch and Saurashtra.
    """
    return 1


@component.add(
    name="Renewable push zones Z4",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def renewable_push_zones_z4():
    """
    Central Gujarat. S3b. Kutch and Saurashtra.
    """
    return 0


@component.add(
    name="Renewable push zones Z5",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def renewable_push_zones_z5():
    """
    South Gujarat. S3b. Kutch and Saurashtra.
    """
    return 0
