from Buff import Buff
from Attributes import *
from Relic import Relic


class HunterOfGlacialForest(Relic):
    name = "Hunter of Glacial Forest"

    def __init__(self, wearerRole, setType, wearerEle=Element.ICE):
        super().__init__(wearerRole, setType)
        self.wearerEle = wearerEle

    def equip(self):
        bl, dbl, al, dl, hl, sl = super().equip()
        if self.wearerEle == Element.ICE:
            bl.append(Buff("GlacialDMG", StatTypes.DMG_PERCENT, 0.10, self.wearerRole, [AtkType.ALL], 1, 1, Role.SELF,
                           TickDown.PERM))
        return bl, dbl, al, dl, hl, sl

    def useUlt(self, enemyID=-1):
        bl, dbl, al, dl, hl, sl = super().useUlt(enemyID)
        if self.setType == 4:
            bl.append(Buff("GlacialCD",  StatTypes.CD_PERCENT, 0.25, self.wearerRole, turns=2, tdType=TickDown.END))
        return bl, dbl, al, dl, hl, sl
