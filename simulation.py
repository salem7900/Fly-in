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
        self._committed: list[Drone] = []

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

    def _apply_move(
        self,
        drone: Drone,
        zone_count: dict[str, int],
        link_usage: dict[frozenset[str], int],
    ) -> tuple[int, str]:
        """Muove il drone di un passo e restituisce (id, testo)."""
        current = drone.position
        new = drone.next_zone
        if new is None:
            raise SimulationError(f"D{drone.drone_id} has no next zone")
        if self._graph.get_zone(new).zone_type == ZoneType.RESTRICTED:
            drone.in_transit = True
            message = f"D{drone.drone_id}-{current}-{new}"
        else:
            drone.step += 1
            message = f"D{drone.drone_id}-{new}"
        pair = frozenset({current, new})
        link_usage[pair] = link_usage.get(pair, 0) + 1
        zone_count[current] = zone_count.get(current, 0) - 1
        zone_count[new] = zone_count.get(new, 0) + 1
        return (drone.drone_id, message)

    def _step(self) -> list[tuple[int, str]]:
        """Calcola un turno della simulazione.
        Restituisce una lista di tuple con il movimento di ogni drone."""
        zone_count = self._count_zones()
        link_usage: dict[frozenset[str], int] = {}
        pending_link: dict[frozenset[str], int] = {}
        moves: list[tuple[int, str]] = []
        leaving: dict[str, int] = {}
        committed = self._committed
        self._committed = []

        active = sorted(  # Ordina i droni dal più vicino all'uscita
            (
                d
                for d in self._drones
                if not d.is_arrived and
                not d.in_transit and
                d not in committed
            ),
            key=lambda d: len(d.path.zones) - 1 - d.step,
        )

        for drone in self._drones:
            if drone.in_transit:
                drone.step += 1
                drone.in_transit = False
                moves.append((drone.drone_id,
                              f"D{drone.drone_id}-{drone.position}"))
                current = drone.position
                new = drone.next_zone
                if new is None:
                    continue
                next_zone = self._graph.get_zone(new)
                conn = self._graph.get_connection(current, new)
                pair = frozenset({current, new})
                used = link_usage.get(pair, 0) + pending_link.get(pair, 0)
                clear = next_zone.is_end or (
                    zone_count.get(new, 0) < next_zone.max_drones
                )
                if clear and used < conn.max_link_capacity:
                    pending_link[pair] = pending_link.get(pair, 0) + 1
                    self._committed.append(drone)
                    leaving[current] = leaving.get(current, 0) + 1

        for drone in committed:
            moves.append(self._apply_move(drone, zone_count, link_usage))

        for drone in active:
            current = drone.position
            new = drone.next_zone
            if new is None:
                continue
            conn = self._graph.get_connection(current, new)
            next_zone = self._graph.get_zone(new)
            pair = frozenset({current, new})
            next_drones = zone_count.get(new, 0) - leaving.get(new, 0)
            if (
                next_drones < next_zone.max_drones
                or next_zone.is_start
                or next_zone.is_end
            ):
                if link_usage.get(pair, 0) >= conn.max_link_capacity:
                    continue
                moves.append(self._apply_move(drone, zone_count, link_usage))

        if not moves and not self._is_over:
            raise SimulationError("Simulation Error - No drone moved")
        return sorted(moves)
