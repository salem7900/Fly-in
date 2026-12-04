from graph import Graph
from models import Drone, ZoneType


class SimulationError(Exception):
    """Errore sollevato quando la simulazione non può proseguire."""


class Simulation:
    """Simula il movimento dei droni in ogni turno"""
    def __init__(self, graph: Graph, drones: list[Drone]) -> None:
        """
        Args:
            graph (Graph): Mappa di tutte le Zone e Connection
            drones (list[Drone]): Lista di tutti i droni
        """
        self._graph: Graph = graph
        self._drones: list[Drone] = drones

        n_zones = len(graph.get_all_zones())
        self._max_turns: int = (len(drones) + 1) * (n_zones + 1) * 2

    @property
    def _is_over(self) -> bool:
        """True quando tutti i droni sono arrivati a destinazione."""
        return all(d.is_arrived for d in self._drones)

    def run(self) -> list[list[tuple[int, str]]]:
        """Simula i turni di movimento dei droni.
        Restituisce una lista con i movimenti svolti ogni turno."""
        turns: list[list[tuple[int, str]]] = []
        while not self._is_over:
            if len(turns) >= self._max_turns:
                raise SimulationError(
                    f"Simulation exceeded {self._max_turns} turns"
                )
            turns.append(self._step())
        return turns

    def _count_zones(self) -> dict[str, int]:
        """Conta quanti droni ci sono in ogni zona."""
        zone_count: dict[str, int] = {}
        for drone in self._drones:
            if drone.is_arrived:
                continue
            if drone.in_transit:
                zone = drone.next_zone
            else:
                zone = drone.position
            if zone is None:
                continue
            zone_count[zone] = zone_count.get(zone, 0) + 1
        return zone_count

    def _step(self) -> list[tuple[int, str]]:
        """Calcola un turno della simulazione.
        Restituisce una lista di tuple con il movimento di ogni drone."""
        zone_count = self._count_zones()
        link_usage: dict[frozenset[str], int] = {}
        moves: list[tuple[int, str]] = []

        active = sorted(    # Ordina i droni dal più vicino all'uscita
            (d for d in self._drones if not d.is_arrived and not d.in_transit),
            key=lambda d: len(d.path.zones) - 1 - d.step,
        )

        for drone in self._drones:
            if drone.in_transit:
                drone.step += 1
                drone.in_transit = False
                moves.append((drone.drone_id,
                              f"D{drone.drone_id}-{drone.position}"))

        for drone in active:
            current = drone.position
            new = drone.next_zone
            if new is None:
                continue
            conn = self._graph.get_connection(current, new)
            if conn is None:
                continue
            next_zone = self._graph.get_zone(new)
            pair = frozenset({current, new})
            if (
                zone_count.get(new, 0) < next_zone.max_drones
                or next_zone.is_start
                or next_zone.is_end
            ):
                if link_usage.get(pair, 0) >= conn.max_link_capacity:
                    continue
                if next_zone.zone_type == ZoneType.RESTRICTED:
                    drone.in_transit = True
                    message = f"D{drone.drone_id}-{current}-{new}"
                else:
                    drone.step += 1
                    message = f"D{drone.drone_id}-{new}"
                link_usage[pair] = link_usage.get(pair, 0) + 1
                zone_count[current] -= 1
                zone_count[new] = zone_count.get(new, 0) + 1
                moves.append((drone.drone_id, message))
        if not moves and not self._is_over:
            raise SimulationError("Simulation Error - No drone moved")
        return sorted(moves)
