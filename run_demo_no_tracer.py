from copy import deepcopy

from demo_scenarios import SCENARIOS
from demo_app.main_flow import process_checkout


def run_scenario(name):
    scenario = deepcopy(SCENARIOS[name])
    result = process_checkout(scenario)

    print(f"\nScenario: {name}")
    print(f"  status: {result['status']}")
    print(f"  total: {result['total']}")
    print(f"  payment: {result['payment']['status']}")
    print(f"  fulfillment: {result['fulfillment']['status']}")

    return result


def main():
    for scenario_name in SCENARIOS:
        run_scenario(scenario_name)


if __name__ == "__main__":
    main()
