*This project has been created as part of the 42 curriculum by sabdalla.*

# Fly-in

## Description

Fly-in routes a fleet of drones from a start zone to an end zone through a
network of connected zones, in as few simulation turns as possible.

The program reads a map file, builds the graph, computes several routes,
assigns every drone to a route and simulates the flight turn by turn,
respecting zone capacities (`max_drones`), connection capacities
(`max_link_capacity`) and movement costs (`normal` and `priority` cost 1
turn, `restricted` costs 2 turns, `blocked` can never be entered).

The whole project is written in Python 3.10+, is fully object-oriented, fully
type-hinted (mypy) and flake8-compliant. No graph library is used: the graph,
the pathfinding and the scheduling are implemented from scratch.

## Instructions

### Installation

```
make install
```

This creates a virtual environment (`venv/`) and installs `flake8` and `mypy`.

### Execution

```
make run                                        # default map
make run MAP=maps/hard/01_maze_nightmare.txt    # choose a map
make run MAP=maps/medium/02_circular_loop.txt ARGS=--visual
```

Or directly:

```
venv/bin/python3 main.py <map_file> [--visual]
```

- Without options, stdout contains **only** the simulation output: one line
  per turn, moves separated by a space (`D1-roof1 D2-corridorA`). A drone
  heading to a restricted zone appears as `D<ID>-<connection>` during its
  flight (e.g. `D1-loop_b-exit_point`) and as `D<ID>-<zone>` when it arrives.
