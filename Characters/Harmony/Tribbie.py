import logging

from Lightcones.Harmony.DanceDanceDance import DanceDanceDance
from Lightcones.Harmony.MemoriesOfThePast import MemoriesOfThePast
from Lightcones.Harmony.IfTimeWereAFlower import IfTimeWereAFlower
from Relics.PoetsDillWreath import PoetsDillWreath
from Relics.EagleOfTwilightLine import EagleOfTwilightLine
from Planars.BoneCollectionsSereneDemesne import BoneCollectionsSereneDemesne
from Planars.LushakaTheSunkenSeas import LushakaTheSunkenSeas
from Buff import *
from Character import Character
from RelicStats import RelicStats
from Result import *
from Turn_Text import Turn
from Healing import *

logger = logging.getLogger(__name__)

class Tribbie(Character):
    # Standard Character Properties
    name = "Tribbie"
    path = Path.HARMONY
    element = Element.QUANTUM
    scaling = Scaling.HP
    baseHP = 1047.8
    baseATK = 523.91
    baseDEF = 727.65
    baseSPD = 96
    maxEnergy = 120.0
    ultCost = 120.0
    currEnergy = 60
    currAV = 100.0
    aggro = 100
    dmgDct = {AtkType.BSC: 0.0 ,AtkType.FUA: 0.0 ,AtkType.ULT: 0.0 ,AtkType.ADD: 0.0 ,AtkType.BRK: 0.0, AtkType.SBK: 0.0}

    # Unique Character Properties
    CharacterList = []
    TeamHp = 0
    UltIsActive = False
    TriggerCount = 0
    E1_TRUE_MUL = 0.24

    E1_IGNORED_MOVES = {"TribbieE1TrueDMG", "AeonAhaELATrueDMG", "SongbirdsE1TrueDMG", "SilverWolf999BigFlippingSword"}
    OWN_BONUS_MOVES = {"TribbieAdditionalDamage", "TribbieE1TrueDMG"}
    # Relic Settings

    def __init__(self, pos: int, role: Role, defaultTarget: int = -1, lc = None, r1 = None, r2 = None, pl = None, subs = None, eidolon = 6, targetPrio = Priority.BROKEN, rotation = None) -> None:
        super().__init__(pos, role, defaultTarget, eidolon, targetPrio)
        self.lightcone = lc if lc else DanceDanceDance(self.role,5)
        self.relic1 = r1 if r1 else EagleOfTwilightLine(self.role,4, Element.QUANTUM)
        self.relic2 = None if self.relic1.setType == 4 else (r2 if r2 else None)
        self.planar = pl if pl else LushakaTheSunkenSeas(self.role)
        self.relicStats = subs if subs else RelicStats(11, 2, 2, 2, 4, 2, 2, 2, 2, 2, 4, 9, StatTypes.CR_PERCENT, StatTypes.SPD,
                                                       StatTypes.HP_PERCENT, StatTypes.ERR_PERCENT)
        self.rotation = rotation if rotation else ["A","A","E"]
        self.E2AddMultiplier = 1.2 if self.eidolon >= 2 else 1.0

    def equip(self):  # function to add base buffs to wearer
        bl, dbl, al, dl, hl, sl = super().equip()
        e5ResPen = 0.264 if self.eidolon >= 5 else 0.24
        bl.append(Buff("TribbieTraceCD", StatTypes.CD_PERCENT, 0.373, self.role))
        bl.append(Buff("TribbieTraceCR", StatTypes.ATK_PERCENT, 0.12, self.role))
        bl.append(Buff("TribbieTraceHP", StatTypes.HP_PERCENT, 0.10, self.role))
        bl.append(Buff("TribbieTechniqueBuff", StatTypes.ERR_F, 30, self.role))
        bl.append(Buff("Numinosity", StatTypes.PEN, e5ResPen, Role.ALL, [AtkType.ALL], 3, 1, self.role, TickDown.START))
        bl.append(Buff("TribbieTrace2HP", StatTypes.HP, 0.09 * self.TeamHp, self.role, [AtkType.ALL], 1, 1, self.role,TickDown.END))
        if self.eidolon >= 6:
            bl.append(Buff("TribbieE6FuaDamageBoost", StatTypes.DMG_PERCENT, 7.29, self.role, [AtkType.FUA],1,1,Role.SELF,TickDown.PERM))
        return bl, dbl, al, dl, hl, sl

    @staticmethod
    def _mergeActions(dst: tuple, src: tuple) -> tuple:
        for d, s in zip(dst, src):
            d.extend(s)
        return dst

    def _isAttack(self, turn: Turn) -> bool:
        return (turn.moveName not in bonusDMG and turn.moveName not in self.OWN_BONUS_MOVES
                and turn.moveName not in self.E1_IGNORED_MOVES)

    def _zoneTurns(self, turn: Turn, result: Result) -> list:
        tl = []
        if not self.UltIsActive or not result.enemiesHit or result.TotalDamage <= 0:
            return tl
        target = max(result.enemiesHit, key=lambda e: e.currHP)
        if self._isAttack(turn):
            e3AdditionalMulti = 0.132 if self.eidolon >= 3 else 0.12
            instances = len(result.enemiesHit) + (1 if self.eidolon >= 2 else 0)
            tl.append(Turn(self.name, self.role, target.enemyID, Targeting.SINGLE, [AtkType.ADD], [self.element],
                           [e3AdditionalMulti * instances * self.E2AddMultiplier, 0], [0, 0], 0, self.scaling, 0,
                           "TribbieAdditionalDamage"))
            logger.debug(f"Tribbie Zone: {instances} Additional DMG instance(s) on Enemy {target.enemyID} (highest HP among the hit)")
        if self.eidolon >= 1 and turn.moveName not in self.E1_IGNORED_MOVES:
            nonTrueDMG = result.TotalDamage - getattr(result, "trueDMG", 0.0)     # True DMG inside the hit does not count
            if nonTrueDMG > 0:
                trueDMG = self.E1_TRUE_MUL * nonTrueDMG
                tl.append(Turn(self.name, self.role, target.enemyID, Targeting.SINGLE, [AtkType.ADD], [self.element],
                               [trueDMG, 0], [0, 0], 0, self.scaling, 0, "TribbieE1TrueDMG"))
                logger.debug(f"Tribbie E1: {trueDMG:.1f} True DMG ({self.E1_TRUE_MUL:.0%} of {turn.moveName}'s {nonTrueDMG:.1f} non-True DMG) on Enemy {target.enemyID}")
        return tl

    def useBsc(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useBsc(enemyID)
        e3MultBasic = 0.33 if self.eidolon >= 5 else 0.3
        e3MultBasic2 = 0.165 if self.eidolon >= 5 else 0.15
        tl.append(Turn(self.name, self.role, self.bestEnemy(enemyID), Targeting.BLAST, [AtkType.BSC], [self.element],
                       [e3MultBasic, e3MultBasic2], [10, 5], 20, self.scaling, 1, "TribbieBasic"))
        return bl, dbl, al, dl, tl, hl, sl

    def useSkl(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useSkl(enemyID)
        e5ResPen = 0.264 if self.eidolon >= 5 else 0.24
        tl.append(Turn(self.name, self.role, self.bestEnemy(enemyID), Targeting.NA, [AtkType.SKL], [self.element],
                       [0,0], [0, 0], 30, self.scaling, -1, "TribbieSkill"))
        bl.append(Buff("Numinosity",StatTypes.PEN,e5ResPen,Role.ALL,[AtkType.ALL],3,1,self.role,TickDown.START))
        if self.eidolon >= 4:
            bl.append(Buff("TribbieE4DefShred",StatTypes.SHRED,0.18,Role.ALL,[AtkType.ALL],3,1,self.role,TickDown.START))
        return bl, dbl, al, dl, tl, hl, sl

    def useUlt(self, enemyID=-1):
        self.currEnergy = self.currEnergy - self.ultCost
        bl, dbl, al, dl, tl, hl, sl = super().useUlt(enemyID)
        e5MultUltimate = 0.33 if self.eidolon >= 5 else 0.3
        e5VulnUltimate = 0.33 if self.eidolon >= 5 else 0.3
        tl.append(Turn(self.name, self.role, self.bestEnemy(enemyID=-1), Targeting.AOE, [AtkType.ULT], [self.element],
                     [e5MultUltimate], [20,0], 5, self.scaling, 0, "TribbieUlt"))
        bl.append(Buff("TribbieUltVuln",StatTypes.VULN,e5VulnUltimate,Role.ALL,[AtkType.ALL],3,1,self.role,TickDown.START))
        dbl.append(Debuff("TribbieUltVulnPlaceHolderDebuff", self.role, StatTypes.VULN, 0, Role.ALL, [AtkType.ALL], 4))
        if self.eidolon == 6:
            self._mergeActions((bl, dbl, al, dl, tl, hl, sl), self.useFua(-1))
        return bl, dbl, al, dl, tl, hl, sl

    def allyTurn(self, turn: Turn, result: Result):
        bl, dbl, al, dl, tl, hl, sl = super().allyTurn(turn, result)

        tl.extend(self._zoneTurns(turn, result))      # Zone Additional DMG (highest-HP hit enemy) + E1 True DMG hit

        if self._isAttack(turn) and result.enemiesHit and result.TotalDamage > 0:
            bl.append(Buff(f"TribbieTrace1Energy{self.TriggerCount}", StatTypes.ERR_T, 1.5*len(result.enemiesHit), self.role, [AtkType.ALL], 1, 100, self.role, TickDown.START))
            self.TriggerCount += 1

        if result.turnName in UltimateList and (result.charName in self.CharacterList):
            self.CharacterList.remove(result.charName)
            # the Follow-up ATK comes on top of the Zone hits of that Ultimate (they used to be dropped here)
            self._mergeActions((bl, dbl, al, dl, tl, hl, sl), self.useFua(-1))

        return bl, dbl, al, dl, tl, hl, sl

    def ownTurn(self, turn: Turn, result: Result):
        bl, dbl, al, dl, tl, hl, sl = super().ownTurn(turn, result)

        tl.extend(self._zoneTurns(turn, result))      # Zone Additional DMG (highest-HP hit enemy) + E1 True DMG hit

        if self._isAttack(turn) and result.enemiesHit and result.TotalDamage > 0:
            bl.append(Buff(f"TribbieTrace1Energy{self.TriggerCount}", StatTypes.ERR_T, 1.5 * len(result.enemiesHit), self.role))
            self.TriggerCount += 1

        bl.append(Buff("TribbieTrace2HP",StatTypes.HP,0.09*self.TeamHp,self.role,[AtkType.ALL],1,1,self.role,TickDown.START))
        return bl, dbl, al, dl, tl, hl, sl

    def useFua(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useFua(enemyID)
        e5TalentFua = 0.198 if self.eidolon >= 3 else 0.18
        tl.append(Turn(self.name, self.role, self.bestEnemy(enemyID=-1), Targeting.AOE, [AtkType.FUA], [self.element],
                       [e5TalentFua], [5, 0], 5, self.scaling, 0, "TribbieTalentFua"))
        bl.append(Buff("TribbieTrace3Dmg", StatTypes.DMG_PERCENT, 0.72, self.role, [AtkType.ALL], 3, 3, self.role,TickDown.START))
        return bl, dbl, al, dl, tl, hl, sl

    def handleSpecialStart(self, specialRes: Special):
        bl, dbl, al, dl, tl, hl, sl = super().handleSpecialStart(specialRes)
        self.CharacterList = specialRes.attr1
        self.TeamHp = specialRes.attr2
        self.UltIsActive = specialRes.attr3
        return bl, dbl, al, dl, tl, hl, sl