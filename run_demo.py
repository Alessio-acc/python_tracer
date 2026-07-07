from copy import deepcopy

from demo_scenarios import SCENARIOS
from demo_app.main_flow import process_checkout
from trace_log import trace_run


def run_scenario(name):
    scenario = deepcopy(SCENARIOS[name])
    html_diagram_path = f"diagrams_html/{name}.html"
    result = trace_run(
        process_checkout,
        scenario,
        html_diagram_path=html_diagram_path,
        trace_roots=["demo_app"],
        max_loop_samples=2,
    )

    print(f"\nScenario: {name}")
    print(f"  status: {result['status']}")
    print(f"  total: {result['total']}")
    print(f"  payment: {result['payment']['status']}")
    print(f"  fulfillment: {result['fulfillment']['status']}")
    print(f"  html diagram: {html_diagram_path}")

    return result


def main():
    for scenario_name in SCENARIOS:
        run_scenario(scenario_name)


if __name__ == "__main__":
    main()
