from .digital_product import DigitalProductTask
from .online_venture import OnlineVentureTask
from .niche_hunt import NicheHuntTask
from .scouted_venture import ScoutedVentureTask

TASKS = {"online_venture": OnlineVentureTask, "digital_product": DigitalProductTask,
         "scouted_venture": ScoutedVentureTask,
         "niche_hunt": NicheHuntTask}
