import logging

from Character import Character
from RelicStats import RelicStats
from Result import *
from Buff import *
from Delay_Text import *
from Lightcones.Harmony.PastAndFuture import PastAndFuture
from Lightcones.Harmony.ButTheBattleIsntOver import ButTheBattleIsntOver
from Lightcones.Harmony.AGroundedAscent import AGroundedAscentSunday
from Relics.SacerdosRelivedOrdeal import SacerdosSunday
from Planars.BrokenKeel import BrokenKeel
from Turn_Text import Turn

logger = logging.getLogger(__name__)


class Sunday(Character):
    # Standard Character Settings
    name = "Sunday"
    path = Path.HARMONY
    element = Element.IMAGINARY
    scaling = Scaling.ATK
    baseHP = 1242
    baseATK = 640
    baseDEF = 534
    baseSPD = 96
    maxEnergy = 130
    currEnergy = 65 + 25  # Bonus 25 from major trace 2
    ultCost = 130
    currAV = 0
    aggro = 100
    dmgDct = {AtkType.BSC: 0, AtkType.BRK: 0}  # Adjust accordingly

    # Unique Character Properties
    targetSummonRole = None
    targetEnergyCap = None
    cdStat = None
    targetCR = None
    firstUlt = True
    Tech = True
    beatifiedLeft = 0

    # Relic Settings
    # First 12 entries are sub rolls: SPD, HP, ATK, DEF, HP%, ATK%, DEF%, BE%, EHR%, RES%, CR%, CD%
    # Last 4 entries are main stats: Body, Boots, Sphere, Rope

    def __init__(self, pos: int, role: Role, defaultTarget: int = -1, lc=None, r1=None, r2=None, pl=None, subs=None,
                 eidolon=0, rotation=None, targetPrio=Priority.DEFAULT, targetRole=Role.DPS) -> None:
        super().__init__(pos, role, defaultTarget, eidolon, targetPrio)
        self.lightcone = lc if lc else AGroundedAscentSunday(role, level=1, targetRole=targetRole)
        self.relic1 = r1 if r1 else SacerdosSunday(role, 4, targetRole=targetRole)
        self.relic2 = None if self.relic1.setType == 4 else (r2 if r2 else None)
        self.planar = pl if pl else BrokenKeel(role)
        # Fast Sunday Build RelicStats(14, 4, 0, 4, 4, 0, 4, 4, 4, 4, 0, 6, StatTypes.CD_PERCENT, StatTypes.SPD, StatTypes.DEF_PERCENT, StatTypes.ERR_PERCENT)
        # Normal Sunday Build RelicStats(4, 4, 0, 4, 4, 0, 4, 4, 4, 10, 0, 10, StatTypes.CD_PERCENT, StatTypes.SPD, StatTypes.DEF_PERCENT, StatTypes.ERR_PERCENT)
        self.relicStats = subs if subs else RelicStats(14, 4, 0, 4, 4, 0, 4, 4, 4, 4, 0, 6, StatTypes.CD_PERCENT, StatTypes.SPD, StatTypes.DEF_PERCENT, StatTypes.ERR_PERCENT)
        self.rotation = rotation if rotation else ["E"]
        self.targetRole = targetRole
        self.beatifiedLeft = 0

    def equip(self):
        bl, dbl, al, dl, hl, sl = super().equip()
        bl.append(Buff("SundayTraceCD", StatTypes.CD_PERCENT, 0.373, self.role, [AtkType.ALL]))
        bl.append(Buff("SundayTraceERS", StatTypes.ERS_PERCENT, 0.18, self.role, [AtkType.ALL]))
        bl.append(Buff("SundayTraceDEF", StatTypes.DEF_PERCENT, 0.125, self.role, [AtkType.ALL]))
        return bl, dbl, al, dl, hl, sl

    def useBsc(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useBsc(enemyID)
        e3Mul = 1.1 if self.eidolon >= 3 else 1.0
        tl.append(Turn(self.name, self.role, self.bestEnemy(enemyID), Targeting.SINGLE, [AtkType.BSC], [Element.IMAGINARY],[e3Mul, 0], [10, 0], 20, Scaling.ATK, 1, "SundayBasic"))
        return bl, dbl, al, dl, tl, hl, sl

    def takeTurn(self) -> str:
        self.beatifiedLeft = max(0, self.beatifiedLeft - 1)
        return super().takeTurn()

    def _targetUnits(self):
        team = Character._current_player_team or []
        target = next((c for c in team if c.role == self.targetRole), None)
        memo = None
        if target is not None:
            memo = next((m for m in team if getattr(m, "isMemosprite", False) and m.MemoSummonerName == target.name and m.MemoActive), None)
        return target, memo

    def useSkl(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useSkl(enemyID)
        target, memo = self._targetUnits()
        hasSummon = self.targetSummonRole is not None or memo is not None
        e5DMG = 0.33 if self.eidolon >= 5 else 0.30
        e5SummonBoost = 0.55 if self.eidolon >= 5 else 0.50
        e5CR = 0.22 if self.eidolon >= 5 else 0.20
        e6Stacks = 3 if self.eidolon >= 6 else 1
        talentTurns = 4 if self.eidolon >= 6 else 3
        dmgBoost = e5DMG + (e5SummonBoost if hasSummon else 0)
        sp = 0 if self.beatifiedLeft > 0 else -1
        if self.Tech:
            bl.append(Buff("SundaySklTechDMG", StatTypes.DMG_PERCENT, 0.50, self.targetRole, [AtkType.ALL], 2, 1, self.targetRole, TickDown.END))
        self.Tech = False
        bl.append(Buff("SundaySklDMG", StatTypes.DMG_PERCENT, dmgBoost, self.targetRole, [AtkType.ALL], 2, 1, self.targetRole, TickDown.END))
        bl.append(Buff("SundaySklCR", StatTypes.CR_PERCENT, e5CR, self.targetRole, [AtkType.ALL], talentTurns, e6Stacks, self.targetRole, TickDown.END))
        if self.eidolon >= 1:
            bl.append(Buff("SundayE1Shred", StatTypes.SHRED, 0.16, self.targetRole, [AtkType.ALL], 2, 1, self.targetRole, TickDown.END))
        if memo is not None:
            bl.append(Buff("SundaySklDMG", StatTypes.DMG_PERCENT, dmgBoost, memo.role, [AtkType.ALL], 2, 1, self.targetRole, TickDown.END))
            if self.eidolon >= 1:
                bl.append(Buff("SundayE1Shred", StatTypes.SHRED, 0.40, memo.role, [AtkType.ALL], 2, 1, self.targetRole, TickDown.END))
        tl.append(Turn(self.name, self.role, -1, Targeting.NA, [AtkType.SKL], [self.element], [0, 0], [0, 0], 30,self.scaling, sp, "SundaySkill"))
        if target is None or target.path != Path.HARMONY:
            al.append(Advance("SundayTargetADV", self.targetRole, 1.0))
            al.append(Advance("SundayTargetADV", self.targetRole, 0.1))
            if self.targetSummonRole is not None:
                al.append(Advance("SundaySummonADV", self.targetSummonRole, 1.0))
            if memo is not None and memo.currSPD > 1:
                al.append(Advance("SundayMemoADV", memo.role, 1.0))
        return bl, dbl, al, dl, tl, hl, sl

    def useUlt(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useUlt(enemyID)
        self.currEnergy = self.currEnergy - self.ultCost
        target, memo = self._targetUnits()
        e3Mul = 0.336 if self.eidolon >= 3 else 0.30
        e3Add = 0.128 if self.eidolon >= 3 else 0.12
        e5CR = 0.22 if self.eidolon >= 5 else 0.20
        EnergyBuff = max(40, self.targetEnergyCap * 0.200)
        SPAmount = 2 if (self.eidolon >= 2 and self.firstUlt) else 0
        tl.append(Turn(self.name, self.role, -1, Targeting.NA, [AtkType.ALL], [self.element], [0, 0], [0, 0], 5,self.scaling, SPAmount, "SundayUlt"))
        self.firstUlt = False
        if self.Tech:
            bl.append(Buff("SundaySklTechDMG", StatTypes.DMG_PERCENT, 0.50, self.targetRole, [AtkType.ALL], 2, 1, self.targetRole, TickDown.END))
        self.Tech = False
        bl.append(Buff("SundayUltERR", StatTypes.ERR_F, EnergyBuff, self.targetRole, [AtkType.ALL]))
        self.beatifiedLeft = 3
        for role in [self.targetRole] + ([memo.role] if memo is not None else []):
            bl.append(Buff("SundayBeatified", StatTypes.CD_PERCENT, self.cdStat * e3Mul + e3Add, role, [AtkType.ALL], 3, 1, self.role, TickDown.START))
            if self.eidolon >= 2:
                bl.append(Buff("SundayE2DMG", StatTypes.DMG_PERCENT, 0.30, role, [AtkType.ALL], 3, 1, self.role, TickDown.START))
        if self.eidolon >= 6:
            bl.append(Buff("SundaySklCR", StatTypes.CR_PERCENT, e5CR, self.targetRole, [AtkType.ALL], 4, 3, self.targetRole, TickDown.END))
        return bl, dbl, al, dl, tl, hl, sl

    def handleSpecialStart(self, specialRes):
        bl, dbl, al, dl, tl, hl, sl = super().handleSpecialStart(specialRes)
        self.targetSummonRole = specialRes.attr1
        self.targetEnergyCap = specialRes.attr2
        self.cdStat = specialRes.attr3
        if self.eidolon >= 4 and specialRes.attr4:
            bl.append(Buff("SundayE4ERR", StatTypes.ERR_T, 8, self.role))
        return bl, dbl, al, dl, tl, hl, sl

    def handleSpecialEnd(self, specialRes):
        bl, dbl, al, dl, tl, hl, sl = super().handleSpecialEnd(specialRes)
        self.targetCR = specialRes.attr1
        excessCR = max(0, self.targetCR - 1.0)
        if self.eidolon == 6:
            bl.append(Buff("SundayE6CD", StatTypes.CD_PERCENT, excessCR * 2, self.targetRole))
        return bl, dbl, al, dl, tl, hl, sl