import sys

from parser import MapParser, ParseError
from pathfinder import NoPathError
from scheduler import Scheduler
from simulation import Simulation, SimulationError


def main() -> int:
    """"""
    if len(sys.argv) != 2:
        print("Usage: python main.py <map>", file=sys.stderr)
        return 1
    try:
        parser = MapParser()
        graph = parser.parse_file(sys.argv[1])
        drones = Scheduler(graph).assign()
        sim = Simulation(graph, drones).run()
        for n, turn in enumerate(sim, 1):
            print(f"Turn {n}: " + " ".join(text for _, text in turn))
    except ParseError as e:
        print(f"Parse error: {e}", file=sys.stderr)
        return 1
    except NoPathError as e:
        print(f"Pathfinding error: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except SimulationError as e:
        print(f"SimulationError: {e}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
