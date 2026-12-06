import heapq

from graph import Graph
from models import Path, ZoneType


class NoPathError(Exception):
    """Errore nel caso non ci sia un percorso valido"""


class Pathfinder:
    """Calcola il path più breve con find_shortest_path()
    e un insieme di path validi con find_all_paths()."""

    def __init__(self, graph: Graph) -> None:
        """Riceve il graph che contiene l'elenco di zone adiacenti"""
        self._graph: Graph = graph

    def find_shortest_path(
        self, penalties: dict[frozenset[str], int] | None = None
    ) -> Path:
        """Trova il Path più breve tra start ed end.

        Usa il Dijkstra, il costo di ogni movimento è il costo d'entrata
        nella zona di destinazione (restricted=2, le altre=1). A parità
        di costo tra due Path vengono controllate le zone di Priorità.

        Returns:
            Il path dall'inizio alla fine e il suo costo in turni.

        Raises:
            NoPathError: Se la fine non può essere raggiunta.
        """
        if penalties is None:
            penalties = {}
        start = self._graph.start.name
        end = self._graph.end.name
        dist: dict[str, tuple[int, int]] = {start: (0, 0)}
        previous: dict[str, str] = {}
        heap: list[tuple[int, int, str]] = [(0, 0, start)]
        while heap:
            cost, priority, name = heapq.heappop(heap)
            if (cost, priority) > dist[name]:
                continue
            if name == end:
                break
            for neigh, _ in self._graph.get_neighbors(name):
                extra_cost = penalties.get(
                        frozenset({name, neigh.name}), 0)
                new_cost = cost + neigh.entry_cost + extra_cost
                extra_prio = 0 if neigh.zone_type == ZoneType.PRIORITY else 1
                new_priority = priority + extra_prio
                new_state = (new_cost, new_priority)
                if neigh.name not in dist or new_state < dist[neigh.name]:
                    dist[neigh.name] = new_state
                    previous[neigh.name] = name
                    heapq.heappush(heap, (new_cost, new_priority, neigh.name))

        if end not in dist:
            raise NoPathError("No path available from start_hub to end_hub")
        current = end
        shortest: list[str] = []
        while current != start:
            shortest.append(current)
            current = previous[current]
        shortest.append(start)
        shortest.reverse()
        real_cost = sum(
            self._graph.get_zone(z).entry_cost for z in shortest[1:]
            )
        path = Path(zones=tuple(shortest), cost=real_cost)
        return path

    def find_all_paths(self, n: int) -> list[Path]:
        """Restituisce fino a n Path validi"""
        penalties: dict[frozenset[str], int] = {}
        paths: list[Path] = []
        for _ in range(n):
            path = self.find_shortest_path(penalties)
            if path in paths:
                break
            paths.append(path)
            # zip accoppia due elementi di una lista e restituisce una tupla
            for a, b in zip(path.zones, path.zones[1:]):
                conn = frozenset({a, b})
                penalties[conn] = penalties.get(conn, 0) + 1
        return paths
