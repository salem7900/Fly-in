from graph import Graph
from models import ZoneType


RESET = "\033[0m"

# Text styles
BOLD = "\033[1m"
DIM = "\033[2m"
UNDERLINE = "\033[4m"
ITALIC = "\033[3m"
REVERSED = "\033[7m"

ANSI_COLORS: dict[str, str] = {
    "black": "\033[30m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "white": "\033[37m",
    "orange": "\033[38;5;208m",
    "purple": "\033[38;5;129m",
    "darkred": "\033[38;5;88m",
}

BG_DARKRED = "\033[48;5;52m"
BG_RESET = "\033[49m"

class Display:
    """Gestisce la rappresentazione grafica della simulazione.
    Va usata la flag --visual"""
    def __init__(
        self,
        graph: Graph,
        turns: list[list[tuple[int, str]]]
            ) -> None:
        """Salva in self._position il numero di droni in ogni zona alla fine
        di ogni turno."""
        self._graph = graph
        self._turns = turns
        self._position: dict[int, str] = {}
        self._in_flight: dict[int, tuple[str, str]] = {}
        self._delivered: int = 0

        start = self._graph.start.name
        self._end = self._graph.end.name
        self._position = {
            i: start for i in range(1, self._graph.nb_drones + 1)
        }

    def _zone_ansi(self, name: str) -> str:
        """Ritorna il codice ANSI di una zona, o '' se non c'è."""
        zone = self._graph.get_zone(name)
        color = ANSI_COLORS.get(zone.color, "") if zone.color else ""
        if zone.zone_type == ZoneType.RESTRICTED:
            pattern = f"{BG_DARKRED}{BOLD}"
        elif zone.zone_type == ZoneType.PRIORITY:
            pattern = f"{ITALIC}"
        else:
            pattern = ""        
        return f"{pattern}{color}"

    def _colorize(self, move: str, in_conn: bool = False) -> str:
        """Riceve il movimento di un drone e lo colora del colore della Zone
        usando ANSI.

        I droni in viaggio verso una zona restricted vengono scritti
        in grassetto.

        Args:
            move: 'id_drone-posizione'.
            in_conn: True se il drone è in una connection
            verso una zona restricted.
        """
        position = move.split("-")[-1]
        ansi = self._zone_ansi(position)
        style = BOLD if in_conn else ""
        if not ansi and not style:
            return move
        return f"{style}{ansi}{move}{RESET}"

    def _format_turn(self, turn: list[tuple[int, str]]) -> str:
        """Restituisce la versione colorata di ogni turno."""
        moves = [
            self._colorize(text, text.count("-") == 2)
            for _, text in turn
            ]
        return " ".join(moves)

    def _drone_counter(self) -> dict[str, int]:
        """Conta quanti droni ci sono in ogni zona."""
        zones: dict[str, int] = {}
        for zone_name in self._position.values():
            zones[zone_name] = zones.get(zone_name, 0) + 1
        return zones

    def _apply_turn(self, turn: list[tuple[int, str]]) -> None:
        """
        Simula un turno di movimenti e calcola quanti droni ci sono
        in ogni zona e connessione.
        """
        for id, text in turn:
            tokens = text.split("-")
            if len(tokens) == 2:
                self._position[id] = tokens[1]
                self._in_flight.pop(id, None)
                if self._position[id] == self._end:
                    self._position.pop(id, None)
                    self._delivered += 1
            else:
                self._in_flight[id] = (tokens[1], tokens[2])
                self._position.pop(id)

    def _format_status(self, zones: dict[str, int]) -> str:
        """Legge e formatta il conteggio delle zone e la capienza
        massima di ogni zona."""
        result: list[str] = []
        for name, count in zones.items():
            zone = self._graph.get_zone(name)
            cap = ("inf" if zone.is_start or zone.is_end
                   else str(zone.max_drones))
            label = f"{name} {count}/{cap}"
            ansi = self._zone_ansi(name)
            result.append(f"{ansi}{label}{RESET}" if ansi else label)
        if self._delivered:
            result.append(f"\033[31mArrived: {self._delivered}{RESET}")
        return " ".join(result)

    def display(self) -> None:
        """Stampa a schermo il numero del turno, le mosse fatte dai droni
        in quel turno e il numero di droni in ogni zona."""
        for n, turn in enumerate(self._turns, 1):
            header = (f"{DIM}──{RESET} {BOLD}Turn {n}"
                      f"{RESET} {DIM}{'─' * 50}{RESET}")
            moves_label = f"{DIM}Moves:{RESET}"
            zones_label = f"{DIM}Zones:{RESET}"

            print(header)
            print(f"  {moves_label}  {self._format_turn(turn)}")
            self._apply_turn(turn)
            zones = self._drone_counter()
            status = self._format_status(zones)
            if status:
                print(f"  {zones_label}  {status}")
            print()
