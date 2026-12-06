from graph import Graph
from models import Drone
from pathfinder import Pathfinder


class Scheduler:
    """Assegna a tutti i droni il Path che impiegherà meno turni ad
    arrivare ad end."""

    def __init__(self, graph: Graph) -> None:
        """Richiama Pathfinder per calcolare diversi Path per gestire
        più droni contemporaneamente

        Args:
            graph (Graph): oggetto Graph che contiene la mappa
            di Zones e Connections e il numero di droni.
        """
        self._graph = graph
        self._nb_drones = graph.nb_drones

        pf = Pathfinder(graph)
        self._paths = pf.find_all_paths(self._nb_drones)

    def assign(self) -> list[Drone]:
        """Assegna ad ogni drone il path che richiede meno turni."""
        load: list[int] = [0] * len(self._paths)
        drones: list[Drone] = []
        for i in range(1, self._nb_drones + 1):
            best = min(
                range(len(self._paths)),
                key=lambda p: self._paths[p].cost + load[p],
            )
            load[best] += 1
            drones.append(Drone(drone_id=i, path=self._paths[best]))
        return drones
