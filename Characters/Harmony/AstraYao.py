from Buff import Buff
from Character import Character
from Delay_Text import *
from Lightcones.Harmony.DanceDanceDance import DanceDanceDance
from Lightcones.Harmony.ShineBrightLikeHer import ShineBrightLikeHer
from Attributes import *
from Planars.SprightlyVonwacq import SprightlyVonwacq
from RelicStats import RelicStats
from Relics.TheEdaciousHeretic import TheEdaciousHeretic
from Result import Result, Special
from Turn_Text import Turn
from Buff import Debuff
from math import floor


class AstraYao(Character):
    # Standard Character Settings
    name = "AstraYao"
    path = Path.HARMONY
    element = Element.QUANTUM
    scaling = Scaling.ATK
    baseHP = 1242
    baseATK = 660
    baseDEF = 461
    baseSPD = 99
    maxEnergy = 240
    ultCost = 240
    currEnergy = 120
    currAV = 0
    aggro = 100
    dmgDct = {AtkType.BSC: 0, AtkType.SPECIAL: 0, AtkType.BRK: 0}

    # Unique Character Properties
    atkStat = 0.0
    skillAtkStat = 0.0   # the ATK her Skill buff is calculated from (atkStat without Robin - Summeretto's Deviated Chords ATK and without her own Skill buff)
    EnhancedBasicCount = 0
    Tech = True
    UltDuration = 0
    Basic_attacks = (AtkType.BSC, AtkType.EBSC, AtkType.UEBSC)
    UltCounter = 0
    TechniqueSP = True

    # Relic Settings

    def __init__(self, pos: int, role: Role, defaultTarget: int = -1, eidolon=0, lc=None, r1=None, r2=None, pl=None,
                 subs=None, rotation=None, targetPrio=Priority.DEFAULT) -> None:
        super().__init__(pos, role, defaultTarget, eidolon, targetPrio)
        self.lightcone = lc if lc else DanceDanceDance(role,5)
        self.relic1 = r1 if r1 else TheEdaciousHeretic(role, 4)
        self.relic2 = None if self.relic1.setType == 4 else (r2 if r2 else None)
        self.planar = pl if pl else SprightlyVonwacq(role)
        self.relicStats = subs if subs else RelicStats(7, 2, 2, 2, 2, 12, 2, 2, 2, 2, 10, 3, StatTypes.ATK_PERCENT,
                                                       StatTypes.SPD, StatTypes.ATK_PERCENT, StatTypes.ERR_PERCENT)
        self.rotation = rotation if rotation else ["A", "A", "E"]

    def equip(self):
        bl, dbl, al, dl, hl, sl = super().equip()
        bl.append(Buff("AstraYaoTraceATK", StatTypes.ATK_PERCENT, 0.18, self.role))
        bl.append(Buff("AstraYaoTraceDMG", StatTypes.DMG_PERCENT, 0.224, self.role))
        bl.append(Buff("AstraYaoTraceSPD", StatTypes.SPD, 5, self.role))
        bl.append(Buff("AstraYaoTrace1CR", StatTypes.CR_PERCENT, 0.50, self.role, [AtkType.ALL], 1, 1, Role.SELF, TickDown.PERM))
        return bl, dbl, al, dl, hl, sl

    def _isAttack(self, turn: Turn) -> bool:
        return turn.moveName not in bonusDMG and turn.moveName not in TrueDamageSources and turn.targeting != Targeting.NA

    def _isBasicAtk(self, turn: Turn) -> bool:
        return self._isAttack(turn) and any(t in self.Basic_attacks for t in turn.atkType)

    def _e1Turns(self, turn: Turn, result: Result) -> list:
        if (self.eidolon < 1 or self.UltDuration <= 0 or not self._isBasicAtk(turn)
                or not result.enemiesHit or result.TotalDamage <= 0):
            return []
        baseDMG = result.TotalDamage - getattr(result, "trueDMG", 0.0)
        if baseDMG <= 0:
            return []
        target = max(result.enemiesHit, key=lambda e: e.currHP)       # hit target with the highest current HP
        return [Turn(self.name, self.role, target.enemyID, Targeting.SINGLE, [AtkType.ADD], [self.element],
                     [0.24 * baseDMG, 0], [0, 0], 0, self.scaling, 0, "AstraYaoE1TrueDMG")]

    def basicTurn(self, target: int, enhanced: bool, spChange: int, name: str) -> Turn:
        e5Mul = 1.1 if self.eidolon >= 5 else 1
        e5EnhancedMul = 1.76 if self.eidolon >= 5 else 1.6
        Trace2ExtraEnergy = 30 if self.eidolon >= 1 else 10
        e4ExtraMult = 1.6 if self.eidolon >= 4 else 1.0
        if enhanced:
            return Turn(self.name, self.role, target, Targeting.AOE, [AtkType.BSC], [self.element],
                        [e5EnhancedMul * e4ExtraMult, 0], [20, 0], 30 + Trace2ExtraEnergy, self.scaling, spChange, name)
        return Turn(self.name, self.role, target, Targeting.SINGLE, [AtkType.BSC], [self.element],
                    [e5Mul, 0], [10, 0], 20, self.scaling, spChange, name)

    def useBsc(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useBsc(enemyID)
        if self.EnhancedBasicCount > 0:
            tl.append(self.basicTurn(self.bestEnemy(enemyID), True, 1, "AstraYaoEnhancedBasic"))
            self.EnhancedBasicCount -= 1
        else:
            tl.append(self.basicTurn(self.bestEnemy(enemyID), False, 1, "AstraYaoBasic"))
        return bl, dbl, al, dl, tl, hl, sl

    @staticmethod
    def partner(name: str):
        return next((c for c in (Character._current_player_team or []) if c.name == name), None)

    @staticmethod
    def mergeInto(dst, src):
        for d, s in zip(dst, src):
            d.extend(s)

    def zonedMinuetPianissimo(self, target: int = -1):
        bl, dbl, al, dl, tl, hl, sl = super().useBsc(target)
        e5Mul = 1.1 if self.eidolon >= 5 else 1.0
        tl.append(Turn(self.name, self.role, target if target != -1 else self.bestEnemy(-1), Targeting.BLAST, [AtkType.BSC], [self.element],
                       [1.80 * e5Mul, 0.90 * e5Mul], [20, 10], 10, self.scaling, 0, "AstraYaoMinuetPianissimo"))
        return bl, dbl, al, dl, tl, hl, sl

    def zonedCadenzaCascade(self, target: int = -1):
        bl, dbl, al, dl, tl, hl, sl = super().useBsc(target)
        tl.append(self.basicTurn(target if target != -1 else self.bestEnemy(-1), True, 0, "AstraYaoCadenzaCascade"))
        return bl, dbl, al, dl, tl, hl, sl

    def useSkl(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl= super().useSkl(enemyID)
        e3Mul = 0.264 if self.eidolon >= 3 else 0.24
        e3Flat = 330 if self.eidolon >= 3 else 300
        e2ExtraMult = 0.12 if self.eidolon >= 2 else 0
        SPUse = 0 if self.TechniqueSP else -1
        self.TechniqueSP = False
        tl.append(Turn(self.name, self.role, -1, Targeting.NA, [AtkType.SKL], [self.element], [0, 0], [0, 0], 30,
                       self.scaling, SPUse, "AstraYaoSkill"))
        bl.append(Buff("AstraYaoSkillATK", StatTypes.ATK, self.skillAtkStat * (e3Mul+e2ExtraMult) + e3Flat, Role.ALL, [AtkType.ALL], 3, 1, self.role, TickDown.START))
        self.EnhancedBasicCount = 2
        return bl, dbl, al, dl, tl, hl, sl

    def useUlt(self, enemyID=-1):
        self.currEnergy = self.currEnergy - self.ultCost
        bl, dbl, al, dl, tl, hl, sl = super().useUlt(enemyID)
        e5Mul = 3.52 if self.eidolon >= 5 else 3.20
        e5VulnAmount = 0.352 if self.eidolon >= 5 else 0.32
        e4ExtraMult = 2.0 if self.eidolon >= 4 else 1.0
        tl.append(Turn(self.name, self.role, self.bestEnemy(enemyID), Targeting.AOE, [AtkType.ULT], [self.element],
                       [e5Mul * e4ExtraMult, 0], [20, 0], 5, self.scaling, 0, "AstraYaoUlt"))
        dbl.append(Debuff("AstraYaoUltVuln", self.role, StatTypes.VULN, e5VulnAmount, Role.ALL, [AtkType.ALL], 4,1, Targeting.AOE))
        self.UltDuration = 4
        if self.eidolon == 6:
            bl.append(Buff("AstraYaoUlte6Pen", StatTypes.PEN, 0.20, Role.ALL,[AtkType.ALL], 4, 1, self.role, TickDown.START))
            if self.UltCounter % 4 == 0:
                self.currEnergy = self.currEnergy + 240
            self.UltCounter += 1
        ellen = self.partner("Ellen")
        if ellen is None:
            self.currEnergy = self.currEnergy + 40
        else:
            self.mergeInto((bl, dbl, al, dl, tl, hl, sl), self.zonedCadenzaCascade(ellen.markedTarget()))
            self.mergeInto((bl, dbl, al, dl, tl, hl, sl), ellen.zonedAfterAstraYaoUlt())
        return bl, dbl, al, dl, tl, hl, sl

    def allyTurn(self, turn: Turn, result: Result):
        bl, dbl, al, dl, tl, hl, sl = super().allyTurn(turn, result)
        e5Mul = 0.44 if self.eidolon >= 5 else 0.40
        e3Mul = 0.055 if self.eidolon >= 3 else 0.05
        if self._isBasicAtk(turn) and result.TotalDamage > 0 and self.UltDuration > 0:
            tl.append(Turn(self.name, self.role, self.bestEnemy(-1), Targeting.SINGLE, [AtkType.ADD], [self.element],
                           [e5Mul, 0], [0, 0], 0, self.scaling, 0, "AstraYaoADDBasic"))
            bl.append(Buff("AstraYaoTalentDMG", StatTypes.DMG_PERCENT, e3Mul, Role.ALL, [AtkType.BSC], 3, 10,self.role, TickDown.START))
            bl.append(Buff("AstraYaoTrace3DMG", StatTypes.DMG_PERCENT, 0.40, Role.ALL, [AtkType.ALL], 3, 1,self.role, TickDown.START))
            if self.eidolon >= 2:
                bl.append(Buff("AstraYaoE2CD", StatTypes.CD_PERCENT, 0.04, Role.ALL, [AtkType.ALL], 3, 10, self.role, TickDown.START))

        if self._isAttack(turn) and result.TotalDamage > 0:
            bl.append(Buff("AstraYaoTalentDMG", StatTypes.DMG_PERCENT, e3Mul, Role.ALL, [AtkType.BSC], 3, 10,self.role, TickDown.START))
            bl.append(Buff("AstraYaoTrace3DMG", StatTypes.DMG_PERCENT, 0.40, Role.ALL, [AtkType.ALL], 3, 1,self.role, TickDown.START))
            if self.eidolon >= 2:
                bl.append(Buff("AstraYaoE2CD", StatTypes.CD_PERCENT, 0.04, Role.ALL, [AtkType.ALL], 3, 10, self.role, TickDown.START))
        tl.extend(self._e1Turns(turn, result))
        return bl, dbl, al, dl, tl, hl, sl

    def ownTurn(self, turn: Turn, result: Result):
        bl, dbl, al, dl, tl, hl, sl = super().ownTurn(turn, result)
        tl.extend(self._e1Turns(turn, result))
        return bl, dbl, al, dl, tl, hl, sl

    def takeTurn(self) -> str:
        if self.UltDuration > 0:
            self.UltDuration -= 1
        return super().takeTurn()

    def handleSpecialStart(self, specialRes: Special):
        bl, dbl, al, dl, tl, hl, sl = super().handleSpecialStart(specialRes)
        self.atkStat = specialRes.attr1
        self.skillAtkStat = specialRes.attr2 if specialRes.attr2 else specialRes.attr1
        e3Mul = 0.055 if self.eidolon >= 3 else 0.05
        if self.Tech == True:
            self.Tech = False
            bl, dbl, al, dl, tl, hl, sl = self.extendLists(bl, dbl, al, dl, tl, hl, sl, *self.useSkl(-1))
            if self.eidolon == 6:
                for _ in range(10):
                    bl.append(Buff("AstraYaoTalentDMG", StatTypes.DMG_PERCENT, e3Mul, Role.ALL, [AtkType.BSC], 3, 10,
                                   self.role, TickDown.START))
                    if self.eidolon >= 2:
                        bl.append(Buff("AstraYaoE2CD", StatTypes.CD_PERCENT, 0.04, Role.ALL, [AtkType.ALL], 3, 10, self.role,
                                 TickDown.START))

        bl.append(Buff("AstraYaoATKtoCD", StatTypes.CD_PERCENT, min(max(floor((self.atkStat-2000)/200)*0.20, 0), 2.00), self.role, [AtkType.ALL], 1, 1,Role.SELF, TickDown.PERM))
        return bl, dbl, al, dl, tl, hl, sl