- With `--visual`, a colored step-by-step visualization is shown instead
  (see [Visual representation](#visual-representation)).
- Errors (invalid map, no path, simulation error, unreadable file) are printed
  on stderr and the program exits with a non-zero code. It never crashes with
  a traceback on invalid input.

### Other Makefile rules

| Rule | Description |
|---|---|
| `make debug` | Run the program with `pdb` |
| `make clean` | Remove `__pycache__`, `.mypy_cache`, `.pytest_cache` |
| `make lint` | `flake8` + `mypy` with the flags required by the subject |
| `make lint-strict` | `flake8` + `mypy --strict` |

### Project structure

```
main.py          entry point (argument parsing, orchestration, error handling)
parser.py        MapParser, ParseError
models.py        ZoneType, Zone, Connection, Path, Drone
graph.py         Graph (zones, adjacency lists)
pathfinder.py    Pathfinder (Dijkstra, multiple paths), NoPathError
scheduler.py     Scheduler (assigns each drone to a path)
simulation.py    Simulation (turn-by-turn engine), SimulationError
display.py       Display (colored visualization)
maps/            provided maps (easy, medium, hard, challenger)
```

### Map format

```
nb_drones: 2
start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [zone=normal color=blue]
hub: waypoint2 2 0 [zone=restricted max_drones=2]
end_hub: goal 3 0 [color=yellow]
connection: start-waypoint1
connection: waypoint1-waypoint2 [max_link_capacity=2]
connection: waypoint2-goal
```

The parser validates the whole file and reports the line and the cause of
the first error: missing or repeated `nb_drones`, `nb_drones` not first,
duplicate zone names, names containing `-`, non-integer coordinates, unknown
metadata keys, invalid zone types, non-positive capacities, unclosed or
malformed `[...]` blocks, connections to undefined zones, duplicate or
self-connections (`a-b` and `b-a` are the same connection), missing or repeated
`start_hub` / `end_hub`, blocked start or end. `max_drones` on start and end
is ignored (both are unlimited). A valid map with no path from start to end
is reported clearly instead of crashing.

## Algorithm and implementation strategy

The work is split in four independent stages, so that each one can be tested
and replaced separately.

### 1. Parsing and graph

`MapParser` reads the file line by line and builds immutable `Zone` and
`Connection` objects. `Graph` stores all zones (blocked ones included, they are
needed by the display) and builds adjacency lists, adding each connection to
both endpoints. `Graph.get_neighbors()` filters out blocked zones, so no
algorithm can ever route a drone through them. Connections are stored in a
dictionary keyed by `frozenset({a, b})`, which makes duplicate detection and
capacity lookups independent of the direction.

### 2. Pathfinding (`Pathfinder`)

- **Dijkstra with a binary heap (`heapq`)**. The cost of a move is the entry
  cost of the destination zone (1 or 2 turns).
- **Priority zones as a tie-breaker.** The heap key is
  `(cost, number_of_non_priority_zones, name)`: at equal cost, the path crossing
  more priority zones wins. Priority never makes a path more expensive.
- **No path** is reported with `NoPathError` when the heap is exhausted without
  reaching the end.
- **Several different paths** (`find_all_paths(n)`): Dijkstra is run
  repeatedly while adding a penalty to every edge already used by the paths
  found so far. The penalty only influences the *search*: the `cost` stored in
  each `Path` is always recomputed as the real cost in turns. The search stops
  at `n` paths or as soon as a path is found twice.

### 3. Scheduling (`Scheduler`)

Each drone is assigned greedily to the path with the best estimated arrival,
`path.cost + number of drones already assigned to that path`. With equal costs
it behaves like a round robin; with different costs it sends more drones on the
cheaper path. The scheduler only decides *which* path each drone follows; it
never decides what is physically possible.

### 4. Simulation (`Simulation`)

The simulation is the only component that enforces the rules, so any
assignment, even a bad one, produces a valid (maybe slow) output.

Each turn (`_step`):

1. Counts the drones per zone at the start of the turn.
2. **Drones in flight** towards a restricted zone arrive (they cannot wait on
   the connection). Their connection is freed in that same turn.
3. **Committed drones**: a drone that has just landed in a restricted zone and
   whose exit is guaranteed (room in the next zone and capacity on the link)
   is *committed*: next turn it moves first, before anybody else can take its
   resources. This guarantee is what allows another drone to start crossing
   towards that restricted zone while the previous one is still inside, which
   is needed to reach the optimum on maps such as `circular_loop` and
   `priority_puzzle`.
4. The other drones move in order of **distance from the end** (closest
   first), so a column of drones advances one step per turn: space freed this
   turn can be used this turn. A drone moves only if the destination zone has
   room (start and end are unlimited) and the link has free capacity;
   otherwise it waits and is omitted from the output line.
5. If nobody moves and drones are still on the map, `SimulationError` is raised
   (deadlock). `run()` also has a maximum number of turns as a safety net.

`Simulation` returns plain data (a list of turns, each a list of
`(drone_id, text)`); printing and colors are handled elsewhere.

### Complexity

Let V be the zones, E the connections, D the drones, P the paths searched
(P ≤ D) and T the number of turns.

- Parsing: O(lines).
- One Dijkstra: O((V + E) log V). `find_all_paths`: O(P (V + E) log V). Paths
  are computed **once** and cached in the scheduler, never recomputed during the
  simulation.
- Scheduling: O(D · P).
- Simulation: O(D log D) per turn (sorting by remaining distance), O(T · D log D)
  in total. Zone and link counters are dictionaries with O(1) access.
- Memory: O(V + E) for the graph, O(D) for the drones, O(T · D) for the stored
  moves; each `Path` is immutable and shared between drones.

### Results

Turns obtained on the provided maps (the required limit is +25% of the optimum):

| Map | Drones | Optimum | Result |
|---|---|---|---|
| easy / linear path | 2 | 4 | 4 |
| easy / simple fork | 4 | 4 | 4 |
| easy / basic capacity | 4 | 4 | 4 |
| medium / dead end trap | 5 | 8 | 8 |
| medium / circular loop | 6 | 10 | 10 |
| medium / priority puzzle | 5 | 6 | 6 |
| hard / maze nightmare | 8 | 13 | 13 |
| hard / capacity hell | 12 | 16 | 16 |
| hard / ultimate challenge | 15 | 26 | 27 |
| challenger / the impossible dream | 25 | 43 | 49 |

The challenger map (optional) is solved validly but not at the optimum: the
greedy estimate `cost + load` ignores that alternative paths share
capacity-1 gates. A reservation-table or time-expanded flow approach would be
the next step.

## Visual representation

`--visual` shows, for every turn:

- **Moves**: each move is colored with the `color` of its destination zone
  (zones without a color, or with a color name that has no ANSI equivalent, are
  left uncolored). Drones in flight on a connection to a restricted zone are
  bolded and drones in a priority zone are italicized so they can be told
  apart from normal moves.
- **Zones**: only the occupied zones, as `name count/capacity` (`inf` for the
  start and end zones), in the zone color. Restricted zones are highlighted and
  full zones are easy to spot, which shows at a glance **where drones pile up
  (bottlenecks)** and why a drone is waiting.
- **Arrived**: number of drones delivered so far.

The state is rebuilt by replaying the moves returned by the simulation, so the
display never depends on the simulation internals. Without `--visual`, no
ANSI code and no extra text is printed on stdout.

## Example

Input (`maps/example.txt`):

```
nb_drones: 2
start_hub: start 0 0
hub: w1 1 0
hub: w2 2 0
end_hub: goal 3 0
connection: start-w1
connection: w1-w2
connection: w2-goal
```

Command:

```
venv/bin/python3 main.py maps/example.txt
```

Output (4 turns, the optimum):

```
D1-w1
D1-w2 D2-w1
D1-goal D2-w2
D2-goal
```

With a restricted zone `r` between `start` and `goal`, a drone appears on the
connection during its first turn and in the zone during the second:

```
D1-start-r
D1-r
D1-goal
```

## Resources

- Dijkstra's algorithm: Cormen et al., *Introduction to Algorithms*, chapter
  on single-source shortest paths.
- Python documentation: [`heapq`](https://docs.python.org/3/library/heapq.html),
  [`dataclasses`](https://docs.python.org/3/library/dataclasses.html),
  [`enum`](https://docs.python.org/3/library/enum.html),
  [`argparse`](https://docs.python.org/3/library/argparse.html),
  [PEP 257](https://peps.python.org/pep-0257/) (docstrings),
  [PEP 484](https://peps.python.org/pep-0484/) (type hints).
- [mypy](https://mypy.readthedocs.io/) and [flake8](https://flake8.pycqa.org/)
  documentation.
- [ANSI escape codes](https://pylandschool.com/en/blog/article/ansi-color-table/).
- Multi-agent path finding and time-expanded networks, as background for the
  scheduling limits.

### Use of AI

AI (Claude) was used as a tutor and reviewer, not as a code generator to paste
blindly:

- **Design discussions**: project structure, class responsibilities, where each
  piece of logic should live, how to model the parser errors and the models.
- **Code review**: finding bugs and style problems (flake8/mypy) in code I wrote.
- **Explanations**: Dijkstra with `heapq`, `zip`, dictionaries with
  `frozenset` keys, `argparse`, pytest, ANSI codes.
- **Tests**: help writing the pytest suites (parser, pathfinder, scheduler,
  simulation, and a rule validator that replays the output). The tests are not
  part of the submission.
- **Debugging and optimization**: diagnosing why `circular_loop` and
  `priority_puzzle` lost turns (reservation of restricted zones) and
  suggesting the committed-drone mechanism.
- **README**: this document was drafted with AI and reviewed by me.

All AI-suggested code was reviewed, tested and is understood and explainable by
me.
