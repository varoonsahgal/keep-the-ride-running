"""Everything one run of Pip needs, in one object. Every function in service/ receives it as `ctx`."""
import json
from pathlib import Path

from .model import ScriptedPip
from .world import ROOT

SERVICE = ROOT / "service"


def read_json(path):
    return json.loads(Path(path).read_text("utf-8"))


class Ctx:
    def __init__(self, world, release=None, config=None, clock=None, model=None):
        self.world = world
        self.clock = clock or world.clock
        self.orders, self.policies, self.rides = world.orders, world.policies, world.rides
        self.payments, self.tickets, self.outbox = world.payments, world.tickets, world.outbox
        self.db = world.desk                       # our own database, desk.db
        self.config = dict(read_json(SERVICE / "config.json"), **(config or {}))
        self.release = release or (ROOT / "releases" / "current.txt").read_text("utf-8").strip()
        self.manifest = read_json(ROOT / "releases" / f"{self.release}.json")
        self.model = model or ScriptedPip(self.manifest["model"])
        self.run_id = self.request_id = None
        self.memory = {}                           # gone when the process dies

    @property
    def token(self):
        return self.world.note("token_override") or read_json(SERVICE / "credentials.json")["token"]

    def log(self, line):
        with open(self.world.folder / "desk.log", "a", encoding="utf-8") as f:
            f.write(line + "\n")
