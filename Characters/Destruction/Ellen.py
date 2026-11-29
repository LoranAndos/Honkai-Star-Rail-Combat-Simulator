import logging

from Buff import *
from Character import Character
from Delay_Text import *
from Delay_Text import Advance
from Healing import Healing
from Lightcones.Abundance.PostOpConversation import PostOpConversation
from Lightcones.Abundance.WhatIsReal import WhatIsReal
from Lightcones.Abundance.ScentAloneStaysTrue import ScentAloneStaysTrueLingsha
from Planars.BrokenKeel import BrokenKeel
from RelicStats import RelicStats
from Relics.WarriorGoddessOfSunAndThunder import WarriorGoddessOfSunAndThunder
from Result import *
from Result import Special
from Turn_Text import Turn

logger = logging.getLogger(__name__)


class Ellen(Character):
    # Standard Character Settings
    name = "Ellen"
    path = Path.DESTRUCTION
    element = Element.ICE
    scaling = Scaling.ATK
    baseHP = 1203
    baseATK = 757
    baseDEF = 534
    baseSPD = 96
    maxEnergy = 240
    currEnergy = 120
    ultCost = 240
    currAV = 0
    aggro = 125
    dmgDct = {AtkType.BSC: 0, AtkType.FUA: 0, AtkType.SKL: 0, AtkType.ULT: 0, AtkType.BRK: 0, AtkType.SBK: 0}  # Adjust accordingly

    # Unique Character Properties
    hasSummon = True
    SharksGottaBite = 0

    # Relic Settings
    # First 12 entries are sub rolls: SPD, HP, ATK, DEF, HP%, ATK%, DEF%, BE%, EHR%, RES%, CR%, CD%
    # Last 4 entries are main stats: Body, Boots, Sphere, Rope

    def __init__(self, pos: int, role: Role, defaultTarget: int = -1, lc=None, r1=None, r2=None, pl=None, subs=None,
                 eidolon=0, targetPrio=Priority.DEFAULT, rotation=None) -> None:
        super().__init__(pos, role, defaultTarget, eidolon, targetPrio)
        self.lightcone = lc if lc else PostOpConversation(role,5)
        self.relic1 = r1 if r1 else WarriorGoddessOfSunAndThunder(role, 4)
        self.relic2 = None if self.relic1.setType == 4 else (r2 if r2 else None)
        self.planar = pl if pl else BrokenKeel(role)
        rope = StatTypes.BE_PERCENT if self.lightcone.name == "Post-Op Conversation" else StatTypes.ERR_PERCENT
        self.relicStats = subs if subs else RelicStats(12, 4, 0, 4, 4, 0, 4, 12, 4, 4, 0, 0, StatTypes.OGH_PERCENT, StatTypes.SPD,
                                                       StatTypes.ATK_PERCENT, rope)
        self.rotation = rotation if rotation else ["E", "A", "A"]

    def equip(self):
        bl, dbl, al, dl, hl, sl = super().equip()
        bl.append(Buff("EllenTraceBE", StatTypes.SPD, 5, self.role))
        bl.append(Buff("EllenTraceATK", StatTypes.CR_PERCENT, 0.187, self.role))
        bl.append(Buff("EllenTraceHP", StatTypes.DMG_PERCENT, 0.144, self.role))
        return bl, dbl, al, dl, hl, sl

    def useBsc(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useBsc(enemyID)
        e5Mul = 1.1 if self.eidolon >= 5 else 1.0
        tl.append(Turn(self.name, self.role, self.bestEnemy(enemyID), Targeting.SINGLE, [AtkType.BSC], [self.element],
                       [e5Mul, 0], [10, 0], 20, self.scaling, 1, "EllenBasic"))
        return bl, dbl, al, dl, tl, hl, sl

    def useSkl(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useSkl(enemyID)

        return bl, dbl, al, dl, tl, hl, sl

    def useUlt(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useUlt(enemyID)
        self.currEnergy = self.currEnergy - self.ultCost

        return bl, dbl, al, dl, tl, hl, sl

    def ownTurn(self, turn: Turn, result: Result):
        bl, dbl, al, dl, tl, hl, sl = super().ownTurn(turn, result)
        if result.turnName == "SharkbooGoGo":
            return self.useFua(-1)

        return bl, dbl, al, dl, tl, hl, sl

    def allyTurn(self, turn: Turn, result: Result):
        bl, dbl, al, dl, tl, hl, sl = super().allyTurn(turn, result)
        if turn.moveName == "SharkbooGoGo":
            return self.useFua(-1)

        return bl, dbl, al, dl, tl, hl, sl

    def useFua(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useFua(enemyID)

        return bl, dbl, al, dl, tl, hl, sl

    def handleSpecialStart(self, specialRes: Special):
        bl, dbl, al, dl, tl, hl, sl = super().handleSpecialStart(specialRes)

        return bl, dbl, al, dl, tl, hl, sl