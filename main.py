import argparse
import sys

from display import Display
from parser import MapParser, ParseError
from pathfinder import NoPathError
from scheduler import Scheduler
from simulation import Simulation, SimulationError


def parse_args() -> argparse.Namespace:
    """Esegue il parsing degli argomenti ricevuti dalla command line"""
    parser = argparse.ArgumentParser(
        description="Route drones through a network of zones."
    )
    parser.add_argument("map_file", help="path to the map file")
    parser.add_argument(
        "--visual",
        action="store_true",
        help="show the colored step-by-step visualization",
    )
    return parser.parse_args()


def main() -> int:
    """Simula i movimenti necessari ad una flotta di droni per andare da
    un punto start ad un punto end nel minor tempo(turni) possibile."""
    args = parse_args()

    try:
        parser = MapParser()
        graph = parser.parse_file(args.map_file)
        drones = Scheduler(graph).assign()
        turns = Simulation(graph, drones).run()
        if args.visual:
            Display(graph, turns).display()
        else:
            for turn in turns:
                print(" ".join(text for _, text in turn))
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
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
