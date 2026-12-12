from Relic import Relic
from Buff import Buff
from Delay_Text import *
from Attributes import *


class TheEdaciousHeretic(Relic):
    name = "The Edacious Heretic"

    def __init__(self, wearerRole, setType):
        super().__init__(wearerRole, setType)

    def equip(self):
        bl, dbl, al, dl, hl, sl = super().equip()
        bl.append(Buff("HereticCD", StatTypes.CD_PERCENT, 0.16, self.wearerRole, [AtkType.ALL], 1, 1, Role.SELF, TickDown.PERM))
        if self.setType == 4:
            bl.append(Buff("HereticBasicDMG", StatTypes.DMG_PERCENT, 0.36, self.wearerRole, [AtkType.BSC,AtkType.EBSC,AtkType.UEBSC], 1, 1, Role.SELF,TickDown.PERM))
        return bl, dbl, al, dl, hl, sl

    def useBsc(self, enemyID=-1):
        bl, dbl, al, dl, hl, sl = super().useBsc(enemyID)
        if self.setType == 4:
            bl.append(Buff("HereticBasicATK", StatTypes.ATK_PERCENT, 0.20, self.wearerRole, [AtkType.ALL], 2, 1, Role.SELF,TickDown.END))
        return bl, dbl, al, dl, hl, sl