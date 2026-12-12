from Buff import *
from Lightcone import Lightcone
from Attributes import *
from Character import Character


class NoShiftsOnRainyDays(Lightcone):
    name = "No Shifts on Rainy Days"
    path = Path.DESTRUCTION
    baseHP = 953
    baseATK = 582
    baseDEF = 529

    def __init__(self, wearerRole, level=1):
        super().__init__(wearerRole, level)
        self._resetState()

    def _resetState(self):
        self._snackExp = -1
        self._icedExp = 3
        self._ownActionId = -10
        self._ultActionId = -10
        self._ultMidTurn = False

    def _turnEndsDone(self, midTurn: bool) -> int:
        idx = getattr(getattr(self, "wearer", None), "turn", 0)
        return max(0, idx - 1) if midTurn else idx

    def _goodMood(self, active: bool) -> Buff:
        ShredAmount = 0.02 * self.level + 0.10
        return Buff("NoShiftsGoodMood", StatTypes.SHRED, ShredAmount if active else 0, self.wearerRole, [AtkType.BSC, AtkType.EBSC, AtkType.UEBSC, AtkType.ULT],
                    1, 1, Role.SELF, TickDown.PERM)

    def _icedDrink(self) -> Buff:
        ShredAmount = 0.02 * self.level + 0.10
        return Buff("NoShiftsIcedDrink", StatTypes.SHRED, ShredAmount, self.wearerRole, [AtkType.BSC, AtkType.EBSC, AtkType.UEBSC, AtkType.ULT],3, 1, self.wearerRole, TickDown.END)

    def equip(self):
        bl, dbl, al, dl, hl, sl = super().equip()
        self._resetState()
        CdAmount = 0.04 * self.level + 0.20
        ErrAmount = 0.02 * self.level + 0.10
        bl.append(Buff("NoShiftsCD", StatTypes.CD_PERCENT, CdAmount, self.wearerRole, [AtkType.ALL], 1, 1, Role.SELF, TickDown.PERM))
        bl.append(Buff("NoShiftsERR", StatTypes.ERR_PERCENT, ErrAmount, self.wearerRole, [AtkType.ALL], 1, 1, Role.SELF, TickDown.PERM))
        bl.append(self._icedDrink())
        return bl, dbl, al, dl, hl, sl

    def useSkl(self, enemyID=-1):
        bl, dbl, al, dl, hl, sl = super().useSkl(enemyID)
        self._ownActionId = Character.actionId
        return bl, dbl, al, dl, hl, sl

    def useBsc(self, enemyID=-1):
        bl, dbl, al, dl, hl, sl = super().useBsc(enemyID)
        AtkAmount = 0.03 * self.level + 0.17
        midTurn = self._ultMidTurn if Character.actionId == self._ultActionId else True
        if Character.actionId != self._ultActionId:
            self._ownActionId = Character.actionId
        bl.append(Buff("NoShiftsSnack", StatTypes.ATK_PERCENT, AtkAmount, self.wearerRole, [AtkType.ALL],2, 1, self.wearerRole, TickDown.END))
        done = self._turnEndsDone(midTurn)
        self._snackExp = done + 2
        bl.append(self._goodMood(self._icedExp > done))
        return bl, dbl, al, dl, hl, sl

    def useUlt(self, enemyID=-1):
        bl, dbl, al, dl, hl, sl = super().useUlt(enemyID)
        # An Ultimate right after her own action comes before the end of her turn (still inside it); otherwise it is between turns
        midTurn = (Character.actionId - 1 == self._ownActionId)
        self._ultActionId, self._ultMidTurn = Character.actionId, midTurn
        done = self._turnEndsDone(midTurn)
        bl.append(self._icedDrink())
        self._icedExp = done + 3
        bl.append(self._goodMood(self._snackExp > done))
        return bl, dbl, al, dl, hl, sl