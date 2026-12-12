from Buff import Buff
from Attributes import *
from Planar import Planar


class TheWondrousBananAmusementPark(Planar):
    name = "The Wondrous BananAmusement Park"

    def __init__(self, wearerRole: Role, summon=False):
        super().__init__(wearerRole)
        self.summon = summon

    def wearerHasSummonOrMemosprite(self) -> bool:
        from Character import Character
        wearer = next((c for c in (Character._current_player_team or []) if c.role == self.wearerRole), None)
        return wearer is not None and (bool(getattr(wearer, "hasSummon", False)) or bool(getattr(wearer, "hasMemosprite", False)))

    def equip(self):
        bl, dbl, al, dl, hl, sl = super().equip()
        bl.append(Buff("BananCD", StatTypes.CD_PERCENT, 0.16, self.wearerRole))
        if self.summon or self.wearerHasSummonOrMemosprite():
            bl.append(Buff("BananSummonCD", StatTypes.CD_PERCENT, 0.32, self.wearerRole))
        return bl, dbl, al, dl, hl, sl