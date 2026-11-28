import heapq

from graph import Graph
from models import Path, ZoneType


class NoPathError(Exception):
    """Errore nel caso non ci sia un percorso valido"""


class Pathfinder:
    def __init__(self, graph: Graph) -> None:
        """Riceve il graph che contiene l'elenco di zone adiacenti"""
        self._graph: Graph = graph

    def find_shortest_path(self) -> Path:
        """Trova il Path più breve tra start ed end.

        Usa il Dijkstra, il costo di ogni movimento è il costo d'entrata
        nella zona di destinazione (restricted=2, le altre=1). A parità
        di costo tra due Path vengono controllate le zone di Priorità.

        Returns:
            Il path dall'inizio alla fine e il suo costo in turni.

        Raises:
            NoPathError: Se la fine non può essere raggiunta.
        """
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
                new_cost = neigh.entry_cost + cost
                extra = 0 if neigh.zone_type == ZoneType.PRIORITY else 1
                new_priority = priority + extra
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
        path = Path(zones=tuple(shortest), cost=dist[end][0])
        return path
