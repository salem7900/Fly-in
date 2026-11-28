import sys

from parser import MapParser, ParseError
from pathfinder import NoPathError, Pathfinder


def main() -> int:
    """"""
    if len(sys.argv) != 2:
        print("Usage: python main.py <map>", file=sys.stderr)
        return 1
    try:
        parser = MapParser()
        graph = parser.parse_file(sys.argv[1])
        pf = Pathfinder(graph)
        path = pf.find_shortest_path()
        print(path)
    except ParseError as e:
        print(f"Parse error: {e}", file=sys.stderr)
        return 1
    except NoPathError as e:
        print(f"Pathfinding error: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
