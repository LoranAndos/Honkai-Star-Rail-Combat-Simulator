from Delay_Text import *
from Lightcone import Lightcone
from Buff import *


class ShineBrightLikeHer(Lightcone):
    name = "Shine Bright Like Her"
    path = Path.HARMONY
    baseHP = 953
    baseATK = 582
    baseDEF = 529

    def __init__(self, wearerRole, level=1):
        super().__init__(wearerRole, level)

    def equip(self):
        bl, dbl, al, dl, hl, sl = super().equip()
        AtkAmount = self.level * 0.09 + 0.27
        bl.append(Buff("ShineBrightATK", StatTypes.ATK_PERCENT, AtkAmount, self.wearerRole, [AtkType.ALL], 1, 1, Role.SELF, TickDown.PERM))
        return bl, dbl, al, dl, hl, sl

    def useUlt(self, enemyID=-1):
        bl, dbl, al, dl, hl, sl = super().useUlt(enemyID)
        CdAmount = self.level * 0.10 + 0.30
        al.append(Advance(f"ShineBright{self.wearerRole}", Role.ALL, 0.24))
        bl.append(Buff("ShineBrightCD", StatTypes.CD_PERCENT, CdAmount, self.wearerRole, [AtkType.ALL], 4, 1, Role.SELF, TickDown.END))
        return bl, dbl, al, dl, hl, sl